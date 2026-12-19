"""Settings read from environment variables.

Secrets come from GitHub Actions secrets in CI and from a git-ignored `.env` locally.
Nothing here ever prints a secret value: `Settings.__repr__` masks them so a stray
`print(settings)` in a log cannot leak a key.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader so we avoid an extra dependency.

    Existing environment variables win, so CI secrets are never overridden by a stray file.
    """
    if not path.exists():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    football_data_api_key: str = field(default="", metadata={"secret": True})
    google_client_id: str = field(default="", metadata={"secret": True})
    google_client_secret: str = field(default="", metadata={"secret": True})
    google_refresh_token: str = field(default="", metadata={"secret": True})
    drive_previews_folder_id: str = ""
    drive_approved_folder_id: str = ""
    drive_published_folder_id: str = ""
    instagram_user_id: str = ""
    instagram_access_token: str = field(default="", metadata={"secret": True})
    # Publishing is off unless explicitly switched on: a test run must never post.
    dry_run: bool = True
    cache_dir: Path = Path(".cache")
    output_dir: Path = Path("output")

    def __repr__(self) -> str:
        parts = []
        for f in fields(self):
            value = getattr(self, f.name)
            if f.metadata.get("secret"):
                value = "***" if value else ""
            parts.append(f"{f.name}={value!r}")
        return f"Settings({', '.join(parts)})"


def load_settings(env_file: Path | None = Path(".env")) -> Settings:
    if env_file is not None:
        _load_dotenv(env_file)
    env = os.environ.get
    return Settings(
        football_data_api_key=env("FOOTBALL_DATA_API_KEY", ""),
        google_client_id=env("GOOGLE_CLIENT_ID", ""),
        google_client_secret=env("GOOGLE_CLIENT_SECRET", ""),
        google_refresh_token=env("GOOGLE_REFRESH_TOKEN", ""),
        drive_previews_folder_id=env("DRIVE_PREVIEWS_FOLDER_ID", ""),
        drive_approved_folder_id=env("DRIVE_APPROVED_FOLDER_ID", ""),
        drive_published_folder_id=env("DRIVE_PUBLISHED_FOLDER_ID", ""),
        instagram_user_id=env("INSTAGRAM_USER_ID", ""),
        instagram_access_token=env("INSTAGRAM_ACCESS_TOKEN", ""),
        dry_run=_flag("DRY_RUN", True),
        cache_dir=Path(env("MWL_CACHE_DIR", ".cache")),
        output_dir=Path(env("MWL_OUTPUT_DIR", "output")),
    )
