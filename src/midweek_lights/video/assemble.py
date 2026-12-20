"""Assemble a short: rendered scenes + narration + captions -> 1080x1920 H.264/AAC MP4.

A short is a list of Beats. Each beat is one scene (a drawing function) and the lines the
narrator says while it is on screen. The beat lasts exactly as long as its lines, so picture
and voice can never drift apart.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib

from midweek_lights.render import style
from midweek_lights.render.frames import DrawFn, RenderedScene, render_scene
from midweek_lights.video.captions import write_ass
from midweek_lights.voice.kokoro_tts import Narrator, Segment

TAIL_SECONDS = 0.6  # a beat of silence on the last frame so the ending does not feel cut off


@dataclass
class Beat:
    draw: DrawFn
    lines: list[str]
    intro: float = 1.0  # seconds of entrance animation


@dataclass
class Short:
    slug: str  # file-safe name, e.g. "md6-table"
    beats: list[Beat] = field(default_factory=list)


def _concat_list(scenes: list[RenderedScene], path: Path) -> Path:
    """ffmpeg concat-demuxer list: each frame with its own on-screen duration."""
    rows = []
    for scene in scenes:
        for f in scene.frames[:-1]:
            rows += [f"file '{f.resolve()}'", f"duration {1 / scene.fps:.6f}"]
        rows += [f"file '{scene.frames[-1].resolve()}'", f"duration {scene.hold_seconds:.6f}"]
    # The concat demuxer ignores the last duration unless the last file is listed again.
    rows.append(f"file '{scenes[-1].frames[-1].resolve()}'")
    path.write_text("\n".join(rows) + "\n")
    return path


def beat_durations(beats: list[Beat], segments: list[Segment]) -> list[float]:
    """Each beat runs from its first line's start to the next beat's first line's start."""
    starts, i = [], 0
    for beat in beats:
        starts.append(segments[i].start)
        i += len(beat.lines)
    ends = starts[1:] + [segments[-1].end + TAIL_SECONDS]
    return [e - s for s, e in zip(starts, ends, strict=True)]


def ffmpeg_command(concat: Path, audio: Path, ass: Path, out: Path) -> list[str]:
    fonts_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"  # same DejaVu as the frames
    ass_arg = str(ass).replace("\\", "/").replace(":", r"\:")
    vf = f"subtitles='{ass_arg}':fontsdir='{fonts_dir}',format=yuv420p"
    return [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat),
        "-i", str(audio),
        "-vf", vf,
        "-af", "apad",  # pad narration with silence so the video, not the audio, sets the length
        "-r", str(style.FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-profile:v", "high",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart",  # metadata up front: required for smooth upload/preview
        "-shortest",
        str(out),
    ]  # fmt: skip


def build_short(short: Short, narrator: Narrator, work_dir: Path, out_dir: Path) -> Path:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is not installed")
    work = work_dir / short.slug
    work.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_lines = [line for beat in short.beats for line in beat.lines]
    audio = work / "narration.wav"
    segments = narrator.narrate(all_lines, audio)
    scenes = [
        render_scene(beat.draw, work / f"scene_{i:02d}", duration=d, intro=beat.intro)
        for i, (beat, d) in enumerate(
            zip(short.beats, beat_durations(short.beats, segments), strict=True)
        )
    ]
    concat = _concat_list(scenes, work / "frames.txt")
    ass = write_ass(segments, work / "captions.ass")
    out = out_dir / f"{short.slug}.mp4"
    subprocess.run(ffmpeg_command(concat, audio, ass, out), check=True)
    return out


def probe(path: Path) -> dict:
    """Width, height, fps and duration via ffprobe; used by tests and as a pre-upload check."""
    import json

    raw = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration",
         "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout  # fmt: skip
    data = json.loads(raw)
    v = next(s for s in data["streams"] if s["codec_type"] == "video")
    a = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    num, den = v["r_frame_rate"].split("/")
    return {
        "width": v["width"],
        "height": v["height"],
        "fps": int(num) / int(den),
        "video_codec": v["codec_name"],
        "audio_codec": a["codec_name"] if a else None,
        "duration": float(data["format"]["duration"]),
    }
