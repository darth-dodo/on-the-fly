"""Makes the soundtracks in game/assets again. Takes about two minutes, and needs ffmpeg.
Usage: uv run --no-project --with numpy==2.5.3 python music/make.py [folder] [track...]
With "flac" as the folder it saves the tunes without any loss, in music/flac."""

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
FLAC = Path(__file__).parent / "flac"
# The tunes by the names players know. The second layers are only for the game.
WHOLE = {
    "noir": "synth-noir",
    "trumpet": "midnight-trumpet",
    "vibes": "after-hours",
    "space": "see-you-space-detective",
}


def main(folder=ASSETS, *names):
    flac = str(folder) == "flac"
    if flac:
        names = names or tuple(WHOLE)
    if len(names) == 1:
        file = FLAC / f"{WHOLE[names[0]]}.flac" if flac else Path(folder) / f"music-{names[0]}.mp3"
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
