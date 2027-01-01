"""Records the lines in lines.json that have no file yet, as game/assets/voice-<who>-<line>.mp3.

Usage: python3 voices/record.py <file with DEEPGRAM_API_KEY> [--yes]
Without --yes it only counts the lines and says what they cost. The key goes only to api.deepgram.com and is never printed."""

import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).parent
ASSETS = HERE.parent / "game/assets"
PRICE = 0.045 / 1000  # dollars for a character, for the Flux voices


def missing():
    """What is still to record: the file, the voice and the words."""
    cast = json.loads((HERE / "lines.json").read_text())
    lines = [
        (ASSETS / f"voice-{who}-{line}.mp3", one["model"], text)
        for who, one in cast.items()
        for line, text in one["lines"].items()
    ]
    return [line for line in lines if not line[0].exists()]


def record(key, model, text):
    """One line as an MP3. The voice is a little livelier than usual, like the sample that was chosen."""
    request = urllib.request.Request(
        f"https://api.deepgram.com/v2/speak?model={model}&encoding=mp3&expressivity=1",
        json.dumps({"text": text}).encode(),
        {"Authorization": "Token " + key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as answer:  # nosec B310
        return answer.read()


def main(env, *options):
    todo = missing()
    print(f"{len(todo)} lines, about ${sum(len(text) for _, _, text in todo) * PRICE:.3f}")
    if "--yes" not in options:
        return
    key = re.search(
        r"^\s*(?:export\s+)?DEEPGRAM_API_KEY\s*=\s*[\"']?([^\"'\s#]+)",
        pathlib.Path(env).read_text(),
        re.M,
    )
    if not key:
        sys.exit("DEEPGRAM_API_KEY is empty or missing in that file")
    for file, model, text in todo:
        try:
            file.write_bytes(record(key[1], model, text))
        except urllib.error.HTTPError as error:
            sys.exit(f"{file.name}: HTTP {error.code} {error.read(300).decode(errors='replace')}")
        print(file.name, file.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(*sys.argv[1:])
