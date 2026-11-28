"""Synthesized keyboard & mouse click sound effects (iPhone iOS & soft mechanical)."""

from __future__ import annotations

import ctypes
import io
import math
import struct
import sys
import tempfile
import threading
import time
import wave
from ctypes import wintypes
from pathlib import Path

if sys.platform == "win32":
    import winsound
else:  # pragma: no cover
    winsound = None

SAMPLE_RATE = 44100

VALID_SOUND_PROFILES = ("iphone", "mechanical")

_WHDR_INQUEUE = 0x00000010
_WAVE_MAPPER = -1
_WAVE_FORMAT_PCM = 1

_IPHONE_MODIFIER_KEYS = frozenset(
    {
        "space",
        "enter",
        "shift",
        "shift_r",
        "tab",
        "caps_lock",
        "ctrl",
        "alt",
        "alt_r",
        "cmd",
        "fn",
        "esc",
    }
)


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


def _extract_wav_pcm(wav_bytes: bytes) -> bytes:
    """Extract raw 16-bit PCM payload bytes from a WAV buffer."""
    idx = wav_bytes.find(b"data")
    if idx == -1 or idx + 8 > len(wav_bytes):
        return b""
    size = struct.unpack("<I", wav_bytes[idx + 4 : idx + 8])[0]
    return wav_bytes[idx + 8 : idx + 8 + size]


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


def synthesize_iphone_click(duration_s: float = 0.022, gain: float = 0.88) -> bytes:
    """Generate the crisp modern iPhone (iOS) standard key tap (~1.8 kHz)."""
    n = int(SAMPLE_RATE * duration_s)
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        attack = min(1.0, t / 0.00025)
        body = math.sin(2.0 * math.pi * 1820.0 * t) * math.exp(-t * 720.0)
        snap = math.sin(2.0 * math.pi * 3400.0 * t) * math.exp(-t * 2100.0) * 0.32
        sub = math.sin(2.0 * math.pi * 920.0 * t) * math.exp(-t * 900.0) * 0.22
        samples.append((body + snap + sub) * attack * gain)
    return _build_wav_bytes(samples)


def synthesize_iphone_delete(duration_s: float = 0.028, gain: float = 0.50) -> bytes:
    """Generate the hollow modern iPhone (iOS) backspace/delete tap (~740 Hz)."""
    n = int(SAMPLE_RATE * duration_s)
    t_peak = 0.0068
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        if t < t_peak:
            env = math.exp(-((t - t_peak) / 0.0014) ** 2)
        else:
            env = math.exp(-(t - t_peak) * 330.0)
        dt = t - t_peak
        body = math.sin(2.0 * math.pi * 740.0 * dt) + math.sin(2.0 * math.pi * 1460.0 * dt) * 0.22
        samples.append(body * env * gain)
    return _build_wav_bytes(samples)


def synthesize_iphone_modifier(duration_s: float = 0.030, gain: float = 0.78) -> bytes:
    """Generate the modern iPhone (iOS) modifier/space/return tap (~1.34 kHz)."""
    n = int(SAMPLE_RATE * duration_s)
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        attack = min(1.0, t / 0.00045)
        body = math.sin(2.0 * math.pi * 1340.0 * t) * math.exp(-t * 380.0)
        snap = math.sin(2.0 * math.pi * 2500.0 * t) * math.exp(-t * 1400.0) * 0.35
        warm = math.sin(2.0 * math.pi * 680.0 * t) * math.exp(-t * 420.0) * 0.24
        samples.append((body + snap + warm) * attack * gain)
    return _build_wav_bytes(samples)


def synthesize_iphone_mouse_tap(duration_s: float = 0.020, gain: float = 0.52) -> bytes:
    """Generate a subtle iOS-inspired UI tap for mouse clicks."""
    n = int(SAMPLE_RATE * duration_s)
    samples: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        attack = min(1.0, t / 0.0004)
        body = math.sin(2.0 * math.pi * 1120.0 * t) * math.exp(-t * 460.0)
        snap = math.sin(2.0 * math.pi * 2240.0 * t) * math.exp(-t * 1500.0) * 0.28
        samples.append((body + snap) * attack * gain)
    return _build_wav_bytes(samples)


def _synthesize_all_clips() -> dict[str, bytes]:
    return {
        "key_soft": synthesize_key_thock(pitch_hz=350.0, duration_s=0.062, gain=0.68),
        "key_deep": synthesize_key_thock(pitch_hz=235.0, duration_s=0.075, gain=0.75),
        "mouse_click": synthesize_mouse_click(duration_s=0.048, gain=0.62),
        "iphone_click": synthesize_iphone_click(),
        "iphone_delete": synthesize_iphone_delete(),
        "iphone_modifier": synthesize_iphone_modifier(),
        "iphone_tap": synthesize_iphone_mouse_tap(),
    }


def _ensure_sfx_files(
    cache_dir: Path | None = None,
    clips: dict[str, bytes] | None = None,
) -> dict[str, str]:
    """Write synthesized WAV clips to a temp cache folder for fallback playback."""
    target_dir = cache_dir or (Path(tempfile.gettempdir()) / "gato_teclado_sfx_v3")
    target_dir.mkdir(parents=True, exist_ok=True)
    clip_map = clips or _synthesize_all_clips()
    paths: dict[str, str] = {}
    for name, data in clip_map.items():
        path = target_dir / f"{name}.wav"
        if not path.exists() or path.stat().st_size != len(data):
            path.write_bytes(data)
        paths[name] = str(path)
    return paths


class _WAVEFORMATEX(ctypes.Structure):
    _fields_ = [
        ("wFormatTag", wintypes.WORD),
        ("nChannels", wintypes.WORD),
        ("nSamplesPerSec", wintypes.DWORD),
        ("nAvgBytesPerSec", wintypes.DWORD),
        ("nBlockAlign", wintypes.WORD),
        ("wBitsPerSample", wintypes.WORD),
        ("cbSize", wintypes.WORD),
    ]


class _WAVEHDR(ctypes.Structure):
    _fields_ = [
        ("lpData", ctypes.c_char_p),
        ("dwBufferLength", wintypes.DWORD),
        ("dwBytesRecorded", wintypes.DWORD),
        ("dwUser", ctypes.c_size_t),
        ("dwFlags", wintypes.DWORD),
        ("dwLoops", wintypes.DWORD),
        ("lpNext", ctypes.c_void_p),
        ("reserved", ctypes.c_size_t),
    ]


class _WaveOutPolyphonicEngine:
    """Low-latency, 8-voice polyphonic in-memory Windows waveOut mixer."""

    def __init__(self, clips: dict[str, bytes], num_voices: int = 8) -> None:
        self._winmm = ctypes.windll.winmm
        self._lock = threading.Lock()
        self._closed = False
        self._cursor = 0
        self._buffers: dict[str, object] = {}
        self._voices: list[dict[str, object]] = []

        pcm_by_clip: dict[str, bytes] = {}
        for name, wav_data in clips.items():
            pcm = _extract_wav_pcm(wav_data)
            if pcm:
                pcm_by_clip[name] = pcm
                self._buffers[name] = ctypes.create_string_buffer(pcm, len(pcm))

        wfx = _WAVEFORMATEX(
            _WAVE_FORMAT_PCM,
            1,
            SAMPLE_RATE,
            SAMPLE_RATE * 2,
            2,
            16,
            0,
        )

        for _ in range(num_voices):
            handle = wintypes.HANDLE()
            res = self._winmm.waveOutOpen(
                ctypes.byref(handle),
                _WAVE_MAPPER,
                ctypes.byref(wfx),
                0,
                0,
                0,
            )
            if res != 0 or not handle.value:
                self.close()
                raise OSError(f"waveOutOpen failed with code {res}")

            hdrs: dict[str, _WAVEHDR] = {}
            for name, pcm in pcm_by_clip.items():
                hdr = _WAVEHDR()
                hdr.lpData = ctypes.cast(self._buffers[name], ctypes.c_char_p)
                hdr.dwBufferLength = len(pcm)
                prep_res = self._winmm.waveOutPrepareHeader(
                    handle, ctypes.byref(hdr), ctypes.sizeof(_WAVEHDR)
                )
                if prep_res != 0:
                    self._winmm.waveOutClose(handle)
                    self.close()
                    raise OSError(f"waveOutPrepareHeader failed with code {prep_res}")
                hdrs[name] = hdr

            self._voices.append({"handle": handle, "hdrs": hdrs, "last_hdr": None})

    def play(self, clip_name: str) -> bool:
        """Play a pre-buffered clip on the next free voice (polyphonic)."""
        with self._lock:
            if self._closed or not self._voices:
                return False
            n = len(self._voices)
            chosen_idx = -1
            for offset in range(n):
                idx = (self._cursor + offset) % n
                last_hdr = self._voices[idx]["last_hdr"]
                if last_hdr is None or not (last_hdr.dwFlags & _WHDR_INQUEUE):
                    chosen_idx = idx
                    break

            if chosen_idx == -1:
                # All voices are busy: recycle the oldest voice cleanly
                chosen_idx = self._cursor
                self._winmm.waveOutReset(self._voices[chosen_idx]["handle"])

            voice = self._voices[chosen_idx]
            hdr = voice["hdrs"].get(clip_name)  # type: ignore[union-attr]
            if hdr is None:
                return False
            res = self._winmm.waveOutWrite(
                voice["handle"], ctypes.byref(hdr), ctypes.sizeof(_WAVEHDR)
            )
            if res != 0:
                return False
            voice["last_hdr"] = hdr
            self._cursor = (chosen_idx + 1) % n
            return True

    def close(self) -> None:
        """Stop playback and release all waveOut handles."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            for voice in self._voices:
                handle = voice["handle"]
                self._winmm.waveOutReset(handle)
                for hdr in voice["hdrs"].values():  # type: ignore[union-attr]
                    self._winmm.waveOutUnprepareHeader(
                        handle, ctypes.byref(hdr), ctypes.sizeof(_WAVEHDR)
                    )
                self._winmm.waveOutClose(handle)
            self._voices.clear()


class SoundPlayer:
    """Non-blocking polyphonic sound trigger with in-memory waveOut and winsound fallback."""

    def __init__(
        self,
        enabled: bool = True,
        profile: str = "iphone",
        cache_dir: Path | None = None,
    ) -> None:
        self.enabled = enabled
        self.profile = profile if profile in VALID_SOUND_PROFILES else "iphone"
        self._last_play = 0.0
        clips = _synthesize_all_clips()
        self._paths = _ensure_sfx_files(cache_dir, clips=clips)
        self._wave_engine: _WaveOutPolyphonicEngine | None = None
        if sys.platform == "win32":
            try:
                self._wave_engine = _WaveOutPolyphonicEngine(clips)
            except Exception:
                self._wave_engine = None

    def play_key(self, key_id: str) -> None:
        if not self.enabled:
            return
        if self.profile == "iphone":
            if key_id == "backspace":
                clip = "iphone_delete"
            elif key_id in _IPHONE_MODIFIER_KEYS:
                clip = "iphone_modifier"
            else:
                clip = "iphone_click"
        else:
            clip = "key_deep" if key_id in ("space", "enter", "backspace") else "key_soft"

        min_interval = 0.0 if self._wave_engine is not None else 0.016
        self._play_file(self._paths[clip], min_interval=min_interval)

    def play_click(self) -> None:
        if not self.enabled:
            return
        clip = "iphone_tap" if self.profile == "iphone" else "mouse_click"
        min_interval = 0.0 if self._wave_engine is not None else 0.020
        self._play_file(self._paths[clip], min_interval=min_interval)

    def _play_file(self, wav_path: str, min_interval: float) -> None:
        if self._wave_engine is not None:
            clip_name = Path(wav_path).stem
            if self._wave_engine.play(clip_name):
                return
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

    def close(self) -> None:
        """Release audio resources cleanly."""
        if self._wave_engine is not None:
            self._wave_engine.close()
            self._wave_engine = None
