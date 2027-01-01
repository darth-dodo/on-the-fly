"""The entries of the What's new page. They live in game.js, written as JSON so that this test can read them."""

import json
import re
import tomllib
from pathlib import Path

import check_case
from cast import CAST
from onthefly.shared import settings

ROOT = Path(__file__).parent.parent
CODE = (ROOT / "game/game.js").read_text(encoding="utf-8")
RELEASES = json.loads(re.search(r"const WHATS_NEW = (\[.*?\n  \]);", CODE, re.S)[1])


def spoken(one):
    """What Flynn or Vesper says: one line, or a list with one for each tap."""
    return [one["says"]] if isinstance(one["says"], str) else one["says"]


def test_the_newest_release_has_an_entry():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    newest = RELEASES[0]["version"]
    assert newest == version, (
        f"pyproject.toml is at {version}, but the newest entry of the What's new page is {newest}. "
        "Add an entry for players at the top of WHATS_NEW in game/game.js."
    )


def test_every_release_of_the_changelog_is_there_in_its_order():
    heading = r"^## \[(\d+\.\d+\.\d+)\] (.+) - \d{4}-\d\d-\d\d$"
    changelog = re.findall(heading, (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert [(one["version"], one["name"]) for one in RELEASES] == changelog


def test_the_lines_are_few_and_short():
    for one in RELEASES:
        assert 1 <= len(one["lines"]) <= 4, one["version"]
        for line in one["lines"]:
            assert 0 < len(line) <= 120, line
            assert not re.search(r"\b20\d\d\b", line), line  # players need no dates (#207)
            assert not re.search("[\u2013\u2014]", line), line


def test_flynn_and_vesper_have_a_picture_and_a_short_line():
    beside = [(who, one[who]) for one in RELEASES for who in ("flynn", "vesper") if who in one]
    assert beside
    for who, one in beside:
        assert (ROOT / f"game/assets/{who}-{one['pose']}.jpg").is_file()
        assert (
            who == "vesper" or f'{one["pose"]}: "' in re.search(r"const POSES = {(.*?)}", CODE)[1]
        )
        for line in spoken(one):
            assert 0 < len(line) <= 80
            assert not re.search("[\u2013\u2014]", line)


def test_a_chosen_suspect_is_one_of_the_cast():
    chosen = [one["suspect"] for one in RELEASES if "suspect" in one]
    assert chosen
    assert set(chosen) <= {one["id"] for one in CAST}
    assert not [
        one["version"] for one in RELEASES if len({"suspect", "flynn", "vesper"} & set(one)) > 1
    ]


def test_no_line_gives_a_case_away():
    files = [settings.HERE / "case.js", settings.HERE / "case-2.js", *settings.CASES.glob("*.json")]
    cases = [c for c in map(check_case.load, files) if "cities" in c]
    assert len(cases) > 2
    secret = {one["name"] for one in CAST}
    for c in cases:
        secret |= {one["name"] for one in c["suspects"] + c["cities"]}
    said = [
        [
            one["name"],
            *one["lines"],
            *(line for who in ("flynn", "vesper") if who in one for line in spoken(one[who])),
        ]
        for one in RELEASES
    ]
    text = " ".join(line for lines in said for line in lines)
    assert not [name for name in secret if re.search(rf"\b{re.escape(name)}\b", text, re.I)]
