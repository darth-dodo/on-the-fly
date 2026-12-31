"""Bombay 1974: a chase from an old Hindi film. 143 beats a minute, 28 bars, around E with a flat second and a sharp
third. Bars 0 to 3 the groove, 4 to 11 the tune, 12 to 17 somebody hides, 18 to 21 the tune a fourth up, 22 to 25 at
home again with everybody, 26 a run to the top, and 27 one blow."""

import numpy as np
from samples import band_of, blow, echoes, filt, guitar, recordings
from studio import SR, Loop, finish, finish_layer, hall, place

BEAT = 0.42
BAR = 4 * BEAT
BARS = 28
S = BARS * BAR
TAIL = 4  # seconds for the last notes to ring into the next round
dice = np.random.default_rng(5)

# The deepest note, and the chord of the brass and the guitar
E = (28, (56, 59, 62, 64))
AM = (33, (57, 60, 64, 69))
F = (29, (57, 60, 65, 69))
CREEP = [(28 + k, (55 + k, 58 + k, 61 + k, 64 + k)) for k in range(6)]  # up by half steps
# The tune, a bar in each row: notes with their beats
TUNE = [
    [(76, 0.75), (77, 0.25), (76, 0.5), (74, 0.5), (72, 0.5), (71, 1.5)],
    [(69, 0.25), (71, 0.25), (72, 0.25), (74, 0.25), (72, 0.5), (71, 0.5), (69, 0.5), (68, 1.5)],
    [
        (65, 0.25),
        (68, 0.25),
        (69, 0.25),
        (71, 0.25),
        (72, 0.5),
        (71, 0.5),
        (74, 0.5),
        (72, 0.5),
        (71, 1),
    ],
    [
        (77, 0.25),
        (76, 0.25),
        (74, 0.25),
        (72, 0.25),
        (71, 0.25),
        (69, 0.25),
        (68, 0.25),
        (65, 0.25),
        (64, 2),
    ],
]
FLUTE = [
    (12, 1, [(76, 0.5), (77, 0.5), (76, 1.5)]),
    (13, 2, [(80, 0.5), (77, 0.5), (76, 2)]),
    (15, 1, [(79, 0.5), (80, 0.5), (83, 2)]),
    (16, 2, [(84, 0.5), (83, 0.5), (81, 0.5), (80, 2)]),
]


def loose(most=0.005):
    return dice.uniform(0, most)


def lift(i):
    return 5 if 18 <= i < 22 else 0


def harmony(i):
    if 12 <= i < 18:
        return CREEP[i - 12]
    if i < 4 or i > 25:
        return E if i % 4 != 2 else F
    deep, chord = (E, AM, F, E)[(i - (4 if i < 12 else 18)) % 4]
    return deep + lift(i), tuple(m + lift(i) for m in chord)


def groove(i, t, play):
    """Bass guitar, wah guitar, drum kit, bongos and a tambourine."""
    deep, chord = harmony(i)
    s = BEAT / 4  # a sixteenth
    line = ((0, 0, 104), (3, 0, 76), (4, 12, 92), (6, 7, 74), (8, 0, 98), (10, 7, 78))
    line += ((11, 12, 82), (13, 7, 70), (14, 12, 88))
    play["bass"] += [(t + k * s + loose(), 1.6 * s, deep + up, v) for k, up, v in line]
    for k, hard in ((2, 0.8), (3, 0.5), (6, 1), (7, 0.5), (10, 0.9), (11, 0.5), (12, 0.5), (14, 1)):
        play["wah"] += [(t + k * s + loose(), 0.07, m, hard) for m in chord[1:]]
    kit = ((0, 36, 104), (3, 36, 64), (4, 38, 96), (7, 38, 36), (8, 36, 88), (10, 36, 92))
    play["kit"] += [(t + k * s, 0.2, m, v) for k, m, v in (*kit, (12, 38, 100), (15, 38, 44))]
    play["hats"] += [(t + k * s, 0.1, 42, 60 if k % 4 == 0 else 34) for k in range(14)]
    play["hats"] += [(t + 14 * s, 0.15, 46, 62)]
    play["hats"] += [(t + k * s, 0.1, 54, 58 if k % 8 == 4 else 34) for k in range(0, 16, 2)]
    if i in (3, 11, 17, 21):  # the drums tumble into the next part
        fill = (50, 50, 48, 48, 47, 45, 43, 41)
        play["kit"] += [(t + (8 + k) * s, 0.2, m, 74 + 5 * k) for k, m in enumerate(fill)]
    if i in (4, 8, 18, 22):
        play["kit"].append((t, 1.5, 49, 84))


def hands(t, play):
    s = BEAT / 4
    accent = {0: 80, 3: 92, 6: 78, 10: 90, 12: 72, 14: 94, 15: 80}
    play["bongos"] += [
        (t + k * s + loose(), 0.2, 60 if k in accent or k % 4 == 0 else 61, accent.get(k, 40))
        for k in range(16)
    ]


def melody(i, t, play):
    """Violins in octaves, and brass that answers. The last time the brass plays the tune, too."""
    row = TUNE[(i - (4 if i < 12 else 18)) % 4]
    last = i >= 22
    at = t
    for note, beats in row:
        m = note + lift(i)
        d = beats * BEAT
        hard = 104 if beats > 0.3 else 88
        play["violins"] += [(at, d * 0.94, m, hard), (at, d * 0.94, m + 12, hard - 16)]
        if last:
            play["brass"].append((at, d * 0.85, m - 12, 92))
        at += d
    chord = harmony(i)[1]
    if i >= 8 and not last:
        for x in (1.5, 2.5, 3.25, 3.5) if i % 2 else (2.75, 3.5):
            play["brass"] += [(t + x * BEAT, 0.12, m, 96) for m in chord]
    play["organ"] += [(t + (q + 0.5) * BEAT, 0.12, m, 70) for q in range(4) for m in chord[1:]]


def hide(i, t, play):
    """The kit stops: footsteps on the bass, strings that creep upwards, and a rattle."""
    deep, chord = harmony(i)
    s = BEAT / 4
    steps = ((0, 100), (4, 74), (8, 88), (12, 74), (14, 70))
    play["bass"] += [(t + k * s, 0.16, deep, v) for k, v in steps]
    play["shiver"] += [(t, BAR, m + 12, 48 + 9 * (i - 12)) for m in (chord[0], chord[2])]
    play["hats"] += [(t + q * BEAT, 0.1, 44, 60) for q in range(4)]
    if i % 2 == 0:
        play["kit"].append((t + 3 * BEAT, 1.5, 58, 90))  # a vibraslap
    if i == 17:
        fill = (50, 50, 48, 48, 47, 45, 43, 41)
        play["kit"] += [(t + (8 + k) * s, 0.2, m, 74 + 5 * k) for k, m in enumerate(fill)]


def wah(x):
    """A wah pedal: a narrow band that the foot moves up and down, twice in a bar."""
    t = np.arange(x.shape[1]) / SR
    foot = 2 - 2 * np.cos(2 * np.pi * t / (2 * BEAT))
    out = np.zeros_like(x)
    for k, f in enumerate((450, 700, 1050, 1600, 2400)):
        near = np.clip(1 - abs(foot - k), 0, 1)
        for ear in (0, 1):
            out[ear] += near * filt(filt(x[ear], f * 0.8, f * 1.2), f * 0.8, f * 1.2)
    return out


def tune(file):
    M = Loop(S)
    names = ("bass", "wah", "kit", "hats", "bongos", "violins", "brass", "organ", "shiver")
    play = {name: [] for name in names}
    for i in range(BARS - 1):
        t = i * BAR
        hands(t, play)
        if 12 <= i < 18:
            hide(i, t, play)
            continue
        groove(i, t, play)
        if 4 <= i < 26:
            melody(i, t, play)
        if i in (1, 3):  # an electric organ trembles between two notes
            play["organ"] += [(t + k * BEAT / 4, 0.09, 76 + k % 2, 84) for k in range(8, 16)]
    t = 26 * BAR
    for k in range(16):
        up = 64 + k
        play["violins"] += [(t + k * BEAT / 4, 0.1, m, 90 + k) for m in (up, up + 12)]
        play["brass"].append((t + k * BEAT / 4, 0.1, up - 12, 80 + 2 * k))
    t = 27 * BAR  # one blow, and it rings
    play["violins"] += [(t, 0.3, m, 112) for m in (80, 92)]
    play["brass"] += [(t, 0.35, m, 112) for m in (52, 56, 59, 62, 68)]
    play["bass"].append((t, 1.4, 28, 112))
    play["kit"] += [(t, 0.3, 36, 112), (t, 2, 49, 96), (t + 2 * BEAT, 1.5, 58, 90)]
    secs = S + TAIL
    players = {  # program, level, room, and whether it is a drum
        "bass": (33, -22.5, (0, 0.05), False),
        "kit": (0, -24, (0.05, 0.2), True),
        "hats": (0, -35, (0.35, 0.15), True),
        "bongos": (0, -28, (-0.4, 0.25), True),
        "violins": (48, -23.5, (-0.15, 0.4), False),
        "brass": (61, -25, (0.25, 0.35), False),
        "organ": (17, -33, (0.4, 0.35), False),
        "shiver": (44, -31, (-0.1, 0.55), False),
    }
    for name, (program, level, room, drum) in players.items():
        place(M, band_of(program, play[name], secs, drum), level, room)
    chops = guitar(recordings("guitar-electric"), play["wah"], secs, 5000, sing=False)
    place(M, wah(chops), -27, (-0.3, 0.2))
    flute = recordings("flute")
    for bar, beat, line in FLUTE:
        x = echoes(blow(flute, line, BEAT, (0.25, 4200, 1.6)), 0.75 * BEAT, 0.45, 4)
        M.add(1.1 * x, (bar * 4 + beat) * BEAT + 0.02, 0.1, 0.6)
    finish(M, file, hall(1.5, 0.6), 0.34, BEAT)


def hurry(file):
    """Congas and a tambourine without a rest, a cowbell on every beat, and an organ that trembles."""
    drums, bell, organ = [], [], []
    for i in range(BARS):
        t = i * BAR
        s = BEAT / 4
        accent = (0, 3, 6, 8, 11, 14)
        for k in range(16):
            m, v = (63, 92) if k in accent else (62, 46)
            drums += [(t + k * s + loose(), 0.2, m, v), (t + k * s, 0.1, 54, 50 if k % 4 else 74)]
            organ.append((t + k * s, 0.08, 76 + (k % 2 if i % 2 else 0), 80))
        bell += [(t + q * BEAT, 0.1, 56, 84) for q in range(4)]
    M = Loop(S)
    secs = S + TAIL
    place(M, band_of(0, drums, secs, drums=True), -25, (0, 0.25))
    place(M, band_of(0, bell, secs, drums=True), -31, (0, 0.2))
    place(M, band_of(17, organ, secs), -34, (0, 0.4))
    finish_layer(M, file)
