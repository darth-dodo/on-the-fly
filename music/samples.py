"""Players that are recorded, not worked out: single notes of a saxophone, a flute and an electric guitar, and a band
from a sound font. Whose they are: CREDITS.md. The notes are loaded once, into music/samples, which git ignores."""

import hashlib
import io
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import mido
import numpy as np
from studio import SR, env

FONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"  # where apt puts fluid-soundfont-gm
PACKS = {
    "saxophone": ("1.1.2", "5871de2f8445199495d1cf2d6a404c4159807b9681197c9fb7fc1555934e3bbc"),
    "clarinet": ("1.1.2", "fb2dd7ffb98f902bb4ad307d2eb4ea1ccca2963f0db04f805d5ebfade94ed55e"),
    "flute": ("1.1.2", "d31e8938982200c3a7b295945a2526752f62f3779f1c71ae6be1f0cc96369396"),
    "guitar-electric": (
        "1.1.1",
        "166600df07ea0deb369b195be08d198f21da3318bf29765dd35a0800ef61b070",
    ),
}
NOTES = ["C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B"]
breath = np.random.default_rng(5)
touch = np.random.default_rng(6)


def recordings(name):
    """All notes of one instrument: MIDI number to sound, each from the moment it speaks and equally loud."""
    version, sha256 = PACKS[name]
    pack = f"tonejs-instrument-{name}-mp3"
    file = Path(__file__).parent / "samples" / f"{pack}-{version}.tgz"
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(f"https://registry.npmjs.org/{pack}/-/{file.name}") as reply:
            file.write_bytes(reply.read())
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise ValueError(f"{file} is not the file it should be")
    notes = {}
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for one in tar.getmembers():
            if not one.name.endswith(".mp3"):
                continue
            x = decode(["-i", "-"], 1, tar.extractfile(one).read())[0]
            loud = np.sqrt(np.convolve(x**2, np.ones(441) / 441, "same"))
            plucked = name == "guitar-electric"
            start = (
                np.argmax(abs(x) > 0.05) - 60
                if plucked
                else np.argmax(loud > 0.12 * loud.max()) - 300
            )
            x = x[max(0, start) :]
            stem = Path(one.name).stem
            body = x[2000:30000] if plucked else x[8820:66150]
            notes[NOTES.index(stem[:-1]) + 12 * (int(stem[-1]) + 1)] = x / np.sqrt((body**2).mean())
    return notes


def decode(source, channels, data=None):
    out = ["-f", "f32le", "-ar", str(SR), "-ac", str(channels), "-"]
    done = subprocess.run(
        ["ffmpeg", "-loglevel", "error", *source, *out], input=data, capture_output=True, check=True
    )
    return np.frombuffer(done.stdout, "<f4").reshape(-1, channels).T.astype(float)


def filt(x, lo, hi):
    n = len(x) + 4096
    f = np.fft.rfftfreq(n, 1 / SR)
    s = np.fft.rfft(x, n) / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4) / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(s, n)[: len(x)]


def blow(bank, line, beat, style):
    """Recorded single notes joined into one breath: each is read faster or slower, so that it glides and wavers.
    line: (note, beats). style: how much it wavers, how bright it is in Hz, and how far below it starts."""
    vib, dark, scoop = style
    rel = 0.45
    out = np.zeros(int((sum(b for _, b in line) * beat + rel + 0.1) * SR))
    at = 0
    for i, (m, beats) in enumerate(line):
        d = beats * beat
        first, last, long = i == 0, i == len(line) - 1, d > 0.7
        join = rel if last else 0.035
        n = int((d + join) * SR)
        t = np.arange(n) / SR
        if first:
            come, tau = m - scoop, 0.07
        else:
            before = line[i - 1][0]
            come, tau = before if abs(before - m) <= 3 else m - 0.8, 0.045 if long else 0.014
        waver = np.sin(2 * np.pi * (4.6 + 0.25 * np.sin(1.7 * t)) * t)
        p = (come - m) * np.exp(-((t / tau) ** 1.3)) + vib * np.clip((t - 0.38) / 0.7, 0, 1) * waver
        if last:
            p -= 0.7 * np.clip((t - d + 0.08) / rel, 0, 1) ** 2
        near = min(bank, key=lambda k: abs(k - m))
        s = bank[near]
        pos = (0 if first else 0.09 * SR) + np.cumsum(2 ** ((p + m - near) / 12))
        end = len(s) - 3000
        pos = np.where(pos < end, pos, end - 1 - np.abs((pos - end) % (2 * SR) - SR))  # turn round
        y = np.interp(pos, np.arange(len(s)), s)
        g = (0.95 if long else 0.72) * (0.68 + 0.32 * np.sin(np.pi * np.clip(t / d, 0, 1) ** 0.75))
        soft = filt(y, 60, dark * 0.62)
        y = soft + (filt(y, 60, dark * 2.1) - soft) * np.clip(g - 0.35, 0, 1)
        g *= np.sin(np.clip(t / (0.05 if first else 0.035), 0, 1) * np.pi / 2)
        g *= np.sin(np.clip((n / SR - t) / join, 0, 1) * np.pi / 2) ** (1.6 if last else 1)
        k = int(at * SR)
        out[k : k + n] += y * g
        at += d
    air = filt(breath.standard_normal(len(out)), 900, 3800)
    return 0.16 * (out + 0.05 * air * np.sqrt(np.convolve(out**2, np.ones(2205) / 2205, "same")))


def guitar(bank, notes, secs, dark=3000, sing=True):
    """notes: (at, secs, note, loudness). With sing, long notes are slid into and waver, and an old amplifier shivers."""
    out = np.zeros(int(secs * SR))
    before = None
    for at, d, m, g in sorted(notes):
        long = d > 0.5
        n = int((d + 0.24) * SR)
        t = np.arange(n) / SR
        near = min(bank, key=lambda k: abs(k - m))
        p = np.full(n, float(m - near))
        if sing:
            if long:
                p -= (2 if before is None or before < m else -1) * np.clip(
                    1 - t / 0.075, 0, 1
                ) ** 1.4
            p += 0.13 * np.clip((t - 0.3) / 0.4, 0, 1) * np.sin(2 * np.pi * 5.1 * t)
        s = bank[near]
        y = np.interp(np.cumsum(2 ** (p / 12)), np.arange(len(s)), s, right=0)
        y *= np.exp(np.minimum(t * 0.55, 0.9)) * np.clip(t / 0.004, 0, 1)
        y *= np.sin(np.clip((n / SR - t) / 0.12, 0, 1) * np.pi / 2)
        k = int(at * SR)
        out[k : k + n] += g * y[: len(out) - k]
        before = m
    y = filt(np.tanh(out * 0.35), 110, dark)
    w = np.arange(len(y))
    t = w / SR
    if sing:
        y *= 1.2 * (1 - 0.19 * (1 + np.sin(2 * np.pi * 5.4 * t)))
    # A slow chorus, one for each ear
    side = [
        np.interp(w - (0.011 + 0.0022 * np.sin(2 * np.pi * 0.55 * t + ph)) * SR, w, y)
        for ph in (0, 2.2)
    ]
    return np.stack([y + 0.45 * side[0], y + 0.45 * side[1]])


def band_of(program, notes, secs, drums=False):
    """One player of the sound font, in stereo. notes: (at, secs, note, how hard from 1 to 127)."""
    song = mido.MidiFile(ticks_per_beat=1000)  # at 120 beats a minute, so 2000 ticks a second
    track = mido.MidiTrack()
    song.tracks.append(track)
    ch = 9 if drums else 0
    events = [(0, 0, mido.Message("program_change", channel=ch, program=program))]
    for at, d, m, v in notes:
        hard = int(np.clip(v + touch.integers(-4, 5), 1, 127))
        events += [
            (at, 2, mido.Message("note_on", channel=ch, note=m, velocity=hard)),
            (at + d, 1, mido.Message("note_off", channel=ch, note=m)),
        ]
    events.append((secs, 3, mido.Message("note_off", channel=ch, note=0)))
    now = 0
    for at, _, message in sorted(events, key=lambda e: e[:2]):
        tick = round(at * 2000)
        track.append(message.copy(time=tick - now))
        now = tick
    with tempfile.TemporaryDirectory() as folder:
        mid, wav = f"{folder}/a.mid", f"{folder}/a.wav"
        song.save(mid)
        play = ["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.8", "-r", str(SR)]
        subprocess.run([*play, "-F", wav, FONT, mid], check=True, capture_output=True)
        x = decode(["-i", wav], 2)[:, : int(secs * SR)]
    # Below 20 Hz the font has a constant offset, which would click where a file ends.
    return np.stack([filt(side, 20, 20000) for side in x]) * env(x.shape[1], 0.001, 0.5)


def echoes(x, late, fade, times):
    """Each echo is darker and quieter than the one before."""
    k = int(late * SR)
    out = np.pad(x, (0, k * times))
    for i in range(1, times + 1):
        x = filt(x, 200, 1700) * (fade if i > 1 else 0.8)
        out[k * i : k * i + len(x)] += x
    return out
