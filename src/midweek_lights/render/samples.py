"""Hand-made sample data for previews and tests.

The names are invented on purpose: sample frames must not be mistaken for real results and
must not pull in any real club's identity.
"""

from __future__ import annotations

from midweek_lights.data.models import Match, StandingRow

SAMPLE_MATCH = Match(
    home="Northbridge",
    away="Real Costa",
    home_goals=3,
    away_goals=2,
    status="FINISHED",
    utc_date="2026-12-10T20:00:00Z",
    stage="LEAGUE_STAGE",
    matchday=6,
)

_TEAMS = [
    "Northbridge",
    "Real Costa",
    "Sporting Vale",
    "Athletic Harbour",
    "Dynamo East",
    "Union Lakes",
    "Red Star Hill",
    "FC Meridian",
    "Olympia North",
    "Inter Riva",
    "Racing Port",
    "Borussia Feld",
    "Celtic Bay",
    "Ajax Mill",
    "Lokomotiv West",
    "Atletico Sur",
]

# Points fall steadily down the table so the sample looks like a real one.
_POINTS = [16, 15, 14, 13, 13, 12, 11, 10, 10, 9, 8, 8, 7, 6, 5, 4]

SAMPLE_TABLE = [
    StandingRow(
        position=i + 1,
        team=name,
        played=6,
        won=pts // 3,
        draw=pts % 3,
        lost=6 - pts // 3 - pts % 3,
        goal_difference=9 - i * 2 + (i > 4),
        points=pts,
    )
    for i, (name, pts) in enumerate(zip(_TEAMS, _POINTS, strict=True))
]
