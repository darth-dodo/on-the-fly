"""Makes the soundtracks in game/assets again. Takes about three minutes. What it needs: README.md.
Usage: uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py [folder] [track...]
With "flac" as the folder it makes the files that players can download, take-home-*.flac."""

import subprocess
import sys
from pathlib import Path

import bollywood
import chase
import jazz
import marine
import noir
import space
from studio import TITLES, Loop

ASSETS = Path(__file__).parents[1] / "game/assets"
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
ROUNDS = 2  # how often a FLAC file plays its tune before it ends


def main(folder=ASSETS, *names):
    flac = str(folder) == "flac"
    if flac:
        names = names or tuple(name for name in TITLES if name in TRACKS)
        Loop.rounds = ROUNDS
    if len(names) == 1:
        take_home = ASSETS / f"take-home-{names[0]}.flac"
        file = take_home if flac else Path(folder) / f"music-{names[0]}.mp3"
        TRACKS[names[0]](file)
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
