"""The title track: one chase, from a ticking clock to the arrest. C minor, 133 beats a minute, 49 bars.
One riff from the first bar to the last. It only ever gets tighter, and then there is one blow."""

import subprocess

import numpy as np
from samples import band_of
from studio import SR, Loop, finish_layer, hall, place, take_home, write

BEAT = 0.45  # seconds
BAR = 4 * BEAT
BARS = 49
# The bars where it gets a heartbeat, breaks loose, gets tighter, and ends
PULSE, DROP, TIGHT, PEAK = 8, 24, 32, 43
RING = 2  # seconds after the last bar, so that the last note rings out
TAIL = 4
dice = np.random.default_rng(3)
RIFF = (0, 3, 7, 8, 7, 3, 2, 3)
BASS = (36, 32, 29, 31)  # two bars each, and so are the chords
CHORDS = ((60, 63, 67), (60, 63, 68), (60, 65, 68), (59, 62, 67))
# The long line: bar, how many bars, note
CLIMB = (
    (24, 2, 67),
    (26, 2, 68),
    (28, 2, 72),
    (30, 2, 71),
    (32, 2, 75),
    (34, 2, 77),
    (36, 1, 79),
    (37, 1, 80),
    (38, 1, 79),
    (39, 1, 83),
    (40, 1, 84),
    (41, 1, 86),
    (42, 0.92, 87),
)
# Program, level, room, and whether it is a drum. Keep the order: the players share their dice, in samples.py
PLAYERS = {
    "riff": (45, -25, (-0.15, 0.4), False),
    "riff2": (45, -27, (0.3, 0.4), False),
    "low": (43, -29, (0, 0.2), False),
    "pulse": (43, -22, (0, 0.12), False),
    "run": (48, -25, (-0.2, 0.3), False),
    "line": (48, -23, (0.15, 0.5), False),
    "shiver": (44, -31, (0.2, 0.6), False),
    "brass": (61, -26, (-0.1, 0.45), False),
    "drums": (48, -25, (0, 0.4), True),
    "kick": (48, -22, (0, 0.3), True),
    "snare": (48, -32, (0.1, 0.3), True),
    "tick": (0, -32, (0.4, 0.3), True),
    "bell": (8, -34, (0.4, 0.7), False),
    "end": (0, -30, (0, 0.6), False),
}


class Score(dict):
    """What each player plays."""

    def __init__(self):
        super().__init__({name: [] for name in PLAYERS})

    def note(self, name, when, secs, m, hard):
        bar, beat = when
        late = dice.uniform(0, 0.004) if name in ("riff", "bell") else 0
        at = bar * 4 * BEAT + beat * BEAT + late
        self[name].append((at, secs, m, int(max(1, min(127, hard)))))


def strings_and_clock(play, i, g):
    """The clock and the riff never stop. g: how far into the chase we are, from 0 to 1."""
    c = (i // 2) % 4
    up = 0 if c < 2 else 5 if c == 2 else -5 if i % 2 else 7
    for q in range(4 if i < TIGHT else 8):
        beat = q if i < TIGHT else q / 2
        play.note("tick", (i, beat), 0.1, 77 if q % 2 else 76, (32 if q % 2 else 44) + 14 * g)
    for k, m in enumerate(RIFF):
        if i >= 2 or k in (0, 4):
            move = up if c > 1 else -4 if c == 1 and k % 4 == 0 else 0
            hard = (44 if k % 4 else 62) + 26 * g
            play.note("riff", (i, k / 2), 0.25, 48 + m + move, hard)
    if i >= DROP:
        for k, m in enumerate(RIFF):
            play.note("riff2", (i, k / 2), 0.2, 60 + m + up, (44 if k % 4 else 64) + 16 * g)


def bass_and_drums(play, i, g):
    """A long note, then a heartbeat, then it runs."""
    deep = BASS[(i // 2) % 4]
    if 2 <= i < PULSE:
        play.note("low", (i, 0), 3.9 * BEAT, deep, 34 + 1.5 * i)
    elif PULSE <= i < DROP:
        for beat in (0, 1.5) if i < 15 else (0, 1.5, 2.5, 3):
            play.note("pulse", (i, beat), 0.24, deep, 66 + 1.2 * (i - PULSE))
    elif i >= DROP:
        for q in range(8):
            play.note("pulse", (i, q / 2), 0.2, deep, (72 if q % 4 else 94) + 8 * g)
    if PULSE <= i < 15:
        play.note("kick", (i, 0), 0.6, 41, 48 + 2 * (i - PULSE))
    elif 15 <= i < DROP:
        play.note("kick", (i, 0), 0.6, 41, 64)
        play.note("kick", (i, 2), 0.6, 41, 54)
    elif i >= DROP:
        play.note("kick", (i, 0), 0.6, 41, 92)
        play.note("kick", (i, 2), 0.6, 41, 82)
        if i >= TIGHT:
            play.note("kick", (i, 1), 0.5, 45, 58)
            play.note("kick", (i, 3), 0.5, 45, 64)
        if i % 4 == 3:
            play.note("drums", (i, 3), 0.4, 45, 58)
            play.note("drums", (i, 3.5), 0.4, 43, 70)


def colours(play, i):
    """Strings in sixteenths, from a whisper, a snare drum, and a bell that answers the riff while it is quiet."""
    chord = CHORDS[(i // 2) % 4]
    if i >= 18:
        for k in range(16):
            m = chord[(0, 0, 1, 0, 2, 0, 1, 0)[k % 8]] - 12
            if i < DROP:
                hard = (46 if k % 4 else 74) * (0.55 + 0.5 * (i - 18) / (PEAK - 18))
            else:
                hard = (56 if k % 4 else 88) + 8 * (i >= TIGHT)
            play.note("run", (i, k / 4), 0.1, m, hard)
    if i >= TIGHT:
        for k in range(16):
            play.note("snare", (i, k / 4), 0.1, 38, (20 if k % 4 else 40) + 2.2 * (i - TIGHT))
    if i < DROP and i % 4 == 3:
        for beat, m in ((0.5, 79), (1.5, 80), (2, 78), (3, 79)):
            play.note("bell", (i, beat), 1.3, m, 56)


def climb(play):
    for bar, bars, m in CLIMB:
        secs = bars * 4 * BEAT * 0.98
        play.note("line", (bar, 0), secs, m, 62 + 1.9 * (bar - DROP))
        if bar >= TIGHT:
            play.note("line", (bar, 0), secs, m - 12, 58 + 1.9 * (bar - DROP))
    for i in range(36, PEAK):
        chord = CHORDS[(i // 2) % 4]
        for m in (67, 72):
            play.note("shiver", (i, 0), BAR, m, 36 + 6 * (i - 36))
        play.note("brass", (i, 0), 1.3 * BEAT, chord[0] - 12, 58 + 5 * (i - 36))
        play.note("brass", (i, 2.5), 0.5 * BEAT, chord[2] - 12, 52 + 5 * (i - 36))


def arrest(play):
    """One blow. Then only the clock, the riff once more, slow, and a last dry note."""
    for m in (24, 36):
        play.note("end", (PEAK, 0), 4, m, 112)
    for m in (48, 55, 60, 63, 67):
        play.note("brass", (PEAK, 0), 1.1 * BEAT, m, 104)
    for m in (72, 75, 79):
        play.note("line", (PEAK, 0), 1.3 * BEAT, m, 100)
    play.note("drums", (PEAK, 0), 2.5, 41, 112)
    play.note("kick", (PEAK, 0), 2.5, 36, 108)
    for i in range(PEAK + 1, BARS - 1):
        for q in (0, 2):
            play.note("tick", (i, q), 0.1, 77 if q else 76, 40 - 3 * (i - PEAK))
    slow = ((0, 0), (1, 3), (2, 7), (3, 8), (4, 7), (6, 3), (8, 2), (10, 3), (12, 0))
    for k, (beat, m) in enumerate(slow):
        play.note("riff", (PEAK + 1, beat), 0.5, 48 + m, 58 - 2 * k)
    play.note("low", (PEAK + 1, 0), 8 * BEAT, 36, 40)
    play.note("low", (PEAK + 3, 0), 7 * BEAT, 36, 30)
    play.note("riff", (BARS - 2, 1), 0.4, 48, 74)
    play.note("riff", (BARS - 2, 1), 0.4, 60, 60)
    play.note("low", (BARS - 2, 1), 0.3, 36, 70)


def breath_before(x, wet):
    """Half a beat of air in front of the blow: only the room is left, and not much of it."""
    start, end, fade = int((PEAK * 4 * BEAT - 0.5 * BEAT) * SR), int(PEAK * 4 * BEAT * SR), 1323
    level = np.ones(x.shape[1])
    level[start : start + fade] = np.linspace(1, 0, fade)
    level[start + fade : end - 80] = 0
    level[end - 80 : end] = np.linspace(0, 1, 80)
    x = x * level
    near = 0.5 * np.sqrt((x**2).mean() / (wet**2).mean())
    return x + wet * near * (1 - 0.6 * (level == 0))


def tune(file):
    play = Score()
    for i in range(PEAK):
        strings_and_clock(play, i, i / PEAK)
        bass_and_drums(play, i, i / PEAK)
        colours(play, i)
    climb(play)
    arrest(play)
    secs = BARS * 4 * BEAT + TAIL
    M = Loop(secs)
    for name, (program, level, room, drum) in PLAYERS.items():
        place(M, band_of(program, play[name], secs, drum), level, room)
    room = hall(2, 0.5)
    size = 2 ** int(np.ceil(np.log2(M.n + room.shape[1])))
    wet = np.fft.irfft(np.fft.rfft(M.wet, size) * np.fft.rfft(room, size), size)[:, : M.n]
    x = breath_before(M.dry, wet)[:, : int((BARS * 4 * BEAT + RING) * SR)]
    # How loud each part is: the quiet start stays quiet, and the blow is the loudest moment
    bars = (0, 7.5, 8, 15, 15.5, 23.9, 24, 32, 42.8, 42.9, 44, 44.4, 49)
    levels = (1.2, 1.15, 1.9, 1.9, 1.65, 1.6, 1.2, 1.17, 1.17, 0.8, 0.8, 1.8, 1.8)
    x *= np.interp(np.arange(x.shape[1]) / SR / (4 * BEAT), bars, levels)
    x[:, -SR // 2 :] *= np.linspace(1, 0, SR // 2)
    pcm = press(x / np.abs(x).max())
    if file.stem.startswith("take-home-"):
        take_home(pcm, file)  # once, because it has an ending
        return
    # In the game it is a loop: what rings past the last bar is added to the first one.
    end = round(BARS * BAR * SR)
    loop = pcm[:end].astype(float)
    loop[: len(pcm) - end] += pcm[end:]
    write(loop.round().astype("<i2"), file, "2", "112k")


def press(x):
    """Brings the loud and the quiet parts closer, with ffmpeg, and keeps the peaks in."""
    squeeze = "acompressor=threshold=-15dB:ratio=2.2:attack=12:release=180:makeup=2.1,alimiter=limit=0.8:level=false"
    form = ["-f", "f32le", "-ar", str(SR), "-ac", "2"]
    done = subprocess.run(
        ["ffmpeg", "-loglevel", "error", *form, "-i", "-", "-af", squeeze, *form, "-"],
        input=x.T.astype("<f4").tobytes(),
        capture_output=True,
        check=True,
    )
    return (np.frombuffer(done.stdout, "<f4").reshape(-1, 2) * 32767).round().astype("<i2")


def hurry(file):
    """The clock ticks twice as fast, a snare drum never rests, and high strings shiver. All of it holds its breath, too."""
    tick, snare, high = [], [], []
    for i in range(BARS):
        t = i * BAR
        beats = 3.5 if i == PEAK - 1 else 4
        steps = range(int(beats * 4))
        tick += [
            (t + k * BEAT / 2, 0.1, 77 if k % 2 else 76, 54 if k % 2 else 70)
            for k in range(int(beats * 2))
        ]
        accent = (0, 3, 6, 10, 12)
        snare += [(t + k * BEAT / 4, 0.1, 38, 72 if k in accent else 34) for k in steps]
        high += [(t, beats * BEAT, 84 + i % 2, 60), (t, beats * BEAT, 72, 50)]
    M = Loop(BARS * BAR)
    secs = BARS * BAR + TAIL
    place(M, band_of(0, tick, secs, drums=True), -27, (0, 0.3))
    place(M, band_of(48, snare, secs, drums=True), -25, (0, 0.3))
    place(M, band_of(44, high, secs), -28, (0, 0.5))
    finish_layer(M, file)
