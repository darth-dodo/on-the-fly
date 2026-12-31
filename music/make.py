"""Makes the soundtracks in game/assets again. Takes about three minutes. What it needs: README.md.
Usage: uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py [folder] [track...]
With "flac" as the folder it makes the files that players can download, take-home-*.flac.
With "labels" it only writes the covers and the facts about each track into those files again, in seconds."""

import subprocess
import sys
import tempfile
from pathlib import Path

import bollywood
import chase
import jazz
import marine
import noir
import numpy as np
import space
from studio import ASSETS, ROUNDS, TITLES, label, take_home

TRACKS = {
    "noir": noir.tune,
    "noir-hurry": noir.hurry,
    "trumpet": jazz.trumpet_tune,
    "jazz-hurry": jazz.hurry,
    "space": space.tune,
    "space-hurry": space.hurry,
    "marine": marine.tune,
    "marine-hurry": marine.hurry,
    "clock": chase.clock,
    "clock-hurry": chase.clock_hurry,
    "heels": chase.heels,
    "heels-hurry": chase.heels_hurry,
    "bombay": bollywood.tune,
    "bombay-hurry": bollywood.hurry,
}


def trio(file):
    """The browser makes this one, so it is recorded there: as many rounds as the file has, and each is a bit different."""
    with tempfile.TemporaryDirectory() as folder:
        pcm = Path(folder) / "trio.pcm"
        script = Path(__file__).with_name("trio.mjs")
        subprocess.run(["node", str(script), str(pcm), str(ROUNDS)], check=True)
        take_home(np.fromfile(pcm, "<i2").reshape(-1, 2), file)


def main(folder=ASSETS, *names):
    if str(folder) == "labels":
        for name in names or TITLES:
            label(ASSETS / f"take-home-{name}.flac")
        return
    flac = str(folder) == "flac"
    if flac:
        names = names or tuple(TITLES)
    if len(names) == 1:
        name = names[0]
        if flac:
            (trio if name == "trio" else TRACKS[name])(ASSETS / f"take-home-{name}.flac")
        else:
            TRACKS[name](Path(folder) / f"music-{name}.mp3")
        return
    # Each in a process of its own: they run at the same time, and each starts with fresh dice.
    runs = [
        subprocess.Popen([sys.executable, __file__, str(folder), name]) for name in names or TRACKS
    ]
    codes = [run.wait() for run in runs]  # wait for all of them
    if any(codes):
        sys.exit("Not every track could be made.")


if __name__ == "__main__":
    main(*sys.argv[1:])
