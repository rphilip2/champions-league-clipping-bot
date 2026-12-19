import numpy as np
import pytest

from midweek_lights.voice.kokoro_tts import GAP_SECONDS, SAMPLE_RATE, Narrator

sf = pytest.importorskip("soundfile")


class FakePipeline:
    """Returns one second of silence per line, shaped like Kokoro's generator output."""

    def __call__(self, text, voice, speed):
        yield text, None, np.zeros(SAMPLE_RATE, dtype=np.float32)


def test_segments_line_up_with_audio(tmp_path):
    n = Narrator("bm_george", pipeline=FakePipeline())
    segs = n.narrate(["one", "two"], tmp_path / "a.wav")
    assert segs[0].start == 0 and segs[0].end == 1
    assert segs[1].start == pytest.approx(1 + GAP_SECONDS, abs=1e-3)
    data, rate = sf.read(tmp_path / "a.wav")
    assert rate == SAMPLE_RATE
    assert len(data) / rate == pytest.approx(2 + 2 * GAP_SECONDS, abs=1e-3)


def test_unknown_voice_rejected():
    with pytest.raises(ValueError):
        Narrator("someone_real")
