"""The late answer, the liar and the classic: planned by our code, and proved again on what nod wrote."""

import copy
import json

import check_case
import pytest
import twists
from cast import PEOPLE
from check_case import TRAITS, TWISTS
from onthefly.catalogue import cases
from onthefly.fairness import solving
from onthefly.orders import book
from onthefly.shared import settings
from onthefly.writing import briefing, checks, planning
from test_server import GOOD, ORDER, answers, fresh, write  # noqa: F401 (fresh keeps tests offline)

FIRST_FIVE = ["ines", "bruno", "odette", "casper", "mina"]  # in every case before there was a cast
SUSPECTS = [PEOPLE[name] for name in FIRST_FIVE]


def wrong(suspect, clues):
    return [i for i, (trait, value) in enumerate(clues) if suspect[trait] != value]


def plan(thief, twist):
    return {**twists.plan_case(SUSPECTS, thief, twist), "suspects": FIRST_FIVE}


def draft(plan):
    """What nod would save for this plan: only its own fields, so no twist and no lie."""
    c = copy.deepcopy(GOOD)
    if "suspects" in plan:  # then the game adds them, and nod leaves them out
        del c["suspects"]
    c.update(thief=plan["thief"], win="The bag is found, and nobody spills a drop.")
    for city, (trait, value) in zip(c["cities"], plan["clues"], strict=True):
        (w,) = check_case.person(city)
        w.update(trait=trait, says=f"I noticed the {value}{' hair' if trait == 'hair' else ''}.")
    for w in check_case.place(c["cities"][4]):
        w["says"] = "They are close by."
    return c


def checked(plan, change=lambda _: None):
    c = draft(plan)
    change(c)
    return c, checks.problems_with(c, {}, plan)


@pytest.fixture(autouse=True)
def solved(monkeypatch):
    monkeypatch.setattr(solving, "solve", answers)


@pytest.mark.parametrize("twist", TWISTS)
@pytest.mark.parametrize("thief", FIRST_FIVE)
def test_every_thief_and_twist_has_fair_clues(thief, twist):
    guilty = next(s for s in SUSPECTS if s["id"] == thief)
    plans = list(twists.fair_plans(SUSPECTS, guilty, twist))
    assert plans
    for clues in plans:  # proved here once more, in other words
        left = [[s["id"] for s in SUSPECTS if not wrong(s, clues[:n])] for n in range(6)]
        if twist == "liar":
            one_lie = [(s["id"], *wrong(s, clues)) for s in SUSPECTS if len(wrong(s, clues)) == 1]
            assert [pair[0] for pair in one_lie] == [thief]
            assert left[5] == []
            trait, value = clues[one_lie[0][1]]
            assert value in [s[trait] for s in SUSPECTS]
        elif twist == "late":
            assert len(left[4]) >= 2
            assert left[5] == [thief]
        else:
            assert left[4] == [thief]
        # A second true clue at the last stop leaves the same single answer.
        for extra in (*clues, *((t, guilty[t]) for t in TRAITS)):
            if guilty[extra[0]] == extra[1]:
                mistakes = [len(wrong(s, (*clues, extra))) for s in SUSPECTS]
                assert mistakes.count(int(twist == "liar")) == 1
                assert twist != "liar" or 0 not in mistakes
    made = plan(thief, twist)
    assert (made["twist"], made["thief"]) == (twist, thief)
    c, problems = checked(made)
    assert problems == []
    assert len(check_case.liars(c)) == (twist == "liar")


@pytest.mark.parametrize("thief", FIRST_FIVE)
def test_the_lie_varies(thief):
    guilty = next(s for s in SUSPECTS if s["id"] == thief)
    lies = set()
    for _ in range(60):
        clues = plan(thief, "liar")["clues"]
        lies |= {(stop, clues[stop][0]) for stop in wrong(guilty, clues)}
        assert len(dict(clues)) >= 3
    assert len({stop for stop, _ in lies}) >= 3
    assert len({trait for _, trait in lies}) >= 3


def test_an_impossible_twist_gives_way_to_one_that_works():
    # Suspect 0 shares hair with 1 and a hobby with 2. No other value is shared, so there is nothing to lie about.
    traits = ["aa00", "a111", "2a22", "3333", "4444"]
    line_up = [{"id": str(n), **dict(zip(TRAITS, v, strict=True))} for n, v in enumerate(traits)]
    assert list(twists.fair_plans(line_up, line_up[0], "liar")) == []
    assert twists.plan_case(line_up, "0", "liar")["twist"] == "classic"
    with pytest.raises(ValueError, match="no fair clues"):
        twists.plan_case(line_up, "3", "liar")


# ---------- A draft that breaks its twist ----------


def rejected(twist, clues, thief="ines", lie_at=None):
    """The case as the checker alone sees it, for example on the command line."""
    c = draft({"thief": thief, "clues": clues})
    c["twist"] = twist
    if lie_at is not None:
        check_case.person(c["cities"][lie_at])[0]["lie"] = clues[lie_at][1]
    return " ".join(check_case.failures(c))


SILVER, CHESS = ["hair", "silver"], ["hobby", "chess"]
PICKLES, GLOVES = ["food", "pickles"], ["accessory", "green gloves"]


def test_a_liar_that_cannot_be_proved_is_rejected():
    # Ines with a false scarf, or Casper with false pickles: nobody can tell.
    two = rejected("liar", [SILVER, PICKLES, SILVER, ["accessory", "red scarf"], SILVER], lie_at=3)
    assert "together leave: ines, casper" in two
    # Every clue fits Odette, so no player could notice a lie.
    none = rejected("liar", [PICKLES, GLOVES, PICKLES, ["hobby", "opera"], PICKLES], lie_at=3)
    assert "nobody seems to lie" in none
    assert "one witness lies" in rejected("liar", [SILVER, CHESS, PICKLES, GLOVES, SILVER])
    assert "one witness lies" in rejected(
        "classic", [SILVER, CHESS, PICKLES, ["accessory", "red scarf"], SILVER], lie_at=3
    )


def test_a_late_answer_that_is_settled_early_or_never_is_rejected():
    assert "before the last city" in rejected("late", [PICKLES, GLOVES, SILVER, PICKLES, CHESS])
    assert "together leave: ines, odette" in rejected(
        "late", [PICKLES, GLOVES, PICKLES, GLOVES, PICKLES]
    )
    assert not rejected("late", [PICKLES, GLOVES, PICKLES, GLOVES, CHESS])


LIAR = {
    "twist": "liar",
    "thief": "ines",
    "suspects": FIRST_FIVE,
    "clues": [SILVER, PICKLES, ["accessory", "red scarf"], CHESS, GLOVES],
}


@pytest.mark.parametrize(
    ("key", "text"),
    [
        ("win", "They still wear the red scarf."),
        ("briefing", "Not everyone tells the truth. Good luck."),
        ("lose", "Somebody lied to you."),
    ],
)
def test_no_text_contradicts_or_reveals_the_liar(key, text):
    _, problems = checked(LIAR, lambda c: c.update({key: text}))
    assert any(key in p for p in problems)


def test_only_person_clues_talk_about_the_thief():
    def also(c):
        check_case.place(c["cities"][1])[0]["says"] = "They asked for pickles and an operator."

    _, problems = checked(LIAR, also)
    assert any("only person clues may mention pickles" in p for p in problems)
    _, problems = checked(
        LIAR,
        lambda c: check_case.person(c["cities"][0])[0].update(says="Silver hair, plays chess."),
    )
    assert any("mentions chess" in p for p in problems)


def says(kind, text, stop=0):
    return lambda c: next(w for w in c["cities"][stop]["witnesses"] if w["kind"] == kind).update(
        says=text
    )


CLASSIC = {
    "twist": "classic",
    "thief": "ines",
    "suspects": FIRST_FIVE,
    "clues": [SILVER, PICKLES, GLOVES, CHESS, SILVER],
}


def test_in_a_classic_nobody_contradicts_the_thiefs_file():
    _, problems = checked(CLASSIC, says("place", "They asked for extra chillies."))
    assert any("only person clues may mention chillies" in p for p in problems)


@pytest.mark.parametrize(
    ("food", "says_"), [("pastries", "They ordered a pastry."), ("pickles", "Just one pickle.")]
)
def test_one_of_a_food_points_to_who_likes_it_as_well(food, says_):
    case = {"suspects": [{"hair": "red", "hobby": "chess", "food": food, "accessory": "bow tie"}]}
    assert check_case.hints(case, says_) == food
    assert not check_case.hints(case, says_, [food])
    _, problems = checked(CLASSIC, says("place", "They asked for extra pickles."))
    assert problems == []


def test_a_hair_clue_is_about_hair():
    for text in ("They paid with a silver coin.", "A silver coin. Nice hair."):
        _, problems = checked(LIAR, says("person", text))
        assert any("does not mention silver hair" in p for p in problems)
    for text in ("Silver-haired and in a hurry.", "Their hair shone like a silver coin."):
        assert checked(LIAR, says("person", text))[1] == []


def test_harmless_words_cost_no_repair():
    def harmless(c):
        c["briefing"] = "The black compass is gone. It was last seen lying on a counter."
        c["win"] = "The compass lies safely in its case, and the truth is out."
        says("person", "Pickles, paid for with a silver coin.", 1)(c)

    black = {**LIAR, "clues": [["hair", "black"], PICKLES, GLOVES, CHESS, GLOVES]}
    assert checked(black, harmless)[1] == []
    _, problems = checked(black, lambda c: c.update(win="Their black hair gave it away."))
    assert any("win mentions what the liar said" in p for p in problems)


def test_a_colour_that_is_not_about_hair_is_no_clue():
    assert checked(LIAR, lambda c: c.update(briefing="A silver compass is gone. Find it."))[1] == []
    _, problems = checked(
        LIAR, lambda c: c.update(lose="Somewhere, silver hair blows in the wind.")
    )
    assert any("lose mentions the thief: silver hair" in p for p in problems)
    text = "Pickles, a black coffee, and they went red."
    assert checked(LIAR, says("person", text, 1))[1] == []
    for text in ("Pickles, and lovely black curls.", "Pickles. Their hair was black."):
        _, problems = checked(LIAR, says("person", text, 1))
        assert any("mentions black hair" in p for p in problems)


@pytest.mark.parametrize("twist", ["LIAR", "CLASSIC"])
def test_nobody_in_the_story_talks_about_lying(twist):
    def arrival(c):
        c["cities"][1]["arrival"] = "You land, and somebody is lying."

    def role(c):
        check_case.place(c["cities"][1])[0]["role"] = "liar"

    for change in (
        says("place", "Do not trust the others, one of them lied to you."),
        arrival,
        role,
    ):
        _, problems = checked(globals()[twist], change)
        assert any("nobody may say who lies" in p for p in problems)


def test_nobody_lies_about_places():
    c, _ = checked(LIAR)
    lie = check_case.liars(c)[0].pop("lie")
    check_case.place(c["cities"][0])[0].update(lie=lie, trait="accessory")
    assert any("nobody lies about places" in p for p in check_case.failures(c))


def test_sentences_that_do_not_follow_the_plan_go_back_to_nod():
    def honest(c):  # nod "repairs" the lie
        check_case.person(c["cities"][2])[0].update(says="Those green gloves again.")

    _, problems = checked(LIAR, honest)
    assert any("does not mention red scarf" in p for p in problems)
    _, problems = checked(LIAR, lambda c: c.update(thief="mina"))
    assert problems == ["The thief must be ines."]


def test_what_nod_says_about_twists_does_not_count():
    def own(c):
        c["twist"] = "liar"
        check_case.person(c["cities"][0])[0]["lie"] = "black"

    c = copy.deepcopy(GOOD)
    own(c)
    assert checks.problems_with(c, {}) == []  # ordered before there were twists
    assert "twist" not in c
    c, problems = checked(LIAR, own)
    assert problems == []
    assert [w["lie"] for w in check_case.liars(c)] == ["red scarf"]


@pytest.mark.parametrize("first", [0, 1])
def test_the_last_city_may_have_a_second_true_clue(first):
    at_the_end = {**LIAR, "clues": [SILVER, PICKLES, GLOVES, CHESS, ["accessory", "red scarf"]]}

    def second(c):
        city = c["cities"][4]
        other = check_case.place(city)[0]
        other.update(kind="person", trait="food", says="They paid in pickles.")
        city["witnesses"].sort(key=lambda w: (w is other) == first)

    c, problems = checked(at_the_end, second)
    assert problems == []
    assert check_case.liars(c)[0]["says"] == "I noticed the red scarf."


def test_there_is_time_to_ask_everyone_on_the_right_route():
    c, problems = checked(
        LIAR, lambda c: [w.update(hours=4) for x in c["cities"] for w in x["witnesses"]]
    )
    assert problems == []
    assert check_case.balance(c)[0] < c["hoursAllowed"]


def test_the_note_keeps_quiet_about_the_liar():
    c, _ = checked(LIAR)
    for note in ("I grew fond of the red scarf.", "Somebody in there lied to me."):
        assert briefing.clean_note({**c, "note": note}) is None
    assert briefing.clean_note({**c, "note": "I read about trams."})


# ---------- From order to saved case ----------


def test_the_plan_survives_a_repair_and_a_restart_and_is_never_served(monkeypatch):
    monkeypatch.setattr(planning, "new_plan", lambda *_: LIAR)
    (brief,) = write(monkeypatch, [draft(LIAR)])
    assert "THE THIEF IS: ines" in brief
    assert "City 3: the person clue is about accessory and says `red scarf`. This witness" in brief
    assert brief.count("wrong on purpose") == 1
    (c,) = cases.saved_cases()
    assert (c["twist"], check_case.failures(c)) == ("liar", [])
    assert "plan" not in book.job_of(99)

    # nod had the brief, the game was restarted, and the first draft needs a repair.
    (settings.CASES / "99.json").unlink()
    monkeypatch.setattr(planning, "new_plan", lambda *_: pytest.fail("a second plan"))
    book.change(99, status="running", step="check")
    monkeypatch.setattr(
        book, "jobs", {99: json.loads((settings.CASES / "queue").read_text())["99"]}
    )
    sent = write(monkeypatch, [{**draft(LIAR), "title": ""}, draft(LIAR)])
    assert "title: text missing" in sent[1]
    assert [w["lie"] for w in check_case.liars(cases.saved_cases()[0])] == ["red scarf"]


def test_a_case_nod_got_before_there_were_twists_is_finished_without_one(monkeypatch):
    book.change(99, step="check")
    monkeypatch.setattr(planning, "new_plan", lambda *_: pytest.fail("nod does not know this plan"))
    assert write(monkeypatch, [copy.deepcopy(GOOD)]) == [""]
    assert "twist" not in cases.saved_cases()[0]
    assert book.jobs[99]["status"] == "done"
    assert ORDER["place"] == book.jobs[99]["place"]
