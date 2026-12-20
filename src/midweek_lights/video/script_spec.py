"""Video scripts as JSON, so Claude can write them in Drive and the pipeline can render them.

Scripts for unreleased videos never go in this public repo (CLAUDE.md rule 2). They live in
the Drive `Plans` folder as `<slug>.short.json`; the render job downloads them from there.

Example:
{
  "slug": "md7-top8-race",
  "title": "Who can still make the top 8?",
  "description": "Two matchdays left in the league phase.",
  "tags": ["ChampionsLeague", "UCL"],
  "voice": "bm_george",
  "beats": [
    {"scene": "score_card", "match": {"home": "...", "away": "...", "home_goals": 2,
     "away_goals": 1, "stage": "LEAGUE_STAGE", "matchday": 7}, "lines": ["..."]},
    {"scene": "standings", "start": 0, "highlight": ["..."], "lines": ["..."]},
    {"scene": "scenario", "start": 4, "lines": ["..."]}
  ]
}
`start` is the 0-based table row the window begins at. Table and fixtures come live from
football-data.org at render time, so numbers on screen are always current.
"""

from __future__ import annotations

from dataclasses import dataclass

from midweek_lights.data.models import Match, StandingRow
from midweek_lights.data.qualification import TeamOutlook
from midweek_lights.publish.models import Post
from midweek_lights.render.scenario import draw_scenario
from midweek_lights.render.score_card import draw_score_card
from midweek_lights.render.standings import draw_standings
from midweek_lights.video.assemble import Beat, Short

SCENES = {"score_card", "standings", "scenario"}


class ScriptError(ValueError):
    pass


@dataclass(frozen=True)
class LiveData:
    table: list[StandingRow]
    outlooks: list[TeamOutlook]


def parse_beats(spec: dict, data: LiveData | None) -> Short:
    beats = []
    for i, b in enumerate(spec.get("beats", [])):
        scene, lines = b.get("scene"), b.get("lines") or []
        if scene not in SCENES:
            raise ScriptError(f"beat {i}: unknown scene {scene!r}")
        if not lines:
            raise ScriptError(f"beat {i}: needs at least one narration line")
        beats.append(Beat(_draw_fn(scene, b, data), list(lines)))
    if not beats:
        raise ScriptError("script has no beats")
    return Short(slug=_slug(spec), beats=beats)


def to_post_meta(spec: dict) -> Post:
    return Post(video=None, title=spec["title"], description=spec.get("description", ""),
                tags=list(spec.get("tags", [])))  # fmt: skip


def _slug(spec: dict) -> str:
    slug = str(spec.get("slug", ""))
    if not slug or not all(c.isalnum() or c in "-_" for c in slug):
        raise ScriptError("slug must be letters, digits, - or _")
    return slug


def _draw_fn(scene: str, b: dict, data: LiveData | None):
    # A separate function per beat, so each lambda closes over its own beat's values.
    if scene == "score_card":
        m = b.get("match") or {}
        match = Match(
            home=m.get("home", "TBD"), away=m.get("away", "TBD"),
            home_goals=m.get("home_goals"), away_goals=m.get("away_goals"),
            status="FINISHED", utc_date="", stage=m.get("stage", ""), matchday=m.get("matchday"),
        )  # fmt: skip
        kicker = b.get("kicker", "Full time")
        return lambda t: draw_score_card(match, t, kicker)
    if data is None:
        raise ScriptError(f"scene {scene!r} needs live table data")
    start = int(b.get("start", 0))
    if scene == "standings":
        rows, hl = data.table[start:], set(b.get("highlight", []))
        return lambda t: draw_standings(rows, highlight=hl, t=t)
    pts = sorted((r.points for r in data.table), reverse=True)
    cut8 = pts[7] if len(pts) > 7 else pts[-1]
    cut24 = pts[23] if len(pts) > 23 else pts[-1]
    looks = data.outlooks[start:]
    return lambda t: draw_scenario(looks, cut8, cut24, t=t)
