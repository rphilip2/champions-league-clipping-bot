"""Google Drive as the review inbox.

Flow (CLAUDE.md weekly loop):
  pipeline uploads a preview  -> Midweek Lights/Previews
  Reuben approves by moving it -> Midweek Lights/Approved
  pipeline publishes it        -> moves it to Midweek Lights/Published

The post's title, description and tags travel with the video inside the Drive file's
`description` field (as JSON), so approving is a single drag and nothing can get out of sync.
After each platform succeeds we stamp its post id on the file (`appProperties`), so a retry
after a half-failed run never posts the same video twice.

Free limits: Drive API is free (per-user quota of thousands of requests a minute); storage
counts against the account's free 15 GB. A 30-second short is ~10-20 MB.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from midweek_lights.config import Settings
from midweek_lights.publish.models import Post

FOLDER_MIME = "application/vnd.google-apps.folder"


@dataclass(frozen=True)
class DriveVideo:
    id: str
    name: str
    meta: dict
    posted: dict  # platform -> post id, from appProperties

    def to_post(self, local_path: Path) -> Post:
        return Post(
            video=local_path,
            title=self.meta.get("title", self.name),
            description=self.meta.get("description", ""),
            tags=list(self.meta.get("tags", [])),
        )


class Drive:
    def __init__(self, settings: Settings, service=None) -> None:
        self.settings = settings
        if service is None:
            from googleapiclient.discovery import build

            from midweek_lights.publish.google_auth import credentials

            service = build("drive", "v3", credentials=credentials(settings), cache_discovery=False)
        self.service = service

    def upload_preview(self, post: Post, folder_id: str | None = None) -> str:
        from googleapiclient.http import MediaFileUpload

        folder = folder_id or self.settings.drive_previews_folder_id
        meta = {"title": post.title, "description": post.description, "tags": post.tags}
        body = {"name": post.video.name, "parents": [folder], "description": json.dumps(meta)}
        media = MediaFileUpload(str(post.video), mimetype="video/mp4", resumable=True)
        created = self.service.files().create(body=body, media_body=media, fields="id").execute()
        return created["id"]

    def upload_file(self, path: Path, folder_id: str, mimetype: str) -> str:
        from googleapiclient.http import MediaFileUpload

        body = {"name": path.name, "parents": [folder_id]}
        media = MediaFileUpload(str(path), mimetype=mimetype, resumable=True)
        return self.service.files().create(body=body, media_body=media, fields="id").execute()["id"]

    def approved_videos(self) -> list[DriveVideo]:
        folder = self.settings.drive_approved_folder_id
        query = f"'{folder}' in parents and mimeType='video/mp4' and trashed=false"
        resp = (
            self.service.files()
            .list(q=query, fields="files(id,name,description,appProperties)", orderBy="name",
                  pageSize=100)
            .execute()
        )  # fmt: skip
        videos = []
        for f in resp.get("files", []):
            try:
                meta = json.loads(f.get("description") or "{}")
            except json.JSONDecodeError:
                meta = {}  # Reuben edited the description by hand; fall back to the file name
            videos.append(DriveVideo(f["id"], f["name"], meta, f.get("appProperties") or {}))
        return videos

    def download(self, video: DriveVideo, dest_dir: Path) -> Path:
        from googleapiclient.http import MediaIoBaseDownload

        dest_dir.mkdir(parents=True, exist_ok=True)
        path = dest_dir / video.name
        with path.open("wb") as fh:
            downloader = MediaIoBaseDownload(fh, self.service.files().get_media(fileId=video.id))
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return path

    def list_json(self, folder_id: str, suffix: str) -> list[dict]:
        """JSON files in a folder whose name ends with `suffix`, skipping ones already done."""
        query = f"'{folder_id}' in parents and name contains '{suffix}' and trashed=false"
        resp = (
            self.service.files()
            .list(q=query, fields="files(id,name,appProperties)", pageSize=100)
            .execute()
        )
        out = []
        for f in resp.get("files", []):
            if not f["name"].endswith(suffix) or (f.get("appProperties") or {}).get("rendered"):
                continue
            raw = self.service.files().get_media(fileId=f["id"]).execute()
            out.append({"id": f["id"], "name": f["name"], "spec": json.loads(raw)})
        return out

    def set_props(self, file_id: str, props: dict[str, str]) -> None:
        self.service.files().update(fileId=file_id, body={"appProperties": props}).execute()

    def mark_posted(self, video: DriveVideo, platform: str, post_id: str) -> None:
        self.set_props(video.id, {platform: post_id})

    def move_to_published(self, video: DriveVideo) -> None:
        target = self.settings.drive_published_folder_id
        if not target:
            return
        self.service.files().update(
            fileId=video.id,
            addParents=target,
            removeParents=self.settings.drive_approved_folder_id,
            fields="id",
        ).execute()
