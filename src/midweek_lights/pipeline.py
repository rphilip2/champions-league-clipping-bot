"""The scheduled pipeline steps, called by .github/workflows/pipeline.yml.

Every step logs only counts and generic status, never titles, scripts, data or metrics:
Actions logs on a public repo are public (CLAUDE.md rule 2). Details go to Drive.
"""

from __future__ import annotations

import json
import logging
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from midweek_lights.config import Settings

log = logging.getLogger("midweek_lights")


def _live_data(settings: Settings):
    from midweek_lights.data.football_data import FootballDataClient
    from midweek_lights.data.models import Match, StandingRow
    from midweek_lights.data.qualification import games_left, outlooks
    from midweek_lights.video.script_spec import LiveData

    client = FootballDataClient(settings.football_data_api_key,
                                cache_dir=settings.cache_dir / "football-data")  # fmt: skip
    table = [StandingRow.from_api(r) for r in client.standings()]
    matches = [Match.from_api(m) for m in client.matches(stage="LEAGUE_STAGE")]
    return client, LiveData(table, outlooks(table, games_left(matches)))


def snapshot(settings: Settings, plans_folder: str) -> None:
    """Monday: save this week's fixtures, results and table to Drive for Claude's plan."""
    from midweek_lights.publish.drive import Drive

    client, _ = _live_data(settings)
    data = {
        "fetched_at": datetime.now(UTC).isoformat(),
        "standings": client.standings(),
        "matches": client.matches(),
    }
    out = settings.output_dir / f"snapshot-{datetime.now(UTC):%Y-%m-%d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data))
    Drive(settings).upload_file(out, plans_folder, "application/json")
    log.info("snapshot uploaded (%d matches)", len(data["matches"]))


def render_scripts(settings: Settings, scripts_folder: str) -> int:
    """Render every new `*.short.json` script in Drive and upload it to Previews."""
    from midweek_lights.publish.drive import Drive
    from midweek_lights.video.assemble import build_short
    from midweek_lights.video.script_spec import parse_beats, to_post_meta
    from midweek_lights.voice.kokoro_tts import DEFAULT_VOICE, Narrator

    drive = Drive(settings)
    scripts = drive.list_json(scripts_folder, ".short.json")
    log.info("%d new script(s) to render", len(scripts))
    if not scripts:
        return 0
    _, data = _live_data(settings)
    failures = 0
    for i, item in enumerate(scripts, 1):
        try:
            spec = item["spec"]
            short = parse_beats(spec, data)
            narrator = Narrator(spec.get("voice", DEFAULT_VOICE))
            video = build_short(short, narrator, settings.cache_dir / "work", settings.output_dir)
            meta = to_post_meta(spec)
            post = type(meta)(video, meta.title, meta.description, meta.tags)
            drive.upload_preview(post)
            drive.set_props(item["id"], {"rendered": datetime.now(UTC).strftime("%Y-%m-%d")})
            log.info("script %d/%d rendered and uploaded", i, len(scripts))
        except Exception as exc:  # keep going: one bad script must not block the rest
            failures += 1
            log.error("script %d/%d failed: %s", i, len(scripts), type(exc).__name__)
    return failures


def publish_approved(settings: Settings) -> int:
    """Post every video in Approved to YouTube and Instagram, then move it to Published."""
    from midweek_lights.publish import instagram, youtube
    from midweek_lights.publish.drive import Drive

    drive = Drive(settings)
    videos = drive.approved_videos()
    log.info("%d approved video(s); dry_run=%s", len(videos), settings.dry_run)
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, video in enumerate(videos, 1):
            post = video.to_post(drive.download(video, Path(tmp)))
            ok = True
            for platform, uploader in [
                ("youtube", youtube.upload),
                ("instagram", instagram.upload),
            ]:
                if video.posted.get(platform):
                    continue  # already posted on an earlier run
                try:
                    result = uploader(post, settings)
                    if not result.dry_run and result.id:
                        drive.mark_posted(video, platform, result.id)
                except Exception as exc:
                    ok = False
                    log.error("video %d: %s failed: %s", i, platform, type(exc).__name__)
            if ok and not settings.dry_run:
                drive.move_to_published(video)
            failures += not ok
    return failures


def weekly_report(settings: Settings, reports_folder: str) -> None:
    """Sunday: a short Markdown report to Drive. Metrics from YouTube/Instagram come later."""
    from midweek_lights.publish.drive import Drive

    drive = Drive(settings)
    since = datetime.now(UTC).timestamp() - 7 * 24 * 3600
    query = f"'{settings.drive_published_folder_id}' in parents and trashed=false"
    files = (
        drive.service.files()
        .list(q=query, fields="files(name,modifiedTime,appProperties)", pageSize=100)
        .execute()
        .get("files", [])
    )
    recent = [
        f for f in files
        if datetime.fromisoformat(f["modifiedTime"].replace("Z", "+00:00")).timestamp() >= since
    ]  # fmt: skip
    lines = [f"# Midweek Lights weekly report ({datetime.now(UTC):%Y-%m-%d})", "",
             f"Published this week: {len(recent)}", ""]  # fmt: skip
    for f in recent:
        props = f.get("appProperties") or {}
        lines.append(f"- {f['name']}: YouTube {props.get('youtube', '-')}, "
                     f"Instagram {props.get('instagram', '-')}")  # fmt: skip
    out = settings.output_dir / f"report-{datetime.now(UTC):%Y-%m-%d}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    drive.upload_file(out, reports_folder, "text/markdown")
    log.info("report uploaded")
