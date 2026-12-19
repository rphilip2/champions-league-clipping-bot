"""Get the Google refresh token for YouTube + Drive. Run this ON YOUR OWN LAPTOP, once.

    pip install -e ".[google]"
    python scripts/get_refresh_token.py

What it does:
1. Reads GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET from your local .env (from the Google
   Cloud OAuth client, type "Desktop app").
2. Opens a browser so you can sign in with the channel's Google account and allow access.
   Google will warn that the app is unverified: that is expected for a private app that only
   you use. Click "Advanced" -> "Go to ... (unsafe)".
3. Writes GOOGLE_REFRESH_TOKEN into your local .env (git-ignored). It is NOT printed, so it
   never ends up in terminal history or a screenshot.

Then add it as a GitHub Actions secret without copy-pasting:

    gh secret set GOOGLE_REFRESH_TOKEN --repo rphilip2/champions-league-clipping-bot \
        < <(grep ^GOOGLE_REFRESH_TOKEN= .env | cut -d= -f2-)

(or open .env, copy the value, and paste it in GitHub > Settings > Secrets > Actions).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from midweek_lights.config import load_settings  # noqa: E402
from midweek_lights.publish.google_auth import SCOPES  # noqa: E402


def upsert_env(path: Path, key: str, value: str) -> None:
    lines = path.read_text().splitlines() if path.exists() else []
    lines = [line for line in lines if not line.startswith(f"{key}=")]
    lines.append(f"{key}={value}")
    path.write_text("\n".join(lines) + "\n")


def main() -> int:
    from google_auth_oauthlib.flow import InstalledAppFlow

    env_path = ROOT / ".env"
    settings = load_settings(env_path)
    if not settings.google_client_id or not settings.google_client_secret:
        print("Put GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env first (see .env.example).")
        return 1

    flow = InstalledAppFlow.from_client_config(
        {
            "installed": {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"],
            }
        },
        scopes=SCOPES,
    )
    # prompt=consent forces Google to issue a refresh token even if you signed in before.
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    if not creds.refresh_token:
        print("Google did not return a refresh token. Remove the app's access at")
        print("https://myaccount.google.com/permissions and run this again.")
        return 1
    upsert_env(env_path, "GOOGLE_REFRESH_TOKEN", creds.refresh_token)
    print(f"Saved GOOGLE_REFRESH_TOKEN to {env_path} (value not shown).")
    print("Next: add it as a GitHub Actions secret (see the top of this script).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
