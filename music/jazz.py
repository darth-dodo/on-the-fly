"""Slow, dark jazz: a 16 bar tune in D minor (A A B A), once with a muted trumpet and once with a vibraphone."""

import numpy as np
from studio import (
    SR,
    Loop,
    band,
    env,
    finish,
    finish_layer,
    hall,
    hz,
    knock,
    piano,
    strings,
    tap,
    upright,
    vibe,
)

B = (
    73.8 / 64
)  # seconds for a beat: the loop must be a whole number of samples at 44.1 and at 48 kHz
BAR = 4 * B
CHORDS = [
    [53, 57, 60, 64],
    [53, 57, 59, 62],
    [55, 58, 62, 64],
    [55, 58, 61, 65],  # Dm9, Bm7b5, Em7b5, A7b9b13
    [53, 57, 60, 64],
    [53, 57, 58, 62],
    [55, 58, 62, 65],
    [55, 58, 61, 64],  # Dm9, Gm9, Eb major 9, A7b9
    [58, 62, 65, 69],
    [58, 62, 64, 69],
    [57, 60, 64, 67],
    [57, 60, 62, 65],  # Gm9, C13, F major 9, Bb major 9
    [55, 58, 62, 64],
    [55, 58, 61, 65],
    [53, 57, 59, 64],
    [55, 58, 61, 64],
]  # Em7b5, A7b9b13, Dm6/9, A7b9
WALK = [
    (38, 45, 36),
    (35, 41, 39),
    (40, 46, 34),
    (33, 43, 37),
    (38, 45, 42),
    (43, 46, 40),
    (39, 46, 34),
    (33, 40, 42),
    (43, 38, 37),
    (36, 43, 40),
    (41, 36, 35),
    (34, 41, 39),
    (40, 46, 34),
    (33, 40, 37),
    (38, 45, 34),
    (33, 43, 37),
]
# The tune: one rising call and a falling answer, moved through the chords. (bar, beat, [(note, beats)...])
TUNE = [
    (0, 1, [(69, 0.66), (72, 0.34), (76, 2), (74, 0.66), (71, 0.34), (69, 1.5)]),
    (2, 1, [(67, 0.66), (70, 0.34), (74, 2), (73, 0.66), (70, 0.34), (65, 1.5)]),
    (4, 1, [(69, 0.66), (72, 0.34), (77, 2), (76, 0.66), (74, 0.34), (70, 1.6)]),
    (6, 1, [(74, 0.66), (75, 0.34), (79, 1.66), (77, 0.34), (76, 1), (73, 1.5)]),
    (8, 0.66, [(74, 0.34), (77, 1), (81, 2), (79, 0.66), (76, 0.34), (74, 2)]),
    (10, 1, [(72, 0.66), (76, 0.34), (79, 1.66), (76, 0.34), (74, 1), (72, 0.66), (69, 1.3)]),
    (12, 1, [(70, 0.66), (74, 0.34), (79, 2), (77, 0.66), (76, 0.34), (73, 1.6)]),
    (14, 1, [(69, 0.66), (72, 0.34), (71, 2), (70, 0.66), (67, 0.34), (64, 2)]),
]
ANSWERS = [
    (1, 2.66, [81, 77]),
    (3, 2.66, [77, 73]),
    (5, 3, [74, 81]),
    (7, 3, [79]),
    (9, 3, [81]),
    (11, 3.33, [77]),
    (13, 2.66, [82, 79]),
    (15, 3, [76]),
]


def trumpet(notes, swell=1.0):
    """A trumpet with a metal mute, close to the microphone: (midi, beats), played as one breath."""
    total = sum(b for _, b in notes) * B + 0.5
    n = int(total * SR)
    t = np.arange(n) / SR
    pitch = np.zeros(n)
    amp = np.zeros(n)
    at = 0
    for i, (m, b) in enumerate(notes):
        d = b * B
        u = t - at
        on = u >= 0
        end = i == len(notes) - 1
        come = notes[i - 1][0] if i else m - 1.1  # the first note is scooped up to
        pitch[on] = m + (come - m) * np.exp(-u[on] / (0.05 if i == 0 else 0.018))
        pitch[on] += (
            0.22
            * np.clip((u - 0.45) / 0.9, 0, 1)
            * np.sin(2 * np.pi * (4.7 + 0.25 * np.sin(t)) * u)
        )[on]
        if end:
            pitch[on] -= (0.5 * np.clip((u - d) / 0.5, 0, 1) ** 2)[
                on
            ]  # and the last one falls away
        here = on & (u < d + (0.5 if end else 0))
        v = np.clip(u[here] / d, 0, 1)
        peak = 0.62 if b < 0.5 else 0.8 if b < 1.2 else 1.0
        amp[here] = (
            peak
            * (0.55 + 0.45 * np.sin(np.pi * v**0.7))
            * (1 - 0.45 * np.exp(-u[here] / 0.03) * (i > 0))
        )
        at += d
    k = int(0.03 * SR)
    w = np.hanning(k)
    amp = np.convolve(amp, w / w.sum(), "same") * env(n, 0.07, 0.55) * swell
    slow = np.interp(
        t,
        np.arange(0, total + 0.1, 0.06),
        strings.standard_normal(len(np.arange(0, total + 0.1, 0.06))),
    )
    f = hz(pitch + 0.025 * slow)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.zeros(n)
    for k in range(1, 17):
        fk = k * f
        mute = (
            0.5
            + 1.1 * np.exp(-(((fk - 1500) / 520) ** 2))
            + 0.55 * np.exp(-(((fk - 2900) / 700) ** 2))
        )
        x += k**-1.25 * mute * amp ** (1 + 0.16 * k) * np.sin(k * ph) * (fk < 9000)
    air = band(n, 1400, 5200) * (0.002 * amp + 0.006 * amp * np.exp(-t / 0.06))
    return x * (1 + 0.04 * slow) * 0.55 + air


def ride(level):
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    x = (
        sum(
            np.sin(2 * np.pi * f * t + strings.uniform(0, 6)) * np.exp(-t * d)
            for f, d in ((2310, 3), (3170, 2.4), (4220, 2.6), (5380, 3.2), (6790, 4), (8150, 5))
        )
        / 6
    )
    return (
        level
        * (
            x * np.exp(-t * 2)
            + 0.5 * band(n, 4500, 11000) * (np.exp(-t * 22) + 0.1 * np.exp(-t * 2))
        )
        * env(n, 0.002, 0.8)
    )


def band_alone():
    M = Loop(16 * BAR)
    for i in range(16):
        at = i * BAR
        bridge = 8 <= i < 12
        a, b, c = WALK[i]
        M.add(upright(a, 1.95 * B, 0.3, 0.6 if i % 4 == 0 else 0), at + 0.012, 0, 0.1)
        M.add(upright(b, 0.95 * B, 0.23), at + 2 * B + 0.02, 0, 0.1)
        M.add(upright(c, 1.0 * B, 0.25), at + 3 * B + 0.015, 0, 0.1)
        if i % 4 == 3:
            M.add(upright(c - 12 if c > 40 else c, 0.3 * B, 0.13), at + 3.66 * B, 0, 0.1)
        first = (0, 0.66, 0, 1.66)[i % 4]
        second = (2.66, None, 2.66, 3)[i % 4]
        for j, m in enumerate(CHORDS[i]):
            roll = 0.014 * j + strings.uniform(0, 0.008)
            pan = -0.45 + 0.12 * j
            M.add(
                0.1 * piano(m, (second or 4) * B - first * B + 0.25, 0.72 + 0.08 * (j == 3)),
                at + first * B + roll,
                pan,
                0.32,
            )
            if second:
                M.add(
                    0.1 * piano(m, (4 - second) * B + 0.3, 0.5), at + second * B + roll, pan, 0.32
                )
        for b in (1, 3):
            M.add(0.05 * tap(0.16), at + b * B + 0.015, 0.3, 0.35)
        if i % 2:
            M.add(0.02 * tap(0.12), at + 3.66 * B + 0.01, 0.3, 0.35)
        if bridge:  # the bridge lifts: the ride cymbal comes in
            for b in (0, 1, 1.66, 2, 3, 3.66):
                M.add(
                    ride(0.034 if b % 1 else 0.05), at + b * B + strings.uniform(0, 0.01), 0.5, 0.3
                )
        elif i % 4 == 0:
            M.add(ride(0.06), at, 0.5, 0.4)
    return M


def answers(M, with_vibes):
    for i, beat, ms in ANSWERS:
        for j, m in enumerate(ms):
            x = vibe(m, 4.5, 0.11, 3.6) if with_vibes else 0.09 * piano(m, 2.5, 0.7)
            M.add(x, (i * 4 + beat + 0.5 * j) * B + 0.02, 0.35 if with_vibes else -0.3, 0.6, 0.1)


def trumpet_tune(file):
    M = band_alone()
    room = hall(2.6, 0.75)
    for bar, beat, line in TUNE:
        M.add(
            0.24 * trumpet(line, 1.08 if 8 <= bar < 12 else 1),
            (bar * 4 + beat) * B + 0.035,
            0.05,
            0.42,
            0.06,
        )
    answers(M, True)
    finish(M, file, room, 0.42, B)


def vibes_tune(file):
    M = band_alone()
    room = hall(2.6, 0.75)
    for bar, beat, line in TUNE:
        at = (bar * 4 + beat) * B + 0.025
        for m, b in line:
            M.add(
                vibe(m, 3.6, 0.17 if b >= 1 else 0.125, 3.6),
                at + strings.uniform(0, 0.015),
                0.15,
                0.5,
                0.06,
            )
            at += b * B
    answers(M, False)
    finish(M, file, room, 0.42, B)


def hurry(file):
    """The layer for when time is short: the bass runs, and a wooden clock ticks."""
    M = Loop(64 * B)
    for i in range(16):
        a, b, c = WALK[i]
        for e, m in enumerate(
            (a, a, b, b, a, a, c, c)
        ):  # the bass runs in eighths above the slow one
            M.add(
                (0.34 if e % 2 == 0 else 0.24) * upright(m + 12 if m < 41 else m, 0.3 * B, 1),
                (i * 4 + e // 2 + (0.66 if e % 2 else 0)) * B,
                0.1,
                0.1,
            )
        for b in range(4):
            M.add(0.2 * knock(1150), (i * 4 + b) * B, 0.4, 0.4)
            M.add(0.12 * knock(920), (i * 4 + b + 0.66) * B, 0.4, 0.4)
            if b % 2:
                M.add(0.08 * knock(920), (i * 4 + b + 0.33) * B, 0.4, 0.4)
    finish_layer(M, file)
