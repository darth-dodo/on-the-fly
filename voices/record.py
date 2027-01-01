"""Records the lines in lines.json that have no file yet, as game/assets/voice-<who>-<line>.mp3.

Usage: python3 voices/record.py <file with OPENROUTER_API_KEY> [--yes]
Without --yes it only counts the lines and guesses what they cost. It needs ffmpeg, because the voices come as WAV.
The key goes only to openrouter.ai and is never printed."""

import json
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).parent
ASSETS = HERE.parent / "game/assets"
MODEL = "google/gemini-3.8-flash-tts"
PRICE = (
    0.00046 / 14
)  # dollars for a character: for a second of sound, with about 14 characters in it


def missing():
    """What is still to record: the file, who speaks, and the words."""
    cast = json.loads((HERE / "lines.json").read_text())
    lines = [
        (ASSETS / f"voice-{who}-{line}.mp3", one, text)
        for who, one in cast.items()
        for line, text in one["lines"].items()
    ]
    return [line for line in lines if not line[0].exists()]


def record(key, one, text):
    """One line as a WAV. The style goes beside the words, or it would be read aloud."""
    body = {
        "model": MODEL,
        "voice": one["voice"],
        "instructions": one["style"],
        "input": text,
        "response_format": "wav",
    }
    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/audio/speech",
        json.dumps(body).encode(),
        {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=90) as answer:  # nosec B310
        return answer.read()


def main(env, *options):
    todo = missing()
    print(f"{len(todo)} lines, about ${sum(len(text) for _, _, text in todo) * PRICE:.3f}")
    if "--yes" not in options:
        return
    key = re.search(
        r"^\s*(?:export\s+)?OPENROUTER_API_KEY\s*=\s*[\"']?([^\"'\s#]+)",
        pathlib.Path(env).read_text(),
        re.M,
    )
    if not key:
        sys.exit("OPENROUTER_API_KEY is empty or missing in that file")
    for file, one, text in todo:
        try:
            sound = record(key[1], one, text)
        except urllib.error.HTTPError as error:
            sys.exit(f"{file.name}: HTTP {error.code} {error.read(300).decode(errors='replace')}")
        command = ["ffmpeg", "-v", "error", "-y", "-i", "-", "-b:a", "64k", str(file)]
        subprocess.run(command, input=sound, check=True)
        print(file.name, file.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(*sys.argv[1:])
