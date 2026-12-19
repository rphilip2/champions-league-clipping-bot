"""One shared look for every frame: palette, type, and the 1080x1920 template.

Colours follow the dataviz skill's method (colour by the job it does, validated for
colour-blind readers). The theme is "floodlit night": a deep navy surface, so we use the
skill's *dark-mode* steps and validated them against our own surface:

    node validate_palette.js "#338ced,#e76624,#00a888" --mode dark --surface "#0e1525" --pairs all
    -> ALL CHECKS PASS (worst CVD dE 12.8, worst normal-vision dE 19.4, all >= 3:1 contrast)

Rules worth remembering:
- Home is always SERIES[0] (blue), away SERIES[1] (orange). Colour follows the entity,
  never its rank, so a team keeps its colour for the whole video.
- At most three categorical colours on screen at once (the validated all-pairs cap).
- Text is always INK / INK_SECONDARY, never a series colour; a coloured mark beside the
  text carries identity.
- No club colours and no crests (CLAUDE.md rule 5): this palette is ours.
"""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")  # headless: CI runners have no display

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

# --- Canvas -------------------------------------------------------------------------------
WIDTH_PX = 1080
HEIGHT_PX = 1920
DPI = 100  # 10.8 x 19.2 inches at 100 dpi = exactly 1080 x 1920 pixels
FPS = 30

# Shorts and Reels draw their own buttons and captions over the video. Keep text and key
# marks inside this box (pixels from each edge) so nothing important is covered.
SAFE_TOP = 260
SAFE_BOTTOM = 420
SAFE_LEFT = 72
SAFE_RIGHT = 150

# Vertical bands inside the safe box. Graphics stay above CONTENT_BOTTOM so burned-in
# captions (CAPTION_TOP..CAPTION_BOTTOM) never sit on top of data.
CONTENT_BOTTOM = 1200
CAPTION_TOP = 1240
CAPTION_BOTTOM = 1440

# --- Colour -------------------------------------------------------------------------------
SURFACE = "#0e1525"  # floodlit-night navy, the frame background
SURFACE_RAISED = "#18223a"  # cards and table rows sitting on the surface
INK = "#efefef"  # primary text
INK_SECONDARY = "#9ca3b4"  # axis labels, footnotes, subtitles
GRID = "#2a3550"  # hairlines
BASELINE = "#46506a"

# Categorical, in fixed order. Never cycle past three on one frame.
SERIES = ("#338ced", "#e76624", "#00a888")
HOME, AWAY, NEUTRAL_THIRD = SERIES

# Accent used only for the channel wordmark and the "lights" motif, never for data.
FLOODLIGHT = "#f6d77a"

# Status colours are reserved for qualification states and always ship with a text label.
STATUS_GOOD = "#0aac23"  # e.g. "Through"
STATUS_WARNING = "#fbb315"  # e.g. "Play-off"
STATUS_CRITICAL = "#dc3c3d"  # e.g. "Out"

# --- Type ---------------------------------------------------------------------------------
# DejaVu Sans ships with matplotlib, so frames render identically on a laptop and in CI with
# no font downloads. Sizes are in points at DPI 100 (1 pt ~= 1.39 px).
FONT_FAMILY = "DejaVu Sans"


@dataclass(frozen=True)
class TypeScale:
    hero: float = 120  # the one big number
    title: float = 54
    subtitle: float = 34
    body: float = 30
    label: float = 26
    footnote: float = 20


TYPE = TypeScale()

BRAND = "MIDWEEK LIGHTS"
# Shown on every frame so nobody mistakes the channel for an official one (CLAUDE.md rule 5).
DISCLAIMER = "Unofficial fan stats · not affiliated with UEFA or any club · data: football-data.org"


def apply_rcparams() -> None:
    plt.rcParams.update(
        {
            "font.family": FONT_FAMILY,
            "text.color": INK,
            "axes.facecolor": SURFACE,
            "figure.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "axes.edgecolor": BASELINE,
            "axes.labelcolor": INK_SECONDARY,
            "xtick.color": INK_SECONDARY,
            "ytick.color": INK_SECONDARY,
            "grid.color": GRID,
            "grid.linewidth": 1,
            "lines.linewidth": 2,
        }
    )


def px_x(px: float) -> float:
    """Horizontal pixel position -> figure fraction (0 = left edge)."""
    return px / WIDTH_PX


def px_y(px_from_top: float) -> float:
    """Vertical pixel position measured from the TOP -> figure fraction (matplotlib counts up)."""
    return 1 - px_from_top / HEIGHT_PX


def new_frame(show_brand: bool = True) -> Figure:
    """A blank 1080x1920 frame with the wordmark and disclaimer in place."""
    apply_rcparams()
    fig = plt.figure(figsize=(WIDTH_PX / DPI, HEIGHT_PX / DPI), dpi=DPI)
    if show_brand:
        fig.text(
            px_x(SAFE_LEFT),
            px_y(SAFE_TOP - 70),
            BRAND,
            fontsize=TYPE.label,
            color=FLOODLIGHT,
            fontweight="bold",
            va="center",
        )
        fig.text(
            0.5,
            px_y(HEIGHT_PX - SAFE_BOTTOM - 20),
            DISCLAIMER,
            fontsize=TYPE.footnote * 0.8,
            color=INK_SECONDARY,
            ha="center",
            va="center",
        )
    return fig


def content_axes(fig: Figure, top: float = SAFE_TOP + 40, bottom: float = SAFE_BOTTOM + 120):
    """An invisible axes covering the safe content area, in pixel-like data units.

    x runs 0..1080 and y runs 0..1920 *from the top*, so renderers can lay things out with
    the same numbers a designer would use.
    """
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, WIDTH_PX)
    ax.set_ylim(HEIGHT_PX, 0)
    ax.axis("off")
    return ax


def ease_out(t: float) -> float:
    """Cubic ease-out for entrance animations; clamps t to 0..1."""
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def save_frame(fig: Figure, path) -> None:
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
