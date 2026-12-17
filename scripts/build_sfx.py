#!/usr/bin/env python3
"""生成一套原创短音效。只使用标准库，不引入外部采样。

  python scripts/build_sfx.py

输出到 assets/sfx/。这些文件是本仓库自己合成的，可以随 skill 分发。
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

SR = 44100
ROOT = Path(__file__).resolve().parents[1] / "assets" / "sfx"


def tone(seconds: float, freq, amp, attack: float, release: float) -> list[float]:
    n = int(SR * seconds)
    out: list[float] = []
    for i in range(n):
        t = i / SR
        f = freq(t) if callable(freq) else freq
        a = amp(t) if callable(amp) else amp
        env = 1.0
        if t < attack:
            env = t / attack
        elif t > seconds - release:
            env = max(0.0, (seconds - t) / release)
        out.append(math.sin(2 * math.pi * f * t) * a * env)
    return out


def noise(seconds: float, amp, attack: float, release: float, seed: int) -> list[float]:
    n = int(SR * seconds)
    out: list[float] = []
    x = seed & 0x7FFFFFFF or 1
    for i in range(n):
        t = i / SR
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        sample = (x / 0x7FFFFFFF) * 2 - 1
        a = amp(t) if callable(amp) else amp
        env = 1.0
        if t < attack:
            env = t / attack
        elif t > seconds - release:
            env = max(0.0, (seconds - t) / release)
        out.append(sample * a * env)
    return out


def mix(*tracks: list[float]) -> list[float]:
    n = max(len(track) for track in tracks)
    out = [0.0] * n
    for track in tracks:
        for i, sample in enumerate(track):
            out[i] += sample
    peak = max(1e-6, max(abs(s) for s in out))
    return [max(-1.0, min(1.0, s / peak * 0.9)) for s in out]


def write(name: str, samples: list[float]) -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT / name
    with wave.open(str(path), "w") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SR)
        frames = b"".join(
            struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples
        )
        handle.writeframes(frames)
    print(f"{name} {len(samples) / SR:.3f}s")


def main() -> None:
    write("whoosh.wav", noise(0.28, lambda t: 0.4 * (1 - t / 0.28) ** 2, 0.01, 0.12, 11))
    write("click.wav", tone(0.06, 1800, 0.5, 0.002, 0.04))
    write(
        "stamp.wav",
        mix(
            tone(0.18, lambda t: 140 - 80 * t, 0.7, 0.002, 0.12),
            noise(0.08, 0.25, 0.001, 0.05, 29),
        ),
    )
    write("paper.wav", noise(0.32, lambda t: 0.18 * math.sin(t * 40) ** 2, 0.02, 0.1, 7))
    write("tick.wav", tone(0.04, 2400, 0.35, 0.001, 0.03))
    write("rise.wav", tone(0.36, lambda t: 420 + 900 * t, 0.3, 0.02, 0.08))
    write("thud.wav", tone(0.22, lambda t: 90 - 30 * t, 0.8, 0.003, 0.16))
    write(
        "chime.wav",
        mix(tone(0.4, 880, 0.25, 0.005, 0.25), tone(0.4, 1320, 0.15, 0.005, 0.28)),
    )
    write("open.wav", tone(0.16, lambda t: 300 + 500 * t, 0.35, 0.01, 0.06))
    write("shut.wav", tone(0.12, lambda t: 500 - 280 * t, 0.4, 0.002, 0.06))
    write("check.wav", mix(tone(0.12, 660, 0.3, 0.004, 0.06), tone(0.16, 990, 0.22, 0.02, 0.08)))
    write("scratch.wav", noise(0.14, lambda t: 0.3 * (1 - t / 0.14), 0.005, 0.04, 41))


if __name__ == "__main__":
    main()
