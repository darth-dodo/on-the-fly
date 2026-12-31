"""Five of the 22 suspects for each case, picked by our code."""

import copy
import json
from collections import Counter
from itertools import pairwise

import check_case
import pytest
import twists
from cast import CAST, PEOPLE
from check_case import TRAITS, TWISTS
from onthefly.catalogue import cases
from onthefly.fairness import solving
from onthefly.orders import book, menu
from onthefly.shared import settings
from onthefly.writing import checks, planning
from test_server import GOOD, answers, fresh, write  # noqa: F401 (fresh keeps tests offline)
from test_twists import FIRST_FIVE, checked, draft

NEW_PLAN = planning.new_plan  # fresh replaces it


@pytest.fixture(autouse=True)
def solved(monkeypatch):
    monkeypatch.setattr(solving, "solve", answers)


def several(place, count=60):
    """Plans one after another, each knowing the ones before."""
    past, plans = [], []
    for _ in range(count):
        plans.append(twists.new_case(place, past))
        past.append((plans[-1]["thief"], plans[-1]["suspects"]))
    return plans


@pytest.mark.parametrize("place", menu.PLACES)
def test_every_line_up_is_new_and_fits_the_place(place):
    plans = several(place)
    for before, after in pairwise(plans):
        assert len(set(before["suspects"]) & set(after["suspects"])) <= 3
        assert before["thief"] != after["thief"]
    for plan in plans:
        five = plan["suspects"]
        assert plan["thief"] in five
        assert len(set(five)) == 5
        if "unitMinutes" in menu.PLACES[place].get("set", {}):  # a chase inside one city has locals
            assert sum(PEOPLE[s]["home"] == place for s in five) >= 3
        if plan["twist"] == "late":
            assert len({trait for trait, _ in plan["clues"][:4]}) >= 2


@pytest.mark.parametrize("place", menu.PLACES)
def test_anyone_in_a_line_up_can_be_the_thief_in_every_twist(place):
    for plan in several(place, 12):
        five = [PEOPLE[name] for name in plan["suspects"]]
        for guilty in five:
            for twist in TWISTS:
                clues = next(twists.fair_plans(five, guilty, twist))
                for trait, value in clues:  # no clue settles the case alone
                    assert sum(s[trait] == value for s in five) >= 2
                misses = [sum(s[t] != v for t, v in clues) for s in five]
                assert misses.count(int(twist == "liar")) == 1


def test_whoever_was_guilty_least_often_is_more_likely_to_be_the_thief():
    past = [("omkar", []), ("kojo", [])] * 30
    thieves = Counter(twists.new_case("world", past)["thief"] for _ in range(200))
    assert thieves["omkar"] + thieves["kojo"] <= 5  # about 28 without the record


def test_the_record_is_the_saved_cases_and_those_being_written(monkeypatch):
    seen = []
    monkeypatch.setattr(planning, "new_case", lambda place, past: seen.append((place, past)))
    book.change("a", status="running", plan={"thief": "kojo", "suspects": ["kojo", "linh"]})
    book.change("b", status="failed", plan={"thief": "anton", "suspects": ["anton"]})
    NEW_PLAN([GOOD], "berlin")
    assert seen == [
        ("berlin", [("casper", [s["id"] for s in GOOD["suspects"]]), ("kojo", ["kojo", "linh"])])
    ]


@pytest.mark.parametrize("known", [[], [{}], [{"thief": "nobody", "suspects": [{"id": "gone"}]}]])
def test_an_empty_or_odd_record_does_not_stop_a_case(known):
    book.jobs.clear()
    assert len(NEW_PLAN(known, "mumbai")["suspects"]) == 5


@pytest.mark.parametrize("place", menu.PLACES)
def test_a_new_case_gets_its_own_five_and_keeps_them_after_a_restart(monkeypatch, place):
    plan = twists.new_case(place, [])
    monkeypatch.setattr(planning, "new_plan", lambda *_: plan)
    (brief,) = write(monkeypatch, [draft(plan)])
    (c,) = cases.saved_cases()
    assert check_case.failures(c) == []
    assert [s["id"] for s in c["suspects"]] == plan["suspects"]
    for s in c["suspects"]:
        person = PEOPLE[s["id"]]
        assert s == {key: person[key] for key in ("id", "name", *TRAITS, "blurb")}
        assert (settings.HERE / f"assets/thief-{s['id']}.jpg").is_file()
    for person in CAST:
        assert (person["name"] in brief) == (person["id"] in plan["suspects"])

    (settings.CASES / "99.json").unlink()
    saved = json.loads((settings.CASES / "queue").read_text())["99"]
    monkeypatch.setattr(book, "jobs", {99: {**saved, "status": "running", "step": "repair"}})
    monkeypatch.setattr(planning, "new_plan", lambda *_: pytest.fail("other suspects"))
    write(monkeypatch, [draft(plan)])
    assert [s["id"] for s in cases.saved_cases()[0]["suspects"]] == plan["suspects"]


def test_a_draft_ordered_before_there_was_a_cast_keeps_the_people_nod_wrote():
    c = copy.deepcopy(GOOD)
    assert checks.problems_with(c, {}) == []
    assert c["suspects"] == GOOD["suspects"]


def test_what_nod_writes_about_the_suspects_does_not_count():
    plan = {**twists.new_case("world", []), "twist": "classic"}
    c, _ = checked(plan, lambda c: c.update(suspects=[{"id": "me", "blurb": "x"}]))
    assert [s["id"] for s in c["suspects"]] == plan["suspects"]


@pytest.mark.parametrize(
    "change", [{"id": "nobody"}, {"id": "linh"}, {"name": "Me"}, {"food": "popcorn"}]
)
def test_a_suspect_who_is_not_in_the_cast_is_rejected(change):
    c = copy.deepcopy(GOOD)
    c["suspects"][0].update(change)
    assert any("gang table" in p for p in check_case.failures(c))


def test_the_first_five_are_still_in_the_cast():
    for s in GOOD["suspects"]:
        assert all(s[key] == PEOPLE[s["id"]][key] for key in ("name", *TRAITS))
    assert sorted(FIRST_FIVE) == sorted(s["id"] for s in GOOD["suspects"])
