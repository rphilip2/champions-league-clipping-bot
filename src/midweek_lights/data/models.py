"""Plain dataclasses for the few fields the renderers need.

Renderers take these rather than raw API JSON, so they can be tested with hand-made data and
so a change in the API only touches this file.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Match:
    home: str
    away: str
    home_goals: int | None
    away_goals: int | None
    status: str
    utc_date: str
    stage: str
    matchday: int | None

    @classmethod
    def from_api(cls, m: dict) -> Match:
        full = (m.get("score") or {}).get("fullTime") or {}
        return cls(
            home=_name(m.get("homeTeam")),
            away=_name(m.get("awayTeam")),
            home_goals=full.get("home"),
            away_goals=full.get("away"),
            status=m.get("status", ""),
            utc_date=m.get("utcDate", ""),
            stage=m.get("stage", ""),
            matchday=m.get("matchday"),
        )


@dataclass(frozen=True)
class StandingRow:
    position: int
    team: str
    played: int
    won: int
    draw: int
    lost: int
    goal_difference: int
    points: int

    @classmethod
    def from_api(cls, r: dict) -> StandingRow:
        return cls(
            position=r["position"],
            team=_name(r.get("team")),
            played=r.get("playedGames", 0),
            won=r.get("won", 0),
            draw=r.get("draw", 0),
            lost=r.get("lost", 0),
            goal_difference=r.get("goalDifference", 0),
            points=r.get("points", 0),
        )


def _name(team: dict | None) -> str:
    # Plain-text team names only (CLAUDE.md rule 5). `shortName` reads better on a phone screen.
    if not team:
        return "TBD"
    return team.get("shortName") or team.get("name") or "TBD"
