"""Synthesize clean 48kHz stereo theatrical trailer stems (sub-bass booms, gold-wipe whooshes, horror riser, dark pulse)."""

from __future__ import annotations

import math
from pathlib import Path
import random
import struct
import wave

ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = ROOT / "docs" / "build_reports" / "trailer_v3_work" / "cinema_sfx"
SR = 48000


def write_stereo_wav(path: Path, left: list[float], right: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max(1e-6, max(max(abs(x) for x in left), max(abs(x) for x in right)))
    scale = min(1.0, 0.92 / peak) * 32767.0
    buf = bytearray()
    for l, r in zip(left, right):
        il = max(-32767, min(32767, int(l * scale)))
        ir = max(-32767, min(32767, int(r * scale)))
        buf += struct.pack("<hh", il, ir)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(bytes(buf))
    print(f"OK  {path.name} ({len(left)/SR:.2f}s)")


def make_boom(path: Path, dur: float, f0: float, f1: float, punch: float) -> None:
    n = int(dur * SR)
    rng = random.Random(42)
    left, right = [], []
    ph1 = 0.0
    ph2 = 0.0
    lp_l = 0.0
    lp_r = 0.0
    for i in range(n):
        t = i / SR
        atk = min(1.0, t / 0.008)
        env = atk * math.exp(-t * 2.15)
        # Pitch-dropping cinema sub-bass (e.g., 64 Hz -> 26 Hz)
        freq = f1 + (f0 - f1) * math.exp(-t * 5.2)
        ph1 += 2.0 * math.pi * freq / SR
        ph2 += 2.0 * math.pi * (freq * 1.98) / SR
        sub = math.sin(ph1) * 0.85 + math.sin(ph2) * 0.24 * math.exp(-t * 4.5)
        # Warm muted low-end thump transient
        thump = math.sin(2.0 * math.pi * 110.0 * t * math.exp(-t * 22.0)) * math.exp(-t * 38.0) * punch
        # Filtered dark air tail
        nl = rng.uniform(-1.0, 1.0)
        nr = rng.uniform(-1.0, 1.0)
        lp_l += 0.025 * (nl - lp_l)
        lp_r += 0.025 * (nr - lp_r)
        tail = math.exp(-t * 1.9) * min(1.0, t / 0.025) * 0.55
        sl = math.tanh((sub + thump) * env * 1.35 + lp_l * tail)
        sr = math.tanh((sub + thump) * env * 1.35 + lp_r * tail)
        left.append(sl)
        right.append(sr)
    write_stereo_wav(path, left, right)


def make_whoosh(path: Path, dur: float = 0.95) -> None:
    n = int(dur * SR)
    rng = random.Random(77)
    left, right = [], []
    lp_l = lp_r = 0.0
    hp_l = hp_r = 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        env = math.sin(math.pi * p) ** 1.65
        # Sweeping low-pass cutoff peaking in the middle as the gold line crosses center
        alpha = 0.015 + 0.14 * (math.sin(math.pi * p) ** 2.0)
        nl = rng.uniform(-1.0, 1.0)
        nr = rng.uniform(-1.0, 1.0)
        lp_l += alpha * (nl - lp_l)
        lp_r += alpha * (nr - lp_r)
        hp_l += 0.004 * (lp_l - hp_l)
        hp_r += 0.004 * (lp_r - hp_r)
        # Stereo pan right -> left following the wipe line!
        pan_l = math.sqrt(p)
        pan_r = math.sqrt(1.0 - p)
        # Subtle warm brass chime shimmer
        shimmer = math.sin(2.0 * math.pi * (420.0 + 180.0 * p) * t) * 0.06 * env
        left.append((lp_l - hp_l) * env * (0.65 + 0.35 * pan_l) + shimmer)
        right.append((lp_r - hp_r) * env * (0.65 + 0.35 * pan_r) + shimmer)
    write_stereo_wav(path, left, right)


def make_riser(path: Path, dur: float = 3.80) -> None:
    n = int(dur * SR)
    rng = random.Random(99)
    left, right = [], []
    ph_a = ph_b = ph_c = 0.0
    lp_l = lp_r = 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        env = (p ** 2.1) * min(1.0, (dur - t) / 0.04)
        # Escalating dissonant horror string/brass tension riser
        f_base = 52.0 * (2.0 ** (p * 1.65))
        ph_a += 2.0 * math.pi * f_base / SR
        ph_b += 2.0 * math.pi * (f_base * 1.498) / SR  # tense tritone/fifth edge
        ph_c += 2.0 * math.pi * (f_base * 2.03) / SR
        tone = (math.sin(ph_a) * 0.55 + math.sin(ph_b) * 0.30 + math.sin(ph_c) * 0.22)
        # Rising breathy wind sweep
        alpha = 0.01 + 0.24 * (p ** 2.4)
        nl = rng.uniform(-1.0, 1.0)
        nr = rng.uniform(-1.0, 1.0)
        lp_l += alpha * (nl - lp_l)
        lp_r += alpha * (nr - lp_r)
        left.append(math.tanh((tone * 0.65 + lp_l * 1.25) * env * 1.4))
        right.append(math.tanh((tone * 0.65 + lp_r * 1.25) * env * 1.4))
    write_stereo_wav(path, left, right)


def make_pulse_bed(path: Path, dur: float = 16.0, bpm: float = 78.0) -> None:
    n = int(dur * SR)
    beat_sec = 60.0 / bpm
    left, right = [], []
    ph_drone = 0.0
    for i in range(n):
        t = i / SR
        # Smooth continuous dark cinema sub-drone (41.2 Hz E1)
        ph_drone += 2.0 * math.pi * 41.2 / SR
        drone = math.sin(ph_drone) * 0.28 + math.sin(ph_drone * 1.5) * 0.08
        # Theatrical muffled double-heartbeat low pulse
        bt = t % beat_sec
        hit1 = math.exp(-bt * 12.0) * math.sin(2.0 * math.pi * (56.0 - 18.0 * bt) * bt) * 0.62
        bt2 = (t - 0.22) % beat_sec
        hit2 = (math.exp(-bt2 * 16.0) * math.sin(2.0 * math.pi * (48.0 - 14.0 * bt2) * bt2) * 0.36) if t > 0.22 else 0.0
        val = (drone + hit1 + hit2) * min(1.0, t / 0.4) * min(1.0, (dur - t) / 0.5)
        left.append(val)
        right.append(val)
    write_stereo_wav(path, left, right)


def main() -> None:
    make_boom(SFX_DIR / "cinema_boom_deep.wav", dur=2.20, f0=66.0, f1=24.0, punch=0.75)
    make_boom(SFX_DIR / "cinema_boom_soft.wav", dur=1.40, f0=58.0, f1=28.0, punch=0.45)
    make_whoosh(SFX_DIR / "cinema_wipe_whoosh.wav", dur=0.95)
    make_riser(SFX_DIR / "cinema_riser_climax.wav", dur=3.80)
    make_pulse_bed(SFX_DIR / "cinema_pulse_bed.wav", dur=16.0, bpm=78.0)


if __name__ == "__main__":
    main()
