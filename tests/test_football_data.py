import pytest

from midweek_lights.data.football_data import (
    FootballDataClient,
    FootballDataError,
    RateLimiter,
)
from midweek_lights.data.models import Match, StandingRow


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.slept = []

    def clock(self):
        return self.now

    def sleep(self, s):
        self.slept.append(s)
        self.now += s


class FakeResponse:
    def __init__(self, status, data=None, headers=None):
        self.status_code = status
        self._data = data or {}
        self.headers = headers or {}

    def json(self):
        return self._data


class FakeSession:
    def __init__(self, responses):
        self.headers = {}
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        return self.responses.pop(0)


def make_client(tmp_path, responses, clock=None):
    clock = clock or FakeClock()
    limiter = RateLimiter(clock=clock.clock, sleep=clock.sleep)
    session = FakeSession(responses)
    client = FootballDataClient("k", cache_dir=tmp_path, session=session, limiter=limiter)
    return client, session, clock


def test_rate_limiter_blocks_eleventh_call():
    clock = FakeClock()
    limiter = RateLimiter(10, 60, clock.clock, clock.sleep)
    for _ in range(10):
        limiter.wait()
    assert clock.slept == []
    limiter.wait()
    assert clock.slept == [60]


def test_cache_avoids_second_request(tmp_path):
    client, session, _ = make_client(tmp_path, [FakeResponse(200, {"matches": [{"id": 1}]})])
    assert client.matches(season=2026) == [{"id": 1}]
    assert client.matches(season=2026) == [{"id": 1}]
    assert len(session.calls) == 1


def test_retries_after_429(tmp_path):
    client, session, clock = make_client(
        tmp_path,
        [
            FakeResponse(429, headers={"X-RequestCounter-Reset": "5"}),
            FakeResponse(200, {"standings": [{"type": "TOTAL", "table": [{"position": 1}]}]}),
        ],
    )
    assert client.standings() == [{"position": 1}]
    assert 6 in clock.slept


def test_error_message_has_no_key(tmp_path):
    client, _, _ = make_client(tmp_path, [FakeResponse(403)])
    with pytest.raises(FootballDataError) as exc:
        client.teams()
    assert "k" not in str(exc.value).split()


def test_missing_key_fails_fast():
    with pytest.raises(FootballDataError):
        FootballDataClient("")


def test_models_parse_api_shapes():
    m = Match.from_api(
        {
            "homeTeam": {"name": "Home FC", "shortName": "Home"},
            "awayTeam": {"name": "Away FC"},
            "score": {"fullTime": {"home": 2, "away": 1}},
            "status": "FINISHED",
            "utcDate": "2026-12-10T20:00:00Z",
            "stage": "LEAGUE_STAGE",
            "matchday": 6,
        }
    )
    assert (m.home, m.away, m.home_goals, m.away_goals) == ("Home", "Away FC", 2, 1)
    r = StandingRow.from_api({"position": 3, "team": {"shortName": "X"}, "points": 12})
    assert r.team == "X" and r.points == 12
