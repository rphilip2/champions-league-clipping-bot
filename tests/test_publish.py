import pytest

from midweek_lights.config import Settings
from midweek_lights.publish import instagram, youtube
from midweek_lights.publish.models import DISCLAIMER, Post


@pytest.fixture
def post(tmp_path):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"\x00" * 1000)
    return Post(video, "Who can still make the top 8?", "Two games left.", ["ChampionsLeague"])


def test_dry_run_uploads_nothing(post):
    s = Settings(dry_run=True)
    assert youtube.upload(post, s).dry_run
    assert instagram.upload(post, s).dry_run


def test_youtube_private_until_switched_on(post, monkeypatch):
    monkeypatch.delenv("YOUTUBE_PUBLIC", raising=False)
    body = youtube.video_body(post, public=False)
    assert body["status"]["privacyStatus"] == "private"
    assert body["snippet"]["title"].endswith("#Shorts")
    assert DISCLAIMER in body["snippet"]["description"]


class FakeResp:
    def __init__(self, data, status=200):
        self._data, self.status_code = data, status

    def json(self):
        return self._data


class FakeSession:
    def __init__(self):
        self.calls = []
        self.statuses = iter(["IN_PROGRESS", "FINISHED"])

    def post(self, url, **kw):
        self.calls.append(("POST", url, kw.get("headers", {})))
        if url.endswith("/media"):
            return FakeResp({"id": "c1"})
        if "rupload" in url:
            return FakeResp({"success": True})
        return FakeResp({"id": "m1"})

    def get(self, url, **kw):
        self.calls.append(("GET", url, kw.get("headers", {})))
        return FakeResp({"status_code": next(self.statuses)})


def test_instagram_resumable_flow(post):
    s = Settings(dry_run=False, instagram_user_id="u1", instagram_access_token="tok")
    session = FakeSession()
    result = instagram.upload(post, s, session=session, poll_seconds=0)
    assert result.id == "m1"
    kinds = [c[1].split("/")[-1] for c in session.calls]
    assert kinds == ["media", "c1", "c1", "c1", "media_publish"]
    upload_headers = session.calls[1][2]
    assert upload_headers["file_size"] == "1000" and upload_headers["offset"] == "0"


def test_instagram_error_hides_token(post):
    class Failing(FakeSession):
        def post(self, url, **kw):
            return FakeResp({"error": {"message": "Invalid parameter"}}, status=400)

    s = Settings(dry_run=False, instagram_user_id="u1", instagram_access_token="tok-secret")
    with pytest.raises(instagram.InstagramError) as exc:
        instagram.upload(post, s, session=Failing(), poll_seconds=0)
    assert "tok-secret" not in str(exc.value)
