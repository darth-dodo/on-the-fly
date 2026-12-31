"""Marine Drive, midnight: a lazy foxtrot for a small Bombay swing band, 32 bars in D minor (A A B A).
The A parts keep to the notes of the late night raga Malkauns, D F G Bb C, and the bridge leaves them."""

import numpy as np
from studio import SR, Loop, env, finish, finish_layer, hall, hz, tap, upright

rng = np.random.default_rng(41)
B = 0.6  # seconds for a beat: the loop must be a whole number of samples at 44.1 and at 48 kHz
BAR = 4 * B
L, S = 0.66, 0.34  # the long and the short eighth note of a swinging band
# Each chord: the bass note, its fifth, and what the guitar plays
DM = (38, 45, [53, 57, 60])
GM = (43, 38, [53, 58, 62])
C9 = (36, 43, [52, 58, 62])
BB = (34, 41, [53, 57, 62])
EM = (40, 46, [55, 58, 62])
A7 = (33, 40, [55, 58, 61])
FM = (41, 36, [52, 57, 60])
EB = (39, 46, [55, 58, 62])
E7 = (39, 46, [55, 58, 61])
AS = (33, 40, [55, 57, 62])
FIRST = [[DM], [DM], [GM], [GM, C9], [BB], [EM, A7], [DM], [EM, A7]]
BRIDGE = [[GM], [C9], [FM], [BB], [EB], [E7], [AS], [A7]]
FORM = FIRST + FIRST + BRIDGE + FIRST
# The tune: (bar, beat, [(note, beats)...]). Each line is one breath.
TUNE = [
    (0, 1, [(65, L), (67, S), (70, L), (72, S), (74, 2), (72, L), (70, S), (67, 1.8)]),
    (2, 1, [(65, L), (67, S), (70, 1), (67, L), (65, S), (67, 2.5)]),
    (4, 1, [(70, L), (72, S), (74, L), (77, S), (79, 2), (77, L), (74, S), (72, L), (70, S), (67, 0.8)]),
    (6, 0, [(65, L), (67, S), (62, 2.6)]),
    (8, 1, [(65, L), (67, S), (70, L), (72, S), (74, 1.66), (77, S), (74, L), (72, S), (70, 1), (67, 0.9)]),
    (10, 1, [(65, L), (67, S), (70, 1), (72, L), (70, S), (67, 2.4)]),
    (12, 1, [(70, L), (72, S), (74, L), (77, S), (82, 2), (79, L), (77, S), (76, 1), (73, 0.9)]),
    (14, 0, [(74, 3.2)]),
    (16, 0, [(74, L), (77, S), (81, 1), (79, 1.66), (76, S), (74, L), (72, S), (70, 2)]),
    (18, 0, [(72, L), (76, S), (79, 1), (77, 1.66), (72, S), (74, L), (72, S), (69, 2)]),
    (20, 0, [(70, L), (74, S), (77, 1), (79, 1.66), (77, S), (73, L), (70, S), (67, 2)]),
    (22, 0, [(69, L), (74, S), (76, 1), (79, 1), (82, 1), (81, L), (79, S), (76, L), (73, S), (70, 1)]),
    (24, 1, [(65, L), (67, S), (70, L), (72, S), (74, 2), (72, L), (70, S), (67, 1.8)]),
    (26, 1, [(65, L), (67, S), (70, 1), (67, L), (65, S), (67, 2.5)]),
    (28, 1, [(74, L), (77, S), (79, L), (82, S), (84, 1.4), (82, 0.6), (79, L), (77, S), (74, L), (72, S), (70, 0.8)]),
    (30, 0, [(72, L), (70, S), (74, 2.8)]),
]  # fmt: skip
# The saxophones answer in three parts: (bar, beat, [(notes, beats)...])
SAXES = [
    (3, 2, [([62, 65, 70], L), ([64, 67, 72], S), ([62, 64, 70], 1.5)]),
    (7, 0.66, [([62, 67, 70], S), ([62, 67, 70], 1), ([61, 67, 70], L), ([61, 64, 69], 1.2)]),
    (11, 2, [([62, 65, 70], L), ([64, 67, 72], S), ([62, 64, 70], 1.5)]),
    (15, 0.66, [([62, 67, 70], S), ([64, 67, 74], 1), ([61, 67, 73], L), ([61, 67, 70], 1.2)]),
    (27, 2, [([62, 65, 70], L), ([64, 67, 72], S), ([62, 64, 70], 1.5)]),
    (31, 0.66, [([62, 67, 70], S), ([62, 67, 70], 1), ([61, 67, 70], L), ([61, 64, 69], 1.2)]),
]
# Under the bridge they hold long, soft chords, one for each bar
HELD = [[58, 62, 65], [58, 62, 64], [57, 60, 64], [57, 62, 65], [58, 62, 67], [58, 61, 67], [57, 62, 64], [58, 61, 64]]  # fmt: skip


def breath(notes, slide, vibrato, rate, fall=0.45):
    """How a wind player moves through a line: the pitch and the pressure at each moment."""
    n = int((sum(b for _, b in notes) * B + fall) * SR)
    t = np.arange(n) / SR
    pitch, amp = np.zeros(n), np.zeros(n)
    at = 0
    for i, (m, b) in enumerate(notes):
        d, u = b * B, t - at
        on = u >= 0
        come = notes[i - 1][0] if i else m - 0.7
        # Long notes are reached by a glide, as a singer of ragas would, and short ones at once.
        pitch[on] = m + (come - m) * np.exp(-((u[on] / (slide if b >= 1 else 0.014)) ** 1.5))
        pitch[on] += (vibrato * np.clip((u - 0.4) / 0.6, 0, 1) * np.sin(2 * np.pi * rate * u))[on]
        here = on & (u < d + (fall if i == len(notes) - 1 else 0))
        v = np.clip(u[here] / d, 0, 1)
        amp[here] = (0.95 if b >= 1 else 0.76) * (0.7 + 0.3 * np.sin(np.pi * v**0.7))
        amp[here] *= 1 - 0.25 * np.exp(-u[here] / 0.03) * (i > 0)
        at += d
    w = np.hanning(int(0.035 * SR))
    return pitch, np.convolve(amp, w / w.sum(), "same") * env(n, 0.06, fall)


def reed(pitch, amp, partial):
    """A sum of overtones that gets brighter with pressure. partial says how loud number k is at a frequency."""
    f = hz(pitch)
    ph = 2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 6)
    return sum(
        partial(k, k * f) * amp ** (1 + 0.15 * k) * np.sin(k * ph + 0.5 * k) * (k * f < 8000)
        for k in range(1, 18)
    )


def clarinet(notes):
    """A pipe closed at one end: nearly only the odd overtones, and the even ones join higher up."""

    def partial(k, f):
        even = 0.07 + 0.35 * np.clip((f - 1500) / 1500, 0, 1)
        return k**-1.15 * (1 if k % 2 else even) / np.sqrt(1 + (f / 3200) ** 4)

    return 0.6 * reed(*breath(notes, 0.075, 0.13, 5.2), partial)


def sax(notes):
    def partial(k, f):
        body = 0.5 + np.exp(-(((f - 600) / 300) ** 2)) + 0.5 * np.exp(-(((f - 1400) / 450) ** 2))
        return k**-1.3 * body / np.sqrt(1 + (f / 3500) ** 4)

    return 0.45 * reed(*breath(notes, 0.03, 0.1, 4.8 + rng.uniform(-0.3, 0.3), 0.3), partial)


def guitar(m, secs, hit):
    """An arched guitar without an amplifier. The left hand lets go early, so it chops more than it rings."""
    n = int(secs * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = sum(
        abs(np.sin(np.pi * k * 0.17)) / k**0.9
        * np.exp(-t * (5 + 1.6 * k))
        * np.sin(2 * np.pi * k * f * np.sqrt(1 + 0.00008 * k * k) * t)
        for k in range(1, int(min(16, 5000 / f)) + 1)
    )  # fmt: skip
    return hit * x * env(n, 0.003, 0.07)


def tanpura(m, secs=4.2):
    """The drone behind a raga. Its flat bridge makes the overtones light up one after another."""
    n = int(secs * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = np.zeros(n)
    for k in range(1, int(min(24, 4200 / f)) + 1):
        bloom = 0.25 + np.exp(-(((t - 0.09 * k**0.8) / (0.25 + 0.03 * k)) ** 2))
        x += k**-0.75 * bloom * np.exp(-t * (0.7 + 0.05 * k)) * np.sin(2 * np.pi * k * f * t + k)
    return x * env(n, 0.03, 1.2)


def tabla(bol, hit):
    """A pair of tuned hand drums. The loaded skin of the small one rings in whole overtones, on D."""
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    if bol in ("dha", "dhi", "ge"):  # the big drum: the heel of the hand bends the note up
        f = 78 + 34 * (1 - np.exp(-t / 0.09)) + 50 * np.exp(-t / 0.008)
        x += 0.9 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8)
    ring = {"dha": (0.35, 1, 0.6, 0.2), "na": (0.35, 1, 0.6, 0.2), "dhi": (1, 0.35, 0.12, 0.05), "ti": (0.5, 0.3, 0.3, 0.2)}  # fmt: skip
    for k, a in enumerate(ring.get(bol, ()), 1):
        decay = 45 if bol == "ti" else 7 + 3 * k
        x += 0.5 * a * np.sin(2 * np.pi * hz(62) * k * t) * np.exp(-t * decay)
    if bol == "ka":
        x += 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 60)
    return hit * x * env(n, 0.002, 0.15)


def late():
    return rng.uniform(0, 0.009)


def tune(file):
    M = Loop(32 * BAR)
    for i, bar in enumerate(FORM):
        at = i * BAR
        bridge = 16 <= i < 24
        a, b = bar[0], bar[-1]
        follow = FORM[(i + 1) % 32][0][0]
        lead = follow + (1 if i % 2 else -1)
        if bridge:  # the bass walks in four, elsewhere it strolls in two
            walk = (a[0], a[2][0] - 12 if a[2][0] - 12 > 38 else a[2][1] - 12, a[1], lead)
            for q, m in enumerate(walk):
                M.add(upright(m, 0.95 * B, 0.25), at + q * B + 0.01, 0, 0.1)
        else:
            M.add(upright(a[0], 1.8 * B, 0.31, 0.4 if i % 4 == 0 else 0), at + 0.01, 0, 0.1)
            M.add(upright(b[0] if b is not a else a[1], 1.5 * B, 0.26), at + 2 * B + 0.01, 0, 0.1)
            if i % 2:
                M.add(upright(lead, 0.34 * B, 0.15), at + 3.66 * B, 0, 0.1)
        for q in range(4):
            chord = (a if q < 2 else b)[2]
            for j, m in enumerate(chord):
                hit = 0.115 if q % 2 else 0.085
                long = 0.3 if q % 2 else 0.42
                M.add(guitar(m, long, hit), at + q * B + 0.007 * j + late(), -0.4, 0.25)
            M.add((0.05 if q % 2 else 0.022) * tap(0.2), at + q * B + late(), 0.35, 0.35)
            if q % 2:
                M.add(0.02 * tap(0.12), at + (q + 0.66) * B + late(), 0.35, 0.35)
        if not bridge:
            # G D D and a low D, as the raga wants it, but not against the C sharp of an A7
            for q, m in enumerate((55, 62) if b is A7 else (55, 62, 62, 50)):
                M.add(0.017 * tanpura(m), at + q * B + 0.02, (-0.6, 0.6, 0.3, -0.3)[q], 0.6)
        else:
            for j, m in enumerate(HELD[i - 16]):
                M.add(0.05 * sax([(m, 3.8)]), at + 0.02 + late(), (0.2, 0.45, 0.7)[j], 0.5)
    for bar, beat, line in SAXES:
        for j in range(3):
            part = [(ms[j], b) for ms, b in line]
            at = (bar * 4 + beat) * B + 0.02 + late()
            M.add(0.1 * sax(part), at, (0.2, 0.45, 0.7)[j], 0.45)
    for bar, beat, line in TUNE:
        M.add(0.25 * clarinet(line), (bar * 4 + beat) * B + 0.025, -0.05, 0.42, 0.05)
    finish(M, file, hall(2.2, 0.6), 0.42, B)


def hurry(file):
    """The layer for when time is short: a tabla plays keherwa, a pattern of eight beats."""
    H = Loop(32 * BAR)
    keherwa = ("dha", "ge", "na", "ti", "na", "ka", "dhi", "na")
    for i in range(32):
        for e, bol in enumerate(keherwa):
            at = (i * 4 + e // 2 + (0.66 if e % 2 else 0)) * B
            H.add(tabla(bol, 0.55 if e in (0, 4, 6) else 0.4), at + late() / 2, 0.15, 0.25)
        for q in range(4):  # quick fingers between the beats
            H.add(tabla("ti", 0.28), (i * 4 + q + 0.33) * B, 0.25, 0.25)
        if i % 4 == 3:
            for e in range(3):
                H.add(tabla("na", 0.35 + 0.08 * e), (i * 4 + 3 + e / 3) * B, 0.15, 0.25)
    finish_layer(H, file)
