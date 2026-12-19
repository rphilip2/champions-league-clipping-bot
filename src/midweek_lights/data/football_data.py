"""Small client for the football-data.org v4 API (free plan).

Free plan limits (checked Dec 2026): 10 requests per minute, Champions League (`CL`) included,
fixtures/results/standings/teams only. Lineups and match stats are paid, so nothing here asks
for them. If we go over the limit the API answers HTTP 429; we wait and retry instead of failing.

Two things keep us far below the limit:
1. A file cache: identical requests inside the TTL never hit the network.
2. A rate limiter: at most 10 calls in any rolling 60 seconds, enforced on our side.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

BASE_URL = "https://api.football-data.org/v4"
COMPETITION = "CL"


class FootballDataError(RuntimeError):
    pass


class RateLimiter:
    """Allow at most `max_calls` in any rolling `period` seconds.

    `clock` and `sleep` are injectable so tests run instantly.
    """

    def __init__(
        self,
        max_calls: int = 10,
        period: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.max_calls = max_calls
        self.period = period
        self._clock = clock
        self._sleep = sleep
        self._calls: deque[float] = deque()

    def wait(self) -> None:
        now = self._clock()
        while self._calls and now - self._calls[0] >= self.period:
            self._calls.popleft()
        if len(self._calls) >= self.max_calls:
            delay = self.period - (now - self._calls[0])
            if delay > 0:
                self._sleep(delay)
            self._calls.popleft()
        self._calls.append(self._clock())


@dataclass
class FileCache:
    """JSON responses on disk, keyed by a hash of the request. Expired entries are ignored."""

    root: Path

    def _path(self, key: str) -> Path:
        return self.root / f"{hashlib.sha256(key.encode()).hexdigest()[:32]}.json"

    def get(self, key: str, ttl: float) -> Any | None:
        path = self._path(key)
        if not path.exists():
            return None
        entry = json.loads(path.read_text())
        if time.time() - entry["saved_at"] > ttl:
            return None
        return entry["data"]

    def set(self, key: str, data: Any) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self._path(key).write_text(json.dumps({"saved_at": time.time(), "data": data}))


# How long each kind of data stays fresh. Results change on matchdays, standings after them,
# team lists almost never.
TTL_MATCHES = 30 * 60
TTL_STANDINGS = 60 * 60
TTL_TEAMS = 7 * 24 * 60 * 60


class FootballDataClient:
    def __init__(
        self,
        api_key: str,
        cache_dir: Path = Path(".cache/football-data"),
        session: requests.Session | None = None,
        limiter: RateLimiter | None = None,
        max_retries: int = 3,
    ) -> None:
        if not api_key:
            raise FootballDataError("FOOTBALL_DATA_API_KEY is not set")
        self._session = session or requests.Session()
        self._session.headers["X-Auth-Token"] = api_key
        self._cache = FileCache(cache_dir)
        self._limiter = limiter or RateLimiter()
        self._max_retries = max_retries

    def get(self, path: str, params: dict[str, Any] | None = None, ttl: float = 0) -> Any:
        params = {k: v for k, v in (params or {}).items() if v is not None}
        key = f"{path}?{json.dumps(params, sort_keys=True)}"
        if ttl:
            cached = self._cache.get(key, ttl)
            if cached is not None:
                return cached

        for attempt in range(self._max_retries + 1):
            self._limiter.wait()
            resp = self._session.get(f"{BASE_URL}{path}", params=params, timeout=30)
            if resp.status_code == 429 and attempt < self._max_retries:
                # The API tells us when the minute window resets; fall back to a full minute.
                reset = float(resp.headers.get("X-RequestCounter-Reset", "60"))
                self._limiter._sleep(reset + 1)
                continue
            if resp.status_code >= 400:
                # Never include request headers here: they carry the API key.
                raise FootballDataError(f"GET {path} failed with HTTP {resp.status_code}")
            data = resp.json()
            if ttl:
                self._cache.set(key, data)
            return data
        raise FootballDataError(f"GET {path} still rate limited after retries")

    # Convenience wrappers for the three things the free plan gives us.

    def matches(
        self,
        season: int | None = None,
        matchday: int | None = None,
        stage: str | None = None,
        status: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> list[dict]:
        params = {
            "season": season,
            "matchday": matchday,
            "stage": stage,
            "status": status,
            "dateFrom": date_from,
            "dateTo": date_to,
        }
        data = self.get(f"/competitions/{COMPETITION}/matches", params, ttl=TTL_MATCHES)
        return data.get("matches", [])

    def standings(self, season: int | None = None) -> list[dict]:
        """League-phase table rows (the 36-team table since 2024/25)."""
        data = self.get(
            f"/competitions/{COMPETITION}/standings", {"season": season}, ttl=TTL_STANDINGS
        )
        for block in data.get("standings", []):
            if block.get("type") == "TOTAL":
                return block.get("table", [])
        return []

    def teams(self, season: int | None = None) -> list[dict]:
        data = self.get(f"/competitions/{COMPETITION}/teams", {"season": season}, ttl=TTL_TEAMS)
        return data.get("teams", [])
