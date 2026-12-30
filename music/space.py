"""See you, space detective: a slow, smooth ballad with a tenor saxophone, 16 bars."""

import numpy as np
from studio import (
    SR,
    Loop,
    cymbal,
    drum,
    env,
    finish,
    finish_layer,
    hall,
    hz,
    knock,
    pad,
    piano,
    upright,
)

rng = np.random.default_rng(31)
B = 0.9  # seconds for a beat: the loop must be a whole number of samples at 44.1 and at 48 kHz
BAR = 4 * B
L, S = 0.66, 0.34  # the long and the short eighth note of a swinging band
FM, EM, A7, DM, CM, F13 = (
    (41, [57, 60, 64, 67]),
    (40, [55, 58, 62, 64]),
    (33, [55, 58, 61, 64]),
    (38, [53, 57, 60, 64]),
    (36, [51, 55, 58, 62]),
    (41, [51, 55, 57, 62]),
)
BM, E9, AM, D7, GM, C13, BB = (
    (34, [50, 53, 57, 60]),
    (39, [53, 55, 57, 61]),
    (33, [55, 59, 60, 64]),
    (38, [54, 57, 60, 63]),
    (43, [53, 57, 58, 62]),
    (36, [52, 57, 58, 62]),
    (34, [53, 55, 58, 61]),
)


def soft(x, s):
    return np.convolve(x, np.hanning(int(s * SR)) / np.hanning(int(s * SR)).sum(), "same")


def tenor(notes, B):
    """A tenor saxophone played softly: notes are leaned into, vibrato comes late, and there is hardly any breath."""
    n = int((sum(b for _, b in notes) * B + 0.7) * SR)
    t = np.arange(n) / SR
    pitch = np.zeros(n)
    amp = np.zeros(n)
    at = 0
    for i, (m, b) in enumerate(notes):
        d = b * B
        u = t - at
        on = u >= 0
        end = i == len(notes) - 1
        long = b >= 1
        come = m - 0.9 if i == 0 or long else notes[i - 1][0]
        pitch[on] = m + (come - m) * np.exp(-u[on] / (0.075 if long else 0.03))
        pitch[on] += (
            0.27
            * np.clip((u - 0.45) / 0.8, 0, 1)
            * np.sin(2 * np.pi * (4.9 + 0.2 * np.sin(1.3 * t)) * u)
        )[on]
        if end:
            pitch[on] -= (0.4 * np.clip((u - d) / 0.6, 0, 1) ** 2)[on]
        here = on & (u < d + (0.7 if end else 0))
        v = np.clip(u[here] / d, 0, 1)
        amp[here] = (
            (0.95 if long else 0.72)
            * (0.62 + 0.38 * np.sin(np.pi * v**0.65))
            * (1 - 0.22 * np.exp(-u[here] / 0.05) * (i > 0))
        )
        at += d
    amp = soft(amp, 0.05) * env(n, 0.11, 0.75)
    f = hz(pitch)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.zeros(n)
    for k in range(1, 20):
        fk = k * f
        shape = (
            0.55
            + 1.0 * np.exp(-(((fk - 520) / 260) ** 2))
            + 0.7 * np.exp(-(((fk - 1250) / 420) ** 2))
            + 0.25 * np.exp(-(((fk - 2500) / 600) ** 2))
        )
        x += k**-1.2 * shape * amp ** (1 + 0.13 * k) * np.sin(k * ph + 0.4 * k) * (fk < 7000)
    return 0.5 * x * (1 + 0.05 * amp * np.sin(2 * np.pi * 4.9 * t))


def tune(file):
    M = Loop(16 * BAR)
    form = [
        [FM],
        [EM, A7],
        [DM],
        [CM, F13],
        [BM],
        [E9],
        [AM, D7],
        [GM, C13],
        [FM],
        [EM, A7],
        [DM],
        [CM, F13],
        [BM],
        [BB, E9],
        [FM, DM],
        [GM, C13],
    ]
    tune = [
        (
            0,
            1,
            [
                (60, 1),
                (64, L),
                (67, S),
                (69, 2),
                (67, L),
                (65, S),
                (61, L),
                (64, S),
                (70, 1),
                (69, 2.4),
            ],
        ),
        (3, 0, [(67, L), (70, S), (74, 1), (72, L), (69, S), (67, L), (65, S), (69, 2.5)]),
        (
            5,
            1,
            [
                (67, L),
                (69, S),
                (70, L),
                (69, S),
                (65, 1),
                (64, 1.66),
                (67, S),
                (66, 1),
                (63, 1),
                (62, 1.6),
            ],
        ),
        (7, 2.3, [(64, 0.7), (69, S), (70, 0.66)]),
        (
            8,
            0,
            [
                (72, 2),
                (69, L),
                (67, S),
                (64, L),
                (67, S),
                (70, 1.66),
                (67, S),
                (65, L),
                (61, S),
                (64, 0.9),
            ],
        ),
        (
            10,
            1,
            [(62, L), (65, S), (69, L), (72, S), (76, 2), (74, L), (70, S), (72, 1), (69, 0.8)],
        ),
        (12, 0, [(74, 2), (69, L), (65, S), (72, 1), (73, 2), (70, L), (67, S), (65, 0.8)]),
        (14, 0, [(69, 1.66), (67, S), (64, L), (65, S), (60, 0.8)]),
        (15, 0, [(62, 1), (58, L), (62, S), (57, 1.5)]),
    ]
    for i, bar in enumerate(form):
        at = i * BAR
        follow = form[(i + 1) % 16][0][0]
        a, b = bar[0], bar[-1]
        M.add(upright(a[0], 1.92 * B, 0.3, 0.4), at + 0.01, 0, 0.1)
        M.add(
            upright(b[0] if b is not a else a[0] + (7 if a[0] < 40 else -5), 1.6 * B, 0.26),
            at + 2 * B + 0.01,
            0,
            0.1,
        )
        M.add(upright(follow + (1 if i % 2 else -1), 0.34 * B, 0.16), at + 3.66 * B, 0, 0.1)
        for first, ch, d in (
            ((0, a[1], 1.9), (2, b[1], 1.9)) if b is not a else ((0, a[1], 2.6), (2.66, a[1], 1.2))
        ):
            for j, m in enumerate(ch):
                M.add(
                    0.13 * piano(m, d * B + 0.5, 0.62),
                    at + first * B + 0.028 * j + rng.uniform(0, 0.008),
                    -0.45 + 0.1 * j,
                    0.45,
                )
        for j, m in enumerate(a[1][1:]):
            M.add(0.02 * pad(m, BAR + 1.8, 420, (-8, 7)), at, (-0.6, 0, 0.6)[j], 0.8)
        for b_ in (0, 1, 2, 3):
            M.add((0.03 if b_ % 2 else 0.022) * cymbal(), at + b_ * B, 0.45, 0.3)
        for b_ in (1, 3):
            M.add(0.035 * knock(700, 0.07), at + b_ * B + 0.01, 0.25, 0.5)
    for bar, beat, m in ((2, 3, 81), (4, 3, 77), (7, 1.66, 79), (11, 3.2, 81), (15, 3, 76)):
        for j, up in enumerate((0, 3 if m == 81 else 5)):
            M.add(0.09 * piano(m + up, 2, 0.7), ((bar * 4) + beat + j * 0.34) * B, -0.3, 0.5)
    for bar, beat, line in tune:
        M.add(0.22 * tenor(line, B), (bar * 4 + beat) * B + 0.03, 0.05, 0.42, 0.05)
    finish(M, file, hall(2.8, 0.6), 0.45, B)


def hurry(file):
    """The layer for when time is short: bongos and a cowbell."""
    H = Loop(16 * BAR)
    for i in range(64):
        H.add(0.2 * knock(845, 0.14), i * B, 0.4, 0.25)
        for e, (g, f) in enumerate(((0.5, 330), (0.22, 330), (0.36, 440), (0.3, 330))):
            H.add(g * drum(f, 40, 18, 0.22), (i + e / 4) * B, -0.35, 0.3)
    finish_layer(H, file)
