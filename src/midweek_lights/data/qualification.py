"""League-phase qualification maths from the table plus remaining fixtures.

Since 2024/25 the Champions League has one 36-team table:
  1-8   go straight to the round of 16
  9-24  go to the knockout play-off
  25-36 are out

We only have points (no tiebreakers on the free plan), so every verdict here is *safe*:
"clinched" means guaranteed even if every tie goes against the team, and "out" means
impossible even if every tie goes their way. Anything else is "still alive".
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from midweek_lights.data.models import Match, StandingRow

TOP_DIRECT = 8
TOP_PLAYOFF = 24


@dataclass(frozen=True)
class TeamOutlook:
    team: str
    position: int
    points: int
    games_left: int
    max_points: int
    clinched_top8: bool
    clinched_top24: bool
    out_of_top8: bool
    out_of_top24: bool

    @property
    def headline(self) -> str:
        if self.clinched_top8:
            return "Top 8 secured"
        if self.out_of_top24:
            return "Out"
        if self.clinched_top24 and self.out_of_top8:
            return "Play-off locked in"
        if self.clinched_top24:
            return "Top 24 safe"
        if self.out_of_top8:
            return "Play-off race"
        return "All to play for"


def games_left(fixtures: Iterable[Match]) -> Counter[str]:
    left: Counter[str] = Counter()
    for m in fixtures:
        if m.status not in {"FINISHED", "AWARDED"}:
            left[m.home] += 1
            left[m.away] += 1
    return left


def outlooks(table: list[StandingRow], remaining: Counter[str]) -> list[TeamOutlook]:
    max_pts = {r.team: r.points + 3 * remaining.get(r.team, 0) for r in table}
    result = []
    for r in table:
        others = [o for o in table if o.team != r.team]
        # Teams that could still finish level with or above r (ties assumed lost):
        can_catch = sum(1 for o in others if max_pts[o.team] >= r.points)
        # Teams already above r's best possible total (ties assumed won):
        surely_above = sum(1 for o in others if o.points > max_pts[r.team])
        result.append(
            TeamOutlook(
                team=r.team,
                position=r.position,
                points=r.points,
                games_left=remaining.get(r.team, 0),
                max_points=max_pts[r.team],
                clinched_top8=can_catch < TOP_DIRECT,
                clinched_top24=can_catch < TOP_PLAYOFF,
                out_of_top8=surely_above >= TOP_DIRECT,
                out_of_top24=surely_above >= TOP_PLAYOFF,
            )
        )
    return result
