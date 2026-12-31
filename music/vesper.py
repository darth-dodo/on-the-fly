"""Vesper's two tracks, slow and hypnotic, both in C minor: "What Vesper dreams", 67 beats a minute, and "Nothing personal",
71 beats a minute, with a beat that drops. Each has 20 bars, and five notes that circle in a bar of sixteen."""

import numpy as np
from samples import band_of, blow, echoes, filt, recordings
from studio import SR, Loop, band, drum, env, finish, finish_layer, hall, pad, place

dice = np.random.default_rng(9)
TAIL = 5  # seconds for the last notes to ring into the next round


def loose(most=0.006):  # people are never exactly on time
    return dice.uniform(0, most)


def clock(beat):
    """From a bar and a beat to seconds."""
    return lambda bar, at: (bar * 4 + at) * beat


# ---------- The machines they play ----------


def time(secs):
    n = int(secs * SR)
    return n, np.arange(n) / SR


def hertz(note):
    return 440 * 2 ** ((note - 69) / 12)


def bassist(notes, secs, cut):
    """A round synthesizer bass. It slides from note to note when they touch. notes: (at, secs, note, loudness)."""
    out = np.zeros(int(secs * SR))
    before = None
    for at, d, m, g in sorted(notes):
        n, t = time(d + 0.05)
        touch = before and at - before[1] < 0.06
        glide = ((before[0] - m) if touch else -0.6) * np.exp(-t / 0.022)
        ph = 2 * np.pi * np.cumsum(hertz(m + glide)) / SR
        x = np.sin(ph)
        c = cut * (0.35 + 0.65 * np.exp(-t * 7))
        for k in range(2, 14):
            x += 0.8 * np.sin(k * ph) / k / np.sqrt(1 + (k * hertz(m) / c) ** 4)
        x = np.tanh(1.25 * x) * env(n, 0.006, 0.05) * np.exp(-t * 0.5) * g
        k = int(at * SR)
        out[k : k + n] += x[: len(out) - k]
        before = (m, at + d)
    return np.stack([out, out])


def kick():
    n, t = time(0.34)
    x = np.sin(2 * np.pi * np.cumsum(47 + 95 * np.exp(-t * 42)) / SR) * np.exp(-t * 10)
    return x * env(n, 0.002, 0.06) + 0.05 * band(n, 1500, 5000) * np.exp(-t * 300)


def snare():
    n, t = time(0.2)
    skin = np.sin(2 * np.pi * np.cumsum(185 + 70 * np.exp(-t * 60)) / SR) * np.exp(-t * 26)
    return (0.55 * skin + 0.32 * band(n, 1200, 7000) * np.exp(-t * 24)) * env(n, 0.001, 0.04)


def rim():
    n, t = time(0.12)
    x = (0.6 * np.sin(2 * np.pi * 1720 * t) + 0.5 * np.sin(2 * np.pi * 820 * t)) * np.exp(-t * 70)
    return x * env(n, 0.001, 0.03) + 0.25 * band(n, 1800, 6000) * np.exp(-t * 110)


def clap():
    n, t = time(0.25)
    hands = ((0, 200), (0.011, 200), (0.023, 22))
    g = sum(np.where(t >= late, np.exp(-(t - late) * fast), 0) for late, fast in hands)
    return 0.3 * band(n, 900, 4200) * g * env(n, 0.001, 0.05)


def hat(is_open=False):
    n, t = time(0.22 if is_open else 0.06)
    return 0.3 * band(n, 6500, 11000) * np.exp(-t * (16 if is_open else 75)) * env(n, 0.001, 0.02)


def heel():
    """One step on a wet street."""
    n, t = time(0.13)
    x = 0.7 * np.sin(2 * np.pi * 640 * t) * np.exp(-t * 85)
    x += 0.4 * np.sin(2 * np.pi * 1480 * t) * np.exp(-t * 140)
    return (x + 0.25 * band(n, 1500, 5000) * np.exp(-t * 170)) * env(n, 0.001, 0.03)


def pluck(m, secs, cut):
    n, t = time(secs)
    c = cut * (0.25 + 0.75 * np.exp(-t * 9))
    x = np.zeros(n)
    for cents in (-4, 5):
        for k in range(1, 14):
            f = k * hertz(m)
            x += np.sin(2 * np.pi * f * 2 ** (cents / 1200) * t + k) / k / np.sqrt(1 + (f / c) ** 4)
    return x * np.exp(-t * 3.4) * env(n, 0.004, 0.12)


def growl(m, secs):
    """A low string that opens its mouth slowly."""
    n, t = time(secs)
    c = 140 + 900 * np.sin(np.pi * np.clip(t / secs, 0, 1)) ** 3
    x = np.zeros(n)
    for cents in (-7, 0, 6):
        for k in range(1, 26):
            f = k * hertz(m)
            mouth = (1 + 1.3 * np.exp(-(((f / c - 1) * 3) ** 2))) / np.sqrt(1 + (f / c) ** 6)
            x += np.sin(2 * np.pi * f * 2 ** (cents / 1200) * t + k * cents) / k * mouth
    return x / 3 * (1 - 0.25 * np.sin(2 * np.pi * 3.57 * t) ** 2) * env(n, secs * 0.4, secs * 0.35)


def riser(secs):
    n, t = time(secs)
    x = np.zeros(n)
    for lo, hi, late in ((300, 900, 0), (900, 2600, 0.3), (2600, 7000, 0.6)):
        x += band(n, lo, hi) * np.clip(t / secs - late, 0, 1) ** 2
    return x * env(n, 0.05, 0.04)


def siren(line, beat):
    """A voice without words, or a machine that dreams of one: it glides from note to note. line: (note, beats)."""
    total = sum(b for _, b in line) * beat
    n, t = time(total + 1.6)
    p = np.full(n, float(line[0][0]))
    at = 0
    for m, b in line:
        p[int(at * SR) :] = m
        at += b * beat
    k = int(0.16 * SR)
    p = np.convolve(np.pad(p, (k, 0), mode="edge"), np.hanning(k) / np.hanning(k).sum())[k : k + n]
    p += 0.16 * np.clip((t - 0.5) / 1.2, 0, 1) * np.sin(2 * np.pi * (4.7 + 0.2 * np.sin(t)) * t)
    ph = 2 * np.pi * np.cumsum(hertz(p)) / SR
    x = np.zeros(n)
    for h in range(1, 12):
        f = h * hertz(p)
        mouth = np.exp(-(((f - 420) / 330) ** 2)) + 0.35 * np.exp(-(((f - 950) / 260) ** 2))
        mouth += 0.06 * np.exp(-(((f - 2700) / 500) ** 2)) + 0.12 / h
        x += np.sin(h * ph) / h**1.1 * mouth
    air = filt(np.random.default_rng(3).standard_normal(n), 500, 3000)
    x += 0.05 * air * np.convolve(abs(x), np.ones(2205) / 2205, "same")
    return x * (0.72 + 0.28 * np.sin(2 * np.pi * t / (total / 1.5) - 1)) * env(n, 0.35, 1.8)


def silk(x, rate):
    """A slow chorus and a gentle pan, so an electric piano swims."""
    w = np.arange(x.shape[1])
    t = w / SR
    ears = [
        np.interp(w - (0.012 + 0.003 * np.sin(2 * np.pi * rate * t + ph)) * SR, w, x.mean(0))
        for ph in (0, 2.1)
    ]
    pan = 0.18 * np.sin(2 * np.pi * 2.4 * t)
    return np.stack([(x[0] + 0.6 * ears[0]) * (1 + pan), (x[1] + 0.6 * ears[1]) * (1 - pan)])


# ---------- What Vesper dreams: bars 0 to 3 the circle, 4 to 9 a voice, 10 to 13 saxophone, 14 to 19 the voice again ----------

BARS = 20
DREAM = 0.9  # seconds for a beat
CIRCLE = [60, 67, 62, 63, 70]
# Each chord lasts two bars: its notes, and the root of the bass
DREAM_CHORDS = [
    *(([48, 55, 58, 63], 36), ([48, 55, 58, 62], 36), ([51, 55, 60, 62], 32)),
    *(([50, 55, 58, 63], 34), ([51, 56, 60, 67], 29), ([53, 56, 60, 62], 38)),
    *(([51, 58, 60, 67], 32), ([50, 58, 62, 65], 31), ([48, 55, 62, 63], 36)),
    ([50, 55, 60, 65], 31),
]
# Each breath: bar, beat, and its notes with their beats
DREAM_VOICE = [
    (4, 0.5, [(67, 1.5), (63, 0.5), (62, 2), (60, 1.5), (63, 0.5), (62, 3)]),
    (7, 0.5, [(58, 1), (60, 1), (67, 2.5), (65, 0.5), (63, 3)]),
    (14, 0.5, [(70, 1.5), (67, 0.5), (65, 2), (62, 1), (65, 1), (67, 4)]),
    (16, 2.5, [(63, 1.5), (62, 0.5), (60, 1), (55, 4)]),
]
DREAM_SAXOPHONE = [
    (10, 0.5, [(56, 0.5), (60, 0.5), (63, 2), (62, 0.5), (60, 3)]),
    (12, 0.5, [(55, 0.5), (60, 0.5), (67, 2), (65, 0.5), (63, 1), (62, 2.6)]),
]


def dreams(file):
    when = clock(DREAM)
    length = BARS * 4 * DREAM
    M = Loop(length)
    for q in range(BARS * 16):
        t = q / (BARS * 16)
        cut = 1100 + 2300 * np.sin(np.pi * t) ** 2 + 350 * np.sin(2 * np.pi * t * 5)
        x = (0.125 if q % 5 else 0.19) * pluck(CIRCLE[q % 5], 0.9, cut)
        M.add(x, when(0, q / 4), 0.55 * np.sin(2 * np.pi * t * 8), 0.45, 0.34)
    keys, bass = [], []
    for i, (chord, root) in zip(range(0, BARS, 2), DREAM_CHORDS, strict=True):
        for m, pan in zip(chord, (-0.6, 0.5, -0.2, 0.6), strict=True):
            x = pad(m, 8 * DREAM + 2.4, 1120 if 8 <= i < 16 else 620, (-9, 0, 8))
            M.add(0.028 * x, (when(i, 0) - 0.6) % length, pan, 0.6)
        steps = [
            *((0, 2.6, 0, 1), (3.25, 0.6, 0, 0.5), (4, 1.4, 0, 0.9), (5.75, 0.4, 7, 0.55)),
            (6.5, 1.4, 12 if root < 34 else 0, 0.7),
        ]
        bass += [(when(i, b), d * DREAM, root + up, g) for b, d, up, g in steps]
        keys += [
            (when(i, b) + 0.02 * k + loose(), d * DREAM, m + (12 if m < 55 else 0), v)
            for b, d, v in ((1.5, 2.2, 46), (5, 1.2, 38), (6.5, 1.4, 34))
            for k, m in enumerate(chord)
        ]
    for i in range(BARS):
        for b, g in ((0, 0.42), (0.5, 0.2)):  # a heart
            M.add(g * drum(43, 48, 8, 0.5), when(i, b), 0, 0.12)
        if 2 <= i < 18:
            M.add(0.12 * rim(), when(i, 3) + loose(), 0.15, 0.9, 0.3)
            n = SR // 2
            brush = band(n, 1200, 5200) * env(n, 0.22, 0.26)
            M.add(0.05 * brush, when(i, 1) - 0.1, -0.25, 0.5)
            for k in (2, 6, 7, 10, 14):
                M.add(0.11 * hat(), when(i, k / 4) + loose(), 0.35, 0.3)
    for bar, beat, line in DREAM_VOICE:
        M.add(0.17 * siren(line, DREAM), when(bar, beat), 0.08, 0.75, 0.12)
    saxophone = recordings("saxophone")
    for bar, beat, line in DREAM_SAXOPHONE:
        x = blow(saxophone, line, DREAM, (0.17, 1350, 1))
        M.add(0.62 * echoes(x, 0.75 * DREAM, 0.35, 3), when(bar, beat), -0.12, 0.75)
    secs = length + TAIL
    place(M, bassist(bass, secs, 260), -20.5, (0, 0.03))
    place(M, silk(band_of(4, keys, secs), 0.35), -29, (-0.15, 0.6))
    finish(M, file, hall(4.6, 0.42), 0.55, DREAM)


def dreams_hurry(file):
    """The dream turns: low strings on every eighth, small drums and a clock."""
    when = clock(DREAM)
    low, hands, ticks = [], [], []
    for i in range(BARS):
        chord, root = DREAM_CHORDS[i // 2]
        deep = root + 12 if root < 36 else root
        low += [(when(i, k / 4), 0.14, deep, 92 if k % 5 == 0 else 58) for k in range(16)]
        low += [(when(i, k / 2), 0.2, chord[k % 2 + 1], 48) for k in range(8)]
        accents = {0: 60, 5: 58, 10: 58, 14: 64, 15: 56}
        hands += [
            (when(i, k / 4) + loose(), 0.2, 64 if k in accents else 62, accents.get(k, 34))
            for k in range(16)
        ]
        ticks += [(when(i, k / 2), 0.1, 77 if k % 2 else 76, 52) for k in range(8)]
    layer(low, hands, ticks, BARS * 4 * DREAM, file)


# ---------- Nothing personal: bars 0 to 7 the stalk, then a beat of silence, 8 to 15 the drop, 16 to 19 back into the dark ----------

HUNT = 0.84
DROP, AFTER = 8, 16
C_LOW = ([48, 55, 58, 63], 36)
D_FLAT = ([49, 56, 60, 65], 37)
A_FLAT_MINOR = ([51, 56, 59, 66], 32)
F_LOW = ([53, 56, 60, 63], 29)
G_LOW = ([50, 53, 59, 65], 31)
D_HALF = ([50, 56, 60, 65], 38)
HUNT_CHORDS = [
    *(C_LOW, C_LOW, C_LOW, D_FLAT, C_LOW, C_LOW, A_FLAT_MINOR, A_FLAT_MINOR),
    *(C_LOW, D_FLAT, F_LOW, F_LOW, A_FLAT_MINOR, A_FLAT_MINOR, D_HALF, G_LOW),
    *(C_LOW, C_LOW, A_FLAT_MINOR, G_LOW),
]
STILL = {7: 3, 15: 2}  # in these bars everybody holds their breath, from this beat on
SIREN = [
    (4, 0.5, [(55, 1), (63, 1.5), (61, 0.5), (60, 3)]),
    (6, 0.5, [(56, 1), (59, 1), (66, 1.5), (63, 2)]),
    (8, 1, [(67, 1.5), (65, 0.5), (61, 1), (60, 3)]),
    (16, 0.5, [(55, 1), (63, 1.5), (61, 0.5), (60, 2.5)]),
    (18, 0.5, [(59, 1.5), (56, 1), (55, 3)]),
]
HUNT_SAXOPHONE = [
    (10, 0.5, [(53, 0.5), (56, 0.5), (60, 1.5), (63, 0.5), (61, 2.4)]),
    (12, 0.5, [(56, 0.5), (59, 0.5), (63, 1.5), (66, 0.5), (63, 2.4)]),
    (14, 0.5, [(62, 0.5), (65, 0.5), (68, 1.5), (65, 0.5), (59, 1.6)]),
]


def moves(bar, beat):
    return beat < STILL.get(bar, 4)


def five_notes(chord):
    """They go round and round in a bar of sixteen, so they never fall on the same beat twice in a row."""
    if chord is C_LOW:
        return [48, 55, 49, 51, 58]
    if chord is A_FLAT_MINOR:
        return [51, 56, 47, 54, 59]
    return [50, 55, 53, 59, 62] if chord is G_LOW else [48, 56, 49, 53, 60]


def personal(file):
    when = clock(HUNT)
    length = BARS * 4 * HUNT
    M = Loop(length)
    for q in range(BARS * 16):
        i, b = q // 16, q % 16 / 4
        if moves(i, b):
            t = q / (BARS * 16)
            cut = 520 + 1700 * np.sin(np.pi * t) ** 2 + 420 * np.sin(2 * np.pi * t * 5)
            m = five_notes(HUNT_CHORDS[i])[q % 5]
            if q % 15 == 5 and HUNT_CHORDS[i] is not G_LOW:
                m += 12
            x = (0.2 if q % 5 == 0 else 0.12) * pluck(m, 0.55, cut)
            M.add(x, when(i, b), 0.4 * np.sin(2 * np.pi * t * 8), 0.3, 0.26)
    bass, shiver, keys = [], [], []
    for i, (chord, root) in enumerate(HUNT_CHORDS):
        dropped = DROP <= i < AFTER
        steps = [
            *((0, 0.9, 0, 1), (1.5, 0.35, 0, 0.6), (2, 0.4, 1, 0.8), (2.5, 0.9, 0, 0.85)),
            (3.5, 0.4, -1 if i % 2 else 7, 0.55),
        ]
        if dropped:
            steps = [
                *((0, 1.4, 0, 1), (1.5, 0.2, 12, 0.8), (1.75, 0.6, 0, 1), (2.5, 0.2, 1, 0.9)),
                *((2.75, 0.7, 0, 1), (3.5, 0.4, 12 if i % 2 else 7, 0.85)),
            ]
        loud = 1.15 if dropped else 0.8
        bass += [
            (when(i, b), d * HUNT, root + up, g * loud) for b, d, up, g in steps if moves(i, b)
        ]
        if moves(i, 2.9):
            for m, pan in zip(chord[1:], (-0.6, 0.6, 0), strict=True):
                x = pad(m, 4 * HUNT + 2.2, 900 if dropped else 480, (-8, 0, 9))
                M.add(0.026 * x, when(i, 0), pan, 0.6)
        if i % 4 == 3:
            shiver += [(when(i, 0), STILL.get(i, 4) * HUNT, m + 12, 58) for m in chord[1:3]]
        if i % 2 == 0:
            keys += [
                (when(i, 1.5) + 0.025 * k, 1.8 * HUNT, m + 12, 42) for k, m in enumerate(chord)
            ]
        for b, g in ((0, 0.6), (0.42, 0.32)):  # a heart
            M.add(g * drum(43, 55, 8, 0.5), when(i, b), 0, 0.12)
        if moves(i, 2.5):
            M.add(0.4 * drum(62, 40, 7, 0.6), when(i, 2.5), -0.2, 0.4)
        if i % 2 and moves(i, 3.6):
            M.add(0.3 * drum(88, 40, 8, 0.5), when(i, 3.25), 0.3, 0.5)
            M.add(0.34 * drum(74, 40, 8, 0.5), when(i, 3.5), 0.1, 0.5)
        for b in range(4):
            if moves(i, b):
                pan = (0.3 if b % 2 else -0.3) * (1 - i / BARS)
                M.add((0.12 if b % 2 else 0.16) * heel(), when(i, b) + loose(0.01), pan, 0.75)
        for k in (2, 3, 6, 10, 11, 14):
            if i >= 4 and moves(i, k / 4):
                M.add((0.12 if k % 4 == 2 else 0.06) * hat(), when(i, k / 4) + loose(), 0.35, 0.3)
    for i, m in ((3, 37), (7, 32), (11, 41), (15, 43)):
        M.add(0.17 * growl(m, 3 * HUNT), when(i, 0), 0, 0.35)
    for k in range(16):  # a roll, and a wind that rises
        M.add((0.03 + 0.012 * k) * snare(), when(6, 0) + k * HUNT * 7 / 16, 0.02, 0.4)
    M.add(0.16 * riser(7 * HUNT), when(6, 0), 0, 0.4)
    for bar, beat, line in SIREN:
        M.add(0.17 * siren(line, HUNT), when(bar, beat), 0.05, 0.6, 0.15)
    saxophone = recordings("saxophone")
    for bar, beat, line in HUNT_SAXOPHONE:
        x = blow(saxophone, line, HUNT, (0.14, 1250, 1.2))
        M.add(0.72 * echoes(x, 0.75 * HUNT, 0.3, 2), when(bar, beat), -0.12, 0.55)
    secs = length + TAIL
    place(M, bassist(bass, secs, 420), -19.5, (0, 0.03))
    place(M, band_of(44, shiver, secs), -35, (0.1, 0.6))
    place(M, silk(band_of(4, keys, secs), 0.35), -34, (-0.15, 0.6))
    pounce(M, when)
    finish(M, file, hall(3, 0.5), 0.42, HUNT)


def pounce(M, when):
    """The drop: a beat of silence with one last step in it, and then a heavy, slow beat."""
    t = np.arange(M.n) / SR
    hush, drop, away = when(DROP - 1, 3), when(DROP, 0), when(AFTER, 0)
    turns = [0, when(DROP - 2, 0), hush - 0.1 * HUNT, drop - 0.001, drop, away, away + HUNT, t[-1]]
    lift = np.interp(t, turns, [0.84, 0.84, 0.95, 0.95, 1.05, 1.05, 0.88, 0.84])
    lift *= 1 - np.clip((t - hush) / 0.05, 0, 1) * (t < drop - 0.004)
    M.dry, M.wet, M.echo = (bus * lift for bus in (M.dry, M.wet, M.echo))
    M.add(0.3 * heel(), when(DROP - 1, 3.5), 0, 0.9)
    n, t = time(2.6)
    deep = np.sin(2 * np.pi * np.cumsum(34 + 50 * np.exp(-t * 6)) / SR) * np.exp(-t * 1.5)
    M.add(0.5 * deep * env(n, 0.003, 0.6), drop, 0, 0.05)
    M.add(0.3 * band(n, 900, 8000) * np.exp(-t * 2.4) * env(n, 0.002, 0.6), drop, 0.1, 0.6)
    for i in range(DROP, AFTER):
        for b in (0, 0.75, 2.5) if i % 2 else (0, 1.75, 2.75):
            if moves(i, b):
                M.add(0.6 * kick(), when(i, b), 0, 0.03)
        if moves(i, 1.9):
            M.add(0.62 * snare(), when(i, 2), 0.02, 0.45)
            M.add(0.3 * clap(), when(i, 2) + 0.008, -0.1, 0.6)
        if i % 4 == 3 and moves(i, 3.5):
            for k, b in enumerate((3.25, 3.5, 3.75)):
                M.add((0.25 + 0.1 * k) * snare(), when(i, b), 0.03, 0.3)
        for k in range(16):
            if moves(i, k / 4):
                g = 0.3 if k % 4 == 2 else 0.12 if k % 2 else 0.2
                M.add(g * hat(k == 14), when(i, k / 4) + loose(0.003), 0.3, 0.12)
        for k in (13, 13.5, 14.5) if i % 2 else (6.5, 7.5):
            if moves(i, k / 4):
                M.add(0.14 * hat(), when(i, k / 4), -0.35, 0.15)
    M.add(0.5 * snare(), when(AFTER - 1, 2), 0.02, 0.9)  # it rings into the second silence


def personal_hurry(file):
    """The prey runs: low strings in twice the tempo, small drums and a clock. They stop when everybody stops."""
    when = clock(HUNT)
    low, hands, ticks = [], [], []
    for i, (chord, root) in enumerate(HUNT_CHORDS):
        deep = root + 12 if root < 36 else root
        beats = [k for k in range(16) if moves(i, k / 4)]
        low += [
            (when(i, k / 4), 0.14, deep + (1 if k % 8 == 6 else 0), 96 if k % 4 == 0 else 64)
            for k in beats
        ]
        low += [(when(i, k / 4), 0.2, chord[k // 2 % 2], 48) for k in beats if k % 2 == 0]
        accents = {0: 62, 3: 56, 6: 62, 10: 56, 12: 62, 14: 68, 15: 58}
        hands += [
            (when(i, k / 4) + loose(), 0.2, 64 if k in accents else 62, accents.get(k, 34))
            for k in beats
        ]
        ticks += [(when(i, k / 4), 0.1, 77 if k % 4 else 76, 52) for k in beats if k % 2 == 0]
    layer(low, hands, ticks, BARS * 4 * HUNT, file)


def layer(low, hands, ticks, length, file):
    M = Loop(length)
    secs = length + TAIL
    place(M, band_of(48, low, secs), -24, (0, 0.3))
    place(M, band_of(0, hands, secs, drums=True), -29, (0, 0.3))
    place(M, band_of(0, ticks, secs, drums=True), -34, (0, 0.3))
    finish_layer(M, file)
