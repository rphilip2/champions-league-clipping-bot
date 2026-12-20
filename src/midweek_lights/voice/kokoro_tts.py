"""Narration with Kokoro-82M, an open-weight TTS model (Apache-2.0) that runs on CPU.

Why Kokoro: free, no API key, no usage cliff, and its voices are synthetic (not cloned from
real people), which keeps us inside CLAUDE.md rule 5.

How captions get their timing: we synthesise the script one caption line at a time and
record where each line starts and ends in the final audio. That gives exact caption timing
without running Whisper.

Setup: `pip install -e ".[voice]"` plus the `espeak-ng` system package. The first run
downloads the model (~330 MB) from Hugging Face into ~/.cache/huggingface; CI caches it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

SAMPLE_RATE = 24_000  # Kokoro's native output rate
GAP_SECONDS = 0.18  # breath between caption lines; short keeps the pace right for 30 s shorts

# Candidate voices for Reuben to choose from (all built into Kokoro, all synthetic).
# lang_code: "a" = American English, "b" = British English.
VOICE_OPTIONS = {
    "bm_george": ("b", "British, male, measured"),
    "bf_emma": ("b", "British, female, clear"),
    "am_michael": ("a", "American, male, warm"),
    "af_heart": ("a", "American, female, bright"),
}
DEFAULT_VOICE = "bm_george"  # placeholder until Reuben picks one


@dataclass(frozen=True)
class Segment:
    text: str
    start: float
    end: float


class Narrator:
    def __init__(self, voice: str = DEFAULT_VOICE, speed: float = 1.05, pipeline=None) -> None:
        if voice not in VOICE_OPTIONS:
            raise ValueError(f"Unknown voice {voice!r}; choose from {sorted(VOICE_OPTIONS)}")
        self.voice = voice
        self.speed = speed
        self._pipeline = pipeline  # injectable so tests never load the model

    @property
    def pipeline(self):
        if self._pipeline is None:
            # Imported lazily: torch is heavy and most commands never need it.
            from kokoro import KPipeline

            self._pipeline = KPipeline(lang_code=VOICE_OPTIONS[self.voice][0])
        return self._pipeline

    def synth_line(self, text: str) -> np.ndarray:
        chunks = [
            np.asarray(audio, dtype=np.float32)
            for _, _, audio in self.pipeline(text, voice=self.voice, speed=self.speed)
        ]
        return np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)

    def narrate(self, lines: list[str], out_wav: Path) -> list[Segment]:
        """Speak each line in turn into one WAV file; return each line's time span."""
        import soundfile as sf

        gap = np.zeros(int(GAP_SECONDS * SAMPLE_RATE), dtype=np.float32)
        parts: list[np.ndarray] = []
        segments: list[Segment] = []
        cursor = 0
        for line in lines:
            audio = self.synth_line(line)
            segments.append(
                Segment(line, cursor / SAMPLE_RATE, (cursor + len(audio)) / SAMPLE_RATE)
            )
            parts += [audio, gap]
            cursor += len(audio) + len(gap)
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        sf.write(out_wav, np.concatenate(parts) if parts else gap, SAMPLE_RATE)
        return segments


SAMPLE_SCRIPT = [
    "Six matchdays down, two to go.",
    "Only eight teams skip the play-off, and the gap to ninth is one point.",
    "Here is what each team still needs.",
]


def write_voice_samples(out_dir: Path) -> list[Path]:
    """One short clip per candidate voice, for Reuben to compare."""
    paths = []
    for voice in VOICE_OPTIONS:
        path = out_dir / f"voice_{voice}.wav"
        Narrator(voice).narrate(SAMPLE_SCRIPT, path)
        paths.append(path)
    return paths
