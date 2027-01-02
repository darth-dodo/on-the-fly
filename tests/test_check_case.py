import copy
import re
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
    ["case.js", "case-2.js", "cases/1798374116488.json", *GENERATED],
)
def test_saved_cases_pass(name):
    assert check_case.failures(check_case.load(GAME / name)) == []


@pytest.mark.parametrize("name", ["case.js", "case-2.js", *GENERATED, "cases/1798374116488.json"])
def test_witnesses_of_the_public_cases_differ_and_suit_any_day(name):
    """A world tour can last until Sunday, a chase inside one city ends on the Tuesday it began. "On Sundays" is fine."""
    c = check_case.load(GAME / name)
    one_day = c["startHour"] * 60 + c["hoursAllowed"] * c.get("unitMinutes", 60) < 24 * 60
    days = rf"\b(mon|{'' if one_day else 'tues|'}wednes|thurs|fri|satur|sun)day\b"
    for city in c["cities"]:
        roles = [w["role"].lower() for w in city["witnesses"]]
        assert len(set(roles)) == 3, roles
        for said in [city["arrival"], *roles, *(w["says"] for w in city["witnesses"])]:
            assert not re.search(days, said, re.I), said


def right_flight(c, leg=0):
    return next(f for f in c["cities"][leg]["flights"] if f["to"] == c["cities"][leg + 1]["id"])


def decoy(c, leg=0):
    return next(f for f in c["cities"][leg]["flights"] if f["to"] != c["cities"][leg + 1]["id"])


def one_way(city, following):
    """The hours a player sees. Those of a wrong route are stored there and back."""
    return [f["hours"] / (1 if f["to"] == following["id"] else 2) for f in city["flights"]]


def ranks(c):
    """Where the right route stands by hours on each leg: 0 is the shortest, 2 the longest."""
    found = []
    for city, following in check_case.legs(c):
        right = next(f["hours"] for f in city["flights"] if f["to"] == following["id"])
        found.append(sum(hours < right for hours in one_way(city, following)))
    return found


def test_the_hours_of_the_public_cases_do_not_give_the_right_route_away():
    files = [GAME / "case.js", GAME / "case-2.js", *(GAME / "cases").glob("*.json")]
    cases = [check_case.load(file) for file in files]
    found = [rank for c in cases for rank in ranks(c)]
    # A third each, with room for older cases that are made public later.
    assert all(1 / 4 <= found.count(rank) / len(found) <= 5 / 12 for rank in range(3)), found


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
    "three short facts": lambda c: right_flight(c).update(facts=["Only one"]),
    "no clue repeats a fact": lambda c: right_flight(c)["facts"].append(
        " ".join(clue(c, "place")["says"].split()[-4:])
    ),
    "no clue or fact is about time zones": lambda c: right_flight(c)["facts"].__setitem__(
        2, "Standard time: 2 hours ahead of London"
    ),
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


@pytest.mark.parametrize(
    "facts",
    [
        *(None, "abc", ["One", "Two"], ["a", "b", "c", "d"], ["Same", "Same", "Other"]),
        *(["Fine", "Good", 7], ["word " * 14, "b", "c"]),
    ],
)
def test_facts_that_a_player_cannot_use_are_refused(case, facts):
    right_flight(case).update(facts=facts)
    assert any(line.startswith("three short facts") for line in check_case.failures(case))


def test_all_routes_without_three_facts_are_named_at_once(case):
    """nod gets two repairs, so it must not hear about one route at a time."""
    flights = [f for city in case["cities"] for f in city["flights"]]
    for f in flights:
        f["facts"] = ["One", "Two"]
    [found] = [x for x in check_case.failures(case) if x.startswith("three short facts")]
    assert all(f["name"] in found for f in flights)


@pytest.mark.parametrize(
    ("says", "caught"),
    [
        ("They asked for the U2.", True),
        ("They packed for the mountains.", True),  # the fact says mountain
        ("They packed for thin air.", False),
        ("They came up to my shop.", False),
        ("That's 40 rupees, I said.", False),
        ("They paid, but it\u2019s 10 more.", False),
    ],
)
def test_a_clue_may_not_share_a_telling_word_with_a_fact(case, says, caught):
    right_flight(case).update(facts=["High on a mountain", "A shop at every corner up there"])
    clue(case, "place").update(says=says)
    found = [x for x in check_case.failures(case) if x.startswith("no clue repeats a fact")]
    assert bool(found) is caught


@pytest.mark.parametrize(
    ("words", "caught"),
    [
        ("Clocks are ten hours behind Greenwich", True),
        ("Keeps the time zone of Paris", True),
        ("Three hours ahead of us, they said.", True),
        ("They asked for something against jet lag.", True),
        # Time that is no sum
        ("The clocks show the same time all year", False),
        ("The Sun does not set in June", False),
        ("The train was two hours behind schedule.", False),
        ("They wound up an old clock.", False),
    ],
)
def test_no_clue_and_no_fact_asks_for_a_sum_with_time_zones(case, words, caught):
    told = copy.deepcopy(case)
    clue(told, "place").update(says=words)
    right_flight(case)["facts"][2] = words
    for c in (case, told):
        found = [x for x in check_case.failures(c) if x.startswith("no clue or fact is about time")]
        assert bool(found) is caught


@pytest.mark.parametrize(
    ("fact", "caught"),
    [
        ("Trams run through the streets", True),
        ("Has no metro", True),
        ("Trains of U-Bahn line U6 stop here", True),
        ("Nearest trains run on the Western Line", True),
        ("Trains stop both above and below the street", True),
        ("Captured spies were once exchanged on its bridge", False),
        ("Its harbour lies on the western shore", False),
        ("Once a railway station, now full of paintings", False),
    ],
)
def test_no_fact_is_about_trams_or_train_lines(case, fact, caught):
    """They are in every guidebook, and nobody tells a friend about them."""
    right_flight(case)["facts"][2] = fact
    found = [x for x in check_case.failures(case) if "trams or train lines" in x]
    assert bool(found) is caught


def test_a_witness_may_drive_a_tram(case):
    clue(case, "place").update(role="Tram driver", says="They waved at my tram. It waved back.")
    assert not [x for x in check_case.failures(case) if "trams or train lines" in x]


@pytest.mark.parametrize("key", ["briefing", "lose", "wrongWarrant"])
def test_texts_do_not_name_the_thief(case, key):
    case[key] = f"Look for {check_case.thief(case)['name']}. You know them."
    assert any("mentions the thief" in line for line in check_case.failures(case))


@pytest.mark.parametrize("key", ["win", "lose", "wrongWarrant"])
def test_an_ending_assumes_no_gender(case, key):
    case[key] = "You arrest the wrong man, and he complains."
    assert any(f"{key}: 'man' assumes a gender" in line for line in check_case.failures(case))
    case[key] = "You arrest the wrong person, and they complain to the manager."
    assert check_case.failures(case) == []


def test_a_line_about_a_suspect_assumes_no_gender(case):
    case["suspects"][0]["blurb"] = "Never takes Her gloves off."
    assert any("'Her' assumes a gender" in line for line in check_case.failures(case))


@pytest.mark.parametrize("name", ["Zagreb Airport", "Sofia International", "aéroport de Lyon"])
def test_a_route_is_not_named_after_an_airport(case, name):
    wrong = next(f for f in case["cities"][0]["flights"] if "wrongLine" in f)
    wrong["name"] = name
    assert any(f"{name} is named after an airport" in line for line in check_case.failures(case))
    for city in case["cities"]:
        city["country"] = "Berlin"
    assert not any("named after an airport" in line for line in check_case.failures(case))


def test_no_route_of_a_public_case_is_named_after_an_airport():
    files = [GAME / "case.js", GAME / "case-2.js", *(GAME / "cases").glob("*.json")]
    for c in map(check_case.load, files):
        for f in [f for city in c["cities"] for f in city["flights"]]:
            assert not check_case.AIRPORT.search(f["name"]), f"{c['title']}: {f['name']}"


def test_no_suspect_and_no_ending_of_a_public_case_assumes_a_gender():
    files = [GAME / "case.js", GAME / "case-2.js", *(GAME / "cases").glob("*.json")]
    for c in map(check_case.load, files):
        for said in [c["win"], c["lose"], c["wrongWarrant"], *(s["blurb"] for s in c["suspects"])]:
            assert not check_case.GENDER.search(said), f"{c['title']}: {said}"
    assert not [
        s["blurb"] for s in check_case.PEOPLE.values() if check_case.GENDER.search(s["blurb"])
    ]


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


def test_a_real_case_written_by_hand_has_a_year_a_source_and_never_claims_to_be_behind_the_story():
    told = [
        c
        for c in map(check_case.load, (GAME / "cases").glob("*.json"))
        if (c.get("real") or {}).get("like")
    ]
    assert told
    assert len({c["real"]["url"] for c in told}) == len(told), "two stories tell the same one"
    for real in (c["real"] for c in told):
        assert real["like"] in ("case", "mystery")
        assert int(re.findall(r"\d{3,4}", real["title"])[-1]) <= 1927, real["title"]
        assert real["url"].startswith("https://en.wikipedia.org/wiki/")
        assert len(real["text"].split()) <= 70, real["title"]
        assert not re.search("[\u2013\u2014]", real["title"] + real["text"])
