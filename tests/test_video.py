import shutil

import numpy as np
import pytest

from midweek_lights.render.samples import SAMPLE_MATCH
from midweek_lights.render.score_card import draw_score_card
from midweek_lights.video.assemble import Beat, Short, beat_durations, build_short, probe
from midweek_lights.video.captions import chunk_segment, write_ass
from midweek_lights.voice.kokoro_tts import SAMPLE_RATE, Narrator, Segment


class FakePipeline:
    def __call__(self, text, voice, speed):
        # 0.5 s of a quiet tone per line, so the audio stream is real but tests stay fast.
        t = np.arange(SAMPLE_RATE // 2) / SAMPLE_RATE
        yield text, None, (0.05 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def test_chunking_keeps_timing_and_words():
    chunks = chunk_segment(Segment("one two three four five six", 1.0, 3.0), max_words=4)
    assert [c.text for c in chunks] == ["one two three four", "five six"]
    assert chunks[0].start == 1.0 and chunks[-1].end == pytest.approx(3.0)


def test_ass_file_has_dialogue(tmp_path):
    path = write_ass([Segment("Hello there", 0, 1)], tmp_path / "c.ass")
    text = path.read_text()
    assert "PlayResY: 1920" in text and "Dialogue: 0,0:00:00.00,0:00:01.00" in text


def test_beat_durations_follow_narration():
    segs = [Segment("a", 0, 1), Segment("b", 1.2, 2), Segment("c", 2.2, 3)]
    beats = [Beat(None, ["a", "b"]), Beat(None, ["c"])]
    d = beat_durations(beats, segs)
    assert d[0] == pytest.approx(2.2) and d[1] == pytest.approx(0.8 + 0.6)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_build_short_produces_vertical_h264(tmp_path):
    short = Short(
        "t",
        [
            Beat(lambda t: draw_score_card(SAMPLE_MATCH, t), ["First line.", "Second."], 0.1),
            Beat(lambda t: draw_score_card(SAMPLE_MATCH, t, kicker="Next"), ["Third."], 0.1),
        ],
    )
    out = build_short(short, Narrator(pipeline=FakePipeline()), tmp_path / "w", tmp_path / "o")
    info = probe(out)
    assert (info["width"], info["height"]) == (1080, 1920)
    assert info["fps"] == 30
    assert info["video_codec"] == "h264" and info["audio_codec"] == "aac"
    assert info["duration"] == pytest.approx(1.5 + 3 * 0.18 + 0.6, abs=0.25)
