"""The recorded lines in game/assets/voice-*.mp3 say what the game shows."""

import json
import re
from pathlib import Path

from onthefly.web import pages

ROOT = Path(__file__).parent.parent
CAST = json.loads((ROOT / "voices/lines.json").read_text())
GAME = (ROOT / "game/game.js").read_text()


def test_every_line_of_vesper_is_recorded_with_the_words_on_the_page():
    notes = re.search(r"const NOTES_FROM_VESPER = \{(.*?)\n  \};", GAME, re.S)[1]
    page = re.search(r"const VESPER_ANSWERED = \[(.*?)\n  \];", GAME, re.S)[1]
    shown = {
        f"{kind}-{letter}": line
        for kind, lines in re.findall(r"(\w+): (\[.*?\])", notes)
        for letter, line in zip("abc", json.loads(lines), strict=True)
    }
    answers = re.findall(r'\["(\w+)", "\\u201c(.*?)\\u201d"\]', page)
    shown |= {f"page-{pose}": line for pose, line in answers}
    assert len(shown) == 14
    assert CAST["vesper"]["lines"] == shown


def test_every_line_of_flynn_is_recorded_with_the_words_on_the_page():
    page = re.search(r"const ANSWERED = \[(.*?)\n  \];", GAME, re.S)[1]
    answers = re.findall(r'\["(\w+)", "\\u201c(.*?)\\u201d"\]', page)
    shown = {f"page-{pose}": line for pose, line in answers}
    notes = re.search(r"const NOTES = \{(.*?)\n  \};", GAME, re.S)[1]
    fixed = re.findall(r'(\w+): \{ art: "[\w-]+", text: \(\) => "([^"]*)", b', notes)
    shown |= {f"note-{kind}": text for kind, text in fixed}
    shown["call"] = re.search(r'const PICKED_UP = "(.*?)"', GAME)[1]
    start, middle, end = re.search(
        r'go: .*?=> "(.*?)" \+ \(hasFacts\(\) \? "(.*?)" \+ placeWord\(\) \+ "(.*?)" :', notes
    ).groups()
    shown |= {f"note-go-{word}": start + middle + word + end for word in ("city", "place")}
    assert len(shown) == 11
    assert CAST["flynn"]["lines"] == shown


def test_every_line_has_a_small_file_and_every_file_a_line():
    lines = {f"voice-{who}-{line}.mp3" for who, one in CAST.items() for line in one["lines"]}
    files = {file.name: file for file in (ROOT / "game/assets").glob("voice-*.mp3")}
    assert set(files) == lines
    for name, file in files.items():
        sound = file.read_bytes()
        assert pages.PUBLIC.fullmatch(f"assets/{name}"), name  # or the server would not send it
        assert sound[:3] == b"ID3" or sound[0] == 0xFF, name  # an MP3, not an error in words
        assert 3_000 < len(sound) < 120_000, name
