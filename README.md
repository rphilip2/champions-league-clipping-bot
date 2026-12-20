# Midweek Lights

Code for a faceless Champions League stats-shorts channel. Every video is generated from data:
animated charts and pitch graphics (matplotlib + mplsoccer), an open-source AI voice (Kokoro),
and ffmpeg. No match footage, no logos.

Built and maintained by Claude Code. Reuben Philip is the owner and reviews every change.

> Not affiliated with UEFA or any club. Data from [football-data.org](https://www.football-data.org/).

## How it works

```
football-data.org -> weekly plan -> script -> graphics -> voice -> video -> review -> publish -> report
```

Plans, previews and reports live in Google Drive, not in this repo.

## Run locally

Requires Python 3.11, ffmpeg and espeak-ng.

```bash
# macOS
brew install ffmpeg espeak-ng
# Ubuntu
sudo apt-get install -y ffmpeg espeak-ng

python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # then fill in your own keys
pytest
```

## Automation

GitHub Actions in `.github/workflows/`:

- `ci.yml`: lint and tests on every pull request.
- `pipeline.yml`: Monday data snapshot, render (every 6 h), publish (Wed-Fri) and Sunday
  report. Each step can also be run by hand from the Actions tab.

Commands (same in CI and locally): `midweek-lights sample | voice-samples | snapshot | render |
publish | report`.

Two repository *variables* (Settings > Secrets and variables > Actions > Variables) control
posting: `DRY_RUN` (default `true`: nothing is posted) and `YOUTUBE_PUBLIC` (default `false`;
set to `true` only after the YouTube API audit passes).

API keys are GitHub Actions secrets. See `SETUP_CHECKLIST.md`.

## Privacy

See [`PRIVACY.md`](PRIVACY.md). It is linked from the YouTube API audit application.

## License

Code: MIT (see `LICENSE`). Generated videos are not included.
