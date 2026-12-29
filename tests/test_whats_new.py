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


def test_the_newest_release_has_an_entry():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    newest = RELEASES[0]["version"]
    assert newest == version, (
        f"pyproject.toml is at {version}, but the newest entry of the What's new page is {newest}. "
        "Add an entry for players at the top of WHATS_NEW in game/game.js."
    )


def test_every_release_of_the_changelog_is_there_in_its_order():
    heading = r"^## \[(\d+\.\d+\.\d+)\] (.+) - (\d{4}-\d\d-\d\d)$"
    changelog = re.findall(heading, (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert [(one["version"], one["name"], one["date"]) for one in RELEASES] == changelog


def test_the_lines_are_few_and_short():
    for one in RELEASES:
        assert 1 <= len(one["lines"]) <= 4, one["version"]
        for line in one["lines"]:
            assert 0 < len(line) <= 120, line
            assert not re.search("[\u2013\u2014]", line), line


def test_no_line_gives_a_case_away():
    files = [settings.HERE / "case.js", settings.HERE / "case-2.js", *settings.CASES.glob("*.json")]
    cases = [c for c in map(check_case.load, files) if "cities" in c]
    assert len(cases) > 2
    secret = {one["name"] for one in CAST}
    for c in cases:
        secret |= {one["name"] for one in c["suspects"] + c["cities"]}
    text = " ".join(line for one in RELEASES for line in [one["name"], *one["lines"]])
    assert not [name for name in secret if re.search(rf"\b{re.escape(name)}\b", text, re.I)]
