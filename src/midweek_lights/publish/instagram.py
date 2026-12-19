"""Instagram Reels uploader (Instagram Graph API, Facebook Login, resumable upload).

Resumable upload means we send the MP4 bytes straight to Meta, so we never need to host the
video at a public URL (no hosting costs, and unreleased videos are never public).

Steps: create a REELS container -> upload the bytes -> wait for processing -> publish.

Free limits: an account may publish 50 posts per 24 hours through the API (we post a few a
week). The access token is a long-lived token (~60 days); `refresh_token()` extends it and
the pipeline calls it weekly.
"""

from __future__ import annotations

import logging
import os
import time

import requests

from midweek_lights.config import Settings
from midweek_lights.publish.models import Post, PublishResult

log = logging.getLogger(__name__)

API_VERSION = os.environ.get("META_GRAPH_VERSION", "v23.0")
GRAPH = f"https://graph.facebook.com/{API_VERSION}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{API_VERSION}"


class InstagramError(RuntimeError):
    pass


def _check(resp: requests.Response, step: str) -> dict:
    if resp.status_code >= 400:
        # Meta's error body explains the problem and never echoes the token.
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except ValueError:
            detail = ""
        raise InstagramError(f"Instagram {step} failed (HTTP {resp.status_code}): {detail}")
    return resp.json()


def upload(
    post: Post,
    settings: Settings,
    session: requests.Session | None = None,
    poll_seconds: float = 10,
    max_polls: int = 60,
) -> PublishResult:
    if settings.dry_run:
        log.info("[dry run] would publish %s as an Instagram Reel", post.video.name)
        return PublishResult("instagram", dry_run=True)
    if not settings.instagram_user_id or not settings.instagram_access_token:
        raise InstagramError("INSTAGRAM_USER_ID / INSTAGRAM_ACCESS_TOKEN are not set")

    s = session or requests.Session()
    auth = {"Authorization": f"OAuth {settings.instagram_access_token}"}
    user = settings.instagram_user_id

    container = _check(
        s.post(f"{GRAPH}/{user}/media", headers=auth, timeout=60, data={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": post.instagram_caption(),
            "share_to_feed": "true",
        }),
        "create container",
    )  # fmt: skip
    container_id = container["id"]

    size = post.video.stat().st_size
    with post.video.open("rb") as fh:
        _check(
            s.post(f"{RUPLOAD}/{container_id}", data=fh, timeout=600,
                   headers={**auth, "offset": "0", "file_size": str(size)}),
            "upload",
        )  # fmt: skip

    for _ in range(max_polls):
        status = _check(
            s.get(f"{GRAPH}/{container_id}", headers=auth, timeout=30,
                  params={"fields": "status_code,status"}),
            "status check",
        )  # fmt: skip
        code = status.get("status_code")
        if code == "FINISHED":
            break
        if code in {"ERROR", "EXPIRED"}:
            raise InstagramError(f"Instagram processing failed: {status.get('status', code)}")
        time.sleep(poll_seconds)
    else:
        raise InstagramError("Instagram processing did not finish in time")

    published = _check(
        s.post(f"{GRAPH}/{user}/media_publish", headers=auth, timeout=60,
               data={"creation_id": container_id}),
        "publish",
    )  # fmt: skip
    media_id = published["id"]
    return PublishResult("instagram", False, media_id, None)


def refresh_token(app_id: str, app_secret: str, token: str, session=None) -> str:
    """Swap a long-lived token for a fresh one (another ~60 days). Value is never logged."""
    s = session or requests.Session()
    data = _check(
        s.get(f"{GRAPH}/oauth/access_token", timeout=30, params={
            "grant_type": "fb_exchange_token",
            "client_id": app_id,
            "client_secret": app_secret,
            "fb_exchange_token": token,
        }),
        "token refresh",
    )  # fmt: skip
    return data["access_token"]
