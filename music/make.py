"""Makes the soundtracks in game/assets again. Takes about two minutes, and needs ffmpeg.
Usage: uv run --no-project --with numpy==2.5.3 python music/make.py [folder] [track...]"""

import subprocess
import sys
from pathlib import Path

import jazz
import noir
import space

ASSETS = Path(__file__).parents[1] / "game/assets"
TRACKS = {
    "noir": noir.tune,
    "noir-hurry": noir.hurry,
    "trumpet": jazz.trumpet_tune,
    "vibes": jazz.vibes_tune,
    "jazz-hurry": jazz.hurry,
    "space": space.tune,
    "space-hurry": space.hurry,
}


def main(folder=ASSETS, *names):
    if len(names) == 1:
        TRACKS[names[0]](Path(folder) / f"music-{names[0]}.mp3")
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
