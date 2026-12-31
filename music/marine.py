"""Marine Drive, midnight: Bombay noir. A minor, 81 beats a minute, 20 bars. A low saxophone, a shivering electric
guitar, a double bass and congas, and the sea behind the wall.
Bars 0 to 1 the guitar alone, 2 to 7 saxophone, 8 to 11 flute and no kit, 12 to 15 guitar, 16 to 19 saxophone again."""

import numpy as np
from samples import band_of, blow, echoes, guitar, recordings
from studio import SR, Loop, band, finish, finish_layer, hall

BEAT = 0.74
BAR = 4 * BEAT
BARS = 20
S = BARS * BAR
SWING = 0.14  # how late every second sixteenth is, in sixteenths
TAIL = 4  # seconds for the last notes to ring into the next round
dice = np.random.default_rng(5)

# Each chord of the electric piano, and the root and the other note of the bass
A = ([56, 59, 60, 64], 33, 40)
A_LOW = ([54, 59, 60, 64], 30, 36)
D = ([53, 57, 59, 64], 38, 33)
B = ([57, 59, 62, 65], 35, 29)
E = ([56, 59, 62, 65], 28, 35)
F = ([52, 55, 57, 60], 29, 36)
B_FLAT = ([53, 57, 62, 64], 34, 29)
CHORDS = [A, A_LOW, A, A_LOW, D, B, A, E, F, D, B, E, A, F, B_FLAT, E, A, D, E, A]
# Each breath: bar, beat, and its notes with their beats
SAXOPHONE = [
    (2, 0.5, [(57, 0.5), (60, 0.5), (64, 2), (63, 0.5), (62, 0.5), (60, 1.3)]),
    (4, 0.5, [(62, 0.5), (65, 0.5), (69, 1.5), (68, 0.5), (65, 0.5), (62, 1), (59, 1.6)]),
    (6, 0.5, [(60, 0.5), (59, 0.5), (57, 1), (52, 1.4)]),
    (7, 1, [(53, 0.5), (56, 0.5), (59, 1), (62, 0.5), (59, 0.8)]),
    (16, 0.5, [(57, 0.5), (60, 0.5), (64, 0.5), (69, 1.5), (68, 0.5), (65, 1), (62, 1.2)]),
    (18, 0, [(59, 1), (56, 0.5), (53, 0.5), (52, 1), (56, 1), (57, 3.7)]),
]
FLUTE = [
    (8, 0.5, [(76, 1.5), (72, 0.5), (69, 0.5), (72, 0.9)]),
    (9, 0, [(77, 1.5), (76, 0.5), (74, 0.5), (69, 1.3)]),
    (10, 0, [(71, 0.5), (74, 0.5), (77, 1.5), (74, 0.5), (71, 0.8)]),
    (11, 0, [(76, 0.5), (74, 0.5), (71, 0.5), (68, 2)]),
]
# The guitar: bar, beat, beats, note, loudness. Its solo starts in bar 12: beat and note, each until the next one
ANSWERS = [
    (0, 1, 0.5, 57, 70),
    (0, 1.5, 0.5, 60, 70),
    (0, 2, 1.8, 64, 80),
    (1, 1, 0.5, 63, 70),
    (1, 1.5, 0.5, 62, 68),
    (1, 2, 1.8, 60, 78),
    (3, 2.6, 0.4, 52, 66),
    (3, 3, 1, 57, 74),
    (6, 3.2, 0.4, 56, 68),
    (6, 3.6, 1.2, 59, 74),
    (19, 1.5, 2.4, 45, 78),
]
SOLO = [
    [(0, 57), (0.5, 60), (1, 64), (2.5, 63), (3, 62), (3.5, 60)],
    [(0, 57), (1, 53), (1.5, 57), (2, 60), (3, 64)],
    [(0, 65), (1, 64), (1.5, 62), (2, 58), (3, 57)],
    [(0, 56), (0.5, 59), (1, 62), (1.5, 65), (2.5, 64), (3, 59)],
]
# Congas: sixteenth, drum (62 muted, 63 open, 64 low) and how hard. By turns, then quiet bars, and a fill
LOW, OPEN, MUTED = 64, 63, 62
CONGAS = [
    [
        (0, MUTED, 40),
        (4, MUTED, 58),
        (7, MUTED, 26),
        (8, LOW, 46),
        (11, MUTED, 28),
        (12, MUTED, 56),
        (14, OPEN, 62),
        (15, OPEN, 54),
    ],
    [
        (0, MUTED, 40),
        (3, MUTED, 26),
        (4, MUTED, 58),
        (6, OPEN, 50),
        (7, OPEN, 34),
        (8, MUTED, 34),
        (10, LOW, 56),
        (12, MUTED, 58),
        (14, OPEN, 62),
        (15, OPEN, 54),
    ],
]
QUIET = [(4, MUTED, 40), (14, OPEN, 50), (15, OPEN, 42)]
FILL = [(10, OPEN, 54), (11, OPEN, 46), (12, LOW, 60), (13, OPEN, 50), (14, LOW, 62), (15, LOW, 56)]


def when(bar, beat):
    late = SWING / 4 if abs(beat * 4 % 2 - 1) < 0.01 else 0
    return (bar * 4 + beat + late) * BEAT


def loose(most=0.012):  # people are never exactly on time
    return dice.uniform(0, most)


def place(M, x, level, room, chord=False):
    """A player for the whole loop, at a fixed loudness in dB. room: from left to right, and how far away.
    chord: it plays the last chord of a FLAC file."""
    pan, wet = room
    x = x * 10 ** (level / 20) / np.sqrt((x**2).mean())
    starts = [
        M.loop * i for i in range(M.rounds or 1)
    ]  # not again for the last chord, as M.add does
    if chord:
        starts = [M.loop * M.rounds] if M.rounds else []
    a = (pan + 1) * np.pi / 4
    if starts:
        M.put(x[0] * np.cos(a) * 2**0.5, starts, -1, (1, wet, 0))
        M.put(x[1] * np.sin(a) * 2**0.5, starts, 1, (1, wet, 0))


def part(bar):
    return sum(bar >= first for first in (2, 8, 12, 16))


def bass_line(i):
    _, root, other = CHORDS[i]
    if i == 0:
        return []
    if i == BARS - 1:
        return [(0, 3.9, root, 84)]
    if part(i) == 1 and i % 2:
        return [
            (0, 1.3, root, 84),
            (1.5, 0.4, root, 60),
            (2, 0.9, other, 74),
            (3.5, 0.45, root, 62),
        ]
    if part(i) == 2:
        return [(0, 2.8, root, 80), (3, 0.9, other, 64)]
    if part(i) == 3:  # it walks, and leans into the next root
        after = CHORDS[i + 1][1]
        high = root + 12 if root < 31 else other
        lean = after + (1 if after < root else -1)
        return [
            (0, 0.9, root, 86),
            (1, 0.4, root, 64),
            (1.5, 0.45, other, 70),
            (2, 0.9, high, 76),
            (3, 0.45, other, 72),
            (3.5, 0.45, lean, 70),
        ]
    return [(0, 1.6, root, 84), (2.5, 0.45, root, 64), (3, 0.9, other, 72)]


def piano_bar(i):
    if part(i) in (0, 2):
        return [(0, 3.7, 46 if i < 2 else 40)]
    if part(i) == 1:
        return [(0, 1.3, 46), (1.5, 2.2, 38)] if i % 2 else [(0, 3.6, 46)]
    if part(i) == 3:
        return [(0, 1.4, 42), (1.5, 2.3, 38)]
    return [(0, 3.7, 46)] if i % 2 else [(0, 2.3, 46), (2.5, 1.3, 38)]


def rhythm():
    """What everybody but the soloists plays."""
    bass, piano, warm, bells, strings, kit, congas, shaker, chops = ([] for _ in range(9))
    for i, (chord, *_) in enumerate(CHORDS):
        end = i == BARS - 1
        full = part(i) not in (0, 2)
        bass += [(when(i, b) + loose(0.007), d * BEAT, m, v) for b, d, m, v in bass_line(i)]
        for b, d, v in piano_bar(i):
            strum = enumerate(chord)
            piano += [(when(i, b) + 0.012 * k + loose(0.006), d * BEAT, m, v) for k, m in strum]
        warm += [(when(i, 0), BAR * 1.05, chord[k] + 12, 34) for k in (0, 2)]
        if part(i) == 2:
            strings += [(when(i, 0), BAR * 1.02, chord[k], 16 + 3 * i) for k in (0, 2)]
        if (part(i) == 4 and not end) or i in (6, 7):
            up = [m + 12 for m in chord] + [chord[0] + 24]
            walk = ((2, 1), (3, 2), (4, 3), (6, 4), (10, 3), (11, 2), (12, 1), (14, 2))
            bells += [
                (when(i, k / 4) + loose(0.005), 1.2, up[n], 58 if k % 4 == 0 else 50)
                for k, n in walk
            ]
        if i == 0 or end:
            continue
        if full:  # brushes, and a ride cymbal under the guitar
            drums = ((0, 36, 60), (2.5, 36, 48), (1.024, 38, 36), (3.024, 38, 42))
            kit += [(when(i, b) + loose(0.006), 0.3, n, v) for b, n, v in drums]
            kit += [
                (when(i, k / 2) + (SWING * BEAT / 4 if k % 2 else 0), 0.1, 42, 15 if k % 2 else 24)
                for k in range(8)
            ]
            if part(i) == 3:
                kit += [(when(i, k), 0.4, 51, 30) for k in range(4)]
            stabs = (6, 14) if i % 2 else (6, 11)
            chops += [(when(i, k / 4), 0.12, m, 0.5) for k in stabs for m in chord[1:]]
        hands = CONGAS[i % 2] if full else QUIET
        if i in (7, 15):
            hands = hands[:-3] + FILL
        congas += [(when(i, k / 4) + loose(0.006), 0.4, n, v) for k, n, v in hands]
        shaker += [
            (when(i, k / 4) + loose(0.006), 0.1, 82, 46 if k % 4 == 2 else 20 if k % 2 else 30)
            for k in range(0, 16, 1 if full else 2)
        ]
    return bass, piano, warm, bells, strings, kit, congas, shaker, chops


def tune(file):
    M = Loop(S)
    bass, piano, warm, bells, strings, kit, congas, shaker, chops = rhythm()
    lead = [(when(i, b), d * BEAT, m, (v / 80) ** 1.3) for i, b, d, m, v in ANSWERS]
    for i, row in enumerate(SOLO, 12):
        for (b, m), (until, _) in zip(row, [*row[1:], (4, 0)], strict=True):
            lead.append((when(i, b), (until - b) * BEAT * 1.05, m, 1 if b % 1 == 0 else 0.84))
    secs = S + TAIL
    electric = recordings("guitar-electric")
    place(M, band_of(32, bass, secs), -23.5, (0, 0.1))
    place(M, band_of(4, piano, secs), -27, (-0.28, 0.45))
    place(M, band_of(89, warm, secs), -37, (0, 0.6))
    place(M, band_of(11, bells, secs), -38, (0.45, 0.55))
    place(M, band_of(49, strings, secs), -36, (-0.1, 0.6))
    place(M, band_of(40, kit, secs, drums=True), -36, (0.1, 0.25))
    place(M, band_of(0, congas, secs, drums=True), -31, (-0.3, 0.3))
    place(M, band_of(0, shaker, secs, drums=True), -41, (0.35, 0.2))
    place(M, guitar(electric, lead, secs), -26.5, (0.18, 0.42))
    place(M, guitar(electric, chops, secs, 2200, sing=False), -36, (0.42, 0.25))
    saxophone, flute = recordings("saxophone"), recordings("flute")
    for bar, beat, line in SAXOPHONE:
        x = blow(saxophone, line, BEAT, (0.19, 1500, 1.0))
        M.add(x, when(bar, beat) + 0.03, -0.03, 0.42)
    for bar, beat, line in FLUTE:
        x = blow(flute, line, BEAT, (0.2, 4200, 1.6))
        M.add(0.62 * echoes(x, 0.75 * BEAT, 0.3, 3), when(bar, beat) + 0.02, -0.2, 0.6)
    chord, root, _ = A
    closing = [(0.012 * k, 6, m, 46) for k, m in enumerate(chord)]
    place(M, band_of(4, closing, 8), -25, (-0.28, 0.45), chord=True)
    place(M, band_of(32, [(0, 5, root, 84)], 8), -25, (0, 0.1), chord=True)
    at = 0.5
    while at < S - 3:  # a small wave every eight seconds or so, a little apart in each ear
        for ear in (-1, 1):
            M.add(0.022 * wave(), at + dice.uniform(0, 0.5), ear, 0)
        at += dice.uniform(6.5, 9.5)
    finish(M, file, hall(3.6, 0.38), 0.5, BEAT)


def wave():
    n = 14 * SR
    t = np.arange(n) / SR
    swell = (t / 2.6) ** 2 * np.exp(2 - 2 * t / 2.6)
    v = np.clip(t - 1.7, 0, None) / 1.6
    return band(n, 120, 650) * swell + 0.22 * band(n, 900, 3200) * v * np.exp(1 - v)


def hurry(file):
    """Low strings that hurry in eighths, congas without a rest, and a clock on every beat."""
    M = Loop(S)
    low, hands, clock = [], [], []
    for i, (chord, root, _) in enumerate(CHORDS):
        deep = root + 12 if root < 36 else root
        for k in range(8):
            m = deep if k % 4 < 3 else deep + 1  # the half step above: somebody is right behind you
            low.append((when(i, k / 2), 0.2, m, 92 if k % 4 == 0 else 66))
            low.append((when(i, k / 2), 0.2, chord[0] if k % 2 else chord[1], 44))
        accents = {0: 58, 3: 60, 6: 66, 8: 48, 11: 60, 14: 70, 15: 62}
        hands += [
            (
                when(i, k / 4) + loose(0.005),
                0.3,
                OPEN if k in accents else MUTED,
                accents.get(k, 34),
            )
            for k in range(16)
        ]
        clock += [(when(i, k), 0.1, 77 if k % 2 else 76, 52) for k in range(4)]
    secs = S + TAIL
    place(M, band_of(48, low, secs), -24, (0, 0.3))
    place(M, band_of(0, hands, secs, drums=True), -25, (0, 0.3))
    place(M, band_of(0, clock, secs, drums=True), -34, (0, 0.3))
    finish_layer(M, file)
