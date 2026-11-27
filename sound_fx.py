"""Synthesized soft mechanical keyboard & mouse click sound effects."""

from __future__ import annotations

import io
import math
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path

if sys.platform == "win32":
    import winsound
else:  # pragma: no cover
    winsound = None

SAMPLE_RATE = 44100


def _build_wav_bytes(samples: list[float]) -> bytes:
    """Encode normalized [-1, 1] float samples into a 16-bit mono WAV buffer."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def synthesize_key_thock(
    pitch_hz: float = 340.0, duration_s: float = 0.065, gain: float = 0.68
) -> bytes:
    """Generate a soft, audible mechanical switch 'thock' sound."""
    n = int(SAMPLE_RATE * duration_s)
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        # Brief 1.5ms ramp-in avoids harsh speaker pop while staying snappy
        attack = min(1.0, t / 0.0015)
        env = attack * math.exp(-t * 62.0)
        body = math.sin(2.0 * math.pi * pitch_hz * t * math.exp(-t * 10.0))
        harmonic = math.sin(2.0 * math.pi * (pitch_hz * 2.1) * t) * 0.40
        click = math.sin(2.0 * math.pi * 1950.0 * t) * math.exp(-t * 210.0) * 0.45
        samples.append((body + harmonic + click) * env * gain)
    return _build_wav_bytes(samples)


def synthesize_mouse_click(duration_s: float = 0.048, gain: float = 0.60) -> bytes:
    """Generate a crisp, audible mouse microswitch click."""
    n = int(SAMPLE_RATE * duration_s)
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        attack = min(1.0, t / 0.001)
        env = attack * math.exp(-t * 95.0)
        tone = (
            math.sin(2.0 * math.pi * 1550.0 * t) * 0.60
            + math.sin(2.0 * math.pi * 640.0 * t) * 0.40
        )
        samples.append(tone * env * gain)
    return _build_wav_bytes(samples)


def _ensure_sfx_files(cache_dir: Path | None = None) -> dict[str, str]:
    """Write synthesized WAV clips to a temp cache folder for async playback."""
    target_dir = cache_dir or (Path(tempfile.gettempdir()) / "gato_teclado_sfx_v2")
    target_dir.mkdir(parents=True, exist_ok=True)
    clips = {
        "key_soft": synthesize_key_thock(pitch_hz=350.0, duration_s=0.062, gain=0.68),
        "key_deep": synthesize_key_thock(pitch_hz=235.0, duration_s=0.075, gain=0.75),
        "mouse_click": synthesize_mouse_click(duration_s=0.048, gain=0.62),
    }
    paths: dict[str, str] = {}
    for name, data in clips.items():
        path = target_dir / f"{name}.wav"
        if not path.exists() or path.stat().st_size != len(data):
            path.write_bytes(data)
        paths[name] = str(path)
    return paths


class SoundPlayer:
    """Non-blocking asynchronous sound trigger using cached WAV files on Windows."""

    def __init__(self, enabled: bool = True, cache_dir: Path | None = None) -> None:
        self.enabled = enabled
        self._last_play = 0.0
        self._paths = _ensure_sfx_files(cache_dir)

    def play_key(self, key_id: str) -> None:
        if not self.enabled:
            return
        clip = "key_deep" if key_id in ("space", "enter", "backspace") else "key_soft"
        self._play_file(self._paths[clip], min_interval=0.024)

    def play_click(self) -> None:
        if not self.enabled:
            return
        self._play_file(self._paths["mouse_click"], min_interval=0.028)

    def _play_file(self, wav_path: str, min_interval: float) -> None:
        if winsound is None:
            return
        now = time.perf_counter()
        if now - self._last_play < min_interval:
            return
        self._last_play = now
        try:
            winsound.PlaySound(
                wav_path,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
        except RuntimeError:
            pass
