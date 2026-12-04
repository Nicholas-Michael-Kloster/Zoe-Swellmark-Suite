"""Clean-room additive-synthesis and formant-envelope PCM16 WAV cue generator."""
from __future__ import annotations

import hashlib
import io
import math
from typing import Any
import wave

import numpy as np

from .constants import (
    CONSTITUTIONAL_INVARIANTS,
    HONEST_IDENTITY,
    HONEST_NOTICE,
    MOOD_PROFILES,
)

DEFAULT_SAMPLE_RATE = 22050
SUPPORTED_SAMPLE_RATES: frozenset[int] = frozenset({22050, 44100})


def _resolve_mood(mood: str) -> dict[str, Any]:
    key = str(mood or "ruby").strip().lower()
    return MOOD_PROFILES.get(key, MOOD_PROFILES["ruby"])


def synthesize_mood_chime(
    mood: str = "ruby",
    duration_sec: float = 0.65,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    stereo: bool = False,
    amplitude: float = 0.36,
) -> np.ndarray:
    """Synthesize a clean harmonic chime with formant-shaped envelope for a style mood."""
    sr = int(sample_rate)
    if sr not in SUPPORTED_SAMPLE_RATES:
        raise ValueError(f"Unsupported sample_rate {sr}; expected one of {sorted(SUPPORTED_SAMPLE_RATES)}")

    dur = max(0.08, min(10.0, float(duration_sec)))
    n_samples = max(1, int(round(dur * sr)))
    t = np.arange(n_samples, dtype=np.float64) / float(sr)

    prof = _resolve_mood(mood)
    base_hz = float(prof["base_hz"])
    ratios = prof["ratios"]
    f1_hz, f2_hz = prof["formant_hz"]
    decay = float(prof["decay_rate"])

    # Smooth attack + exponential resonant decay
    attack_n = max(1, int(round(0.018 * sr)))
    env = np.exp(-decay * t)
    env[:attack_n] *= np.linspace(0.0, 1.0, attack_n, dtype=np.float64)
    # Gentle fade-out tail to eliminate clicks
    tail_n = min(n_samples, max(1, int(round(0.03 * sr))))
    env[-tail_n:] *= np.linspace(1.0, 0.0, tail_n, dtype=np.float64)

    sig = np.zeros(n_samples, dtype=np.float64)
    for idx, ratio in enumerate(ratios):
        freq = base_hz * float(ratio)
        # Mild formant spectral tilt around f1_hz and f2_hz
        w1 = math.exp(-0.5 * ((freq - f1_hz) / 360.0) ** 2)
        w2 = 0.55 * math.exp(-0.5 * ((freq - f2_hz) / 520.0) ** 2)
        partial_weight = (0.65 / (idx + 1.0)) * (0.55 + w1 + w2)
        sig += partial_weight * np.sin(2.0 * math.pi * freq * t)

    # Subtle cadence pulse modulation
    cadence_mod = 0.88 + 0.12 * np.sin(2.0 * math.pi * 4.5 * t)
    mono = sig * env * cadence_mod
    peak = float(np.max(np.abs(mono)))
    if peak > 1e-9:
        mono = mono * (float(amplitude) / peak)

    if not stereo:
        return mono

    # Clean stereo shimmer via mild inter-channel harmonic phase offset
    pan_l = np.cos(0.68) * mono
    pan_r = np.sin(0.68) * (mono * 0.92 + 0.08 * np.roll(mono, max(1, int(0.004 * sr))))
    return np.stack([pan_l, pan_r], axis=1)


def synthesize_shot_cadence(
    shots: list[dict[str, Any]],
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    stereo: bool = False,
    default_mood: str = "ruby",
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Generate a continuous audio cue & cadence track aligned to shot t0..t1 windows."""
    sr = int(sample_rate)
    if sr not in SUPPORTED_SAMPLE_RATES:
        raise ValueError(f"Unsupported sample_rate {sr}; expected one of {sorted(SUPPORTED_SAMPLE_RATES)}")

    if not shots:
        empty = synthesize_mood_chime(default_mood, duration_sec=0.5, sample_rate=sr, stereo=stereo)
        return empty, [{
            "shot_id": "shot_1",
            "t0": 0.0,
            "t1": 0.5,
            "mood": default_mood,
            "cue_hz": float(_resolve_mood(default_mood)["base_hz"]),
        }]

    total_sec = 0.0
    markers: list[dict[str, Any]] = []
    for idx, shot in enumerate(shots):
        dur = max(0.4, min(15.0, float(shot.get("duration_sec", 2.0))))
        t0 = float(shot.get("t0", total_sec))
        t1 = t0 + dur
        total_sec = max(total_sec, t1)
        mood = str(shot.get("audio_mood", default_mood) or default_mood)
        prof = _resolve_mood(mood)
        markers.append({
            "shot_id": str(shot.get("shot_id", f"shot_{idx + 1}")),
            "title": str(shot.get("title", f"Shot {idx + 1}")),
            "t0": round(t0, 3),
            "t1": round(t1, 3),
            "mood": mood,
            "cue_hz": float(prof["base_hz"]),
        })

    # Bound total audio length for snappy studio preview
    total_sec = min(60.0, max(0.5, total_sec))
    total_samples = max(1, int(round(total_sec * sr)))
    buf = np.zeros((total_samples, 2) if stereo else (total_samples,), dtype=np.float64)

    for idx, m in enumerate(markers):
        start_idx = int(round(m["t0"] * sr))
        if start_idx >= total_samples:
            continue
        shot_dur = max(0.35, m["t1"] - m["t0"])
        # Opening shot chime + subtle rhythmic cadence pulse
        chime_dur = min(0.85, shot_dur * 0.65)
        chime = synthesize_mood_chime(
            mood=m["mood"],
            duration_sec=chime_dur,
            sample_rate=sr,
            stereo=stereo,
            amplitude=0.34,
        )
        end_idx = min(total_samples, start_idx + len(chime))
        buf[start_idx:end_idx] += chime[: end_idx - start_idx]

        # Mid-shot cadence breath pulse for shots >= 1.4s
        if shot_dur >= 1.4:
            pulse_start = int(round((m["t0"] + shot_dur * 0.52) * sr))
            if pulse_start < total_samples:
                pulse = synthesize_mood_chime(
                    mood=m["mood"],
                    duration_sec=min(0.32, shot_dur * 0.25),
                    sample_rate=sr,
                    stereo=stereo,
                    amplitude=0.14,
                )
                p_end = min(total_samples, pulse_start + len(pulse))
                buf[pulse_start:p_end] += pulse[: p_end - pulse_start]

    # Soft peak limiter
    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf = buf * (0.92 / peak)

    return buf, markers


def encode_wav_bytes(audio: np.ndarray, sample_rate: int = DEFAULT_SAMPLE_RATE) -> bytes:
    """Encode float64 mono or stereo audio array to PCM16 WAV bytes."""
    arr = np.asarray(audio, dtype=np.float64)
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    if arr.ndim == 1:
        channels = 1
    elif arr.ndim == 2 and arr.shape[1] in (1, 2):
        channels = int(arr.shape[1])
    else:
        raise ValueError(f"Unsupported audio array shape: {arr.shape}")

    if arr.size == 0:
        arr = np.zeros((1, channels) if channels > 1 else (1,), dtype=np.float64)

    peak = float(np.max(np.abs(arr)))
    if peak > 0.99:
        arr = arr * (0.98 / peak)
    pcm_i16 = np.clip(np.round(arr * 32767.0), -32768, 32767).astype("<i2")

    out = io.BytesIO()
    with wave.open(out, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(int(sample_rate))
        wf.writeframes(pcm_i16.tobytes())
    return out.getvalue()


def build_audio_manifest(
    shots: list[dict[str, Any]],
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    stereo: bool = False,
    default_mood: str = "ruby",
) -> tuple[bytes, dict[str, Any]]:
    """Render PCM16 WAV bytes alongside honest-identity metadata and cue markers."""
    audio, markers = synthesize_shot_cadence(
        shots=shots,
        sample_rate=sample_rate,
        stereo=stereo,
        default_mood=default_mood,
    )
    wav_bytes = encode_wav_bytes(audio, sample_rate=sample_rate)
    sha256 = hashlib.sha256(wav_bytes).hexdigest()
    duration_sec = round(len(audio) / float(sample_rate), 3)
    manifest = {
        "sample_rate": int(sample_rate),
        "channels": 2 if stereo else 1,
        "duration_sec": duration_sec,
        "byte_length": len(wav_bytes),
        "sha256": sha256,
        "markers": markers,
        "honest_identity": dict(HONEST_IDENTITY),
        "honest_notice": HONEST_NOTICE,
        "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
    }
    return wav_bytes, manifest
