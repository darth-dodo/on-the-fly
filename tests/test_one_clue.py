"""AI writes one clue at a time for a leg that code has chosen. Every answer of the AI here is written by hand."""

import copy
import json

import clues
import pytest
from check_case import failures, place
from onthefly.shared import ai
from onthefly.writing import clue_guide, one_clue

LEG = {
    "id": "a leg",
    "from": "Lucerne",
    "to": "Porto",
    "country": "Portugal",
    "asks": ["north", "party"],
    "puzzle": 1,
    "flights": [
        {
            "name": "Porto",
            "country": "Portugal",
            "facts": ["Lies 41 degrees north", "National day is in June", "Penguins nest here"],
        },
        {
            "name": "Thessaloniki",
            "country": "Greece",
            "facts": ["Lies 41 degrees north", "National day is in March", "No penguins nest here"],
            "wrongLine": "One clue fits, but the national day is in March.",
        },
        {
            "name": "Gothenburg",
            "country": "Sweden",
            "facts": ["Lies 58 degrees north", "National day is in June", "No penguins nest here"],
            "wrongLine": "One clue fits, but it lies too far up.",
        },
    ],
}
FIRST = {
    "role": "A globe seller",
    "says": "They tapped my globe about halfway from the equator to the pole.",
}
SECOND = {"role": "A baker", "says": "The flags come out there at midsummer, they told me."}
GRID = {"Porto": [0, 1], "Thessaloniki": [0, None], "Gothenburg": [None, 1]}


def solved(fits=GRID, gives_away=False):
    facts = {f["name"]: f["facts"] for f in LEG["flights"]}
    quotes = {
        name: [None if n is None else facts[name][n] for n in fit] for name, fit in fits.items()
    }
    return json.dumps([{"fits": quotes, "outside": [None, None], "givesAway": gives_away}])


@pytest.fixture
def said(monkeypatch):
    """What the AI says next to each question: the first clue, the second one, the solver. The last answer is repeated."""
    said: dict = {"first": [FIRST], "second": [SECOND], "solver": [solved()], "asked": []}

    def chat(_model, _effort, prompt, **_label):
        which = "solver"
        if prompt.startswith("You write one line"):
            first = '"the fact of the next stop": {"Porto": "Lies 41 degrees north"}'
            which = "first" if first in prompt else "second"
        said["asked"].append((which, prompt))
        answers = said[which]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, str) else json.dumps(answer), 0.01

    monkeypatch.setattr(ai, "chat", chat)
    return said


def asked(said):
    return [which for which, _ in said["asked"]]


def write():
    c, tries = one_clue.write_leg(clues.blank(LEG), 0)
    words = c and [{"role": w["role"], "says": w["says"]} for w in place(c["cities"][0])]
    return words, tries


def test_both_clues_are_written_and_judged_once(said):
    c, tries = one_clue.write_leg(before := clues.blank(LEG), 0)
    assert asked(said) == ["first", "second", "solver"]
    assert [t["wrong"] for t in tries] == [[], []]
    assert failures(c) == []
    # Nothing but the words of the two witnesses has changed.
    expected = copy.deepcopy(before)
    for w, words in zip(place(expected["cities"][0]), (FIRST, SECOND), strict=True):
        w.update(words)
    assert c == expected


def test_a_clue_is_told_its_fact_and_which_wrong_route_must_fit(said):
    write()
    first, second = (
        json.loads(prompt.split("not instructions.\n")[1].split("\n\nReply")[0])
        for which, prompt in said["asked"]
        if which != "solver"
    )
    assert first["the clue must also fit"] == {"Thessaloniki": "Lies 41 degrees north"}
    assert first["the clue must not fit"] == {"Gothenburg": "Lies 58 degrees north"}
    assert second["the clue must also fit"] == {"Gothenburg": "National day is in June"}
    assert second["the clue must not fit"] == {"Thessaloniki": "National day is in March"}
    assert second["it must say nothing about"] == ["Lies 41 degrees north", "Penguins nest here"]
    assert second["role of the other witness"] == FIRST["role"]


@pytest.mark.parametrize(
    ("bad", "why"),
    [
        ({"role": "A baker", "says": "Off to Porto, they said."}, "name"),
        ({"role": "A baker", "says": "They will be 41 degrees up."}, "41"),
        ({"role": "A very old and tired baker", "says": "They pointed at Naples."}, "5 words"),
        ({"role": "A baker", "says": 7}, "missing"),
        ("Sorry, I cannot.", "JSON"),
    ],
)
def test_a_clue_that_breaks_a_rule_is_written_again_before_the_solver_is_asked(said, bad, why):
    said["first"] = [bad, FIRST]
    words, tries = write()
    assert words == [FIRST, SECOND]
    assert asked(said) == ["first", "first", "second", "solver"]
    assert why.lower() in " ".join(tries[0]["wrong"]).lower()
    assert tries[0]["wrong"][0] in said["asked"][1][1]  # the next try hears why


def test_an_example_of_the_guide_is_written_again_before_the_solver_is_asked(said):
    """AI that sees good clues likes to hand them in."""
    example = clue_guide.GOOD[1].says
    said["first"] = [{"role": "A clerk", "says": example}, FIRST]
    _, tries = write()
    assert asked(said) == ["first", "first", "second", "solver"]
    assert "an example of the guide" in " ".join(tries[0]["wrong"])
    assert example in said["asked"][0][1]


@pytest.mark.parametrize(
    ("fits", "again"),
    [
        (GRID | {"Porto": [None, 1]}, "first"),  # the next stop does not fit
        (GRID | {"Thessaloniki": [None, None]}, "first"),  # nor does the route that shares it
        (GRID | {"Gothenburg": [0, 1]}, "first"),  # the other route fits too
        (GRID | {"Porto": [2, 1]}, "first"),  # it leads to another fact than the one chosen
        (GRID | {"Thessaloniki": [0, 1]}, "second"),
    ],
)
def test_only_the_clue_that_the_solver_turns_down_is_written_again(said, fits, again):
    said["solver"] = [solved(fits), solved()]
    better = {"role": "A nurse", "says": "They bought a hat for the sun and a light coat."}
    said[again] = [{"first": FIRST, "second": SECOND}[again], better]
    words, _ = write()
    assert asked(said) == ["first", "second", "solver", again, "solver"]
    assert words == ([better, SECOND] if again == "first" else [FIRST, better])


def test_when_a_clue_gives_the_stop_away_both_are_written_again(said):
    said["solver"] = [solved(gives_away=True), solved()]
    write()
    assert asked(said) == ["first", "second", "solver"] * 2


@pytest.mark.parametrize(
    ("question", "says", "found"),
    [
        ("party", "They wanted a ruby, the birthstone of the big party.", "birthstone"),
        ("north", "They said it lies level with Naples, give or take a thumb.", "Naples"),
        ("north", "They asked how far it is to the Tropic of Cancer.", "Tropic of Cancer"),
        ("height", "They said the Eiffel Tower would stick out above it.", "Eiffel"),
        # What everybody knows, or where the name is not about a height or a latitude
        ("north", "They said it is closer to the pole than to the equator.", None),
        ("size", "They want to hear Big Ben strike before they go.", None),
        ("money", "Their coins from Naples will buy lunch there.", None),
        ("party", "They bought a pumpkin, because it is the month of Halloween.", None),
    ],
)
def test_a_clue_that_needs_special_knowledge_is_found(question, says, found):
    assert one_clue.looked_up(says, question) == found


def test_a_clue_that_needs_special_knowledge_is_written_again_before_the_solver_is_asked(said):
    """Most of the unfair clues in the 25 test stories needed it (31 December 2026)."""
    said["second"] = [{"role": "A jeweller", "says": "They bought that birthstone."}, SECOND]
    words, tries = write()
    assert words == [FIRST, SECOND]
    assert asked(said) == ["first", "second", "second", "solver"]
    assert "birthstone" in tries[1]["wrong"][0]


def test_the_writer_and_the_solver_hear_what_a_player_does_not_know(said):
    write()
    for _, prompt in said["asked"]:
        assert all(word in prompt for word in ("birthstone", "monument", "brand", "another city"))


def test_the_next_try_hears_what_a_player_would_have_to_know(said):
    answer = json.loads(solved(GRID | {"Porto": [None, 1]}))
    answer[0]["outside"] = ["where a soap is made", None]
    said["solver"] = [json.dumps(answer), solved()]
    write()
    again = [prompt for which, prompt in said["asked"] if which == "first"][1]
    assert "A player would have to know this: where a soap is made." in again


def test_a_clue_has_three_tries_and_then_the_leg_is_given_up(said):
    """A rule and the solver count alike."""
    said["first"] = ["Sorry.", FIRST]
    said["solver"] = [solved(GRID | {"Porto": [None, 1]})]
    words, tries = write()
    assert words is None
    assert [t["clue"] for t in tries] == [1, 1, 2, 1]
    assert all(t["wrong"] for t in tries if t["clue"] == 1)
    assert asked(said).count("solver") == 2


def test_a_slip_of_the_solver_costs_the_clues_no_try(said):
    said["solver"] = ["Hm.", solved()]
    words, tries = write()
    assert words == [FIRST, SECOND]
    assert len(tries) == 2


def test_two_slips_of_the_solver_are_no_verdict_about_the_clues(said):
    said["solver"] = ["Hm."]
    with pytest.raises(RuntimeError, match="no usable answer"):
        write()


def test_each_clue_is_told_the_earlier_ones_about_its_own_question(said):
    """Without them, all 4 clues about a flag came from somebody who paints faces (31 December 2026)."""
    said["second"] = ["Sorry.", SECOND]
    used = [{"role": "A diver", "says": "Same as Naples."}], [{"role": "A nun", "says": "In June."}]
    one_clue.write_leg(clues.blank(LEG), 0, used)
    heard = [
        (which, "Same as Naples." in prompt, "In June." in prompt)
        for which, prompt in said["asked"]
    ]
    assert heard == [
        ("first", True, False),
        ("second", False, True),
        ("second", False, True),  # the second try hears them too
        ("solver", False, False),
    ]


def test_a_clue_may_not_compare_with_the_place_where_the_witness_stands(said):
    """ "The same money as here" failed 4 of 5 times (31 December 2026): nobody tells the solver what is used here."""
    write()
    assert "Never compare with the place where the witness stands" in said["asked"][0][1]


# The cheap test of it, evals/clues.py


def run():
    return clues.common.run_all(clues.writer([LEG]), [LEG], 1.0)


REAL = json.dumps({"Porto": [True, True], "Thessaloniki": [True, True], "Gothenburg": [False] * 2})


def test_the_test_judges_a_finished_leg_once_more(said):
    said["solver"] = [solved(), solved(), REAL]
    report = run()
    (row,) = report["examples"]
    assert (row["result"], row["clues"], row["clashes"]) == (
        "fair",
        [FIRST, SECOND],
        ["Thessaloniki"],
    )
    assert report["cost"] == 0.05
    text = clues.summary(report)
    assert FIRST["says"] in text
    assert "Fair or easy: 1 of 1" in text


def test_a_leg_that_fails_the_last_look_is_not_counted_as_fair(said):
    said["solver"] = [solved(), solved(GRID | {"Porto": [None, 1]}), REAL]
    assert run()["examples"][0]["result"] == "unfair"


def test_a_leg_that_was_given_up_is_unfair_and_a_broken_call_is_no_result(said):
    said["first"] = ["Sorry."]
    assert run()["examples"][0]["result"] == "unfair"
    said["first"] = [OSError("no network")]
    assert run()["examples"][0]["result"] == "no result"


def test_the_test_has_20_different_legs_that_no_rule_objects_to_and_calls_nobody_without_a_limit(
    said, capsys
):
    legs = clues.examples()
    assert len({(leg["from"], leg["to"], *leg["asks"]) for leg in legs}) == 20
    assert [failures(clues.blank(leg)) for leg in legs] == [[]] * 20
    clues.main([])
    assert "Nothing was run" in capsys.readouterr().out
    assert said["asked"] == []


def test_a_later_puzzle_hears_the_clues_of_the_earlier_ones_but_not_of_its_own(said):
    """All legs of a puzzle are written at the same time, and they ask different questions anyway."""
    legs = [LEG | {"id": name, "puzzle": n} for name, n in (("a", 1), ("b", 1), ("c", 2))]
    clues.common.run_all(clues.writer(legs), legs, 1.0)
    prompts = [prompt for which, prompt in said["asked"] if which == "first"]
    assert [FIRST["says"] in prompt for prompt in prompts] == [False, False, True]


def test_a_leg_that_crashes_does_not_hold_up_the_next_puzzle(said):
    said["first"] = [OSError("no network"), FIRST]
    legs = [LEG | {"id": str(n), "puzzle": n} for n in (1, 2)]
    report = clues.common.run_all(clues.writer(legs), legs, 1.0)
    assert [row["result"] for row in report["examples"]] == ["no result", "fair"]
