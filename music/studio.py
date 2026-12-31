"""What all tracks share: a loop to mix on, the instruments and the room. Everything here is worked out from sine
waves and noise. The recorded instruments are in samples.py. Time is in seconds, and notes are MIDI numbers."""

import subprocess

import numpy as np

SR = 44100
rng = np.random.default_rng(7)  # always the same dice, so the same script gives the same file
# The FLAC files, and the title a music player shows
TITLES = {
    "trio": "Jazz trio",
    "noir": "Synth noir",
    "trumpet": "Midnight trumpet",
    "space": "See you, space detective",
    "marine": "Marine Drive, midnight",
    "clock": "Ticking clock",
    "heels": "On their heels",
    "bombay": "Bombay 1974",
}
# What the licences of the recordings ask for: CREDITS.md
BAND = "Band: FluidR3 by Frank Wen, MIT licence."
CC_BY = (
    "both from tonejs-instruments by Nicholaus P. Brosowsky, CC BY 3.0, "
    "https://creativecommons.org/licenses/by/3.0/, changed."
)
CREDITS = {
    "marine": f"Saxophone and guitar by Karoryfer, flute from VSO2, {CC_BY} {BAND}",
    "clock": BAND,
    "heels": f"Saxophone and guitar by Karoryfer, {CC_BY} {BAND}",
    "bombay": f"Guitar by Karoryfer, flute from VSO2, {CC_BY} {BAND}",
}


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


class Loop:
    """Time is a circle here: whatever rings past the last bar is added to the first one.
    With rounds it is a piece with a start and an end instead: the loop that many times, then its first chord,
    which rings out. No player has to join anything then."""

    rounds = 0
    RING = 12  # seconds for the last chord and its room, before the silence is cut off

    def __init__(self, secs):
        self.loop = int(secs * SR)
        self.n = self.loop * self.rounds + self.RING * SR if self.rounds else self.loop
        self.dry, self.wet, self.echo = (np.zeros((2, self.n)) for _ in range(3))

    def add(self, x, at, pan=0.0, wet=0.3, echo=0.0):
        starts = [int(at * SR)]
        if self.rounds:
            starts = [starts[0] + self.loop * i for i in range(self.rounds + (at < 0.15))]
        self.put(x, starts, pan, (1, wet, echo))

    def put(self, x, starts, pan, buses):
        where = np.concatenate([start + np.arange(len(x)) for start in starts]) % self.n
        x = np.tile(x, len(starts))
        a = (pan + 1) * np.pi / 4
        for c, side in enumerate((np.cos(a), np.sin(a))):
            for bus, g in zip((self.dry, self.wet, self.echo), buses, strict=True):
                if g:
                    np.add.at(bus[c], where, x * side * g)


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


def env(n, a, r, curve=1.0):
    """Rise over a seconds, hold, fall over r seconds. Smooth at every edge."""
    t = np.arange(n) / SR
    T = n / SR
    up = np.sin(np.clip(t / a, 0, 1) * np.pi / 2) ** 2
    return up * (np.sin(np.clip((T - t) / r, 0, 1) * np.pi / 2) ** 2) ** curve


def saw(f, cut, voices=(0,), res=0.0):
    """A sawtooth through a moving lowpass, as a sum of harmonics, so nothing aliases."""
    out = np.zeros(len(f))
    t = np.arange(len(f)) / SR
    top = int(min(48, 9000 / f.min(), 6 * np.max(cut) / f.min())) + 1
    for c in voices:
        drift = 1 + 0.0009 * np.sin(2 * np.pi * rng.uniform(0.1, 0.35) * t + rng.uniform(0, 6))
        ff = f * 2 ** (c / 1200) * drift
        ph = 2 * np.pi * np.cumsum(ff) / SR + rng.uniform(0, 6)
        for k in range(1, top + 1):
            r = k * ff / cut
            out += (
                np.sin(k * ph) / k * (1 + res * np.exp(-(((r - 1) * 3) ** 2))) / np.sqrt(1 + r**6)
            )
    return out / len(voices)


def band(n, lo, hi):
    f = np.fft.rfftfreq(n, 1 / SR)
    s = np.fft.rfft(rng.standard_normal(n))
    s *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4) / np.sqrt(1 + (f / hi) ** 4)
    x = np.fft.irfft(s, n)
    return x / np.sqrt((x**2).mean())


def tap(secs=0.22):
    n = int(secs * SR)
    t = np.arange(n) / SR
    return band(n, 900, 5200) * np.exp(-t * 26) * env(n, 0.009, 0.05)


def vibe(m, secs=4.5, level=1.0, trem=4.2):
    n = int(secs * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = (
        np.sin(2 * np.pi * f * t) * np.exp(-t * 0.9)
        + 0.16 * np.sin(2 * np.pi * 3.98 * f * t) * np.exp(-t * 5)
        + 0.05 * np.sin(2 * np.pi * 9.7 * f * t) * np.exp(-t * 22)
    )
    return level * x * (1 - 0.22 * (1 + np.sin(2 * np.pi * trem * t)) / 2) * env(n, 0.004, 1)


strings = np.random.default_rng(11)
metal = np.random.default_rng(21)


def piano(m, secs, touch):
    """Struck strings: slightly sharp overtones, two strings a hair apart, and a felt hammer."""
    n = int(secs * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = np.zeros(n)
    for k in range(1, 15):
        fk = k * f * np.sqrt(1 + 0.0004 * k * k)
        if fk > 7000:
            break
        a = k**-1.15 * np.exp(-k * (0.34 - 0.2 * touch)) * (1 + 0.3 * np.cos(k * 2.1))
        for c in (-0.7, 0.8):
            x += (
                a
                * np.sin(2 * np.pi * fk * 2 ** (c / 1200) * t + strings.uniform(0, 6))
                * (0.75 * np.exp(-t * (0.8 + 0.5 * k)) + 0.25 * np.exp(-t * (0.25 + 0.12 * k)))
            )
    x += 0.12 * band(n, 150, 900) * np.exp(-t * 60)
    return touch * x * env(n, 0.004, min(0.5, secs / 3))


def upright(m, secs, hit, slide=0.0):
    """A plucked double bass: the low partials bloom after the finger leaves the string."""
    n = int(secs * SR)
    t = np.arange(n) / SR
    f = hz(m - slide * np.exp(-t / 0.05)) * (1 + 0.004 * np.exp(-t / 0.06))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.zeros(n)
    for k in range(1, 15):
        pluck = abs(np.sin(np.pi * k * 0.23)) / k**0.95
        grow = 1 - 0.5 * np.exp(-t / 0.05) if k < 3 else 1
        x += pluck * grow * np.sin(k * ph * (1 + 0.00012 * k * k)) * np.exp(-t * (0.7 + 0.55 * k))
    x += 0.1 * band(n, 500, 2400) * np.exp(-t * 90)
    return hit * x * env(n, 0.006, min(0.14, secs / 4))


def cymbal():  # mostly metal, little hiss
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    x = sum(
        np.sin(2 * np.pi * f * t + metal.uniform(0, 6)) * np.exp(-t * d)
        for f, d in ((2510, 9), (3380, 7), (4470, 8), (5630, 10))
    )
    return (
        (x / 4 + 0.3 * band(n, 4500, 9000) * np.exp(-t * 60)) * np.exp(-t * 3) * env(n, 0.002, 0.2)
    )


def drum(f, drop, d, secs):
    n = int(secs * SR)
    t = np.arange(n) / SR
    return (
        np.sin(2 * np.pi * np.cumsum(f + drop * np.exp(-t * 35)) / SR)
        * np.exp(-t * d)
        * env(n, 0.003, 0.05)
    )


def knock(f, secs=0.09):  # a wooden clock: a tone, so it does not hiss
    n = int(secs * SR)
    t = np.arange(n) / SR
    return (
        (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.7 * t) * np.exp(-t * 60))
        * np.exp(-t * 55)
        * env(n, 0.002, 0.02)
    )


def heart(f=52, secs=0.35):
    n = int(secs * SR)
    t = np.arange(n) / SR
    return (
        np.sin(2 * np.pi * np.cumsum(f + 30 * np.exp(-t * 40)) / SR)
        * np.exp(-t * 11)
        * env(n, 0.006, 0.08)
    )


def pad(m, secs, bright, detune):
    n = int(secs * SR)
    t = np.arange(n) / SR
    cut = 260 + bright * np.sin(np.pi * t / secs) ** 1.2 * (
        1 + 0.12 * np.sin(2 * np.pi * 0.4 * t + m)
    )
    return saw(np.full(n, hz(m)), cut, detune) * env(n, 1.5, 2.4)


def boom(secs=5.0):
    n = int(secs * SR)
    t = np.arange(n) / SR
    f = 36 + 26 * np.exp(-t * 9)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 0.95) * env(n, 0.012, 1)


def hall(secs, dark):
    n = int(secs * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    for lo, hi, d in (
        (90, 400, 1.0),
        (400, 1600, 0.85),
        (1600, 5000, 0.5 * dark),
        (5000, 9000, 0.25 * dark),
    ):
        for c in (0, 1):
            ir[c] += band(n, lo, hi) * np.exp(-6.9 * t / (secs * d)) * (0.9 if lo < 1600 else 0.4)
    ir *= np.clip(t / 0.035, 0, 1)
    return ir / np.sqrt((ir**2).sum(1, keepdims=True))


def write(pcm, file, channels, rate):
    """score.js loops the part between the first and the last half second, so nobody hears where the MP3 starts or ends.
    A FLAC is for other players, so it is a whole piece and ends when its last chord has faded."""
    raw = ["-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-"]
    if file.suffix == ".flac":
        heard = np.flatnonzero(np.abs(pcm).max(1) > 30)[-1]  # quieter than -60 dB is silence
        fade = np.linspace(1, 0, SR)[:, None]
        pcm = np.concatenate([pcm[:heard], pcm[heard : heard + SR] * fade]).round().astype("<i2")
        words = [
            "-metadata",
            f"title={TITLES[file.stem.removeprefix('take-home-')]}",
            "-metadata",
            "album=On the Fly",
        ]
        if credit := CREDITS.get(file.stem.removeprefix("take-home-")):
            words += ["-metadata", f"comment={credit}"]
        flac = ["-c:a", "flac", "-compression_level", "8", *words, "-flags:a", "+bitexact"]
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", *raw, *flac, "-fflags", "+bitexact", str(file)],
            input=pcm.tobytes(),
            check=True,
        )
        return
    edge = SR // 2
    sound = np.concatenate([pcm[-edge:], pcm, pcm[:edge]])
    mp3 = [
        "-ac",
        channels,
        "-c:a",
        "libmp3lame",
        "-b:a",
        rate,
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
    ]
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", *raw, *mp3, str(file)],
        input=sound.tobytes(),
        check=True,
    )


def finish(M, file, rev, level_wet, beat):
    """Mix, add echo and room, keep the peaks in, and write the file."""
    e = np.zeros_like(M.echo)
    d = int(beat * 0.75 * SR)
    for k in range(1, 7):
        e += np.roll(M.echo if k % 2 else M.echo[::-1], d * k, 1) * 0.52**k
    # A product of spectra is a convolution on a circle: the hall carries over the join by itself.
    wet = np.fft.irfft(np.fft.rfft(M.wet + 0.5 * e) * np.fft.rfft(rev, M.n), M.n)
    x = M.dry + e + level_wet * wet
    x -= x.mean(1, keepdims=True)
    x = np.tanh(x / np.percentile(np.abs(x), 99.9) * 0.6)
    x *= 0.8 / np.abs(x).max()
    write((x.T * 32767).round().astype("<i2"), file, "2", "112k")


def finish_layer(M, file, rms=-24, wet=0.25, secs=1.6):
    """The same for the second layer of a track, at a fixed loudness and in mono."""
    w = np.fft.irfft(np.fft.rfft(M.wet) * np.fft.rfft(hall(secs, 0.5), M.n), M.n)
    x = M.dry + wet * w
    x -= x.mean(1, keepdims=True)
    x *= 10 ** (rms / 20) / np.sqrt((x**2).mean())
    if abs(x).max() >= 1:
        raise ValueError(f"{file} is too loud")
    write((x.T * 32767).round().astype("<i2"), file, "1", "48k")
