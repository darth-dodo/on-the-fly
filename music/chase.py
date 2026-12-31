"""Two thrillers. Each starts as a mystery, turns into a chase, and then has no time left.
Ticking clock: an orchestra, C minor, 132 beats a minute, 26 bars. On their heels: a small band, F minor, 140, 28 bars."""

import numpy as np
from samples import band_of, blow, guitar, recordings
from studio import Loop, finish, finish_layer, hall, place

TAIL = 4  # seconds for the last notes to ring into the next round
CHASE, LATE = 8, 18  # the bars where the chase starts, and where the time runs out
dice = np.random.default_rng(5)


def loose(most=0.005):
    return dice.uniform(0, most)


CLOCK = 0.455  # seconds a beat
CLOCK_BARS = 26
# The deepest note, and the chord above it: four chords of two bars, and at the end one a bar
SEARCH = [
    (36, (60, 63, 67)),
    (36, (60, 63, 67)),
    (32, (60, 63, 68)),
    (32, (60, 63, 68)),
    (29, (60, 65, 68)),
    (29, (60, 65, 68)),
    (31, (59, 62, 65)),
    (31, (59, 62, 68)),
]
PANIC = [
    (36, (60, 63, 67)),
    (37, (61, 65, 68)),
    (36, (60, 63, 67)),
    (33, (60, 63, 66)),
    (32, (60, 63, 68)),
    (29, (60, 65, 68)),
    (30, (60, 63, 66)),
    (31, (59, 62, 65)),
]


def clock_chord(i):
    return PANIC[(i - LATE) % 8] if i >= LATE else SEARCH[i % 8]


def clock_search(i, t, play):
    """Somebody looks around: a piano figure, a celesta, and strings that come closer."""
    deep = clock_chord(i)[0]
    b = CLOCK
    for k, up in enumerate((0, 3, 7, 8, 7, 3, 2, 3)):
        if i > 1 or k in (0, 4):
            play["piano"].append((t + k * b / 2 + loose(), 0.25, 48 + up, 66 if k % 4 == 0 else 46))
    play["low"].append((t, 4.08 * b, deep if deep > 28 else deep + 12, 40 + 3 * i))
    if i % 4 > 1:
        bell = ((0.5, 75), (2, 74)) if i % 2 else ((0.5, 79), (1.5, 80), (2, 78), (3, 79))
        play["celesta"] += [(t + x * b, 1.4, m, 60) for x, m in bell]
    if i in (3, 7):
        play["drums"].append((t + 3 * b, 1, 41, 60 + 5 * i))
    if i >= CHASE - 2:
        play["shiver"] += [(t, 4.08 * b, m, 30 + (i - 6) * 22) for m in (67, 68)]


def clock_run(i, t, play):
    """Strings in sixteenths over big drums, and one long line that climbs."""
    deep, chord = clock_chord(i)
    b = CLOCK
    late = i >= LATE
    for k in range(16):
        m = chord[(0, 0, 1, 0, 2, 0, 1, 0)[k % 8]] - 12
        high = 12 if late and k % 8 == 4 else 0
        play["run"].append((t + k * b / 4, 0.1, m + high, 88 if k % 4 == 0 else 58))
        if late:
            play["run"].append((t + k * b / 4, 0.1, m + 12, 64 if k % 4 == 0 else 40))
    play["low"] += [(t + q * b / 2, 0.2, deep, 96 if q % 4 == 0 else 70) for q in range(8)]
    play["drums"] += [(t, 1, 41, 96), (t + 1.5 * b, 0.6, 41, 72), (t + 2.5 * b, 0.6, 45, 78)]
    if i % 2:
        fill = ((3.25, 45, 70), (3.5, 43, 80), (3.75, 41, 90))
        play["drums"] += [(t + x * b, 0.4, m, v) for x, m, v in fill]
    if not late:
        if i % 2 == 0:
            q = (i - CHASE) // 2
            climb = (67, 68, 72, 74, 75)[q], (66, 67, 71, 75, 77)[q]
            play["violins"].append((t, 6 * b, climb[0], 64 + 4 * q))
            play["violins"].append((t + 6 * b, 2 * b, climb[1], 66 + 4 * q))
        if i >= 12:
            at = t + (2.5 * b if i % 2 else 0)
            play["brass"] += [(at, 0.3 * b, m - 12, 66) for m in chord]
        return
    play["violins"].append((t, 2.9 * b, chord[2] + 12, 84))
    play["violins"].append((t + 3 * b, 0.95 * b, chord[2] + 13, 84))
    play["shiver"] += [(t, 4 * b, m + 24, 44 + 3 * (i - LATE)) for m in chord[:2]]
    for x in (0.5, 2, 3.5) if i % 2 else (0, 1.5, 3):
        play["brass"] += [(t + x * b, 0.22 * b, m - (12 if m > 62 else 0), 92) for m in chord]
    rise = 2 if i % 4 == 1 else 0
    play["snare"] += [
        (t + k * b / 4, 0.1, 38, (52 if k % 4 == 0 else 24) + k * rise) for k in range(16)
    ]


def clock(file):
    M = Loop(CLOCK_BARS * 4 * CLOCK)
    names = ("piano", "celesta", "low", "run", "violins", "shiver", "brass", "drums", "snare")
    play = {name: [] for name in (*names, "end", "tick")}
    for i in range(CLOCK_BARS):
        t = i * 4 * CLOCK
        if i == CLOCK_BARS - 1:  # one blow, and silence
            play["end"] += [(t, 3, m, 110) for m in (24, 36)]
            play["brass"] += [(t, 0.5 * CLOCK, m, 100) for m in (48, 55, 60, 63)]
            play["drums"] += [(t, 2, 41, 100)]
            break
        play["tick"] += [
            (t + q * CLOCK, 0.1, 77 if q % 2 else 76, 34 if q % 2 else 46 if q == 0 else 34)
            for q in range(4)
        ]
        (clock_run if i >= CHASE else clock_search)(i, t, play)
    secs = CLOCK_BARS * 4 * CLOCK + TAIL
    players = {  # program, level, room, and whether it is a drum
        "piano": (45, -29, (-0.2, 0.45), False),
        "celesta": (8, -32, (0.4, 0.7), False),
        "low": (43, -24, (0, 0.15), False),
        "run": (48, -25, (-0.15, 0.3), False),
        "violins": (49, -26, (0.15, 0.5), False),
        "shiver": (44, -31, (0.2, 0.6), False),
        "brass": (61, -27, (-0.1, 0.45), False),
        "end": (0, -36, (0, 0.6), False),
        "drums": (48, -23, (0, 0.4), True),
        "snare": (48, -32, (0.1, 0.35), True),
        "tick": (0, -33, (0.45, 0.35), True),
    }
    for name, (program, level, room, drum) in players.items():
        place(M, band_of(program, play[name], secs, drum), level, room)
    finish(M, file, hall(2.6, 0.5), 0.45, CLOCK)


def clock_hurry(file):
    """The clock ticks twice as fast, a snare drum never rests, and high strings shiver a half step apart."""
    tick, snare, high = [], [], []
    for i in range(CLOCK_BARS):
        t = i * 4 * CLOCK
        tick += [(t + k * CLOCK / 2, 0.1, 77 if k % 2 else 76, 70 - 16 * (k % 2)) for k in range(8)]
        accent = (0, 3, 6, 10, 12)
        snare += [(t + k * CLOCK / 4, 0.1, 38, 72 if k in accent else 34) for k in range(16)]
        high += [(t, 4 * CLOCK, 84 + (i % 2), 60), (t, 4 * CLOCK, 72, 50)]
    M = Loop(CLOCK_BARS * 4 * CLOCK)
    secs = CLOCK_BARS * 4 * CLOCK + TAIL
    place(M, band_of(0, tick, secs, drums=True), -27, (0, 0.3))
    place(M, band_of(48, snare, secs, drums=True), -25, (0, 0.3))
    place(M, band_of(44, high, secs), -28, (0, 0.5))
    finish_layer(M, file)


HEELS = 0.43
HEELS_BARS = 28
# F minor with a major seventh, B flat minor, and C with a flat ninth, two bars each
HARMONY = [
    ((56, 60, 64), 0),
    ((56, 60, 64), 0),
    ((58, 61, 65), 5),
    ((55, 58, 64), -5),
]
RIFF = ((29, 29, 32, 0, 35, 36, 0, 32), (29, 0, 30, 29, 0, 36, 35, 32))  # 0 is a rest
# Each phrase: bar, beat, and its notes with their beats
GUITAR = [
    (2, 0, [(53, 1.5), (56, 0.5), (59, 1.8)]),
    (4, 2, [(60, 1), (59, 0.5), (56, 0.5), (52, 2.5)]),
    (6, 2, [(53, 1), (54, 1), (56, 3)]),
    (8, 0, [(65, 3), (64, 0.5), (65, 0.5), (68, 3.5)]),
    (10, 0, [(70, 1.5), (68, 0.5), (67, 0.5), (65, 0.5), (64, 4)]),
    (16, 0, [(65, 1), (67, 1), (68, 1), (71, 1), (72, 3.5)]),
]
SAXOPHONE = [
    (12, 0, [(53, 0.5), (56, 0.5), (59, 1.5), (60, 0.5), (56, 0.5), (53, 2.5)]),
    (14, 0, [(58, 0.5), (61, 0.5), (64, 1.5), (61, 0.5), (58, 0.5), (55, 2.5)]),
    (18, 0, [(65, 1.5), (64, 0.5), (60, 1), (56, 0.8)]),
    (19, 0, [(59, 0.5), (60, 0.5), (56, 0.5), (53, 2)]),
    (20, 0, [(65, 1.5), (68, 0.5), (67, 1), (64, 0.8)]),
    (21, 0, [(62, 0.5), (61, 0.5), (58, 0.5), (53, 2)]),
    (22, 0, [(70, 1.5), (68, 0.5), (65, 1), (61, 0.8)]),
    (23, 0, [(64, 0.5), (65, 0.5), (61, 0.5), (58, 2)]),
    (24, 0, [(67, 1), (70, 1), (73, 1.7)]),
    (25, 0, [(72, 0.5), (70, 0.5), (67, 0.5), (64, 2)]),
    (26, 0, [(65, 0.5), (67, 0.5), (68, 0.5), (71, 0.5), (72, 1.8)]),
]


def heels_bass(i, t):
    up = HARMONY[(i // 2) % 4][1] if i >= CHASE else 0
    line = []
    for k, m in enumerate(RIFF[i % 2]):
        if m and (i > 3 or k in (0, 2, 4, 5)):
            low = m + up if m + up > 27 else m + up + 12  # the deepest string is E
            hard = (98 if k == 0 else 80) if i >= CHASE else 74
            line.append((t + k * HEELS / 2 + loose(), 0.24 if i >= CHASE else 0.3, low, hard))
    if i >= LATE:
        high = (29 + up if 29 + up > 27 else 41 + up) + 12
        line += [(t + (k + 0.5) * HEELS / 2, 0.12, high, 58) for k in range(8)]
    return line


def heels_bar(i, t, play):
    b = HEELS
    chase, late = i >= CHASE, i >= LATE
    chord = HARMONY[(i // 2) % 4 if chase else 3 if i % 4 == 3 else 0][0]
    play["bass"] += heels_bass(i, t)
    quick = 8 if chase else 4
    play["hat"] += [(t + q * 4 * b / quick, 0.1, 42, 24 if q % 2 else 40) for q in range(quick)]
    if i % 4 == 0:
        play["piano"] += [(t, 2.5, 29, 70)]
    if not chase and i % 2:
        play["vibes"] += [(t + 2.5 * b, 2, m, 52) for m in chord]
    if i >= 4:
        for k in range(16) if chase else (0, 3, 6, 8, 11, 14):
            drum = (60, 61, 61, 60, 61, 60, 61, 61)[k % 8]
            hard = (58 if k in (0, 6, 10, 12) else 32) + (12 if late else 6 if chase else 0)
            play["bongos"].append((t + k * b / 4 + loose(), 0.2, drum, hard))
    if i in (6, 7, 16, 17) or late:
        hard = 40 + (18 if i % 2 else 0) + (10 if late else 0)
        play["shiver"] += [(t, 4 * b, m + 12, hard) for m in (chord[1], chord[1] + 1)]
    if not chase:
        return
    play["vibes"] += [
        (t + x * b, 0.5, m, 58) for x in ((1.5,) if i % 2 else (0.5, 3)) for m in chord
    ]
    snare = 38 if late else 37
    beats = ((0, 36, 84), (2.5, 36, 66), (1, snare, 66), (3, snare, 72))
    play["drums"] += [(t + x * b, 0.3, m, v) for x, m, v in beats]
    if i in (17, 25, 26):
        play["drums"] += [(t + k * b / 4, 0.1, 38, 20 + 3 * k) for k in range(8, 16)]
    if late:
        for x in (1.5, 3, 3.5) if i % 2 else (0, 0.75, 2.5):
            play["brass"] += [(t + x * b, 0.2, m, 88) for m in chord]


def heels(file):
    M = Loop(HEELS_BARS * 4 * HEELS)
    play = {
        name: [] for name in ("bass", "vibes", "brass", "drums", "bongos", "shiver", "hat", "piano")
    }
    for i in range(HEELS_BARS - 1):
        heels_bar(i, i * 4 * HEELS, play)
    t = (HEELS_BARS - 1) * 4 * HEELS  # one blow, and silence
    play["bass"].append((t, 3, 29, 115))
    play["vibes"] += [(t, 3, m, 84) for m in (56, 60, 64, 67)]
    play["brass"] += [(t, 0.4, m, 96) for m in (56, 60, 64)]
    play["drums"] += [(t, 1, 36, 110), (t, 2, 49, 60)]
    lead = []
    for bar, beat, line in GUITAR:
        at = (bar * 4 + beat) * HEELS
        for m, beats in line:
            lead.append((at, beats * HEELS, m, 0.85))
            at += beats * HEELS
    secs = HEELS_BARS * 4 * HEELS + TAIL
    players = {
        "bass": (32, -22, (0, 0.06), False),
        "vibes": (11, -31, (0.35, 0.5), False),
        "brass": (59, -26.5, (-0.3, 0.4), False),
        "drums": (0, -27, (0.05, 0.25), True),
        "bongos": (0, -29, (-0.35, 0.3), True),
        "shiver": (44, -32, (0, 0.6), False),
        "hat": (0, -39, (0.4, 0.2), True),
        "piano": (0, -29, (-0.1, 0.5), False),
    }
    for name, (program, level, room, drum) in players.items():
        place(M, band_of(program, play[name], secs, drum), level, room)
    place(M, guitar(recordings("guitar-electric"), lead, secs, 2600), -24.5, (0.2, 0.45))
    saxophone = recordings("saxophone")
    for bar, beat, line in SAXOPHONE:
        x = blow(saxophone, line, HEELS, (0.15, 2800, 0.7))
        M.add(x, (bar * 4 + beat) * HEELS + 0.02, -0.05, 0.35)
    finish(M, file, hall(1.7, 0.5), 0.36, HEELS)


def heels_hurry(file):
    """Hard bongos in sixteenths, a ride cymbal, and a low piano that knocks on every off beat."""
    bongos, ride, knocks = [], [], []
    for i in range(HEELS_BARS):
        t = i * 4 * HEELS
        up = HARMONY[(i // 2) % 4][1] if CHASE <= i < HEELS_BARS - 1 else 0
        accent = (0, 3, 6, 8, 11, 14)
        bongos += [
            (t + k * HEELS / 4 + loose(), 0.2, 60 if k in accent else 61, 86 if k in accent else 40)
            for k in range(16)
        ]
        ride += [(t + k * HEELS / 2, 0.3, 51, 40 if k % 2 else 62) for k in range(8)]
        knocks += [(t + (k + 0.5) * HEELS, 0.15, m + up, 84) for k in range(4) for m in (29, 41)]
    M = Loop(HEELS_BARS * 4 * HEELS)
    secs = HEELS_BARS * 4 * HEELS + TAIL
    place(M, band_of(0, bongos, secs, drums=True), -25, (0, 0.3))
    place(M, band_of(0, ride, secs, drums=True), -34, (0, 0.2))
    place(M, band_of(0, knocks, secs), -26, (0, 0.3))
    finish_layer(M, file)
