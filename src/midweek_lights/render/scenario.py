"""'What each team needs': current points to maximum possible points, against the cut lines.

Each team is a range bar from the points it has to the most it can still reach. Two vertical
lines show what 8th and 24th place currently have, so a viewer sees at a glance who can still
climb into the top 8 and who cannot drop out of the top 24.
"""

from __future__ import annotations

from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

from midweek_lights.data.qualification import TeamOutlook
from midweek_lights.render import style

ROW_H = 76
TOP = 600
MAX_ROWS = (style.CONTENT_BOTTOM - TOP) // ROW_H  # 7 rows fit above the caption band


def draw_scenario(
    outlooks: list[TeamOutlook],
    cut8_points: int,
    cut24_points: int,
    title: str = "What each team needs",
    t: float = 10.0,
) -> Figure:
    rows = outlooks[:MAX_ROWS]
    fig = style.new_frame()
    ax = style.content_axes(fig)
    left, right = style.SAFE_LEFT, style.WIDTH_PX - style.SAFE_RIGHT
    name_w = 300
    x0, x1 = left + name_w, right - 20
    lo = min(min(o.points for o in rows), cut24_points) - 1
    hi = max(max(o.max_points for o in rows), cut8_points) + 1

    def sx(points: float) -> float:
        return x0 + (points - lo) / (hi - lo) * (x1 - x0)

    ax.text(left, 420, title, fontsize=style.TYPE.title, fontweight="bold", va="center")
    ax.text(
        left,
        485,
        "Bar = points now → most still possible",
        fontsize=style.TYPE.label,
        color=style.INK_SECONDARY,
        va="center",
    )

    bottom = TOP + len(rows) * ROW_H
    for pts, label in [(cut8_points, "8th now"), (cut24_points, "24th now")]:
        ax.plot(
            [sx(pts), sx(pts)],
            [TOP - 20, bottom],
            color=style.BASELINE,
            lw=2,
            linestyle=(0, (6, 6)),
        )
        ax.text(
            sx(pts),
            TOP - 40,
            f"{label}: {pts}",
            fontsize=style.TYPE.footnote,
            color=style.INK_SECONDARY,
            ha="center",
            va="bottom",
        )

    for i, o in enumerate(rows):
        grow = style.ease_out(t / 0.6 - i * 0.08)
        y = TOP + i * ROW_H + ROW_H / 2
        ax.text(
            left,
            y,
            o.team,
            fontsize=style.TYPE.label * (1 if len(o.team) <= 12 else 0.8),
            va="center",
        )
        start, end = sx(o.points), sx(o.points + (o.max_points - o.points) * grow)
        ax.add_patch(
            FancyBboxPatch(
                (start, y - 14),
                max(end - start, 1),
                28,
                boxstyle="round,pad=0,rounding_size=4",
                facecolor=style.HOME,
                edgecolor="none",
            )
        )
        ax.plot(
            [start],
            [y],
            marker="o",
            markersize=12,
            color=style.INK,
            markeredgecolor=style.SURFACE,
            markeredgewidth=2,
        )
        ax.text(
            end + 12,
            y,
            str(o.max_points) if grow > 0.95 else "",
            fontsize=style.TYPE.footnote,
            color=style.INK_SECONDARY,
            va="center",
        )
        ax.text(
            left,
            y + 32,
            o.headline,
            fontsize=style.TYPE.footnote * 0.75,
            color=style.INK_SECONDARY,
            va="center",
        )
    return fig
