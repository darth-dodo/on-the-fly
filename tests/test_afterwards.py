"""What a player reads after a win: the diary of the thief, and the real theft behind a story."""

import json
import urllib.error

import check_case
import pytest
from check_case import thief
from onthefly.shared import ai, journal, outside, settings
from onthefly.writing import diary, real_theft

CASE = check_case.load(settings.HERE / "case-2.js")
ORDER = {"place": "world", "loot": "any", "subject": "any", "mood": "dry", "players": "any"}
ENTRY = "I took it because the shelf looked tired, and then I needed a very long lunch."
URL = "https://en.wikipedia.org/wiki/An_old_theft"
QUOTE = "In 1871 a silver spoon was stolen from the town hall of Plumford."
CLAIM = {
    "year": 1871,
    "text": "In 1871 somebody stole the silver spoon of Plumford. It was never found.",
    "quote": QUOTE,
    "url": URL,
}
YES = {"supported": True, "theft": True, "gentle": True}


@pytest.fixture
def said(monkeypatch):
    """The answers of the AI, one for each call, and the questions it got."""
    answers, asked = [], []

    def chat(_model, _effort, prompt, **_more):
        asked.append(prompt)
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return json.dumps(answer), 0.001

    monkeypatch.setattr(ai, "chat", chat)
    monkeypatch.setattr(journal, "log", lambda *_: None)
    monkeypatch.setattr(
        outside,
        "wikipedia",
        lambda url: f"Plumford. {QUOTE}[3] Nobody was hurt." if url == URL else None,
    )
    chat.answers, chat.asked = answers, asked
    return chat


def entries(**changed):
    return [changed.get(f"e{n}", ENTRY) for n in range(len(CASE["cities"]))]


def test_a_diary_has_one_entry_for_each_stop(said):
    said.answers.append(entries(e1=ENTRY.replace(", and", " \u2013 and")))
    assert diary.diary_for(CASE, ORDER) == entries()
    for city in CASE["cities"]:
        assert city["name"] in said.asked[0]


def someone_else():
    return next(s for s in CASE["suspects"] if s["id"] != CASE["thief"])["name"]


@pytest.mark.parametrize(
    "bad",
    [
        entries()[:-1],
        "no list",
        entries(e1="Too short."),
        entries(e1=ENTRY + " word" * 60),
        entries(e1=ENTRY + " He was late."),
        entries(e1=ENTRY + " One witness lied."),
        entries(e1=ENTRY + f" {someone_else()} would laugh."),
        entries(e0=ENTRY + f" Next comes {CASE['cities'][2]['name']}."),
        entries(e1=7),
        TimeoutError(),
    ],
)
def test_a_diary_that_breaks_a_rule_is_asked_for_once_more_and_then_left_out(said, bad):
    said.answers += [bad, entries()]
    assert diary.diary_for(CASE, ORDER) == entries()
    said.answers += [bad, bad]
    assert diary.diary_for(CASE, ORDER) is None


def test_the_diary_hears_what_really_happened_where_a_witness_lied():
    guilty = thief(CASE)
    city = {"witnesses": [{"kind": "person", "trait": "hair", "says": "Red hair!", "lie": "red"}]}
    assert "Red hair!" not in diary.seen_at(city, guilty)
    assert guilty["hair"] in diary.seen_at(city, guilty)


REAL = {**ORDER, "theft": "real"}


def test_a_real_theft_is_shown_when_its_page_says_so(said):
    said.answers.append(YES)
    assert real_theft.checked(CLAIM, REAL) == {"text": CLAIM["text"], "url": URL}
    assert QUOTE in said.asked[0]


@pytest.mark.parametrize(
    "claim",
    [
        None,
        "text",
        {},
        {**CLAIM, "year": 1990, "quote": QUOTE.replace("1871", "1990")},
        {**CLAIM, "year": "1871"},
        {**CLAIM, "year": 1872},
        {**CLAIM, "text": "word " * 80},
        {**CLAIM, "quote": "In 1871 a golden spoon was stolen from the town hall."},
        {**CLAIM, "url": "https://example.org/wiki/An_old_theft"},
    ],
)
def test_a_claim_without_proof_never_reaches_the_second_ai(said, claim):
    assert real_theft.checked(claim, REAL) is None
    assert not said.asked


@pytest.mark.parametrize(
    "answer",
    [
        *({**YES, key: False} for key in YES),
        {**YES, "gentle": "yes"},
        {},
        urllib.error.URLError("x"),
    ],
)
def test_a_real_theft_that_the_second_ai_doubts_is_left_out(said, answer):
    said.answers.append(answer)
    assert real_theft.checked(CLAIM, REAL) is None


def test_without_the_wish_no_theft_is_looked_at(said):
    assert real_theft.checked(CLAIM, ORDER) is None
    assert not said.asked


TOLD = {key: CLAIM[key] for key in ("year", "text", "quote")}
SHOWN = {"text": CLAIM["text"], "url": URL}


def test_a_wrong_quote_gets_a_second_look_at_the_page_that_inspired_the_story(said):
    """nod copied the sentence badly, but the page does tell of the theft."""
    said.answers.extend([TOLD, YES])
    claim = {**CLAIM, "quote": "In 1871 a golden spoon was stolen from the town hall."}
    assert real_theft.found(claim, REAL, CASE, []) == SHOWN
    assert QUOTE in said.asked[0]


@pytest.mark.parametrize("claim", [None, "text", {**CLAIM, "url": "https://example.org/wiki/x"}])
def test_without_a_page_from_nod_a_theft_like_this_one_is_told_and_marked(said, claim):
    said.answers.extend([["No such page", 7, "An old theft"], TOLD, YES])
    assert real_theft.found(claim, REAL, CASE, []) == {**SHOWN, "like": "case"}
    assert CASE["stolen"] in said.asked[0]


def test_a_theft_that_another_story_tells_is_not_told_again(said):
    said.answers.append(["An old theft"])
    assert real_theft.found(None, REAL, CASE, [{"real": {"url": URL}}]) is None
    assert URL in said.asked[0]


@pytest.mark.parametrize(
    "answers",
    [
        [urllib.error.URLError("x")],
        [{}],
        [["An old theft"], urllib.error.URLError("x")],
        [["An old theft"], ["not an object"]],
        [["An old theft"], {**TOLD, "year": 1872}],
        [["An old theft"], TOLD, {**YES, "supported": False}],
    ],
)
def test_only_a_confirmed_theft_is_told_and_nothing_stops_the_story(said, answers):
    said.answers.extend(answers)
    assert real_theft.found(None, REAL, CASE, []) is None
    assert not said.answers


def test_nobody_waits_for_page_after_page(said, monkeypatch):
    monkeypatch.setattr(real_theft, "PATIENCE", -1)
    said.answers.append(["An old theft"])
    assert real_theft.found(None, REAL, CASE, []) is None


def test_without_the_wish_no_theft_is_searched(said):
    assert real_theft.found(CLAIM, ORDER, CASE, []) is None
    assert not said.asked
