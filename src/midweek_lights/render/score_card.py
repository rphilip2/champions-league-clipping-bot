"""Full-time score card: the opening frame of a match recap."""

from __future__ import annotations

from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

from midweek_lights.data.models import Match
from midweek_lights.render import style

STAGE_LABELS = {
    "LEAGUE_STAGE": "League phase",
    "PLAYOFFS": "Knockout play-off",
    "LAST_16": "Round of 16",
    "QUARTER_FINALS": "Quarter-final",
    "SEMI_FINALS": "Semi-final",
    "FINAL": "Final",
}


def stage_label(m: Match) -> str:
    label = STAGE_LABELS.get(m.stage, m.stage.replace("_", " ").title())
    if m.stage == "LEAGUE_STAGE" and m.matchday:
        label += f" · Matchday {m.matchday}"
    return label


def draw_score_card(match: Match, t: float = 10.0, kicker: str = "Full time") -> Figure:
    fig = style.new_frame()
    ax = style.content_axes(fig)
    appear = style.ease_out(t / 0.8)  # names and bars slide in over 0.8 s
    score_in = style.ease_out((t - 0.4) / 0.6)  # score lands just after

    ax.text(
        style.SAFE_LEFT,
        420,
        kicker.upper(),
        fontsize=style.TYPE.subtitle,
        color=style.INK_SECONDARY,
        fontweight="bold",
        va="center",
    )
    ax.text(
        style.SAFE_LEFT,
        480,
        stage_label(match),
        fontsize=style.TYPE.label,
        color=style.INK_SECONDARY,
        va="center",
    )

    card_w = style.WIDTH_PX - style.SAFE_LEFT - style.SAFE_RIGHT
    for i, (team, goals, colour) in enumerate(
        [(match.home, match.home_goals, style.HOME), (match.away, match.away_goals, style.AWAY)]
    ):
        y = 620 + i * 300
        x0 = style.SAFE_LEFT - (1 - appear) * 400 * (1 if i == 0 else -1)
        ax.add_patch(
            FancyBboxPatch(
                (x0, y),
                card_w,
                240,
                boxstyle="round,pad=0,rounding_size=24",
                facecolor=style.SURFACE_RAISED,
                edgecolor="none",
                alpha=appear,
            )
        )
        # The coloured bar carries identity; the name stays in ink (dataviz rule).
        ax.add_patch(
            FancyBboxPatch(
                (x0, y),
                14,
                240,
                boxstyle="round,pad=0,rounding_size=4",
                facecolor=colour,
                edgecolor="none",
                alpha=appear,
            )
        )
        ax.text(
            x0 + 50,
            y + 120,
            team,
            fontsize=style.TYPE.title * _fit(team),
            fontweight="bold",
            va="center",
            alpha=appear,
        )
        if goals is not None:
            ax.text(
                x0 + card_w - 50,
                y + 120,
                str(goals),
                fontsize=style.TYPE.hero,
                fontweight="bold",
                ha="right",
                va="center",
                alpha=score_in,
            )
    return fig


def _fit(name: str) -> float:
    """Shrink long team names so they never run into the score."""
    return 1.0 if len(name) <= 12 else max(0.6, 12 / len(name))
