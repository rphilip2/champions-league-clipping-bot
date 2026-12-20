# Privacy policy: Midweek Lights publishing tool

_Last updated: 19 December 2026_

Midweek Lights is a fan-run, unofficial Champions League stats channel. This repository holds
the small tool that renders our videos and uploads them to **our own** YouTube channel and
Instagram account. It is not a public app: nobody else signs in to it.

## What the tool accesses

- **YouTube (YouTube API Services):** uploads videos to our own channel, and reads view and
  watch-time numbers for our own videos so we can write a private weekly summary.
- **Google Drive:** reads and writes files in one folder we own (`Midweek Lights`), which
  holds video previews and weekly notes.
- **Instagram Graph API:** publishes Reels to our own Instagram account.
- **football-data.org:** public match data (fixtures, results, tables).

## What we store

- OAuth tokens are stored only as encrypted GitHub Actions secrets and on the owner's own
  computer. They are never written to this repository or to logs.
- Channel statistics are written to a private weekly report in our Google Drive and kept for
  up to 12 months, then deleted. We do not collect, store or share data about any other
  YouTube user or viewer.
- We do not sell or share data with anyone.

## Google and YouTube

This tool uses YouTube API Services. By using it you are subject to the
[YouTube Terms of Service](https://www.youtube.com/t/terms) and the
[Google Privacy Policy](https://policies.google.com/privacy).
You can revoke this tool's access at any time at
[Google security settings](https://myaccount.google.com/permissions).

## Contact

Open an issue in this repository.
