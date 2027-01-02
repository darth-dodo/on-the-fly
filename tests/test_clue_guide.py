"""The guide that teaches AI to write clues, and the check that no story gets one of its examples."""

import json
from pathlib import Path

import pytest
from onthefly.writing import clue_guide

EXAMPLES = (*clue_guide.GOOD, *clue_guide.BAD)
CASES = sorted((Path(__file__).parents[1] / "game/cases").glob("*.json"))


def clues():
    """Every clue about a place in the public stories."""
    cases = [json.loads(path.read_text(encoding="utf-8")) for path in CASES]
    return [
        w["says"]
        for c in cases
        if isinstance(c, dict)
        for city in c.get("cities", [])
        for w in city["witnesses"]
        if w["kind"] == "place"
    ]


def test_the_guide_shows_good_and_weak_clues_and_says_why():
    guide = clue_guide.text()
    for example in EXAMPLES:
        assert example.says in guide
        assert example.why in guide


def test_an_example_about_the_same_kind_of_fact_is_left_out():
    guide = clue_guide.text(["Leopards walk here at night"])
    assert "very large cat" not in guide
    assert "You needed a judge" in guide


@pytest.mark.parametrize("example", EXAMPLES, ids=[e.fact for e in EXAMPLES])
def test_an_example_is_found_again_word_for_word(example):
    assert clue_guide.copied(example.says) == example.says


@pytest.mark.parametrize(
    "says",
    [
        "My guest wondered about the polite thing to say to a tiger.",
        "They wanted a tide table, because at the wrong hour the sea has shut the door.",
        "Nobody went to that town by choice in its early days, they said. First you needed to meet a judge.",
    ],
)
def test_an_example_in_other_words_is_found_too(says):
    assert clue_guide.copied(says)


def test_other_clues_are_no_copies():
    """The check would cost a try for each good clue that it stops. Only the examples themselves may be found."""
    own = {e.says for e in EXAMPLES}
    found = {says for says in clues() if clue_guide.copied(says)}
    assert len(clues()) > 300
    assert {
        says for says in found if clue_guide.copied(says) not in says and says not in own
    } == set()
