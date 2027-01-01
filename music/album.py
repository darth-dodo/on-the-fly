"""Packs the whole soundtrack into one zip, in the order that tells a story. It changes no sound: only the track numbers
and a line of the story are new in each file. It needs ffmpeg and no packages. README.md says where the zip goes.
Usage: python3 music/album.py <folder>"""

import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ASSETS = Path(__file__).parents[1] / "game/assets"
ALBUM = "On the Fly - The Soundtrack"  # the folder in the zip
ZIP = "on-the-fly-soundtrack.zip"
STORY = {
    "title": "The whole case in a minute and a half.",
    "trio": "A quiet day at the bureau.",
    "trumpet": "Night falls, and something is missing.",
    "marine": "Flynn follows the trail to Mumbai.",
    "noir": "Alone with the clues, in neon and rain.",
    "dreams": "The rival enters, slowly.",
    "clock": "Time is running out.",
    "personal": "Vesper makes a move, and the beat drops.",
    "bombay": "The chase breaks loose.",
    "heels": "The last sprint.",
    "space": "Case closed.",
}


def facts(file):
    ask = ["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", str(file)]
    return json.loads(subprocess.run(ask, capture_output=True, check=True).stdout)["format"]["tags"]


def main(folder):
    target = Path(folder) / ZIP
    with tempfile.TemporaryDirectory() as drafts, zipfile.ZipFile(target, "w") as album:
        for number, (track, line) in enumerate(STORY.items(), 1):
            source = ASSETS / f"take-home-{track}.mp3"
            told = facts(source)
            file = Path(drafts) / f"{number:02d} - {told['title']}.mp3"
            new = {"track": f"{number}/{len(STORY)}", "comment": f"{line} {told['comment']}"}
            words = [word for fact in new.items() for word in ("-metadata", "{}={}".format(*fact))]
            copy = ["-map", "0", "-c", "copy", "-id3v2_version", "3", "-fflags", "+bitexact"]
            subprocess.run(
                ["ffmpeg", "-loglevel", "error", "-i", str(source), *copy, *words, str(file)],
                check=True,
            )
            # The same day for every file, so the same files give the same zip. An MP3 does not get smaller in a zip.
            entry = zipfile.ZipInfo(f"{ALBUM}/{file.name}", (2027, 1, 1, 0, 0, 0))
            entry.external_attr = 0o644 << 16
            album.writestr(entry, file.read_bytes())
    print(target, f"{target.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:])
