"""League-phase table, showing a window of rows (36 rows do not fit a phone screen)."""

from __future__ import annotations

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from midweek_lights.data.models import StandingRow
from midweek_lights.render import style

ROW_H = 64
TOP = 560
MAX_ROWS = (style.CONTENT_BOTTOM - TOP) // ROW_H  # 10 rows fit above the caption band


def zone(position: int) -> tuple[str, str]:
    """(status colour, label) for a league-phase position. Colour never appears without label."""
    if position <= 8:
        return style.STATUS_GOOD, "Round of 16"
    if position <= 24:
        return style.STATUS_WARNING, "Play-off"
    return style.STATUS_CRITICAL, "Out"


def draw_standings(
    rows: list[StandingRow],
    title: str = "League phase table",
    highlight: set[str] | None = None,
    t: float = 10.0,
) -> Figure:
    rows = rows[:MAX_ROWS]
    highlight = highlight or set()
    fig = style.new_frame()
    ax = style.content_axes(fig)
    left, right = style.SAFE_LEFT, style.WIDTH_PX - style.SAFE_RIGHT

    ax.text(left, 420, title, fontsize=style.TYPE.title, fontweight="bold", va="center")
    head_y = TOP - 40
    for x, label, ha in [
        (left + 70, "Team", "left"),
        (right - 260, "P", "center"),
        (right - 150, "GD", "center"),
        (right - 30, "Pts", "right"),
    ]:
        ax.text(
            x,
            head_y,
            label,
            fontsize=style.TYPE.footnote,
            color=style.INK_SECONDARY,
            ha=ha,
            va="center",
        )

    last_zone = None
    for i, r in enumerate(rows):
        a = style.ease_out(t / 0.5 - i * 0.12)  # rows cascade in, top first
        y = TOP + i * ROW_H
        colour, label = zone(r.position)
        is_hl = r.team in highlight
        ax.add_patch(
            Rectangle(
                (left, y + 2),
                right - left,
                ROW_H - 4,
                facecolor=style.SURFACE_RAISED if is_hl else style.SURFACE,
                edgecolor="none",
                alpha=a,
            )
        )
        ax.add_patch(Rectangle((left, y + 2), 8, ROW_H - 4, facecolor=colour, alpha=a))
        if label != last_zone:
            # Label each zone once, at its first row, so colour is never the only cue.
            ax.text(
                left + 20,
                y + 14,
                label.upper(),
                fontsize=style.TYPE.footnote * 0.6,
                color=style.INK_SECONDARY,
                va="center",
                alpha=a,
            )
            last_zone = label
        mid = y + ROW_H / 2 + 6
        weight = "bold" if is_hl else "normal"
        ax.text(
            left + 50,
            mid,
            str(r.position),
            fontsize=style.TYPE.label,
            color=style.INK_SECONDARY,
            ha="right",
            va="center",
            alpha=a,
        )
        ax.text(
            left + 70,
            mid,
            r.team,
            fontsize=style.TYPE.label,
            fontweight=weight,
            va="center",
            alpha=a,
        )
        gd = f"{r.goal_difference:+d}" if r.goal_difference else "0"
        for x, val, ha in [
            (right - 260, str(r.played), "center"),
            (right - 150, gd, "center"),
            (right - 30, str(r.points), "right"),
        ]:
            ax.text(
                x,
                mid,
                val,
                fontsize=style.TYPE.label,
                fontweight=weight,
                ha=ha,
                va="center",
                alpha=a,
            )
    return fig
