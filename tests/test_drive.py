import json

from midweek_lights.config import Settings
from midweek_lights.publish.drive import Drive


class Call:
    def __init__(self, result, log, name, kwargs):
        self.result, self.log, self.name, self.kwargs = result, log, name, kwargs

    def execute(self):
        self.log.append((self.name, self.kwargs))
        return self.result


class FakeFiles:
    def __init__(self, listing):
        self.listing, self.log = listing, []

    def list(self, **kw):
        return Call({"files": self.listing}, self.log, "list", kw)

    def update(self, **kw):
        return Call({"id": kw["fileId"]}, self.log, "update", kw)


class FakeService:
    def __init__(self, listing):
        self._files = FakeFiles(listing)

    def files(self):
        return self._files


SETTINGS = Settings(drive_approved_folder_id="APP", drive_published_folder_id="PUB")


def test_approved_videos_read_metadata_and_posted_ids():
    listing = [
        {
            "id": "1",
            "name": "a.mp4",
            "description": json.dumps({"title": "T", "tags": ["x"]}),
            "appProperties": {"youtube": "yt1"},
        },
        {"id": "2", "name": "b.mp4", "description": "edited by hand"},
    ]
    drive = Drive(SETTINGS, service=FakeService(listing))
    a, b = drive.approved_videos()
    assert a.meta["title"] == "T" and a.posted == {"youtube": "yt1"}
    assert b.meta == {} and b.to_post(None).title == "b.mp4"
    query = drive.service.files().log[0][1]["q"]
    assert "'APP' in parents" in query


def test_move_to_published_swaps_parents():
    drive = Drive(SETTINGS, service=FakeService([]))
    drive.move_to_published(type("V", (), {"id": "9"})())
    _, kw = drive.service.files().log[-1]
    assert kw["addParents"] == "PUB" and kw["removeParents"] == "APP"
