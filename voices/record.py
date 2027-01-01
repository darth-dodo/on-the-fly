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
# For each family of voices: the address, and dollars for a character. Flux can be livelier than usual.
FAMILIES = {
    "flux": ("https://api.deepgram.com/v2/speak?expressivity=1&encoding=mp3&model=", 0.045 / 1000),
    "aura": ("https://api.deepgram.com/v1/speak?encoding=mp3&model=", 0.03 / 1000),
}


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
    """One line as an MP3."""
    request = urllib.request.Request(
        FAMILIES[model.split("-")[0]][0] + model,
        json.dumps({"text": text}).encode(),
        {"Authorization": "Token " + key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as answer:  # nosec B310
        return answer.read()


def main(env, *options):
    todo = missing()
    price = sum(len(text) * FAMILIES[model.split("-")[0]][1] for _, model, text in todo)
    print(f"{len(todo)} lines, about ${price:.3f}")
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
