"""Google credentials shared by the YouTube uploader and the Drive client.

One OAuth refresh token covers every Google API we use, so Reuben runs the sign-in script
once. The token lives only in the GOOGLE_REFRESH_TOKEN secret (CI) or a local `.env`.

Why the consent screen must be "In production": in "Testing" mode Google expires refresh
tokens after 7 days, which would silently break the weekly pipeline.
"""

from __future__ import annotations

from midweek_lights.config import Settings

TOKEN_URI = "https://oauth2.googleapis.com/token"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",  # upload videos
    "https://www.googleapis.com/auth/youtube.readonly",  # read our own video stats
    "https://www.googleapis.com/auth/yt-analytics.readonly",  # watch time for the Sunday report
    # Full Drive scope: the pipeline must see files Reuben moves into `Approved` by hand,
    # which the narrower drive.file scope cannot.
    "https://www.googleapis.com/auth/drive",
]


def credentials(settings: Settings):
    missing = [
        name
        for name, value in [
            ("GOOGLE_CLIENT_ID", settings.google_client_id),
            ("GOOGLE_CLIENT_SECRET", settings.google_client_secret),
            ("GOOGLE_REFRESH_TOKEN", settings.google_refresh_token),
        ]
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing Google settings: {', '.join(missing)}")
    # Imported after the check so a missing secret gives a clear message even without the
    # optional google extra installed (CI runs tests with only the dev extra).
    from google.oauth2.credentials import Credentials

    return Credentials(
        token=None,
        refresh_token=settings.google_refresh_token,
        token_uri=TOKEN_URI,
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=SCOPES,
    )
