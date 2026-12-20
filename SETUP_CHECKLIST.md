# Setup checklist: week one

Two lists. Reuben does only what needs his identity, his accounts or his approval. Claude does the rest.
Tick items as they are done.

## Only Reuben can do

Accounts and keys (about 3-4 hours total, can be spread over the week):

- [ ] **Handle check.** Search YouTube and Instagram for `@midweeklights` (and a fallback like
      `@midweeklightsfc`). Pick one handle that is free on both.
- [ ] **Google account + YouTube channel** under the brand name. No UEFA or club names in it.
- [ ] **Google Cloud project** (free) on that account: enable *YouTube Data API v3* and
      *Google Drive API*. Create an OAuth client (type: Desktop app).
      Set the OAuth consent screen to **In production** (unverified is fine for your own account),
      otherwise refresh tokens expire after 7 days.
- [ ] **Apply for the YouTube API compliance audit** (free) right away. API uploads stay private
      until it passes, and it can take weeks. Claude will draft the form answers for you.
- [ ] **Instagram professional account** (Creator or Business) under the same handle, linked to a
      Facebook Page, plus a free **Meta developer app** with Instagram Graph API access.
- [ ] **football-data.org** free API key.
- [ ] **Google Drive folder** `Midweek Lights` (Claude created it with subfolders `Plans`,
      `Previews`, `Approved`, `Published`, `Reports`). If the YouTube channel uses a different
      Google account from your own, share `Midweek Lights` with that account as Editor. Add the
      five subfolder IDs (the part of the URL after `/folders/`) as secrets
      `DRIVE_PLANS_FOLDER_ID`, `DRIVE_PREVIEWS_FOLDER_ID`, `DRIVE_APPROVED_FOLDER_ID`,
      `DRIVE_PUBLISHED_FOLDER_ID`, `DRIVE_REPORTS_FOLDER_ID`.
- [ ] **Generate the refresh token** (one token covers YouTube and Drive) by running
      `python scripts/get_refresh_token.py` on your own laptop. It opens a browser for you to
      sign in and saves the token to your local `.env` without printing it.
- [ ] **Add GitHub Actions secrets** (repo > Settings > Secrets and variables > Actions), names as in
      `.env.example`. Paste values there only, never in chat.

Repo and project settings (about 20 minutes):

- [ ] Install the **Claude GitHub App** on `rphilip2/champions-league-clipping-bot`.
- [ ] Create the **build project** in Claude, paste `PROJECT_INSTRUCTIONS.md` as its instructions,
      connect GitHub and Google Drive, attach the repo.
- [ ] **Protect `main`** (Settings > Branches > Add rule): require a pull request before merging,
      require the `ci` check to pass.

Decisions (about 1 hour):

- [ ] Pick a voice from Claude's 3-4 Kokoro samples.
- [ ] Approve the visual style (colours, fonts, layout) from Claude's sample frames.
- [ ] Review and merge Claude's first PRs.

## Claude does

- [x] Commit these setup files and scaffold the package (`pyproject.toml`, `src/`, `tests/`).
- [x] football-data.org client with caching and rate limiting (10 req/min).
- [x] Style module (palette, fonts, 1080x1920 template) using the dataviz skill.
- [x] First renderers: score card, standings table, "what each team needs" scenario.
- [ ] Kokoro voice module + 3-4 voice samples to Drive for Reuben to choose. (module done; samples pending)
- [ ] ffmpeg assembly with burned-in captions; one full sample short to Drive `Previews`. (assembly done; sample pending)
- [x] `scripts/get_refresh_token.py` for YouTube + Drive OAuth.
- [x] YouTube and Instagram uploaders (dry-run mode by default).
- [x] Drive upload of previews and reading of the `Approved` folder.
- [x] Fill in the jobs in `.github/workflows/pipeline.yml`.
- [ ] Draft answers for the YouTube API audit form.
- [ ] Week-one summary in Drive: what works, what's blocked, what Reuben needs to do next.

## Done when

A sample short renders end to end in Actions, lands in Drive `Previews`, and the audit is submitted.
First public post is expected in week 2-3.
