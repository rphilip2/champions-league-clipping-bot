"""YouTube Shorts uploader (YouTube Data API v3).

Free limits: 10,000 quota units a day; one upload costs about 1,600, so ~6 uploads a day.
Over the limit, the API returns 403 quotaExceeded and we simply try again the next day.

Until Google's compliance audit passes, every video uploaded through the API is locked to
private. So we always upload as `private` unless YOUTUBE_PUBLIC=true is set, which Reuben
switches on after the audit. Dry run (the default) uploads nothing.
"""

from __future__ import annotations

import logging
import os

from midweek_lights.config import Settings
from midweek_lights.publish.models import Post, PublishResult

log = logging.getLogger(__name__)

SPORTS_CATEGORY_ID = "17"


def video_body(post: Post, public: bool) -> dict:
    return {
        "snippet": {
            "title": post.youtube_title(),
            "description": post.full_description(),
            "tags": post.tags[:15],
            "categoryId": SPORTS_CATEGORY_ID,
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": "public" if public else "private",
            "selfDeclaredMadeForKids": False,
        },
    }


def upload(post: Post, settings: Settings, service=None) -> PublishResult:
    public = os.environ.get("YOUTUBE_PUBLIC", "").lower() == "true"
    body = video_body(post, public)
    if settings.dry_run:
        log.info(
            "[dry run] would upload %s to YouTube as %s",
            post.video.name,
            body["status"]["privacyStatus"],
        )
        return PublishResult("youtube", dry_run=True)

    from googleapiclient.http import MediaFileUpload

    if service is None:
        from googleapiclient.discovery import build

        from midweek_lights.publish.google_auth import credentials

        service = build("youtube", "v3", credentials=credentials(settings), cache_discovery=False)

    media = MediaFileUpload(
        str(post.video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True
    )
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:  # resumable: each call sends one 8 MB chunk
        _, response = request.next_chunk()
    video_id = response["id"]
    return PublishResult("youtube", False, video_id, f"https://youtube.com/shorts/{video_id}")
