"""Turn a drawing function into numbered PNG frames for ffmpeg.

A scene is `draw(t) -> Figure`, where t is seconds since the scene started. Most of a short
is a still frame being narrated, so we only render the animated intro frame by frame and
then write the final frame once with a hold duration. That keeps a 30-second short to a few
hundred matplotlib renders instead of 900, which matters on free Actions minutes.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from matplotlib.figure import Figure

from midweek_lights.render import style

DrawFn = Callable[[float], Figure]


@dataclass(frozen=True)
class RenderedScene:
    frames: list[Path]  # intro frames, one per 1/FPS second, then the held last frame
    hold_seconds: float  # how long the last frame stays on screen
    fps: int = style.FPS

    @property
    def duration(self) -> float:
        return (len(self.frames) - 1) / self.fps + self.hold_seconds


def render_scene(
    draw: DrawFn, out_dir: Path, duration: float, intro: float = 1.0, fps: int = style.FPS
) -> RenderedScene:
    out_dir.mkdir(parents=True, exist_ok=True)
    intro = min(intro, duration)
    n_intro = max(1, round(intro * fps))
    frames = []
    for i in range(n_intro + 1):
        path = out_dir / f"frame_{i:04d}.png"
        style.save_frame(draw(i / fps), path)
        frames.append(path)
    return RenderedScene(
        frames=frames, hold_seconds=max(duration - n_intro / fps, 1 / fps), fps=fps
    )
