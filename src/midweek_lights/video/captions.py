"""Burned-in captions as an ASS subtitle file (rendered by ffmpeg's libass).

Most people watch Shorts and Reels muted at first, so every word is on screen. Each narrated
line is split into short chunks (a few words) shown one after another, which reads faster
on a phone than a full sentence.
"""

from __future__ import annotations

from pathlib import Path

from midweek_lights.render import style
from midweek_lights.voice.kokoro_tts import Segment

MAX_WORDS = 4

# Captions sit in their own band under the graphics, above the Shorts/Reels buttons.
# MarginV is measured up from the bottom edge to the bottom of the text.
CAPTION_MARGIN_V = style.HEIGHT_PX - style.CAPTION_BOTTOM


def chunk_segment(seg: Segment, max_words: int = MAX_WORDS) -> list[Segment]:
    """Split one spoken line into chunks, timing each by its share of the characters."""
    words = seg.text.split()
    if not words:
        return []
    chunks = [" ".join(words[i : i + max_words]) for i in range(0, len(words), max_words)]
    total = sum(len(c) for c in chunks)
    out, t = [], seg.start
    for c in chunks:
        dur = (seg.end - seg.start) * len(c) / total
        out.append(Segment(c, t, t + dur))
        t += dur
    return out


def _ts(seconds: float) -> str:
    cs = round(seconds * 100)
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _ass_colour(hex_rgb: str) -> str:
    """ASS wants &HAABBGGRR (alpha, then blue-green-red)."""
    r, g, b = hex_rgb[1:3], hex_rgb[3:5], hex_rgb[5:7]
    return f"&H00{b}{g}{r}".upper()


def write_ass(segments: list[Segment], path: Path) -> Path:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {style.WIDTH_PX}
PlayResY: {style.HEIGHT_PX}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, \
Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, \
Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{style.FONT_FAMILY},76,{_ass_colour(style.INK)},{_ass_colour(style.INK)},\
{_ass_colour(style.SURFACE)},&H80000000,-1,0,0,0,100,100,0,0,1,6,0,2,\
{style.SAFE_LEFT},{style.SAFE_RIGHT},{CAPTION_MARGIN_V},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [
        f"Dialogue: 0,{_ts(c.start)},{_ts(c.end)},Caption,,0,0,0,,{c.text.replace(chr(10), ' ')}"
        for seg in segments
        for c in chunk_segment(seg)
    ]
    path.write_text(header + "\n".join(lines) + "\n")
    return path
