"""Synth noir: a 16 bar theme in D minor."""

import numpy as np
from studio import (
    SR,
    Loop,
    boom,
    env,
    finish,
    finish_layer,
    hall,
    heart,
    hz,
    pad,
    saw,
    tap,
    upright,
)

B = (
    71.1 / 64
)  # seconds for a beat: the loop must be a whole number of samples at 44.1 and at 48 kHz
BAR = 4 * B
CHORDS = [
    (38, [53, 57, 60, 64]),
    (34, [53, 57, 60, 62]),
    (31, [53, 57, 58, 62]),
    (33, [55, 57, 62, 64]),  # Dm9, Bb maj9, Gm9, A7sus
    (38, [53, 57, 60, 64]),
    (36, [53, 57, 60, 65]),
    (34, [57, 60, 62, 65]),
    (36, [55, 60, 62, 64]),  # Dm9, F over C, Bb maj9, C add9
    (31, [58, 62, 65, 69]),
    (33, [57, 60, 64, 67]),
    (34, [57, 62, 65, 69]),
    (36, [58, 62, 64, 69]),  # Gm9, Am7, Bb maj7, C13
    (39, [58, 62, 67, 69]),
    (31, [58, 62, 64, 67]),
    (33, [57, 62, 64, 67]),
    (33, [58, 61, 64, 67]),
]  # Eb maj7 #11, Gm6, A7sus, A7b9
THEME = [
    (0, 2, [(69, 1), (74, 1), (77, 2), (76, 1), (72, 1), (74, 3)]),
    (3, 1, [(69, 0.5), (74, 0.5), (76, 3)]),
    (4, 2, [(69, 1), (74, 1), (81, 2), (79, 1), (77, 1), (74, 2.5)]),
    (7, 1, [(72, 0.5), (74, 0.5), (76, 1), (79, 1), (82, 2.5), (81, 0.5), (77, 1), (76, 3)]),
    (10, 1, [(74, 0.5), (77, 0.5), (81, 2), (82, 1), (79, 1), (76, 1.5)]),
    (
        12,
        0.5,
        [
            (79, 0.5),
            (82, 1),
            (81, 2),
            (79, 1),
            (76, 1),
            (74, 2),
            (76, 3),
            (74, 1),
            (73, 1.5),
            (76, 1.5),
        ],
    ),
]


def brass(notes, detune, power):
    """A big analogue brass voice: every note opens its filter slowly, then leans back."""
    tail = 1.8
    n = int((sum(b for _, b in notes) * B + tail) * SR)
    t = np.arange(n) / SR
    pitch = np.zeros(n)
    press = np.zeros(n)
    at = 0
    for i, (m, b) in enumerate(notes):
        d = b * B
        u = t - at
        on = u >= 0
        end = i == len(notes) - 1
        come = notes[i - 1][0] if i else m - 0.4
        pitch[on] = m + (come - m) * np.exp(-u[on] / 0.06)
        pitch[on] += (0.2 * np.clip((u - 0.7) / 1.2, 0, 1) * np.sin(2 * np.pi * 5.3 * u))[on]
        here = on & (u < d + (tail if end else 0))
        h = u[here]
        press[here] = (
            (0.35 + 0.65 * (1 - np.exp(-h / 0.22)))
            * np.exp(-np.maximum(h - 0.9, 0) / 3.2)
            * (1 if b >= 1 else 0.75)
        )
        at += d
    w = np.hanning(int(0.07 * SR))
    press = np.convolve(press, w / w.sum(), "same")
    cut = 260 + 2700 * power * press**2
    x = saw(hz(pitch), cut, detune, 0.35) + 0.4 * saw(hz(pitch - 12), cut * 0.6, detune[:1])
    return x * (0.35 + 0.65 * press) * env(n, 0.12, 1.7)


def pluck(m, bright):  # the pulse: a short, muted sequencer note
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    return (
        saw(np.full(n, hz(m)), 260 + bright * np.exp(-t * 11), (-4, 5))
        * np.exp(-t * 7)
        * env(n, 0.005, 0.12)
    )


def glass(m):
    n = int(5 * SR)
    t = np.arange(n) / SR
    f = hz(m)
    return sum(
        a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
        for r, a, d in ((1, 1, 0.9), (2.76, 0.35, 1.8), (5.4, 0.15, 3.5), (1.003, 0.7, 0.8))
    ) * env(n, 0.01, 1)


def tune(file):
    M = Loop(16 * BAR)
    for i, (root, ch) in enumerate(CHORDS):
        at = i * BAR
        rise = (
            1 - np.cos(2 * np.pi * (i - 4) / 16)
        ) / 2  # fullest at bar 13, quiet again at the join
        for j, m in enumerate(ch):
            for side, det in (
                (-0.8, (-10, 3)),
                (0.8, (-3, 9)),
            ):  # each ear gets its own tuning, which makes it wide
                M.add(
                    (0.05 + 0.024 * rise) * pad(m, BAR + 2.2, 650 + 1300 * rise, det),
                    at,
                    side * (0.5 + 0.15 * j),
                    0.7,
                )
        M.add((0.13 + 0.03 * rise) * pad(root, BAR + 1.3, 200 + 160 * rise, (-3, 3)), at, 0, 0.06)
        if i % 4 == 0:
            M.add(0.26 * boom(), at, 0, 0.5)
        low = root + 12 if root < 34 else root
        M.add(upright(low, 2.2 * B, 0.2, 0.5), at + 0.015, 0, 0.15)
        M.add(upright(low + 7, 1.3 * B, 0.14), at + 2.66 * B, 0, 0.15)
        for b in (1, 3):
            M.add(0.05 * tap(0.16), at + b * B + 0.012, 0.25, 0.6)
        if (
            i >= 6
        ):  # the pulse creeps in as the hours run out, and lets go before the loop starts again
            p = min(1, (i - 5) / 4) * (0.45 if i == 15 else 1)
            order = (0, 2, 1, 3, 2, 1, 3, 2)
            for e in range(8):
                M.add(
                    0.2 * p * (1 if e % 4 == 0 else 0.72) * pluck(ch[order[e]], 900 + 1500 * rise),
                    at + e * B / 2,
                    -0.45 if e % 2 else 0.45,
                    0.35,
                    0.4,
                )
    for bar, beat, line in THEME:
        for side, det in ((-0.3, (-7, 4)), (0.3, (-4, 8))):
            M.add(
                0.135 * brass(line, det, 0.8 if bar < 7 else 1),
                (bar * 4 + beat) * B,
                side,
                0.6,
                0.28,
            )
    for bar, beat, m in (
        (1, 3, 84),
        (3, 3.5, 81),
        (6, 2.5, 86),
        (9, 3, 88),
        (11, 3, 82),
        (15, 3, 81),
    ):
        M.add(0.07 * glass(m), (bar * 4 + beat) * B, 0.55 if bar % 2 else -0.55, 1, 0.6)
    finish(M, file, hall(5.0, 0.85), 0.5, B)


def hurry(file):
    """The layer for when time is short: a faster pulse and a heartbeat."""
    M = Loop(64 * B)
    for i, (_, ch) in enumerate(CHORDS):
        for e in range(16):
            order = (0, 2, 3, 1, 2, 0, 3, 2)
            M.add(
                (0.2 if e % 4 == 0 else 0.13) * pluck(ch[order[e % 8]] + 12 * (e % 8 == 6), 1900),
                (i * 4 + e / 4) * B,
                0.5 if e % 2 else -0.5,
                0.3,
            )
        for b in range(4):
            for d, g in ((0, 0.5), (0.33, 0.32)):
                M.add(g * heart(), (i * 4 + b + d) * B, 0, 0.05)
    finish_layer(M, file)
