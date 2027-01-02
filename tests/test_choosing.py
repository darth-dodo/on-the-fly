"""Code chooses the stops, the wrong routes and the facts behind the clues. All places here are invented, but for the last tests."""

import json
from collections import Counter
from pathlib import Path

import pytest
from onthefly.fairness import atlas, choosing
from onthefly.fairness.choosing import Clue

EUROPE = json.loads((Path(__file__).parents[1] / "evals/places.json").read_text(encoding="utf-8"))
QUESTIONS = {
    "water": {"asks": "What water does it lie on?"},
    "height": {"asks": "How high?", "same": 150, "apart": 300},
    "trams": {"asks": "Do trams run?", "one": True, "silent": ["no trams"]},
}


def place(name, **answers):
    """An answer is what is true, or a pair of what is true and what is known to be untrue."""
    said = {
        question: {"is": answer[0], "not": answer[1]}
        if isinstance(answer, tuple)
        else {"is": answer}
        for question, answer in answers.items()
    }
    return {"name": name, "country": f"Land of {name}", "answers": said}


def table(*places):
    return {"questions": QUESTIONS, "places": list(places)}


def leg(**changed):
    """Riverton: a river, high up, trams. Lowford shares the river, Highmoor the height, and neither has trams."""
    answers = {
        "Riverton": {"water": ["river"], "height": [2400], "trams": ["trams"]},
        "Lowford": {"water": ["river"], "height": [10], "trams": ["no trams"]},
        "Highmoor": {"water": ([], ["river"]), "height": [2300], "trams": ["no trams"]},
    }
    for name, answer in changed.items():
        answers[name] |= answer
    return table(*(place(name, **said) for name, said in answers.items()))


def to_riverton(places):
    return [found for found in choosing.fair_legs(places) if found[0]["name"] == "Riverton"]


@pytest.mark.parametrize(
    ("question", "value", "answer", "expected"),
    [
        ("water", "river", ["river", "lake"], True),
        ("water", "river", (["lake"], ["river"]), False),
        ("water", "river", ["lake"], None),  # nobody has said that there is no river
        ("trams", "trams", ["no trams"], False),  # only one answer can be true
        ("height", 2400, [2250], True),
        ("height", 2400, [2100], False),
        ("height", 2400, [2249], None),
        ("height", 2400, [2101], None),
    ],
)
def test_a_clue_fits_a_place_or_not_or_nobody_knows(question, value, answer, expected):
    somewhere = place("Somewhere", **{question: answer})
    assert choosing.fits(table(somewhere), somewhere, Clue(question, value)) is expected


def test_nothing_is_known_about_a_place_without_an_answer():
    nowhere = place("Nowhere")
    assert choosing.fits(table(nowhere), nowhere, Clue("water", "river")) is None


def test_each_wrong_route_fits_one_clue_and_the_third_question_has_none():
    [(_, one, other, first, second, third)] = to_riverton(leg())
    assert (one["name"], other["name"]) == ("Lowford", "Highmoor")
    assert (first, second) == ([Clue("water", "river")], [Clue("height", 2400)])
    assert third == ["trams"]


@pytest.mark.parametrize(
    "changed",
    [
        {"Highmoor": {"water": ["river"]}},  # it would fit both clues
        {"Highmoor": {"water": ["lake"]}},  # does it have a river too? A player may know
        {"Highmoor": {"height": [900]}},  # it would fit neither
        {"Lowford": {"height": [2350]}},  # it would fit both
        {"Lowford": {"trams": ["trams"]}},  # the third question would show the odd one out
        {"Riverton": {"trams": ["no trams"]}},  # all three have the same answer
    ],
)
def test_a_leg_that_is_not_fair_is_never_offered(changed):
    assert to_riverton(leg(**changed)) == []


def test_no_clue_is_about_something_that_is_missing():
    """'There are no trams' is a poor thing to hint at, and a player cannot see it."""
    there = place("There", trams=["no trams"])
    assert choosing.known(table(there), there, "trams", silent=False) == []
    assert choosing.known(table(there), there, "trams") == [Clue("trams", "no trams")]


def test_a_dull_question_rules_places_out_but_never_carries_a_clue():
    """How high a city lies is no story, but it may be the third fact."""
    riverton = place("Riverton", height=[2400])
    t = table(riverton)
    t["questions"]["height"] = {**t["questions"]["height"], "silent": "all"}
    assert choosing.known(t, riverton, "height", silent=False) == []
    assert choosing.known(t, riverton, "height") == [Clue("height", 2400)]


@pytest.mark.parametrize("dull", ["capital", "sea", "money", "language", "flag", "side", "size"])
def test_no_clue_of_the_world_is_about_what_fits_hundreds_of_places(dull):
    table = atlas.whole()
    assert dull in table["questions"]
    assert not [p["name"] for p in table["places"] if choosing.known(table, p, dull, silent=False)]


@pytest.mark.parametrize("city", ["berlin", "mumbai"])
def test_a_story_in_a_city_often_asks_for_a_fact_worth_telling(city):
    """`lively` questions come first half of the time, and few places answer them."""
    puzzles = [choosing.choose(atlas.some(city, seed=n), seed=n) for n in range(8)]
    asked = [{clue.question for leg in p.legs for clue in leg.clues} for p in puzzles if p]
    assert sum("tale" in questions for questions in asked) >= 2


@pytest.mark.parametrize("city", ["berlin", "mumbai"])
def test_a_story_in_a_city_may_tell_several_surprising_stories_but_none_twice(city):
    """Any other question comes once in a puzzle. A surprising story is a new one each time, so it may come again."""
    puzzles = [choosing.choose(atlas.some(city, seed=n), seed=n) for n in range(8)]
    clues = [[clue for leg in p.legs for clue in leg.clues] for p in puzzles if p]
    assert all(len(set(asked)) == len(asked) for asked in clues)
    others = [[c.question for c in asked if c.question != "tale"] for asked in clues]
    assert all(len(set(asked)) == len(asked) for asked in others)
    assert sum([c.question for c in asked].count("tale") >= 2 for asked in clues) >= 3


def test_a_table_that_is_too_small_gives_no_puzzle_and_says_what_is_missing():
    small = leg(Highmoor={"water": ["lake"]})
    assert choosing.choose(small, seed=1) is None
    assert ("Highmoor", "water") in choosing.missing(small)


@pytest.mark.parametrize("seed", range(10))
def test_a_puzzle_from_the_real_table_is_fair(seed):
    """Checked here once more in other words, so that a mistake in the code cannot hide."""
    puzzle = choosing.choose(EUROPE, seed)
    places = {p["name"]: p for p in EUROPE["places"]}
    used = [puzzle.start, *(name for leg in puzzle.legs for name in (leg.stop, *leg.routes))]
    assert len(set(used)) == len(used) == 13
    asked = [clue.question for leg in puzzle.legs for clue in leg.clues]
    assert len(set(asked)) == 8
    assert len({leg.third for leg in puzzle.legs}) == 4
    stops = [puzzle.start, *(leg.stop for leg in puzzle.legs)]
    assert len({places[name]["country"] for name in stops}) >= 3
    for leg in puzzle.legs:
        assert leg.third not in {clue.question for clue in leg.clues}
        grid = [
            [choosing.fits(EUROPE, places[name], clue) for clue in leg.clues]
            for name in (leg.stop, *leg.routes)
        ]
        assert grid == [[True, True], [True, False], [False, True]]
        for name in (leg.stop, *leg.routes):  # the board can show all three answers
            assert {leg.third, *(clue.question for clue in leg.clues)} <= places[name][
                "answers"
            ].keys()


def test_the_same_seed_gives_the_same_puzzle():
    assert choosing.choose(EUROPE, 3) == choosing.choose(EUROPE, 3)


def test_every_answer_in_the_table_has_a_short_fact_and_a_source():
    for one in EUROPE["places"]:
        for question, answer in one["answers"].items():
            assert question in EUROPE["questions"]
            assert answer["url"].startswith("https://en.wikipedia.org/wiki/")
            assert 0 < len(answer["fact"].split()) <= 10


def test_a_question_can_compare_how_many_times_as_many():
    """90,000 people and 130,000 are alike, and so are 1.4 million and 2 million. A gap in people cannot say both."""
    size = {"questions": {"size": {"asks": "How many?", "ratio": True, "same": 1.5, "apart": 3}}}
    fits = [
        choosing.fits(size, place("There", size=[people]), Clue("size", 100_000))
        for people in (90_000, 140_000, 200_000, 290_000, 400_000, 20_000)
    ]
    assert fits == [True, True, None, None, False, False]


def test_every_route_shows_its_facts_in_the_same_order():
    places = leg()
    for p in places["places"]:
        for question, answer in p["answers"].items():
            answer["fact"] = f"{question} of {p['name']}"
    chosen = choosing.Leg(
        "Riverton",
        ("Lowford", "Highmoor"),
        (Clue("water", "river"), Clue("height", 2400)),
        "trams",
    )
    stop, one, other = choosing.board(places, chosen)
    assert stop == {
        "name": "Riverton",
        "country": "Land of Riverton",
        "facts": ["water of Riverton", "height of Riverton", "trams of Riverton"],
    }
    assert one["facts"] == ["water of Lowford", "height of Lowford", "trams of Lowford"]
    assert one["wrongLine"] == (
        "One clue fits: water of Lowford. The other one does not: height of Lowford."
    )
    assert other["wrongLine"] == (
        "One clue fits: height of Highmoor. The other one does not: water of Highmoor."
    )


def test_no_question_is_in_nearly_every_puzzle():
    """It was so with 11 questions: metro, trams, union and money were in all of 50 puzzles."""
    asked = Counter(
        question
        for seed in range(20)
        for question in {
            c.question for leg in choosing.choose(EUROPE, seed).legs for c in leg.clues
        }
    )
    assert len(asked) >= 15
    assert max(asked.values()) < 20


def test_a_case_begins_where_the_player_wants():
    for name in ("Porto", "Vienna"):
        puzzle = choosing.choose(EUROPE, 3, starts=[name], start=name)
        assert puzzle.start == name
        assert name not in {one for leg in puzzle.legs for one in (leg.stop, *leg.routes)}


def test_a_case_begins_where_none_did_or_where_it_is_longest_ago():
    first = choosing.choose(EUROPE, 3)
    assert choosing.choose(EUROPE, 3, starts=[first.start]).start != first.start
    names = [p["name"] for p in EUROPE["places"]]
    for seed in range(5):
        puzzle = choosing.choose(EUROPE, seed, starts=names)
        in_legs = {name for leg in puzzle.legs for name in (leg.stop, *leg.routes)}
        free = [
            name
            for name in names
            if name not in in_legs and choosing.travels(EUROPE, name, puzzle.legs)
        ]
        assert puzzle.start == free[0]
