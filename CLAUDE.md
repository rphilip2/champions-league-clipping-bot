# CLAUDE.md

Instructions for Claude Code working in this repo. Read this first in every session.

## What this is

**Midweek Lights**: a faceless, team-neutral Champions League channel of 20-40 second vertical
stats and tactics shorts (1080x1920), made only from code-generated graphics, data and an AI voice.
Second format later: matchday image carousels from the same codebase.

Goal is experience and a following, not revenue.

## Who decides

- **Reuben is the sole decision maker.** Claude does all other work: code, scripts, rendering,
  posting, reporting.
- Reuben has about 4-5 hours a week, mostly approvals. Bundle questions; never block on him for
  anything you can decide and he can undo.
- Ask before anything that cannot be undone: publishing a video, deleting data, changing secrets,
  changing branch protection.

## Hard rules

1. **No added costs.** Free tiers only. Before relying on any service, name its free limit and
   what happens at the cliff. No paid APIs, no paid hosting, no paid Actions minutes.
2. **Code only in this repo.** The repo is public. Never commit or post in issues/PRs/commit
   messages/Action logs: weekly plans, scripts for unreleased videos, preview videos, rendered
   frames, metrics, or anything from Reuben's accounts.
3. **Plans, previews and reports go to Google Drive** (the `Midweek Lights` folder), never the repo.
4. **Every change goes through a pull request** for Reuben's review. Never push to `main`.
   Keep PRs small, one purpose each, with a plain-English summary and how to test it.
5. **Content rules (copyright and trademark):** never use match footage, broadcast screenshots,
   news or agency photos, UEFA or club logos/crests, the anthem, the starball, or AI-cloned real
   voices. Never imply the channel is official. Write facts from match reports in our own words,
   never copied text. Use team names as plain text and our own colour palette.
6. **Secrets** live only in GitHub Actions secrets and a local, git-ignored `.env`. Never print
   them, never ask Reuben to paste them in chat, never echo them in logs.

## Stack

| Part | Tool | Notes |
|---|---|---|
| Language | Python 3.11 | `pyproject.toml`, `ruff` for lint, `pytest` for tests |
| Data | football-data.org free plan (competition code `CL`) | 10 req/min; fixtures, results, standings only. Lineups and match stats are paid: do not depend on them. Cache responses. |
| Graphics | matplotlib + mplsoccer | One shared style module; follow the dataviz skill for colours |
| Video | ffmpeg | 1080x1920, 30 fps, H.264 + AAC, burned-in captions |
| Voice | Kokoro-82M (`kokoro` pip package, Apache-2.0) | Needs `espeak-ng` installed. Runs on CPU. |
| Captions | From the script; Whisper (open source) only if alignment is needed | |
| Automation | GitHub Actions | Free on public repos |
| Publish | YouTube Data API v3, Instagram Graph API | YouTube uploads stay private until Google's compliance audit passes. Instagram Reels: use resumable upload (no public video URL needed). |
| Review inbox | Google Drive | Previews uploaded by the pipeline; Reuben approves there |

TikTok is out of scope for now.

## Suggested layout (build it in week one)

```
src/midweek_lights/
  data/       # football-data.org client + cache
  plan/       # weekly storylines -> plan doc for Drive
  render/     # pitch graphics, charts, frame animation
  voice/      # Kokoro narration
  video/      # ffmpeg assembly + captions
  publish/    # YouTube + Instagram uploaders, Drive upload
  report/     # Sunday metrics summary
tests/
.github/workflows/
```

## Weekly loop

1. **Monday (Claude):** pull fixtures/results/standings, write a plan doc with ~5 video ideas and
   2 carousels to Drive.
2. **Reuben:** approves ideas and picks hooks for the big matches (~30 min).
3. **Claude:** scripts, renders, voices and uploads previews to the Drive `Previews` folder.
4. **Reuben:** approves or vetoes each preview (~1 h). Default approval signal: moving the file to
   `Approved`.
5. **Pipeline:** publishes approved videos on the schedule in `.github/workflows/pipeline.yml`.
6. **Sunday (Claude):** one-page report to Drive: views, watch time, followers, failed posts,
   one suggested change.

In weeks with no Champions League matches, switch to evergreen content (qualification scenarios,
records), with the same approvals.

## Working style

- Run `ruff check .` and `pytest` before opening a PR.
- Prefer small, readable modules; Reuben is learning from this code, so comment the *why*.
- Keep `README.md` and `SETUP_CHECKLIST.md` current when setup steps change.
