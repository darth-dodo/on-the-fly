import copy
from pathlib import Path

import check_case
import pytest

GAME = Path(check_case.__file__).parent
GOOD = check_case.load(GAME / "case-2.js")


@pytest.fixture
def case():
    return copy.deepcopy(GOOD)


GENERATED = [f"cases/{file.name}" for file in (GAME / "cases").glob("*-*.json")]


@pytest.mark.parametrize(
    "name",
    ["case.js", "case-2.js", "cases/1798369919698.json", "cases/1798374116488.json", *GENERATED],
)
def test_saved_cases_pass(name):
    assert check_case.failures(check_case.load(GAME / name)) == []


def right_flight(c, leg=0):
    return next(f for f in c["cities"][leg]["flights"] if f["to"] == c["cities"][leg + 1]["id"])


def decoy(c, leg=0):
    return next(f for f in c["cities"][leg]["flights"] if f["to"] != c["cities"][leg + 1]["id"])


def clue(c, kind, leg=0):
    return next(w for w in c["cities"][leg]["witnesses"] if w["kind"] == kind)


def other_hobby(c):
    return "opera" if check_case.thief(c)["hobby"] != "opera" else "sailing"


# One break per rule, so a rule that stops working cannot pass unnoticed.
BREAKS = {
    "fixed values and texts": lambda c: c.update(title=" "),
    "gang matches the contract": lambda c: c["suspects"][0].update(hair="green"),
    "route arrivals and witnesses": lambda c: c["cities"][0]["witnesses"][0].update(hours=5),
    "no decoy twice": lambda c: decoy(c, 1).update(to=decoy(c, 0)["to"]),
    "clue counts": lambda c: clue(c, "place").update(kind="person", trait="hair"),
    "three flights per leg": lambda c: c["cities"][0]["flights"].pop(),
    "no quote names": lambda c: clue(c, "place").update(says=f"Off to {c['cities'][1]['name']}."),
    "person clues agree": lambda c: clue(c, "person").update(says="She said nothing useful."),
    "person clues leave one suspect": lambda c: [
        w.update(trait="hair") for i in range(4) for w in [clue(c, "person", i)]
    ],
    "time balance": lambda c: right_flight(c).update(hours=90),
    "https source": lambda c: c["cities"][0]["learned"][0].update(url="http://example.org"),
    "no em or en dashes": lambda c: c.update(win="Done \u2014 at last."),
}


@pytest.mark.parametrize("rule", BREAKS)
def test_each_rule_catches_its_break(case, rule):
    BREAKS[rule](case)
    assert any(line.startswith(rule) for line in check_case.failures(case))


@pytest.mark.parametrize("key", ["briefing", "lose", "wrongWarrant"])
def test_texts_do_not_name_the_thief(case, key):
    case[key] = f"Look for {check_case.thief(case)['name']}. You know them."
    assert any("mentions the thief" in line for line in check_case.failures(case))


@pytest.mark.parametrize(
    "bad",
    [{}, {"cities": None}, {"cities": [1, 2]}, {**GOOD, "cities": []}, {**GOOD, "suspects": "x"}],
)
def test_odd_shapes_fail_every_time_and_never_crash(bad):
    assert check_case.failures(bad)


def test_a_red_scarf_is_not_red_hair_but_another_trait_is_caught(case):
    clue(case, "person")["says"] += f" Loves {other_hobby(case)}."
    assert any("mentions" in line for line in check_case.failures(case))


def test_the_city_may_be_named_in_a_chase_inside_it():
    c = copy.deepcopy(GOOD)
    check_case.place(c["cities"][0])[0]["says"] = "They asked for the best bread in Berlin."
    c["cities"][1]["country"] = "Berlin"
    assert any("names Berlin" in p for p in check_case.failures(c))
    for city in c["cities"]:
        city["country"] = "Berlin"
    assert not any("names Berlin" in p for p in check_case.failures(c))
