"""Vesper's theme: a slow tango for somebody who is never in a hurry. C minor, 96 beats a minute, 24 bars. A low
clarinet, a double bass, a vibraphone, a tango accordion and fingers that snap.
Bars 0 to 1 bass and fingers, 2 to 9 clarinet, 10 to 15 accordion, where it smiles for a moment, 16 to 23 clarinet again."""

import numpy as np
from samples import band_of, blow, echoes, recordings
from studio import SR, Loop, band, env, finish, finish_layer, hall, place

BEAT = 0.625
BAR = 4 * BEAT
BARS = 24
S = BARS * BAR
TAIL = 4  # seconds for the last notes to ring into the next round
dice = np.random.default_rng(8)

# Each chord of the vibraphone, and the root and the other note of the bass
C = ([55, 58, 62, 63], 36, 31)
C_SIX = ([55, 57, 62, 63], 36, 31)
C_DARK = ([52, 58, 61, 64], 36, 31)
F = ([56, 60, 63, 67], 29, 36)
D = ([53, 56, 60, 62], 38, 32)
G = ([53, 56, 59, 65], 31, 38)
A_FLAT = ([55, 60, 63, 67], 32, 39)
A_FLAT_SEVEN = ([54, 60, 63, 66], 32, 39)
B_FLAT = ([56, 60, 62, 65], 34, 29)
E_FLAT = ([55, 58, 62, 65], 39, 34)
CHORDS = [
    *(C, C_SIX, C, C_SIX, F, F, D, G, C, G),
    *(A_FLAT, B_FLAT, E_FLAT, C_DARK, F, G),
    *(C, C_DARK, F, D, A_FLAT_SEVEN, G, C_SIX, G),
]
# Each breath: bar, beat, and its notes with their beats
CLARINET = [
    (2, 0.5, [(55, 0.5), (63, 1.5), (62, 0.5), (60, 0.5), (55, 2.4)]),
    (4, 0.5, [(56, 0.5), (65, 1.5), (63, 0.5), (60, 0.5), (56, 2.2)]),
    (6, 0.5, [(62, 0.5), (65, 0.5), (68, 1.5), (67, 0.5), (65, 0.5), (62, 1), (59, 1.7)]),
    (8, 0.5, [(60, 1), (55, 0.5), (60, 0.5), (63, 1.3)]),
    (16, 0.5, [(55, 0.5), (63, 1.5), (62, 0.5), (60, 0.5), (67, 1.5), (64, 0.5), (61, 1.2)]),
    (18, 0.5, [(60, 0.5), (68, 1.5), (67, 0.5), (65, 0.5), (62, 1.5), (60, 0.5), (56, 1.2)]),
    (
        20,
        0.5,
        [
            (60, 0.5),
            (63, 0.5),
            (66, 1.5),
            (65, 0.5),
            (63, 0.5),
            (62, 1),
            (59, 0.5),
            (56, 0.5),
            (55, 1.6),
        ],
    ),
    (22, 0.5, [(57, 0.5), (60, 3)]),
]
# The accordion: bar, beat, beats, note, how hard. In the middle it leads, elsewhere it answers
ACCORDION = [
    (9, 1, 0.45, 67, 54),
    (9, 1.5, 0.45, 68, 58),
    (9, 2, 1.5, 71, 66),
    (9, 3.5, 0.45, 74, 60),
    (10, 0, 1.4, 72, 76),
    (10, 1.5, 0.5, 70, 64),
    (10, 2, 1, 68, 68),
    (10, 3, 0.9, 67, 66),
    (11, 0, 1.4, 70, 74),
    (11, 1.5, 0.5, 68, 62),
    (11, 2, 1, 65, 68),
    (11, 3, 0.9, 62, 62),
    (12, 0, 1.4, 67, 74),
    (12, 1.5, 0.5, 70, 68),
    (12, 2, 1.8, 74, 80),
    (13, 0, 1, 73, 78),
    (13, 1, 1, 70, 68),
    (13, 2, 1, 67, 66),
    (13, 3, 0.9, 64, 62),
    (14, 0, 1.4, 68, 74),
    (14, 1.5, 0.5, 72, 70),
    (14, 2, 1.8, 65, 68),
    (15, 0, 1, 68, 68),
    (15, 1, 1, 65, 62),
    (15, 2, 1.8, 59, 58),
]


def when(bar, beat):
    return (bar * 4 + beat) * BEAT


def loose(most=0.012):  # people are never exactly on time
    return dice.uniform(0, most)


def snap():
    """Two fingers: a short crack with a hollow tone in it."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    x = 0.5 * band(n, 1500, 3400) * np.exp(-t * 75)
    x += 0.7 * np.sin(2 * np.pi * 1850 * t) * np.exp(-t * 95)
    return x * env(n, 0.001, 0.04)


def rhythm():
    """What everybody but the clarinet plays."""
    bass, vibes, plucks, warm, brushes = ([] for _ in range(5))
    for i, (chord, root, other) in enumerate(CHORDS):
        middle, end = 10 <= i < 16, i == BARS - 1
        after = CHORDS[(i + 1) % BARS][1]
        lean = after + (1 if after < root else -1) if i % 2 else other
        # The step of the tango: long, short, and two more
        steps = [
            (0, 1.35, root, 88),
            (1.5, 0.45, other, 66),
            (2, 0.9, root + 12, 76),
            (3, 0.9, lean, 72),
        ]
        bass += [(when(i, b) + loose(0.007), d * BEAT, m, v) for b, d, m, v in steps]
        if i == 0:
            continue
        for b, d, v in ((1.5, 1.2, 44), (3, 0.9, 36)) if i % 2 else ((0, 3.6, 48),):
            vibes += [(when(i, b) + 0.014 * k, d * BEAT, m, v) for k, m in enumerate(chord)]
        if i > 1 and not end:
            hits = (
                ((0.5, 40), (1.5, 52), (2.5, 40), (3.5, 46)) if middle else ((1.5, 46), (3.5, 40))
            )
            plucks += [(when(i, b) + loose(0.006), 0.3, m, v) for b, v in hits for m in chord[1:3]]
        if middle or i >= 16:
            warm += [
                (when(i, 0), BAR * 1.03, m + (12 if middle else 0), 44)
                for m in (chord[0], chord[2])
            ]
        if i > 1:
            beats = (
                (0, 36, 46),
                (1.5, 36, 32),
                (2, 36, 40),
                (1, 38, 24),
                (3, 38, 28),
                (3.5, 38, 16),
            )
            brushes += [(when(i, b) + loose(0.006), 0.3, n, v) for b, n, v in beats]
            brushes += [(when(i, k / 2), 0.1, 42, 22 if k % 2 else 14) for k in range(8)]
    return bass, vibes, plucks, warm, brushes


def tune(file, lead="clarinet"):
    M = Loop(S)
    bass, vibes, plucks, warm, brushes = rhythm()
    squeeze = [(when(i, b) + loose(0.008), d * BEAT, m, v) for i, b, d, m, v in ACCORDION]
    secs = S + TAIL
    place(M, band_of(32, bass, secs), -22.5, (0, 0.12))
    place(M, band_of(11, vibes, secs), -29, (-0.3, 0.5))
    place(M, band_of(45, plucks, secs), -35, (0.35, 0.45))
    place(M, band_of(49, warm, secs), -34, (0, 0.6))
    place(M, band_of(40, brushes, secs, drums=True), -34, (0.1, 0.25))
    place(M, band_of(23, squeeze, secs), -29.5, (0.2, 0.5))
    for i in range(BARS):
        for beat in (1, 3):
            M.add(0.05 * snap(), when(i, beat) + loose(0.008), -0.2, 0.7)
    voice = recordings(lead)
    style = (0.15, 1900, 0.9) if lead == "clarinet" else (0.19, 1500, 1.0)
    for bar, beat, line in CLARINET:
        x = blow(voice, line, BEAT, style)
        M.add(0.75 * echoes(x, 0.75 * BEAT, 0.25, 2), when(bar, beat) + 0.035, -0.05, 0.45)
    finish(M, file, hall(2.8, 0.45), 0.45, BEAT)


def hurry(file):
    """The tango gets serious: low strings on every eighth, castanets, a snare drum with brushes, and a clock."""
    M = Loop(S)
    low, hands, clock = [], [], []
    for i, (chord, root, other) in enumerate(CHORDS):
        deep = root + 12 if root < 36 else root
        for k in range(8):
            m = other + 12 if k in (3, 7) and other < 36 else deep
            low.append((when(i, k / 2), 0.18, m, 94 if k in (0, 3, 6) else 62))
            low.append((when(i, k / 2), 0.18, chord[k % 2], 46))
        accents = {0: 62, 6: 66, 8: 50, 12: 62, 14: 46, 15: 54}
        hands += [
            (when(i, k / 4) + loose(0.005), 0.1, 85, accents.get(k, 26))
            for k in range(16)
            if k in accents or k % 2 == 0
        ]
        hands += [(when(i, k), 0.2, 40, 40) for k in (1, 3)]
        clock += [(when(i, k), 0.1, 77 if k % 2 else 76, 52) for k in range(4)]
    secs = S + TAIL
    place(M, band_of(48, low, secs), -24, (0, 0.3))
    place(M, band_of(0, hands, secs, drums=True), -29, (0, 0.3))
    place(M, band_of(0, clock, secs, drums=True), -35, (0, 0.3))
    finish_layer(M, file)
