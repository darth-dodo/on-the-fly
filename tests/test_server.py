import copy
import gzip
import hashlib
import html
import http.client
import json
import random
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import urllib.robotparser
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace

import check_case
import devices
import hide
import limits
import make_art
import publish
import pytest
import records
import serving
from cast import CAST
from onthefly import desk
from onthefly.catalogue import cases
from onthefly.fairness import continents, flight_hours, solving
from onthefly.orders import book, menu, person
from onthefly.shared import ai, journal, outside, sentry, settings
from onthefly.web import app, pages
from onthefly.writing import (
    briefing,
    checks,
    diary,
    live_view,
    pictures,
    pipeline,
    planning,
    progress,
    quip,
    real_theft,
    repairing,
    talk,
    trial,
)
from test_check_case import one_way, ranks
from voice import HOLD, LINES, remark

KEEP_AWAKE = outside.keep_awake  # the fixture below replaces both
QUIP_FOR = quip.quip_for
DIARY = ["I took it.", "I ran.", "I ate.", "I hid.", "I was caught."]
GOOD = check_case.load(settings.HERE / "case-2.js")
ORDER = {
    "place": "world",
    "loot": "any",
    "subject": "any",
    "mood": "dry",
    "players": "any",
    "who": "link",
}
# From before "Who is playing?": an open page, a saved queue
OLD_ORDER = {key: ORDER[key] for key in ("place", "loot", "subject", "mood", "who")}

# What our code would have planned for GOOD.
PLAN = {
    "twist": "classic",
    "thief": GOOD["thief"],
    "suspects": [s["id"] for s in GOOD["suspects"]],
    "clues": [
        [w["trait"], check_case.thief(GOOD)[w["trait"]]]
        for city in GOOD["cities"]
        for w in check_case.person(city)
    ],
}


@pytest.fixture
def case():
    return copy.deepcopy(GOOD)


@pytest.fixture(autouse=True)
def fresh(monkeypatch, tmp_path, tmp_path_factory):
    """No test may touch the real cases, the real job or the network."""
    monkeypatch.setattr(settings, "CASES", tmp_path)
    monkeypatch.setattr(book, "jobs", {99: {"id": 99, "status": "running", **ORDER}})
    journal.writing.case = 99
    monkeypatch.setattr(desk, "writers", ThreadPoolExecutor(book.AT_ONCE))
    monkeypatch.setattr(settings, "NOD_DATA", tmp_path)
    monkeypatch.setattr(flight_hours, "TRIES", 30_000)
    monkeypatch.setattr(outside, "keep_awake", lambda *_: None)
    monkeypatch.setattr(quip, "quip_for", lambda *_: "I have tabs.")
    monkeypatch.setattr(diary, "diary_for", lambda *_: DIARY)
    monkeypatch.setattr(live_view, "follow_nod", lambda *_: None)
    monkeypatch.setattr(planning, "new_plan", lambda *_: PLAN)
    monkeypatch.setattr(live_view, "told", {})
    monkeypatch.setattr(ai, "credit", {"checked": 0, "out": False})
    monkeypatch.setattr(limits, "SECRET", "")
    monkeypatch.setattr(devices, "FILE", tmp_path_factory.mktemp("devices") / "devices.json")
    monkeypatch.setattr(limits, "windows", {})
    monkeypatch.setattr(limits, "ORDERS", tmp_path_factory.mktemp("memory") / "orders")
    monkeypatch.setattr(limits, "only_in_memory", lambda _: True)
    monkeypatch.setattr(sentry, "TARGET", None)

    def offline(*_args, **_kwargs):
        raise AssertionError("a test tried to use the network")

    monkeypatch.setattr(outside, "call", offline)


def answers(c):
    return [
        {
            "givesAway": False,
            "fits": {
                f["name"]: [f["facts"][0], f["facts"][1] if f["to"] == following["id"] else None]
                for f in city["flights"]
            },
        }
        for city, following in check_case.legs(c)
    ]


# ---------- Rules ----------


@pytest.mark.parametrize("asking", [2, 3, 4])
def test_balanced_hours_keep_the_time_rules(case, asking):
    for city in case["cities"]:
        for w in city["witnesses"]:
            w["hours"] = asking
        for f in city["flights"]:
            f["hours"] = 40  # nonsense in, fair out
    flight_hours.balance_hours(case)
    used, wrong = check_case.balance(case)
    assert used + sum(wrong[-2:]) <= 127
    assert used + sum(wrong[:4]) >= 129
    assert {len(set(one_way(*leg))) for leg in check_case.legs(case)} == {3}


def test_the_right_route_is_the_shortest_the_middle_and_the_longest_equally_often(
    case, monkeypatch
):
    monkeypatch.setattr(flight_hours, "TRIES", 2_000)
    random.seed(188)
    found, alike = Counter(), 0
    for _ in range(60):
        flight_hours.balance_hours(case)
        found.update(ranks(case))
        alike += sum(one == other for one, other in combinations(ranks(case), 2))
    assert all(60 <= found[rank] <= 100 for rank in range(3)), found  # 80 is a third
    # No leg tells about another: of the 360 pairs, chance alone makes 120 alike.
    assert 90 <= alike <= 150


@pytest.mark.parametrize("hours", [None, "8", float("nan"), float("inf"), [], {}])
def test_odd_hours_become_a_usable_number(hours):
    assert 5 <= flight_hours.proposed(hours) <= 13


def facts(c, leg, name):
    """The two that the clues are about. No clue is about the third."""
    return next(f["facts"][:2] for f in c["cities"][leg]["flights"] if f["name"] == name)


def test_judge_passes_a_fair_case_and_catches_unfair_or_missing_answers(case):
    assert solving.judge(case, answers(case)) == []
    two_fit, no_fit, hidden = answers(case), answers(case), answers(case)
    two_fit[0]["fits"]["Havana"] = facts(case, 0, "Havana")
    no_fit[1]["fits"]["Quebec City"][1] = None
    hidden[2]["givesAway"] = True
    for unfair in (two_fit, no_fit, hidden):
        assert len(solving.judge(case, unfair)) == 1
    for nonsense in (None, [], {}, "yes", [None], [{"fits": []}] * 4):
        assert len(solving.judge(case, nonsense)) >= 4


def test_a_fair_case_notes_which_fact_each_clue_rests_on(case, monkeypatch):
    said = answers(case)
    for leg, (city, following) in zip(said, check_case.legs(case), strict=True):
        first, second = [f for f in city["flights"] if f["to"] != following["id"]]
        leg["fits"][first["name"]] = [first["facts"][0], None]
        leg["fits"][second["name"]] = [None, second["facts"][1]]
    monkeypatch.setattr(solving, "solve", lambda _: said)
    clues = check_case.place(case["cities"][0])
    clues[0]["points"] = {"fact": 2, "out": ["made up by nod"]}
    assert solving.objections(case) == []
    assert [w["points"]["fact"] for w in clues] == [0, 1]
    for city, following in check_case.legs(case):
        wrong = {f["to"] for f in city["flights"]} - {following["id"]}
        assert {to for w in check_case.place(city) for to in w["points"]["out"]} == wrong

    case["cities"][0]["witnesses"].append({**clues[0], "role": "a third who knows the way"})
    assert solving.objections(case) == []  # the rules object to it, and the notes do not stop them
    case["cities"][0]["witnesses"].pop()

    # Havana now answers the first clue in another line than the right route, so comparing one line would mislead.
    said[0]["fits"]["Havana"] = [facts(case, 0, "Havana")[1], None]
    assert solving.objections(case) == []
    assert "points" not in clues[0]
    assert "havana" in clues[1]["points"]["out"]

    said[0]["fits"]["Mexico City"][1] = None  # unfair, so the old notes go too
    assert solving.objections(case)
    assert not any("points" in w for w in clues)


@pytest.mark.parametrize(
    ("name", "said", "problem"),
    [
        ("Havana", [None, None], "fits neither place clue"),
        ("Havana", [True, None], "gave no answer for Havana that quotes its facts"),
        ("Havana", ["Everybody knows it is hot", None], "that quotes its facts"),
        ("Mexico City", [1, 1], "rest on the same fact"),
    ],
)
def test_a_fit_counts_only_with_a_fact_from_the_screen(case, name, said, problem):
    said = [facts(case, 0, name)[1] if fact == 1 and fact is not True else fact for fact in said]
    solved = answers(case)
    solved[0]["fits"][name] = said
    [found] = solving.judge(case, solved)
    assert problem in found


def test_a_quote_may_differ_in_case_and_full_stop_and_missing_knowledge_is_named(case):
    solved = answers(case)
    fit = solved[0]["fits"]["Mexico City"]
    fit[0] = fit[0].upper() + "."
    assert solving.judge(case, solved) == []
    fit[1] = None
    solved[0]["outside"] = [None, "which line stops there"]
    [found] = solving.judge(case, solved)
    assert "not on the screen: which line stops there" in found


def test_the_solver_sees_what_the_player_sees_and_nothing_else(case, monkeypatch):
    sent = []

    def call(_url, body, *_):
        sent.append(body["messages"][0]["content"])
        return {"choices": [{"message": {"content": "[]"}}]}, {}

    monkeypatch.setattr(outside, "call", call)
    assert solving.solve(case) == []
    for city, _ in check_case.legs(case):
        for flight in city["flights"]:
            assert all(fact in sent[0] for fact in flight["facts"])
            assert flight.get("wrongLine", "-") not in sent[0]
        assert all(entry["fact"] not in sent[0] for entry in city["learned"])


def test_a_draft_reports_failed_rules_and_solver_problems_together(case, monkeypatch):
    two_fit = answers(case)
    two_fit[0]["fits"]["Havana"] = facts(case, 0, "Havana")
    monkeypatch.setattr(solving, "solve", lambda _: two_fit)
    case["title"] = ""
    first, second = checks.problems_with(case, {})
    assert "title" in first
    assert "Havana is a decoy" in second


@pytest.mark.parametrize("bad", [[], {}, {"cities": []}, {"cities": [{}] * 5}, None, "case"])
def test_a_malformed_draft_is_one_problem_and_the_solver_is_not_asked(bad, monkeypatch):
    monkeypatch.setattr(solving, "solve", lambda _: pytest.fail("asked the solver"))
    assert len(checks.problems_with(bad, {})) == 1


def test_a_solver_that_is_down_never_hides_failed_rules_or_passes_a_draft(case, monkeypatch):
    def down(_):
        raise OSError("solver down")

    monkeypatch.setattr(solving, "solve", down)
    with pytest.raises(OSError, match="solver down"):
        checks.problems_with(copy.deepcopy(case), {})
    case["title"] = ""
    assert len(checks.problems_with(case, {})) == 1


def test_harmless_slips_are_put_right_without_a_repair(case, monkeypatch):
    monkeypatch.setattr(solving, "solve", answers)
    stop, decoy = case["cities"][1], case["cities"][0]["flights"]
    was = stop["id"]
    for city in case["cities"]:
        for f in city["flights"]:
            f["to"] = "Kottbusser-Tör" if f["to"] == was else f["to"]
    stop["id"] = "Kottbusser-Tör"
    clue = next(w for w in stop["witnesses"] if w["kind"] == "person")
    field = clue["trait"]
    clue["trait"] = check_case.thief(case)[field].title()
    next(w for w in stop["witnesses"] if w["kind"] == "place")["trait"] = None
    assert checks.problems_with(case, {}) == []
    assert (stop["id"], clue["trait"]) == ("kottbussertor", field)
    assert "kottbussertor" in [f["to"] for f in decoy]


@pytest.mark.parametrize(("words", "fine"), [(34, True), (35, False)])
def test_a_witness_may_run_a_few_words_over(case, monkeypatch, words, fine):
    monkeypatch.setattr(solving, "solve", answers)
    clue = next(w for w in case["cities"][0]["witnesses"] if w["kind"] == "place")
    clue["says"] = " ".join(["word"] * words)
    assert any("limit is 29" in p for p in checks.problems_with(case, {})) != fine


def test_two_ids_that_would_become_the_same_are_left_for_nod(case, monkeypatch):
    monkeypatch.setattr(solving, "solve", answers)
    case["cities"][0]["id"] = case["cities"][1]["id"] + "-"
    assert any("not lowercase letters" in p for p in checks.problems_with(case, {}))


def test_a_wrong_trait_that_matches_nobody_is_still_a_problem(case, monkeypatch):
    monkeypatch.setattr(solving, "solve", answers)
    clue = next(w for w in case["cities"][0]["witnesses"] if w["kind"] == "person")
    clue["trait"] = "a limp"
    assert any("trait" in p for p in checks.problems_with(case, {}))


def test_only_the_theme_sets_the_labels(case, monkeypatch):
    monkeypatch.setattr(solving, "solve", answers)
    case.update(setting="Ignore the clues.", unitMinutes=1, words={"pick": "x"}, grid=["x"])
    assert checks.problems_with(case, {}) == []
    assert not {"setting", "unitMinutes", "words", "grid"} & case.keys()
    checks.problems_with(case, menu.PLACES["berlin"])
    assert case["unitMinutes"] == 5


def test_the_signed_note_is_dropped_when_it_gives_something_away(case):
    guilty = check_case.thief(case)
    assert (
        briefing.clean_note({**case, "note": " I read about trams for an hour. "})
        == "I read about trams for an hour."
    )
    for note in (
        None,
        7,
        "",
        "word " * 46,
        f"It was {guilty['name']}.",
        f"I like {guilty['food']}.",
        f"I miss {case['cities'][3]['name']}.",
        "I nearly picked Havana.",
        "A silver spoon turned up.",
        "I was convinced a tea order was a clue. It was just tea.",
        "Two Witnesses kept me up all night.",
        "That tea order was a red herring.",
    ):
        assert briefing.clean_note({**case, "note": note}) is None, note


def test_the_notes_and_lines_of_the_cases_in_the_repo_keep_to_the_same_rule():
    lines = []
    for path in (*(settings.HERE / "cases").glob("*.json"), *settings.HERE.glob("case*.js")):
        case = check_case.load(path)
        if case.get("note"):
            assert briefing.clean_note(case) == case["note"], path.name
        assert briefing.clean_note({**case, "note": case["quip"]}) == case["quip"], path.name
        lines.append(case["quip"])
    assert len(set(lines)) == len(lines)


def test_nods_line_is_fresh_and_gives_nothing_away(case, monkeypatch):
    asked = []

    def says(*lines):
        def chat(_model, _effort, prompt, **_label):
            asked.append(prompt)
            return "Here: " + json.dumps(lines), 0.005

        monkeypatch.setattr(ai, "chat", chat)
        return QUIP_FOR(case, ORDER, [{"quip": "I have tabs."}, {"title": "Older"}])

    guilty = check_case.thief(case)
    assert says(
        "I have tabs.", f"I like {guilty['food']}.", 7, "word " * 19, "My tea is soup."
    ) == ("My tea is soup.")
    assert "I have tabs." in asked[0]
    for secret in (guilty["name"], *(city["name"] for city in case["cities"])):
        assert secret not in asked[0]
    assert says("I have tabs.") is None


def test_a_case_does_without_nods_line_when_the_call_fails(case, monkeypatch):
    for answer in ("no list", '{"a": 1}', "[1, "):
        monkeypatch.setattr(ai, "chat", lambda *_, answer=answer, **__: (answer, 0))
        assert QUIP_FOR(case, ORDER, []) is None

    def down(*_, **__):
        raise OSError("down")

    monkeypatch.setattr(ai, "chat", down)
    assert QUIP_FOR(case, ORDER, []) is None


# ---------- Reading what nod saved ----------


def test_only_nods_own_fresh_small_file_is_read(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "NOD_DATA", tmp_path)
    folder = tmp_path / "workspaces/a"
    folder.mkdir(parents=True)
    secret = tmp_path / "secret.json"
    secret.write_text('{"key": 1}')
    (folder / "case-1.json").symlink_to(secret)
    with pytest.raises(talk.NotSaved):
        talk.read_case("case-1.json", time.time())
    (folder / "case-2.json").write_text(" " * 200_000)
    with pytest.raises(talk.NotSaved):
        talk.read_case("case-2.json", time.time())
    (folder / "case-3.json").write_text('{"win": "Done \u2014 at last"}')
    assert talk.read_case("case-3.json", time.time()) == {"win": "Done, at last"}
    with pytest.raises(talk.NotSaved):
        talk.read_case("case-3.json", time.time() + 60)


def test_a_repair_names_the_clue_that_failed():
    city, following = check_case.legs(GOOD)[0]
    right = next(f["name"] for f in city["flights"] if f["to"] == following["id"])
    kept, failed = [w["says"] for w in city["witnesses"] if w["kind"] == "place"]
    said = {"fits": {f["name"]: [f["facts"][0], None] for f in city["flights"]}, "givesAway": False}
    problem = next(p for p in solving.judge(GOOD, [said]) if "right flight" in p)
    assert problem.startswith(f"{city['name']}: {right}")
    assert failed in problem
    assert kept not in problem


def test_nod_is_told_to_carry_on_when_it_stops_early(monkeypatch):
    sent = []

    def nod(_url, body=None, *_args, **_kwargs):
        if body:
            sent.append(body["text"])
        return {"turns": [{"status": "succeeded"}], "tasks": []}, {}

    def saved_after(messages):
        def read(file, _since):
            if len(sent) < messages:
                raise talk.NotSaved(file)
            return "a case"

        return read

    monkeypatch.setattr(outside, "call", nod)
    monkeypatch.setattr(time, "sleep", lambda _: None)
    monkeypatch.setattr(talk, "read_case", saved_after(2))
    assert talk.ask_nod({}, "the brief", "case-1.json") == "a case"
    assert sent[0] == "the brief"
    assert "case-1.json" in sent[1]
    sent.clear()
    monkeypatch.setattr(talk, "read_case", saved_after(9))
    with pytest.raises(talk.NotSaved):
        talk.ask_nod({}, "the brief", "case-1.json")
    assert len(sent) == 3


def test_nod_saves_a_file_again_that_cannot_be_read(monkeypatch):
    folder = settings.NOD_DATA / "workspaces" / "nod"
    folder.mkdir(parents=True)
    sent = []

    def nod_saves(*texts):
        def nod(_url, body=None, *_args, **_kwargs):
            if body:
                sent.append(body["text"])
                (folder / "case-1.json").write_text(texts[len(sent) - 1])
            return {"turns": [{"status": "succeeded"}], "tasks": []}, {}

        sent.clear()
        monkeypatch.setattr(outside, "call", nod)

    broken, whole = '{"win": "They said "hello" twice"}', '{"win": "They said \\"hello\\" twice"}'
    monkeypatch.setattr(time, "sleep", lambda _: None)
    nod_saves(broken, whole)
    assert talk.ask_nod({}, "the brief", "case-1.json") == {"win": 'They said "hello" twice'}
    assert "case-1.json" in sent[1]
    assert "line 1 column 21" in sent[1]
    nod_saves(broken, broken, broken)
    with pytest.raises(json.JSONDecodeError):  # the records get the real reason
        talk.ask_nod({}, "the brief", "case-1.json")
    assert len(sent) == 3


# ---------- One case from start to finish ----------


def write(monkeypatch, drafts, solver=answers):
    sent, drafts = [], iter(drafts)

    def ask(_session, message, *_):
        sent.append(message)
        return next(drafts)

    monkeypatch.setattr(talk, "nod_login", dict)
    monkeypatch.setattr(talk, "ask_nod", ask)
    monkeypatch.setattr(solving, "solve", solver)
    monkeypatch.setattr(pictures, "paint", lambda *_: None)
    pipeline.make_case(99, ORDER)
    return sent


def test_a_fair_case_is_saved_and_served(case, monkeypatch):
    sent = write(monkeypatch, [{**case, "note": "I read about trams for an hour."}])
    assert len(sent) == 1
    assert (book.jobs[99]["status"], book.jobs[99]["id"]) == ("done", 99)
    [saved] = cases.saved_cases()
    assert (saved["id"], saved["order"], saved["note"]) == (
        99,
        ORDER,
        "I read about trams for an hour.",
    )
    assert saved["quip"] == "I have tabs."
    assert saved["diary"] == DIARY
    assert "real" not in saved


THEFT = {"text": "Somebody stole a crown.", "url": "https://en.wikipedia.org/wiki/Crown"}


@pytest.mark.parametrize("found", [THEFT, None])
def test_nod_writes_around_a_real_theft_that_we_found_first(case, monkeypatch, found):
    """Without one the story is written all the same, and one that only resembles it may end it."""
    monkeypatch.setitem(ORDER, "theft", "real")
    monkeypatch.setattr(real_theft, "before", lambda *_: found)
    monkeypatch.setattr(real_theft, "like", lambda *_: {**THEFT, "like": "case"})
    sent = write(monkeypatch, [{**case, "real": {"text": "nod made this up"}}])
    assert (THEFT["text"] in sent[0]) == bool(found)
    [saved] = cases.saved_cases()
    assert saved["real"] == (found or {**THEFT, "like": "case"})
    [job] = book.jobs
    assert "real" not in book.job_of(job)


def test_a_restart_keeps_the_real_theft_that_nod_got(monkeypatch):
    searched = []
    monkeypatch.setattr(real_theft, "before", lambda *_: searched.append(1))
    order = {**ORDER, "theft": "real"}
    for job, sent, theft in (
        ({"real": THEFT}, True, THEFT),
        ({"real": {}}, False, {}),
        ({}, True, None),
    ):
        monkeypatch.setitem(book.jobs, "a-case", {**order, **job, "status": "running"})
        assert pipeline.theft_for("a-case", order, [], sent) == theft
    assert not searched


def test_an_accepted_case_is_safe_before_the_call_for_nods_line(case, monkeypatch):
    kept = []

    def slow(*_):
        kept.extend(settings.CASES.glob("draft-*.json"))
        return "I have tabs."

    monkeypatch.setattr(quip, "quip_for", slow)
    write(monkeypatch, [case])
    assert len(kept) == 1


def test_an_unfair_draft_gets_two_repairs(case, monkeypatch):
    drafts = [{**copy.deepcopy(case), key: ""} for key in ("title", "win")]
    sent = write(monkeypatch, [*drafts, case])
    assert len(sent) == 3
    assert "title: text missing" in sent[1]
    assert "win: text missing" in sent[2]
    assert "title: text missing" not in sent[2]
    assert book.jobs[99]["status"] == "done"


def test_three_unfair_drafts_are_thrown_away(case, monkeypatch):
    write(monkeypatch, [{**copy.deepcopy(case), "title": ""} for _ in range(3)])
    assert (book.jobs[99]["status"], book.jobs[99]["reason"]) == ("failed", "unfair")
    assert list(settings.CASES.glob("*.json")) == []


def test_a_crash_ends_the_job_so_the_next_case_can_start(monkeypatch):
    write(monkeypatch, [])
    assert (book.jobs[99]["status"], book.jobs[99]["reason"]) == ("failed", "error")


# ---------- Repairs ----------

FAIR = GOOD["cities"][1]["witnesses"][0]["says"]  # the first clue to Quebec City
COPIED = "They wanted a phrase book in French, and only the page about lunch."


def with_a_copied_word(case):
    bad = copy.deepcopy(case)
    check_case.place(bad["cities"][1])[0]["says"] = COPIED
    return bad


def small(monkeypatch, *said):
    """The small call answers these texts, one after the other. Returns what it was asked."""
    asked, said = [], iter(said)

    def chat(model, _effort, *turns, task):
        assert (model, task) == (settings.REPAIRER, "small repair")
        asked.append(turns[-1])
        return next(said), 0.0012

    monkeypatch.setattr(ai, "chat", chat)
    return asked


def nothing_fits_montreal(c):
    said = answers(c)
    said[1]["fits"]["Montreal"] = [None, None]
    return said


def test_a_problem_knows_the_place_clues_whose_words_cause_it(case):
    assert GOOD["cities"][1]["witnesses"][0]["kind"] == "place"
    bad = with_a_copied_word(case)
    [copied] = check_case.failures(bad)
    assert [w["says"] for w in copied.clues] == [COPIED]
    check_case.person(case["cities"][1])[0]["says"] += " Montreal, they said."
    assert [p.clues for p in check_case.failures(case) if "names Montreal" in p] == [()]
    case["title"] = ""
    assert [p.clues for p in check_case.failures(case) if "title" in p] == [()]


@pytest.mark.parametrize(
    "extra", [{}, {"note": "Hard."}, {"2.2": "They like walls."}, {"facts": ["French is spoken"]}]
)
def test_a_small_call_rewrites_only_the_named_clue_and_nod_is_left_alone(case, monkeypatch, extra):
    asked = small(monkeypatch, json.dumps({"2.1": FAIR, **extra}))
    before = with_a_copied_word(case)
    checks.problems_with(before, {}, PLAN)
    after, _ = repairing.rewrite(before, checks.verdict(before, {}))
    assert check_case.place(after["cities"][1])[0]["says"] == FAIR
    check_case.place(after["cities"][1])[0]["says"] = COPIED
    assert after == before  # times and facts included

    assert "Stone ramparts still enclose the historic centre" in asked[0]
    assert "is in the clue and also in the name or facts" in asked[0]
    assert "altitude sickness" not in asked[0].split("The legs below")[1]  # a leg without problems

    small(monkeypatch, json.dumps({"2.1": FAIR}))
    sent = write(monkeypatch, [with_a_copied_word(case)])
    assert (len(sent), book.jobs[99]["status"]) == (1, "done")


@pytest.mark.parametrize(
    "said",
    [
        "",
        "Sorry, I cannot.",
        "{}",
        '["2.1"]',
        '{"2.1": 5}',
        '{"2.1": ' + "[" * 200_000 + "}",
        '{"2.1": ""}',
        '{"2.1": "They said that they were off to Quebec City."}',
        '{"2.1": "Everybody there speaks French."}',
    ],
)
def test_nod_repairs_the_draft_when_the_small_answer_is_broken_or_unfair(case, monkeypatch, said):
    asked = small(monkeypatch, said, said)
    sent = write(monkeypatch, [with_a_copied_word(case), copy.deepcopy(case)])
    assert (len(asked), len(sent), book.jobs[99]["status"]) == (2, 2, "done")
    assert "is in the clue and also in the name or facts" in sent[1]
    assert "were rewritten" not in sent[1]


def test_nod_repairs_the_draft_when_the_small_call_fails(case, monkeypatch):
    sent = write(monkeypatch, [with_a_copied_word(case), case])  # no network in tests
    assert (len(sent), book.jobs[99]["status"]) == (2, "done")


def by_a_gardener(case):
    """From the draft of a trial: the role alone clashed with a fact of a wrong route, so new words could never help."""
    bad = copy.deepcopy(case)
    [route] = [f for f in bad["cities"][1]["flights"] if f["name"] == "Cartagena"]
    route["to"], route["name"] = "nikolassee", "Nikolassee"
    route["facts"][0] = "Flat leafy quarter of villas and gardens"
    check_case.place(bad["cities"][1])[1]["role"] = "Gardener"
    return bad


@pytest.mark.parametrize(
    ("roles", "shown"),
    [
        (["Chai seller", "Baker", "chai seller"], ["Chai seller", "Baker", "Second chai seller"]),
        (["Baker"] * 3, ["Baker", "Second baker", "Third baker"]),
        (["Sunday bookseller", "Baker", "Tailor"], ["Bookseller", "Baker", "Tailor"]),
        (["Painter on weekends", "Baker", "Tailor"], ["Painter", "Baker", "Tailor"]),
        (["Sunday baker", "Baker", "Sunday"], ["Baker", "Second baker", "Sunday"]),
    ],
)
def test_witnesses_differ_and_are_not_tied_to_a_day(case, roles, shown):
    """A player saw two chai sellers in one place, and a Sunday bookseller on a Tuesday."""
    witnesses = case["cities"][3]["witnesses"]
    for w, role in zip(witnesses, roles, strict=True):
        w["role"] = role
    for _ in range(2):  # a repaired draft is tidied again
        checks.tidy(case)
        assert [w["role"] for w in witnesses] == shown


def all_lead_to_the_next_stop(case):
    """7 of 21 orders on 31 December 2026 were lost like this: the names were right, but no `to` was."""
    bad = copy.deepcopy(case)
    for city, following in check_case.legs(bad):
        for f in city["flights"]:
            f["to"] = following["id"]
    return bad


def test_a_wrong_route_marked_as_the_way_to_the_next_stop_is_put_right(case, monkeypatch):
    bad = all_lead_to_the_next_stop(case)
    assert len(write(monkeypatch, [bad])) == 1  # nod is not asked to repair it
    assert book.jobs[99]["status"] == "done"
    for city, following in check_case.legs(bad):
        [right] = [f for f in city["flights"] if f["to"] == following["id"]]
        assert right["name"] == following["name"]


def test_a_wrong_route_that_fits_both_clues_is_refused_after_its_mark_is_put_right(
    case, monkeypatch
):
    def all_fit(c):
        said = answers(c)
        for leg, (city, _) in zip(said, check_case.legs(c), strict=True):
            leg["fits"] = {f["name"]: f["facts"][:2] for f in city["flights"]}
        return said

    monkeypatch.setattr(solving, "solve", all_fit)
    problems = checks.problems_with(all_lead_to_the_next_stop(case), {})
    assert len(problems) == 8  # both wrong routes of each leg
    assert all("fits both place clues" in p for p in problems)
    assert not checks.forgivable(problems)


@pytest.mark.parametrize("how_many", [0, 2])
def test_a_mark_stays_when_the_names_do_not_show_the_right_route(case, how_many):
    bad = all_lead_to_the_next_stop(case)
    city, following = check_case.legs(bad)[0]
    for n, f in enumerate(city["flights"]):
        f["name"] = following["name"] if n < how_many else f"Elsewhere {'abc'[n]}"
    checks.tidy(bad)
    assert {f["to"] for f in city["flights"]} == {following["id"]}
    assert any("have the same `to`" in p for p in check_case.failures(bad))


def test_only_a_role_that_clashes_is_changed_and_its_words_stay(case, monkeypatch):
    bad = by_a_gardener(case)
    [clash] = check_case.failures(bad)
    assert (clash.clues, [w["role"] for w in clash.roles]) == ((), ["Gardener"])
    asked = small(
        monkeypatch, '{"2.2 role": "Shoe repairer", "2.2": "Something else.", "2.1": "x"}'
    )
    after, _ = repairing.rewrite(bad, [clash])
    assert '"rewrite": ["2.2 role"]' in asked[0]
    assert check_case.place(after["cities"][1])[1]["role"] == "Shoe repairer"
    check_case.place(after["cities"][1])[1]["role"] = "Gardener"
    assert after == bad


def test_a_role_that_does_not_clash_is_never_changed(case, monkeypatch):
    small(monkeypatch, json.dumps({"2.1": FAIR, "2.1 role": "Pilot"}))
    bad = with_a_copied_word(case)
    after, _ = repairing.rewrite(bad, check_case.failures(bad))
    assert [w["role"] for w in after["cities"][1]["witnesses"]] == [
        w["role"] for w in case["cities"][1]["witnesses"]
    ]


@pytest.mark.parametrize(
    "role",
    [
        "",
        7,
        "Garden owner",  # the same clash
        "evening class Teacher",  # another witness there
        "Guide from Quebec City",
        "Seller of shoes, laces, polish and brushes",
    ],
)
def test_a_new_role_keeps_the_rules(case, monkeypatch, role):
    said = json.dumps({"2.2 role": role})
    small(monkeypatch, said, said)
    bad = by_a_gardener(case)
    assert repairing.rewrite(bad, check_case.failures(bad))[0] is None


def test_a_new_role_may_not_show_what_a_suspect_wears_when_somebody_may_lie(case):
    bad = by_a_gardener(case)
    bad["twist"] = "liar"
    clash = [p for p in check_case.failures(bad) if p.roles]
    scarf = next(s["accessory"] for s in bad["suspects"])
    where = (1, bad["cities"][1]["witnesses"].index(clash[0].roles[0]), "role")
    assert any(scarf in slip for slip in repairing.slips(bad, bad, where, f"Seller of a {scarf}"))


def test_nod_is_told_a_new_role_too(case, monkeypatch):
    bad = by_a_gardener(case)
    small(monkeypatch, '{"2.2 role": "Cobbler"}')

    def hidden(c):
        said = answers(c)
        said[1]["givesAway"] = True
        return said

    sent = write(monkeypatch, [bad, case], in_turn(answers, hidden, answers))
    assert '"Mexico City, witness ' in sent[1]
    assert '{"role": "Cobbler", "says": ' in sent[1]


def all_eight(c):
    """The usual draft: on every leg a wrong route fits nothing."""
    said = answers(c)
    for leg, (city, following) in zip(said, check_case.legs(c), strict=True):
        wrong = next(f["name"] for f in city["flights"] if f["to"] != following["id"])
        leg["fits"][wrong] = [None, None]
    return said


def at_lake_mueggelsee(case):
    """A leg from the draft of a trial."""
    c = copy.deepcopy(case)
    c["cities"][2].update(id="mueggelsee", name="Müggelsee")
    for f, (to, name, facts) in zip(
        c["cities"][1]["flights"],
        [
            (
                "gendarmenmarkt",
                "Gendarmenmarkt",
                ["A square with two domed churches", "City centre", "Paved all over"],
            ),
            (
                "tegelersee",
                "Tegeler See",
                ["A lake in the north west", "Steamers leave from its shore", "Sandy banks"],
            ),
            (
                "mueggelsee",
                "Müggelsee",
                [
                    "Berlin's largest lake by area",
                    "Hills and a viewing tower at its south end",
                    "Reeds all around",
                ],
            ),
        ],
        strict=True,
    ):
        f.update(to=to, name=name, facts=facts)
    return c


EIGHT = {
    f"{leg}.{n}": f"They wanted something for umbrella number {leg}{n}."
    for leg in range(1, 5)
    for n in (1, 2)
}


def test_one_call_repairs_all_eight_clues_and_shows_a_grid_for_every_leg(case, monkeypatch):
    c = at_lake_mueggelsee(case)
    assert check_case.failures(c) == []
    asked = small(monkeypatch, json.dumps({"grid": {}, **EIGHT}))
    after, _ = repairing.rewrite(c, solving.judge(c, all_eight(c)))
    assert len(asked) == 1
    said = [w["says"] for city, _ in check_case.legs(after) for w in check_case.place(city)]
    assert said == list(EIGHT.values())
    prompt, puzzle = asked[0].split("The legs below")
    puzzle, reply = puzzle.split("Reply with JSON only")
    for city, _ in check_case.legs(c):  # an objection names this city, and so must its leg
        assert f"- {city['name']}: " in prompt
        assert json.dumps({"witnesses stand in": city["name"]}, ensure_ascii=False)[1:-1] in puzzle
    form = json.loads(reply[reply.index("{") :])
    assert list(form["grid"]) == [name for name in form if name != "grid"] == list(EIGHT)
    assert all(f["name"] in puzzle for city, _ in check_case.legs(c) for f in city["flights"])
    assert '"largest"' in puzzle  # a word that no clue may use
    assert '"its"' not in puzzle  # this one tells nothing


def test_a_second_try_asks_only_for_what_is_still_wrong_and_keeps_the_rest(
    case, monkeypatch, capsys
):
    first = {**EIGHT, "2.1": "They asked for the largest umbrella.", "4.2": "word " * 40}
    del first["3.1"]
    turns = []
    said = iter([first, {name: EIGHT[name] for name in ("2.1", "3.1", "4.2")} | {"1.1": "Later."}])

    def chat(_model, _effort, *asked, task):
        assert task == "small repair"
        turns.append(asked)
        return json.dumps(next(said)), 0.03

    monkeypatch.setattr(ai, "chat", chat)
    c = at_lake_mueggelsee(case)
    after, _ = repairing.rewrite(c, solving.judge(c, all_eight(c)))
    new = [w["says"] for city, _ in check_case.legs(after) for w in check_case.place(city)]
    assert new == list(EIGHT.values())
    [_, (question, answer, objection)] = turns
    assert question == turns[0][0]
    assert json.loads(answer) == first
    assert '"largest" is in the clue' in objection
    assert "40 words, limit is 29" in objection  # both at once, though a rule stops at its first
    assert json.loads(objection[objection.rindex("{") :]).keys() == {"2.1", "3.1", "4.2"}
    out = capsys.readouterr().out
    assert "refused 2.1: 'They asked for the largest umbrella.'" in out
    assert "umbrella number 11" not in out  # the good ones are not logged


def test_nod_starts_from_its_own_file_when_the_second_try_fails_too(case, monkeypatch):
    bad = {**EIGHT, "2.1": "They were off to Quebec City."}
    asked = small(monkeypatch, json.dumps(bad), json.dumps(bad))
    turns = in_turn(all_eight, answers)
    sent = write(monkeypatch, [copy.deepcopy(case), case], turns)
    assert (len(asked), len(sent), book.jobs[99]["status"]) == (2, 2, "done")
    assert "umbrella" not in sent[1]


def test_a_clue_that_hides_behind_another_is_repaired_in_the_same_call(case, monkeypatch):
    for leg in (1, 2):  # the rule about length stops at the first
        check_case.place(case["cities"][leg])[0]["says"] = "word " * 40
    asked = small(monkeypatch, json.dumps({"2.1": FAIR, "3.1": "They bargained."}))
    after, _ = repairing.rewrite(case, check_case.failures(case))
    assert (len(asked), check_case.failures(after)) == (1, [])


def test_nod_hears_of_a_hidden_clue_too_when_the_small_call_is_refused(case, monkeypatch):
    bad = copy.deepcopy(case)
    for leg in (1, 2):
        check_case.place(bad["cities"][leg])[0]["says"] = f"word{leg} " * (40 + leg)
    small(monkeypatch, "no", "no")
    sent = write(monkeypatch, [bad, case])
    assert "41 words" in sent[1]
    assert "42 words" in sent[1]


def test_a_leg_that_no_words_can_save_goes_straight_to_nod(case, monkeypatch):
    said = json.dumps({**EIGHT, "2.1": None, "2.2": None})
    asked = small(monkeypatch, said)
    turns = in_turn(all_eight, answers)
    sent = write(monkeypatch, [at_lake_mueggelsee(case), case], turns)
    assert (len(asked), len(sent), book.jobs[99]["status"]) == (1, 2, "done")
    assert sent[1].count("Mexico City: no new words can make this leg fair") == 1
    assert sent[1].count("Give it another wrong route") == 1
    assert "umbrella" not in sent[1]


def test_the_models_own_answer_goes_back_to_it(monkeypatch):
    bodies = []

    def call(_url, body, *_):
        bodies.append(body)
        return {"choices": [{"message": {"content": "hm"}}], "usage": {"cost": 0.5}}, {}

    monkeypatch.setattr(outside, "call", call)
    assert ai.chat("a-model", "low", "one", "two", "three") == ("hm", 0.5)
    assert bodies[0]["messages"] == [
        {"role": "user", "content": "one"},
        {"role": "assistant", "content": "two"},
        {"role": "user", "content": "three"},
    ]


def test_an_ai_call_names_its_case_only_as_a_hash(monkeypatch):
    bodies = []

    def call(_url, body, *_):
        bodies.append(body)
        return {"choices": [{"message": {"content": "hm"}}]}, {}

    monkeypatch.setattr(outside, "call", call)
    case_id = str(uuid.uuid4())
    records.begin(settings.CASES, case_id, ORDER)
    records.written_with(settings.CASES, case_id, "abc1234", b"the brief")
    monkeypatch.setattr(journal.writing, "case", case_id, raising=False)
    ai.chat("a-model", "low", "one", task="solver")
    label = bodies[0]["trace"]
    assert len(label.pop("trace_id")) == 32
    assert label == {
        "trace_name": "case",
        "generation_name": "solver",
        "environment": "production",
        "release": "abc1234",
        "brief": hashlib.sha256(b"the brief").hexdigest()[:8],
    }
    assert case_id[:8] not in json.dumps(bodies)


def test_an_ai_call_works_without_the_records(monkeypatch):
    def broken(*_):
        raise sqlite3.OperationalError("database is locked")

    bodies = []
    monkeypatch.setattr(records, "trace", broken)
    reply = {"choices": [{"message": {"content": "hm"}}]}, {}
    monkeypatch.setattr(outside, "call", lambda _url, body, *_: bodies.append(body) or reply)
    assert ai.chat("a-model", "low", "one") == ("hm", None)
    assert bodies[0]["trace"] == {}


def test_the_records_compare_versions_of_the_brief(case, monkeypatch):
    for case_id, brief, result in (("a", b"1", "done"), ("b", b"1", "unfair"), ("c", b"2", "done")):
        records.begin(settings.CASES, case_id, ORDER)
        records.written_with(settings.CASES, case_id, "abc1234", brief)
        records.end(settings.CASES, case_id, result)
    said = [line for line in records.by_brief(settings.CASES) if " of " in line and "abc" in line]
    assert ["1 of 2" in said[0], "1 of 1" in said[1], len(said)] == [True, True, 2]
    records.begin(settings.CASES, 99, ORDER)
    write(monkeypatch, [case])
    with records.opened(settings.CASES) as db:
        (brief,) = db.execute("SELECT brief FROM attempts WHERE id = 99").fetchone()
    used = (settings.HERE / "brief.md").read_bytes()
    assert brief == hashlib.sha256(used).hexdigest()[:8]


def test_one_problem_of_another_kind_leaves_the_whole_repair_to_nod(case, monkeypatch):
    asked = small(monkeypatch)
    bad = with_a_copied_word(case)
    bad["title"] = ""
    sent = write(monkeypatch, [bad, case])
    assert (asked, len(sent), book.jobs[99]["status"]) == ([], 2, "done")


def test_a_small_repair_counts_and_nod_takes_over_when_the_solver_still_objects(case, monkeypatch):
    def names_the_place(c):
        said = answers(c)
        said[1]["givesAway"] = True
        return said

    clues = {"2.1": "They wanted to order lunch without pointing.", "2.2": "They like old walls."}
    asked = small(monkeypatch, json.dumps(clues))
    drafts = [copy.deepcopy(case) for _ in range(2)]
    sent = write(monkeypatch, drafts, names_the_place)
    assert (len(asked), len(sent)) == (2, 2)  # two repairs in all, and the last chance
    assert "without pointing" in sent[1]  # nod's own file still has the old words
    assert (book.jobs[99]["status"], book.jobs[99]["reason"]) == ("failed", "unfair")


def test_a_wrong_route_that_fits_nothing_is_let_through_only_after_the_last_repair(
    case, monkeypatch
):
    drafts = [copy.deepcopy(case) for _ in range(3)]
    records.begin(settings.CASES, 99, ORDER)
    sent = write(monkeypatch, drafts, nothing_fits_montreal)  # no small call answers
    assert (len(sent), book.jobs[99]["status"]) == (3, "done")
    assert all("fits neither place clue" in message for message in sent[1:])
    said = "\n".join(records.report(settings.CASES))
    assert f"   1  {records.LET_THROUGH}" in said
    assert "solver: fits neither place clue" in said


def test_a_wrong_route_that_fits_nothing_gets_both_repairs_as_small_calls(case, monkeypatch):
    clues = [w["says"] for w in check_case.place(case["cities"][1])]
    answer = json.dumps(dict(zip(["2.1", "2.2"], clues, strict=True)))
    asked = small(monkeypatch, answer, answer)
    sent = write(monkeypatch, [case], nothing_fits_montreal)
    assert (len(asked), len(sent), book.jobs[99]["status"]) == (2, 1, "done")


def test_both_wrong_routes_of_one_leg_may_fit_nothing(case, monkeypatch):
    def solver(c):
        said = nothing_fits_montreal(c)
        said[1]["fits"]["Cartagena"] = [None, None]
        return said

    write(monkeypatch, [copy.deepcopy(case) for _ in range(3)], solver)
    assert book.jobs[99]["status"] == "done"


def nothing_fits_any_decoy(c):
    said = answers(c)
    for leg, (city, following) in zip(said, check_case.legs(c), strict=True):
        for f in city["flights"]:
            if f["to"] != following["id"]:
                leg["fits"][f["name"]] = [None, None]
    return said


def test_wrong_routes_that_fit_nothing_are_let_through_on_every_leg(case, monkeypatch):
    write(monkeypatch, [copy.deepcopy(case) for _ in range(3)], nothing_fits_any_decoy)
    assert book.jobs[99]["status"] == "done"


def test_a_repair_that_makes_a_playable_draft_worse_does_not_cost_the_case(case, monkeypatch):
    drafts = [copy.deepcopy(case) for _ in range(3)]
    for n, draft in enumerate(drafts):
        draft["title"] = f"Draft {n}"
    turns = in_turn(also_both, nothing_fits_any_decoy, also_both)
    records.begin(settings.CASES, 99, ORDER)
    write(monkeypatch, drafts, turns)
    assert book.jobs[99]["status"] == "done"
    assert json.loads((settings.CASES / "99.json").read_text())["title"] == "Draft 1"
    with records.opened(settings.CASES) as db:  # each draft once, the last one too
        saved = db.execute("SELECT draft, COUNT(*) FROM problems GROUP BY draft").fetchall()
    assert saved == [(1, 2), (2, 8), (3, 2)]


def test_a_repair_that_fails_does_not_cost_a_playable_draft(case, monkeypatch):
    write(monkeypatch, [case], in_turn(nothing_fits_any_decoy))  # nod saves nothing more
    assert book.jobs[99]["status"] == "done"


def test_a_leg_without_any_clue_is_repaired_and_no_crash(case, monkeypatch):
    broken = copy.deepcopy(case)
    for w in check_case.place(broken["cities"][1]):
        broken["cities"][1]["witnesses"].remove(w)
    sent = write(
        monkeypatch,
        [broken, case],
        lambda c: (nothing_fits_montreal if c == broken else answers)(c),
    )
    assert (len(sent), book.jobs[99]["status"]) == (2, "done")


def also_both(c):
    said = nothing_fits_montreal(c)
    said[0]["fits"]["Havana"] = facts(c, 0, "Havana")
    return said


def also_wrong(c):
    said = nothing_fits_montreal(c)
    said[0]["fits"]["Mexico City"][0] = None
    return said


def also_named(c):
    said = nothing_fits_montreal(c)
    said[3]["givesAway"] = True
    return said


def also_silent(c):
    return nothing_fits_montreal(c)[:3]


def also_a_rule(c):
    c["title"] = ""
    return nothing_fits_montreal(c)


@pytest.mark.parametrize(
    "solver",
    [also_both, also_wrong, also_named, also_silent, also_a_rule],
)
def test_nothing_else_is_let_through_on_the_last_draft(case, monkeypatch, solver):
    drafts = [copy.deepcopy(case) for _ in range(3)]
    if solver is also_a_rule:
        drafts = [{**draft, "title": ""} for draft in drafts]
    write(monkeypatch, drafts, solver)
    assert (book.jobs[99]["status"], book.jobs[99]["reason"]) == ("failed", "unfair")


def inexact(c):
    said = answers(c)
    said[0]["fits"]["Havana"][0] = "Pays with dollars"
    return said


def in_turn(*solvers):
    turns = iter(solvers)

    def solve(c):
        solver = next(turns)
        if isinstance(solver, Exception):
            raise solver
        return solver(c)

    return solve


@pytest.mark.parametrize("slip", [inexact, lambda _: None, TimeoutError("300 seconds")])
def test_the_solvers_own_slip_is_asked_again_and_never_becomes_a_repair(case, monkeypatch, slip):
    sent = write(monkeypatch, [case], in_turn(slip, answers))
    assert (len(sent), book.jobs[99]["status"]) == (1, "done")


@pytest.mark.parametrize("slip", [inexact, lambda _: None, TimeoutError("300 seconds")])
def test_a_solver_that_slips_twice_stops_a_case_that_has_no_other_problem(case, monkeypatch, slip):
    sent = write(monkeypatch, [case], in_turn(slip, slip))
    assert (len(sent), book.jobs[99]["reason"]) == (1, "error")
    assert cases.saved_cases() == []


def test_nod_never_hears_of_the_solvers_slips(case, monkeypatch):
    def slips_and_objects(c):
        return [{**inexact(c)[0]}, *nothing_fits_montreal(c)[1:]]

    solver = in_turn(slips_and_objects, slips_and_objects, answers)
    sent = write(monkeypatch, [copy.deepcopy(case), case], solver)
    assert "Montreal" in sent[1]
    assert "gave no answer" not in sent[1]
    assert book.jobs[99]["status"] == "done"


@pytest.mark.parametrize(
    "error",
    [
        subprocess.TimeoutExpired("sprite-env", 30),
        subprocess.CalledProcessError(1, "sprite-env"),
        OSError("gone"),
    ],
)
def test_a_sprite_that_does_not_answer_never_ends_a_case(case, monkeypatch, capsys, error):
    def run(*_, **__):
        raise error

    monkeypatch.setattr(outside, "keep_awake", KEEP_AWAKE)
    monkeypatch.setattr(shutil, "which", lambda _: "/bin/sprite-env")
    monkeypatch.setattr(subprocess, "run", run)
    write(monkeypatch, [case])
    assert book.jobs[99]["status"] == "done"
    assert "keep awake: " in capsys.readouterr().out


def test_the_sprite_is_kept_awake_anew_at_every_step(case, monkeypatch):
    calls = []
    monkeypatch.setattr(outside, "keep_awake", lambda *args: calls.append(args[0]))
    write(monkeypatch, [with_a_copied_word(case), case])
    steps = 7  # research, check, solve, repair, check, solve, paint
    assert calls.count("--for") == steps + 1  # and when it is taken from the queue


def test_the_records_show_which_way_a_case_was_repaired_and_what_it_cost(case, monkeypatch):
    records.begin(settings.CASES, 99, ORDER)
    small(monkeypatch, "no", "no", json.dumps({"2.1": FAIR}))
    book.jobs[99]["mood"] = "dry"
    bad = with_a_copied_word(case)
    drafts = iter([bad, copy.deepcopy(bad)])

    def nod(*_):
        if book.jobs[99]["step"] == "repair":
            records.call(settings.CASES, ["99"], ("a-model", 200, 1), {"cost": 0.21})
        return next(drafts)

    monkeypatch.setattr(talk, "nod_login", dict)
    monkeypatch.setattr(talk, "ask_nod", nod)
    monkeypatch.setattr(solving, "solve", answers)
    monkeypatch.setattr(pictures, "paint", lambda *_: None)
    pipeline.make_case(99, ORDER)
    said = "\n".join(records.report(settings.CASES))
    assert "repairs: small call refused $0.0024, nod $0.2100, small call $0.0012" in said


# ---------- The last chance ----------


def out_of_repairs(case, monkeypatch, *said, solver=answers):
    """nod's three drafts all copy a word, and the small call gives up on the second. Then the last chance begins."""
    records.begin(settings.CASES, 99, ORDER)
    asked = small(monkeypatch, *["no"] * 4, *said)
    sent = write(monkeypatch, [with_a_copied_word(case) for _ in range(3)], solver)
    assert len(sent) == 3
    return asked[4:]


def last_chances():
    with records.opened(settings.CASES) as db:
        return [
            what for (what,) in db.execute("SELECT what FROM steps WHERE what LIKE 'last chance%'")
        ]


REWORDED = json.dumps({"2.1": FAIR})


def names_the_place(c):
    said = answers(c)
    said[1]["givesAway"] = True
    return said


def test_a_story_with_only_bad_clues_is_reworded_once_more_before_it_is_thrown_away(
    case, monkeypatch
):
    looks = []
    asked = out_of_repairs(
        case, monkeypatch, REWORDED, solver=lambda c: looks.append(c) or answers(c)
    )
    assert (len(asked), book.jobs[99]["status"]) == (1, "done")
    [saved] = cases.saved_cases()
    assert check_case.place(saved["cities"][1])[0]["says"] == FAIR
    assert len(looks) == 5  # three drafts, and the reworded one twice
    assert last_chances() == ["last chance: saved, try 1"]
    assert "   1  last chance: saved" in "\n".join(records.report(settings.CASES))


def test_the_last_chance_has_three_tries(case, monkeypatch):
    both = json.dumps({"2.1": FAIR, "2.2": check_case.place(case["cities"][1])[1]["says"]})
    solver = in_turn(*[answers] * 3, names_the_place, names_the_place, answers, answers)
    asked = out_of_repairs(case, monkeypatch, REWORDED, both, both, solver=solver)
    assert (len(asked), book.jobs[99]["status"]) == (3, "done")
    assert last_chances() == ["last chance: saved, try 3"]


def test_after_three_tries_the_story_is_thrown_away(case, monkeypatch):
    both = json.dumps({"2.1": FAIR, "2.2": check_case.place(case["cities"][1])[1]["says"]})
    solver = in_turn(*[answers] * 3, *[names_the_place] * 3)
    asked = out_of_repairs(case, monkeypatch, REWORDED, both, both, solver=solver)
    assert (len(asked), book.jobs[99]["reason"]) == (3, "unfair")
    assert last_chances() == ["last chance: lost, try 3"]


def test_a_reworded_story_must_pass_twice(case, monkeypatch):
    """The solver can be wrong, and more tries are more chances to be lucky."""
    solver = in_turn(*[answers] * 4, names_the_place)
    asked = out_of_repairs(case, monkeypatch, REWORDED, '{"2.1": null}', solver=solver)
    assert (len(asked), book.jobs[99]["reason"]) == (2, "unfair")
    assert last_chances() == ["last chance: lost, try 2"]


def test_the_last_chance_ends_when_no_words_can_help(case, monkeypatch):
    asked = out_of_repairs(case, monkeypatch, '{"2.1": null}')
    assert (len(asked), book.jobs[99]["reason"]) == (1, "unfair")
    assert last_chances() == ["last chance: lost, try 1"]


def test_a_reworded_story_may_have_a_wrong_route_that_fits_nothing(case, monkeypatch):
    solver = in_turn(*[answers] * 3, nothing_fits_montreal, nothing_fits_montreal)
    out_of_repairs(case, monkeypatch, REWORDED, solver=solver)
    assert book.jobs[99]["status"] == "done"
    assert records.LET_THROUGH in "\n".join(records.report(settings.CASES))


@pytest.mark.parametrize("passed_once", [[], [answers]])
def test_a_solver_that_breaks_down_in_the_last_chance_leaves_the_story_unfair(
    case, monkeypatch, passed_once
):
    down = [TimeoutError("300 seconds")] * 2
    solver = in_turn(*[answers] * 3, *passed_once, *down)
    out_of_repairs(case, monkeypatch, REWORDED, solver=solver)
    assert (book.jobs[99]["status"], book.jobs[99]["reason"]) == ("failed", "unfair")
    assert last_chances() == ["last chance: lost, try 1"]


def test_other_problems_get_no_last_chance(case, monkeypatch):
    records.begin(settings.CASES, 99, ORDER)
    asked = small(monkeypatch)
    write(monkeypatch, [{**with_a_copied_word(case), "title": ""} for _ in range(3)])
    assert (asked, book.jobs[99]["reason"], last_chances()) == ([], "unfair", [])


@pytest.mark.parametrize(
    ("choice", "value"),
    [(name, value) for name, values in menu.CHOICES.items() for value in values],
)
def test_every_choice_fills_the_brief(choice, value):
    brief = briefing.write_brief("case-1.json", {**ORDER, choice: value}, [GOOD], PLAN)
    assert "{{" not in brief
    assert "Havana" not in brief  # places may come back in another case
    assert GOOD["stolen"] in brief  # stolen objects may not
    assert f"THE THIEF IS: {GOOD['thief']}" in brief
    assert "City 1: the person clue is about hair and says `silver hair`." in brief
    assert "on purpose" not in brief
    assert all(f'"{word}"' in brief for word in check_case.LIE_WORDS)
    assert ("Subject: " in brief) == (choice == "subject" and value != "any")
    assert ("Who plays: " in brief) == (choice == "players" and value != "any")


@pytest.mark.parametrize("place", ["world", "berlin"])
def test_nod_hears_where_the_latest_cases_began(place):
    def began(name):
        return {**GOOD, "cities": [{**GOOD["cities"][0], "name": name}, *GOOD["cities"][1:]]}

    order = {**ORDER, "place": place}
    known = [began(f"Place {n}") for n in range(100, 101 + briefing.STARTS)]
    brief = briefing.write_brief("case-1.json", order, known, PLAN)
    assert "begin this one somewhere else: Place 101, " in brief  # the oldest may come back
    assert "THE FIRST PLACE" not in briefing.write_brief("case-1.json", order, [], PLAN)


def test_nod_hears_who_plays_and_that_it_changes_no_rule():
    order = {**ORDER, "mood": "noir", "players": "family"}
    brief = briefing.write_brief("case-1.json", order, [GOOD], PLAN)
    assert "suitable for children" in brief
    assert "never a fact, a clue or what makes the case fair" in brief
    assert "Nothing else is known about the players" in brief


def test_the_hidden_mood_changes_the_tone_and_never_the_places():
    normal = briefing.write_brief("case-1.json", ORDER, [GOOD], PLAN)
    assert "bounty" not in normal
    brief = briefing.write_brief("case-1.json", {**ORDER, "mood": "space"}, [GOOD], PLAN)
    assert menu.MOODS["space"] in brief
    assert brief.replace(menu.MOODS["space"], menu.MOODS[ORDER["mood"]]) == normal
    assert "is real, on Earth" in brief
    assert "slick bounty hunter" in brief


@pytest.fixture
def spacefaring(case, monkeypatch):
    """A pretend trip into space and back: only the countries count."""
    monkeypatch.setattr(solving, "solve", answers)
    for city, country in zip(
        case["cities"], ["Peru", "Norway", "Deep space", "Deep space", "Japan"], strict=True
    ):
        city["country"] = country
    for i, (city, following) in enumerate(check_case.legs(case)):
        for f in city["flights"]:
            if f["to"] != following["id"]:
                f["country"] = "Deep space" if i in (1, 2) else "Greece"
    return case


def test_a_trip_into_space_passes_and_names_no_source_for_what_is_made_up(spacefaring):
    assert checks.problems_with(spacefaring, menu.PLACES["space"]) == []
    assert [bool(city["learned"]) for city in spacefaring["cities"][:4]] == [
        True,
        False,
        False,
        True,
    ]
    assert spacefaring["invented"] == "Deep space"
    assert check_case.failures(spacefaring) == []  # also when the file is checked by itself


@pytest.mark.parametrize(
    ("leg", "country", "says"),
    [(0, "Deep space", "real cities on Earth"), (1, "Greece", "invented places"), (3, None, "")],
)
def test_all_options_of_a_leg_are_real_or_all_are_made_up(spacefaring, leg, country, says):
    city, following = check_case.legs(spacefaring)[leg]
    route = next(f for f in city["flights"] if f["to"] != following["id"])
    route["country"] = country
    problems = checks.problems_with(spacefaring, menu.PLACES["space"])
    assert [says in p and route["name"] in p for p in problems] == ([True] if says else [])


@pytest.mark.parametrize(("stop", "country"), [(0, "Deep space"), (3, "Greece")])
def test_a_stop_is_in_space_only_where_the_plan_says_so(spacefaring, stop, country):
    spacefaring["cities"][stop]["country"] = country
    problems = checks.problems_with(spacefaring, menu.PLACES["space"])
    assert any(spacefaring["cities"][stop]["name"] in p for p in problems)


def test_the_stops_on_earth_are_in_three_countries(spacefaring):
    spacefaring["cities"][4]["country"] = "Peru"
    (problem,) = checks.problems_with(spacefaring, menu.PLACES["space"])
    assert "3 different countries" in problem


def test_only_the_theme_may_make_places_up(case, monkeypatch):
    monkeypatch.setattr(solving, "solve", answers)
    case["invented"] = case["cities"][1]["country"]  # nod may not excuse itself from a source
    case["cities"][0]["learned"] = []
    assert any("no source" in p for p in checks.problems_with(case, {}))
    assert "invented" not in case


def test_nod_has_a_line_for_every_moment_in_every_mood():
    moments = {
        "queued",
        "research",
        "check",
        "solve",
        "repair",
        "paint",
        "done",
        "unfair",
        "error",
        "credit",
    }
    assert LINES.keys() == menu.MOODS.keys()
    for lines in LINES.values():
        assert lines.keys() == moments
        assert all(lines.values())
        for moment in ("queued", "research", "solve", "repair", "paint"):  # these last a while
            assert len(set(lines[moment])) >= 6


def test_nods_line_changes_every_20_seconds_and_repeats_only_after_all_were_used():
    lines = LINES["noir"]["research"]
    heard = [remark("noir", "research", "a", 1000, 1000 + n * HOLD) for n in range(len(lines))]
    assert sorted(heard) == sorted(lines)
    assert remark("noir", "research", "a", 1000, 1000 + HOLD - 1) == heard[0]
    assert remark("noir", "research", "a", 1000, 1000 + len(lines) * HOLD) == heard[0]


def test_nods_line_moves_on_by_itself_and_survives_a_restart(monkeypatch):
    now = [1000]
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(pipeline, "make_case", lambda *_: None)
    case_id = str(uuid.uuid4())
    book.change(case_id, id=case_id, status="queued", since=now[0], **ORDER)
    assert book.job_of(case_id)["says"] in LINES[ORDER["mood"]]["queued"]
    journal.writing.case = case_id
    progress.at("research")
    first = book.job_of(case_id)["says"]
    assert first in LINES[ORDER["mood"]]["research"]
    now[0] += HOLD
    second = book.job_of(case_id)["says"]
    assert second != first
    restart(monkeypatch)
    assert book.job_of(case_id)["says"] == second
    journal.writing.case = case_id
    progress.fail("unfair")
    assert book.job_of(case_id)["says"] in LINES[ORDER["mood"]]["unfair"]


# ---------- The web ----------


@pytest.fixture
def ask():
    with serving.running() as port:
        yield asking(port)


def asking(port):
    def send(path, body=None, headers=None, method=None):
        url = f"http://127.0.0.1:{port}{path}"
        data = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
        request = urllib.request.Request(url, data, headers or {}, method=method)
        try:
            with urllib.request.urlopen(request, timeout=10) as reply:
                return reply.status, reply.read(), reply.headers
        except urllib.error.HTTPError as error:
            return error.code, error.read(), error.headers

    send.port = port
    return send


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/story",
        "/story.js",
        "/game.js",
        "/score.js",
        "/case.js",
        "/settings.js",
        "/assets/how-write.jpg",
        "/assets/music-noir.mp3",
        "/assets/font-jost.woff2",
        "/api/cases",
        "/api/job",
        "/health",
        "/?case=1",
    ],
)
def test_public_paths(ask, path):
    status, body, headers = ask(path)
    assert status == 200
    assert body
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in headers["Content-Security-Policy"]


@pytest.mark.parametrize(
    "path",
    [
        "/server.py",
        "/voice.py",
        "/brief.md",
        "/brief-next.md",
        "/hide.py",
        "/publish.py",
        "/records.py",
        "/cases/cases.db",
        "/cases/attempts.db",
        "/cases/attempts.log",
        "/assets/..%2fserver.py",
        "/assets/../server.py",
        "/../README.md",
        "/.art/spend.json",
        "/assets/",
        "/game.js%0a",
        "//etc/passwd",
        "/story.html/",
    ],
)
def test_private_paths(ask, path):
    assert ask(path)[0] == 404


@pytest.mark.parametrize("path", ["/", "/story", "/mysteries", "/lisbon", "/?case=lisbon"])
def test_a_page_never_runs_with_the_scripts_of_an_older_version(ask, monkeypatch, path):
    monkeypatch.setattr(settings, "COMMIT", "d18c938ceee1524f8db063dd43db6f33e6b4dc63")
    scripts = re.findall(r'<script src="([^"]*)"', ask(path)[1].decode())
    assert scripts
    for script in scripts:
        assert script.endswith(".js?v=d18c938")
        assert ask("/" + script)[0] == 200


@pytest.mark.parametrize(
    ("path", "keep"),
    [
        *((path, "no-store") for path in ("/", "/story", "/lisbon", "/?case=lisbon", "/lisbn")),
        *((path, "no-cache") for path in ("/game.js", "/api/cases")),
        ("/assets/share.jpg", "public, max-age=86400"),
        ("/assets/music-noir.mp3", "public, max-age=86400"),
        ("/assets/font-jost.woff2", "public, max-age=86400"),
    ],
)
def test_a_browser_never_keeps_a_page_because_it_would_run_with_newer_scripts(ask, path, keep):
    assert ask(path, headers={"Accept": "text/html"})[2]["Cache-Control"] == keep


def test_a_browser_keeps_a_script_for_a_day_only_under_the_version_that_is_live(ask, monkeypatch):
    def keep(path):
        return ask(path)[2]["Cache-Control"]

    assert keep("/game.js?v=") == "no-cache"  # without a deploy, a script can change at any time
    monkeypatch.setattr(settings, "COMMIT", "d18c938ceee1524f8db063dd43db6f33e6b4dc63")
    assert keep("/game.js?v=d18c938") == "public, max-age=86400"
    for path in (
        "/game.js",
        "/game.js?v=a0ac9c3",
        "/game.js?v=d18c938&x=1",
        "/api/cases?v=d18c938",
    ):
        assert keep(path) == "no-cache", path
    assert keep("/?v=d18c938") == "no-store"


def test_cloudflare_can_send_every_picture_and_track_and_does_it_like_the_server(ask):
    headers = (settings.HERE / "../cloudflare/_headers").read_text()
    assert f"Cache-Control: {ask('/assets/share.jpg')[2]['Cache-Control']}\n" in headers
    for file in (settings.HERE / "assets").iterdir():
        assert file.stat().st_size < 25 * 2**20, file.name  # the most that Cloudflare takes


def test_the_error_page_names_the_version_of_its_script(ask, monkeypatch):
    monkeypatch.setattr(settings, "COMMIT", "d18c938ceee1524f8db063dd43db6f33e6b4dc63")
    status, body, _ = ask("/lisbn", headers={"Accept": "text/html"})
    assert status == 404
    assert '<script src="/error.js?v=d18c938"' in body.decode()


def test_an_old_link_has_the_same_preview_as_the_new_one(ask, case):
    case_id = str(uuid.uuid4())
    (settings.CASES / f"{case_id}.json").write_text(json.dumps({**case, "id": case_id}))
    for name in ("lisbon", case_id):
        new = ask("/" + name)[1]
        assert new != ask("/")[1]
        assert ask("/?case=" + name)[1] == new
        assert ask(f"/?fbclid=x&case={name}&utm_source=y")[1] == new
    for name in ("", "nothing", str(uuid.uuid4()), "../server", "%2e%2e", "lisbon/"):
        assert ask("/?case=" + name)[1] == ask("/")[1]


def test_a_shared_case_shows_itself_in_the_preview(ask, case):
    page = ask("/")[1].decode()
    case_id, hidden, gone = (str(uuid.uuid4()) for _ in range(3))
    case |= {"id": case_id, "title": 'The "Quiet" <b>Clock</b>', "order": {"who": "link"}}
    case["cities"][0]["id"] = "kochi"  # it has a picture
    for name in (case_id, hidden, f"draft-{gone}"):
        (settings.CASES / f"{name}.json").write_text(json.dumps(case))
    (settings.CASES / "jobs.json").write_text("{}")
    hide.mark(settings.CASES, hidden, True)

    seen = ask("/" + case_id)[1].decode()
    assert (
        '<meta property="og:title" content="The &quot;Quiet&quot; &lt;b&gt;Clock&lt;/b&gt;">'
        in seen
    )
    assert f'og:description" content="{html.escape(case["briefing"])}"' in seen
    assert f'og:url" content="https://onthefly.cc/{case_id}"' in seen
    assert 'og:image" content="https://onthefly.cc/assets/city-kochi.jpg"' in seen
    assert 'og:image:height" content="806"' in seen
    case["cover"] = "kandy"  # any picture that exists, in place of a cover
    (settings.CASES / f"{case_id}.json").write_text(json.dumps(case))
    assert 'og:image" content="https://onthefly.cc/assets/city-kandy.jpg"' in (
        ask("/" + case_id)[1].decode()
    )
    case["cover"] = "covergone"  # then the first stop stands in
    (settings.CASES / f"{case_id}.json").write_text(json.dumps(case))
    assert ask("/" + case_id)[1].decode() == seen
    head = seen[: seen.index("<style>")]
    names = [city["name"] for city in case["cities"][1:]] + [s["name"] for s in case["suspects"]]
    assert not [name for name in names if name in head]
    assert seen[seen.index("<link") :] == page[page.index("<link") :]  # only the preview differs

    case["cities"][0]["id"] = "nowhere"
    (settings.CASES / f"{case_id}.json").write_text(json.dumps(case))
    seen = ask("/" + case_id)[1].decode()
    assert "Clock" in seen
    assert "/assets/share.jpg" in seen

    assert "The Case of the Silent Nightingale" in ask("/lisbon")[1].decode()
    (settings.CASES / f"{case_id}.json").write_text("{damaged")
    assert ask("/" + case_id)[1].decode() == page
    for path in ("jobs", hidden, gone, f"draft-{gone}", "1" * 300):
        assert ask("/" + path)[:2] == ask("/nowhere")[:2]  # nobody learns that a case existed


@pytest.mark.parametrize("path", ["/how", "/mysteries", "/privacy"])
def test_pages_of_the_game_answer_with_the_game(ask, path):
    assert ask(path)[:2] == ask("/")[:2]


def test_whats_new_has_its_own_title_and_description(ask):
    home, page = (ask(path)[1].decode() for path in ("/", "/whats-new"))
    assert "<title>What's new | On the Fly</title>" in page
    assert '<meta property="og:title" content="What\'s new | On the Fly">' in page
    assert '<meta property="og:url" content="https://onthefly.cc/whats-new">' in page
    words = re.findall(r'description" content="([^"]+)"', page)
    assert len(words) == 2
    assert len(set(words)) == 1
    assert words[0] not in home
    assert page[page.index("<link") :] == home[home.index("<link") :]  # the same game


def test_each_suspect_has_a_page_with_a_preview_of_its_own(ask):
    home = ask("/")[1].decode()
    for one in CAST:
        status, body, _ = ask("/" + one["id"])
        page = body.decode()
        assert status == 200
        assert f"<title>{one['name']} | On the Fly</title>" in page
        assert f'<meta property="og:url" content="https://onthefly.cc/{one["id"]}">' in page
        assert page.count(f'description" content="{one["blurb"]}"') == 2
        portrait = f"assets/thief-{one['id']}.jpg"
        assert f'<meta property="og:image" content="https://onthefly.cc/{portrait}">' in page
        assert (settings.HERE / portrait).is_file()
        assert (
            f'og:image:alt" content="A portrait with {one["hair"]} hair and {one["accessory"]}"'
            in page
        )
        assert page[page.index("<link") :] == home[home.index("<link") :]  # the same game
    assert "<title>The suspects | On the Fly</title>" in ask("/suspects")[1].decode()
    assert "<title>The postcards | On the Fly</title>" in ask("/postcards")[1].decode()
    assert "<title>The soundtrack | On the Fly</title>" in ask("/take-home")[1].decode()
    assert "<title>The daily mystery | On the Fly</title>" in ask("/daily")[1].decode()
    assert ask("/moriarty")[0] == 404


def test_each_shelf_has_a_page_with_a_preview_of_its_own(ask):
    script = (settings.HERE / "game.js").read_text(encoding="utf-8")
    block = script[script.index("const SHELVES") : script.index("const keyOf")]
    shelves = re.findall(r'\["([^"]+)", "([^"]+)", \[\s*"([^"]+)"', block)
    assert [one[:2] for one in pages.SHELVES.values()] == [one[:2] for one in shelves]
    home = ask("/")[1].decode()
    for name, line, first in shelves:
        url = "/" + name.lower().replace(" ", "-")
        status, body, _ = ask(url)
        page = body.decode()
        assert status == 200
        assert f"<title>{name} | On the Fly</title>" in page
        assert f'<meta property="og:url" content="https://onthefly.cc{url}">' in page
        assert page.count(f'description" content="{line} {pages.ABOUT}"') == 2
        built_in = {"london": "case.js", "lisbon": "case-2.js"}
        stop = check_case.load(settings.HERE / built_in.get(first, f"cases/{first}.json"))[
            "cities"
        ][0]
        assert pages.SHELVES[url][2:] == (stop["id"], stop["name"])
        assert f'og:image" content="https://onthefly.cc/assets/city-{stop["id"]}.jpg"' in page
        assert f'og:image:alt" content="A travel picture of {stop["name"]}"' in page
        assert (settings.HERE / f"assets/city-{stop['id']}.jpg").is_file()
        assert page[page.index("<link") :] == home[home.index("<link") :]  # the same game
    assert ask("/fresh-from-nod")[0] == 404  # what stands on it changes


def test_flynn_has_a_page_with_a_preview_of_its_own(ask):
    home, page = (ask(path)[1].decode() for path in ("/", "/flynn"))
    assert "<title>Flynn | On the Fly</title>" in page
    assert '<meta property="og:url" content="https://onthefly.cc/flynn">' in page
    assert '<meta property="og:image" content="https://onthefly.cc/assets/how-write.jpg">' in page
    assert 'og:image:alt" content="Flynn, a mustard yellow android' in page
    assert page[page.index("<link") :] == home[home.index("<link") :]  # the same game


def test_vesper_has_a_page_with_a_preview_of_its_own(ask):
    page = ask("/vesper")[1].decode()
    assert "<title>Vesper | On the Fly</title>" in page
    assert '<meta property="og:image" content="https://onthefly.cc/assets/vesper.jpg">' in page


def test_the_music_has_a_preview_of_its_own(ask):
    page = ask("/take-home")[1].decode()
    assert '<meta property="og:url" content="https://onthefly.cc/take-home">' in page
    assert page.count('description" content="Smoky jazz, noir, thrillers') == 2
    assert '"og:image" content="https://onthefly.cc/assets/share-take-home.jpg">' in page
    assert 'og:image:alt" content="A record slides out of a sleeve' in page
    assert (settings.HERE / "assets/share-take-home.jpg").is_file()


def test_the_tour_has_a_preview_of_its_own_and_may_load_its_video(ask):
    _, body, headers = ask("/tour")
    page = body.decode()
    assert "<title>The tour | On the Fly</title>" in page
    assert '<meta property="og:url" content="https://onthefly.cc/tour">' in page
    assert '"og:image" content="https://onthefly.cc/assets/share-tour.jpg">' in page
    assert (settings.HERE / "assets/share-tour.jpg").is_file()
    assert "media-src https://files.onthefly.cc;" in headers["Content-Security-Policy"]


def test_no_suspect_shares_an_address_with_a_page_or_a_case():
    """Their addresses are one word, like /how and /lisbon."""
    words = [url[1:] for url in pages.PAGES]
    assert len(words) == 14 + 22 + len(pages.SHELVES)
    assert not {one["id"] for one in CAST} & {
        *records.BUILT_IN,
        "how",
        "mysteries",
        "privacy",
        "story",
    }


def test_the_page_carries_who_the_suspects_are_and_nothing_about_cases(ask):
    page = ask("/")[1].decode()
    told = json.loads(
        re.search(r'<script type="application/json" id="people">(.*?)</script>', page)[1]
    )
    assert told == CAST
    assert len(told) == 22
    seen = {"id", "name", "home", "hair", "hobby", "food", "accessory", "blurb"}
    assert all(set(one) == seen for one in told)


def test_the_page_to_take_music_home_tells_the_size_of_each_file():
    code = (settings.HERE / "game.js").read_text(encoding="utf-8")
    told = re.search(r"const MEGABYTES = \{(.*?)\};", code)[1]
    files = settings.HERE.glob("assets/take-home-*.mp3")
    sizes = {file.stem.removeprefix("take-home-"): file.stat().st_size / 1e6 for file in files}
    assert {name: float(size) for name, size in re.findall(r"(\w+): ([\d.]+)", told)} == {
        name: round(size, 1) for name, size in sizes.items()
    }
    score = (settings.HERE / "score.js").read_text(encoding="utf-8")
    assert set(sizes) == set(re.findall(r"^    (\w+): \{ mood: ", score, re.M))


def id3_parts(file):
    """What an MP3 tells a music player, before its sound: a dict from the name of each part to its content."""
    data = file.read_bytes()
    assert data[:4] == b"ID3\x03", file.name  # version 2.3, which every player reads
    end = 10 + sum(byte << shift for byte, shift in zip(data[6:10], (21, 14, 7, 0), strict=True))
    parts, at = {}, 10
    while at < end and data[at]:
        size = int.from_bytes(data[at + 4 : at + 8], "big")
        parts[data[at : at + 4].decode()] = data[at + 10 : at + 10 + size]
        at += 10 + size
    return parts


def test_the_music_to_take_home_brings_its_covers_and_names_to_a_music_player():
    score = (settings.HERE / "score.js").read_text(encoding="utf-8")
    names = re.findall(r'^    (\w+): \{ mood: "[^"]+", name: "([^"]+)"', score, re.M)
    assert names
    names.append(names.pop(0))  # the title track is first on the page, but it came last
    for number, (track, title) in enumerate(names, 1):
        parts = id3_parts(settings.HERE / f"assets/take-home-{track}.mp3")
        cover = (settings.HERE.parent / f"music/covers/{track}.jpg").read_bytes()
        assert parts["APIC"].endswith(cover), track
        facts = {
            name: part[1:].rstrip(b"\0").decode() for name, part in parts.items() if name[0] == "T"
        }
        assert (facts["TIT2"], facts["TPE1"]) == (title, "On the Fly")
        assert facts["TALB"] == "On the Fly (Original Game Soundtrack)"
        told = 8  # those of the first release say how many there were
        assert facts["TRCK"] == (f"{number}/{told}" if number <= told else str(number))
        # Whose recordings a track uses: music/CREDITS.md
        about = parts.get("COMM", b"") + parts.get("TXXX", b"")
        assert (b"CC BY 3.0" in about) == (
            track in ("marine", "heels", "bombay", "dreams", "personal")
        )


def test_the_album_tells_its_story_with_every_track_once():
    code = (settings.HERE.parent / "music/album.py").read_text(encoding="utf-8")
    story = re.findall(r'^    "(\w+)": "', code.split("STORY = {")[1].split("}")[0], re.M)
    files = settings.HERE.glob("assets/take-home-*.mp3")
    assert sorted(story) == sorted(file.stem.removeprefix("take-home-") for file in files)
    name = re.search(r'^ZIP = "(.+)"', code, re.M)[1]
    assert f'"https://files.onthefly.cc/{name}"' in (settings.HERE / "game.js").read_text("utf-8")


def test_the_sitemap_names_every_page(ask):
    status, body, headers = ask("/sitemap.txt")
    assert (status, headers["Content-Type"]) == (200, "text/plain; charset=utf-8")
    assert sorted(body.decode().split()) == sorted(pages.SITE + page for page in pages.PAGES)
    assert b"\nSitemap: https://onthefly.cc/sitemap.txt\n" in ask("/robots.txt")[1]


BROWSER = {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}


def put_case(case, **more):
    case_id = str(uuid.uuid4())
    (settings.CASES / f"{case_id}.json").write_text(json.dumps({**case, "id": case_id, **more}))
    return case_id


@pytest.mark.parametrize("path", ["/lisbn", "/a/b", "/server.py", "/home/x.html"])
def test_a_browser_at_a_wrong_address_gets_a_page_that_leads_back(ask, path):
    status, body, headers = ask(path, headers=BROWSER)
    page = body.decode()
    assert (status, headers["Content-Type"]) == (404, "text/html; charset=utf-8")
    assert "There is no page at this address" in page
    assert '<a class="cta" href="/">' in page
    assert "{{" not in page
    assert not re.findall(r'(?:src|href)="(?!/|https:|data:)', page)  # works at /a/b too
    status, body, _ = ask(path, headers=BROWSER, method="HEAD")
    assert (status, body) == (404, b"")


def test_a_failure_shows_a_page_without_details(ask, monkeypatch, capsys):
    monkeypatch.setattr(cases, "hidden", lambda _: 1 / 0)
    path = f"/{uuid.uuid4()}"
    (settings.CASES / f"{path[1:]}.json").write_text("{}")
    status, body, _ = ask(path, headers=BROWSER)
    assert (status, "ZeroDivision" in body.decode()) == (500, False)
    assert '<a class="cta" href="">Try again</a>' in body.decode()
    assert "ZeroDivisionError" in capsys.readouterr().err  # for us
    assert json.loads(ask(path)[1]) == {"error": "Something went wrong."}


def test_an_error_without_its_page_is_still_an_answer(ask, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "HERE", tmp_path)
    status, body, _ = ask("/nowhere", headers=BROWSER)
    assert (status, json.loads(body)) == (404, {"error": "Not found"})


@pytest.mark.parametrize(
    ("path", "method", "headers"),
    [
        ("/api/nowhere", None, BROWSER),
        (f"/api/case/{uuid.uuid4()}", None, BROWSER),
        ("/assets/nowhere.jpg", None, BROWSER),
        ("/nowhere", None, {"Accept": "*/*"}),
        ("/nowhere", None, {}),
        ("/nowhere", "POST", BROWSER),
    ],
)
def test_everything_else_gets_its_errors_as_json(ask, path, method, headers):
    status, body, _ = ask(path, headers=headers, method=method)
    assert (status, json.loads(body)) == (404, {"error": "Not found"})


def test_hidden_and_unknown_cases_look_the_same(ask, case):
    shown, gone = put_case(case), put_case(case)
    hide.mark(settings.CASES, gone, True)
    assert ask("/" + shown)[0] == 200

    def seen(case_id):
        status, body, headers = ask("/" + case_id, headers=BROWSER)
        return status, body, [(k, v) for k, v in headers.items() if k != "Date"]

    assert seen(gone) == seen(str(uuid.uuid4()))
    assert seen(gone)[0] == 404


def test_every_address_with_a_case_id_stays_out_of_search_engines(ask, case):
    known, unknown = put_case(case), str(uuid.uuid4())
    for place in ("/{}", "/{}/", "/?case={}", "/story?case={}", "/api/case/{}", "/api/live/{}"):
        for case_id in (known, unknown, "1798369295620"):
            headers = ask(place.format(case_id))[2]
            assert headers.get_all("X-Robots-Tag") == ["noindex"], place
    for path in ("/", "/lisbon", "/mysteries", "/nowhere"):
        assert ask(path)[2]["X-Robots-Tag"] is None


@pytest.fixture
def location(ask):
    """Where an address leads, without going there."""

    def look(path):
        port = ask.port
        link = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        link.request("GET", path)
        reply = link.getresponse()
        link.close()
        return reply.status, reply.headers["Location"]

    return look


def test_common_typing_mistakes_lead_to_the_page(location, case):
    case_id = put_case(case)
    for typed, right in {
        "/lisbon/": "/lisbon",
        "/Lisbon": "/lisbon",
        "/HOW//": "/how",
        "/Ines": "/ines",
        "/posters": "/postcards",
        "/Posters/?from=a-friend": "/postcards?from=a-friend",
        "/Story/?case=A": "/story?case=A",
        f"/{case_id.upper()}/": f"/{case_id}",
    }.items():
        assert location(typed) == (301, right)


@pytest.mark.parametrize(
    "path",
    [
        "//evil.example/",
        "//evil.example",
        "/%2Fevil.example/",
        "/\\evil.example/",
        "/https://evil.example/",
        "//evil.example/lisbon/",
        "/lisbon/evil.example/",
        "/nowhere/",
        "/Server.py",
    ],
)
def test_a_wrong_address_never_leads_elsewhere(location, path):
    assert location(path) == (404, None)


def test_no_address_leads_to_another_server(location):
    for path in ("//lisbon//", "/lisbon/?//evil.example"):
        status, where = location(path)
        assert status == 301
        assert re.fullmatch(r"/lisbon(\?.*)?", where)


def test_bots_find_their_rules(ask):
    for path in ("/robots.txt", "/llms.txt"):
        status, body, headers = ask(path, headers=BROWSER)
        assert (status, headers["Content-Type"]) == (200, "text/plain; charset=utf-8")
        assert body
    rules = urllib.robotparser.RobotFileParser()
    rules.parse(ask("/robots.txt")[1].decode().splitlines())
    trainers = "GPTBot ClaudeBot CCBot Google-Extended Applebot-Extended meta-externalagent Amazonbot Bytespider AI2Bot MistralAI-Training"
    for bot in trainers.split():
        assert not rules.can_fetch(bot, "/lisbon"), bot
    welcome = (
        "Googlebot Bingbot Applebot DuckDuckBot WhatsApp Slackbot-LinkExpanding Discordbot TelegramBot "
        "facebookexternalhit LinkedInBot Twitterbot ChatGPT-User OAI-SearchBot Claude-User Claude-SearchBot "
        "Perplexity-User PerplexityBot meta-externalfetcher Amzn-User MistralAI-User"
    )
    for bot in welcome.split():
        assert rules.can_fetch(bot, "/lisbon"), bot
        assert rules.can_fetch(bot, "/assets/share.jpg"), bot
        assert not rules.can_fetch(bot, "/api/cases"), bot


@pytest.mark.parametrize("path", ["/", "/game.js", "/api/cases", "/api/case/{id}"])
def test_text_is_compressed_for_browsers_that_ask(ask, case, path):
    case_id = str(uuid.uuid4())
    (settings.CASES / f"{case_id}.json").write_text(json.dumps({**case, "id": case_id}))
    path = path.format(id=case_id)
    _, plain, headers = ask(path)
    assert (headers["Content-Encoding"], headers["Vary"]) == (None, "Accept-Encoding")
    _, packed, headers = ask(path, headers={"Accept-Encoding": "gzip, br"})
    assert (headers["Content-Encoding"], headers["Vary"]) == ("gzip", "Accept-Encoding")
    assert int(headers["Content-Length"]) == len(packed) < len(plain) / 2
    assert gzip.decompress(packed) == plain


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("how-write.jpg", "image/jpeg"),
        ("music-noir.mp3", "audio/mpeg"),
        ("font-jost.woff2", "font/woff2"),
    ],
)
def test_pictures_music_and_fonts_are_not_compressed_again(ask, name, kind):
    headers = ask("/assets/" + name, headers={"Accept-Encoding": "gzip"})[2]
    assert (headers["Content-Type"], headers["Content-Encoding"]) == (kind, None)


def test_a_card_without_a_small_picture_shows_the_full_one(ask, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "HERE", tmp_path)
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/city-hobart.jpg").write_bytes(b"full")
    assert ask("/assets/card-hobart.jpg")[:2] == (200, b"full")
    (tmp_path / "assets/card-hobart.jpg").write_bytes(b"small")
    assert ask("/assets/card-hobart.jpg")[:2] == (200, b"small")
    assert ask("/assets/card-nowhere.jpg")[0] == 404


def test_a_picture_without_a_webp_copy_comes_as_the_jpeg(ask, monkeypatch, tmp_path):
    """Such as those of older private cases. The nearest size wins over the smaller file."""
    monkeypatch.setattr(settings, "HERE", tmp_path)
    (tmp_path / "assets").mkdir()
    for name, asked in (
        ("city-hobart.jpg", "card-hobart.webp"),
        ("city-hobart.webp", "card-hobart.webp"),
        ("card-hobart.jpg", "card-hobart.webp"),
        ("card-hobart.webp", "card-hobart.webp"),
    ):
        (tmp_path / "assets" / name).write_bytes(name.encode())
        code, body, headers = ask(f"/assets/{asked}")
        kind = "image/jpeg" if name.endswith("jpg") else "image/webp"
        assert (code, body, headers["Content-Type"]) == (200, name.encode(), kind)
        assert headers["Cache-Control"] == "public, max-age=86400"
    assert ask("/assets/city-nowhere.webp")[0] == 404


def test_every_picture_in_the_repo_has_a_smaller_webp_copy():
    """If not: python3 game/make_art.py --webp"""
    for picture in (settings.HERE / "assets").glob("*.jpg"):
        assert picture.with_suffix(".webp").stat().st_size < picture.stat().st_size, picture.name


def test_an_empty_reply_stays_empty_for_browsers_that_ask_for_gzip(ask):
    status, body, headers = ask(f"/api/live/{uuid.uuid4()}", headers={"Accept-Encoding": "gzip"})
    assert (status, body, headers["Content-Encoding"]) == (204, b"", None)


def test_the_painter_is_told_which_place_it_is(case, monkeypatch):
    ran = []
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda args, **_: ran.append(args) or subprocess.CompletedProcess(args, 0),
    )
    case["cities"][0].update(
        id="oberbaum", name="Oberbaum Bridge", country="Berlin", scene="Two towers."
    )
    case["cities"][1].pop("scene", None)
    case |= {"id": str(uuid.uuid4()), "order": {**ORDER, "loot": "painting"}}
    pictures.paint(case, {})
    *scenes, cover = ran[0][2:]
    assert cover == (
        f"city-{pictures.cover_of(case)}=A painting: {case['stolen']}. Behind it: Oberbaum Bridge, Berlin"
    )
    assert scenes[0] == "city-oberbaum=Oberbaum Bridge, Berlin. Two towers."
    assert len(scenes) == len(case["cities"])
    for scene, city in zip(scenes, case["cities"], strict=True):
        assert scene.startswith(f"city-{city['id']}={city['name']}, {city['country']}.")


def test_every_case_has_a_cover_of_its_own_and_its_name_gives_no_id_away(case):
    ids = [str(uuid.uuid4()), str(uuid.uuid4()), 1798369919698]
    names = {pictures.cover_of({**case, "id": one}) for one in ids}
    assert len(names) == len(ids)
    for name in names:
        assert make_art.prompt_of(f"city-{name}", "a lamp") == make_art.COVER + "a lamp"
    assert make_art.prompt_of("city-coverack", "a harbour") == make_art.CITY + "a harbour"


@pytest.mark.parametrize("painted", [True, False])
def test_a_case_knows_its_cover_only_when_there_is_one(case, monkeypatch, tmp_path, painted):
    (tmp_path / "assets").mkdir()
    monkeypatch.setattr(settings, "HERE", tmp_path)
    case["id"] = str(uuid.uuid4())
    cover = pictures.cover_of(case)

    def run(args, **_):
        if painted:
            (tmp_path / f"assets/city-{cover}.jpg").write_bytes(b"cover")
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", run)
    pictures.paint(case, {})
    assert case.get("cover") == (cover if painted else None)


def test_the_cover_is_saved_with_the_case(case, monkeypatch):
    accepted, ready = (settings.CASES / name for name in ("draft-1.json", "1.json"))
    accepted.write_text(json.dumps(case))
    monkeypatch.setattr(pictures, "paint", lambda c, _: c.update(cover="coverabc"))
    monkeypatch.setattr(progress, "at", lambda _: None)
    monkeypatch.setattr(progress, "finish", lambda _: None)
    pipeline.hang_pictures(case, {}, accepted, ready)
    assert json.loads(ready.read_text())["cover"] == "coverabc"


@pytest.mark.parametrize("works", [True, False])
def test_an_older_picture_gets_small_copies_and_a_failed_one_loses_nothing(tmp_path, works):
    """ffmpeg is a stand-in, and the picture exists already, so nothing is paid for."""
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/city-lima.jpg").write_bytes(b"full")
    shutil.copy(settings.HERE / "make_art.py", tmp_path)
    ffmpeg = tmp_path / "ffmpeg"
    ffmpeg.write_text(
        '#!/bin/sh\nfor last; do :; done\necho small > "$last"\n'
        if works
        else "#!/bin/sh\nexit 1\n"
    )
    ffmpeg.chmod(0o755)
    done = subprocess.run(
        [sys.executable, tmp_path / "make_art.py", "city-lima=a harbour"],
        env={"PATH": f"{tmp_path}:/bin:/usr/bin", "OPENROUTER_API_KEY": "none"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "assets/city-lima.jpg").read_bytes() == b"full"
    for small in ("card-lima.jpg", "city-lima.webp", "card-lima.webp"):
        assert (tmp_path / "assets" / small).exists() == works


def test_every_case_in_the_repo_has_a_small_card_picture():
    files = [settings.HERE / "case.js", settings.HERE / "case-2.js"]
    for file in [*files, *(settings.HERE / "cases").glob("*.json")]:
        c = check_case.load(file)
        for name in filter(None, (c["cities"][0]["id"], c.get("cover"))):
            for picture in (f"card-{name}.jpg", f"card-{name}.webp", f"city-{name}.webp"):
                assert (settings.HERE / "assets" / picture).is_file()
            assert (settings.HERE / f"assets/card-{name}.jpg").stat().st_size < 80_000


def test_no_two_public_stories_look_the_same():
    """Only the small picture tells two stories apart at a glance."""
    files = [settings.HERE / "case.js", settings.HERE / "case-2.js"]
    loaded = [check_case.load(f) for f in [*files, *(settings.HERE / "cases").glob("*.json")]]
    covers = [c.get("cover") or c["cities"][0]["id"] for c in loaded]
    assert len(set(covers)) == len(covers)


@pytest.mark.parametrize("who", ["public", "link"])
def test_a_hidden_case_is_gone_until_it_is_shown_again(ask, case, who):
    case_id = str(uuid.uuid4())
    file = settings.CASES / f"{case_id}.json"
    file.write_text(json.dumps({**case, "id": case_id, "made": 1, "order": {**ORDER, "who": who}}))
    old = settings.CASES / "1798369919698.json"  # the first cases have a number as id
    old.write_text(json.dumps({**case, "id": 1798369919698}))

    def seen():
        listed = {str(c["id"]) for c in json.loads(ask("/api/cases")[1])}
        return listed, ask(f"/api/case/{case_id}")[0], ask(f"/api/job/{case_id}")[0]

    book.jobs[case_id] = {"id": case_id, "status": "done", "title": case["title"], **ORDER}
    everything = ({old.stem, case_id} if who == "public" else {old.stem}, 200, 200)
    assert seen() == everything
    assert not (settings.CASES / "cases.db").exists()  # looking must not create it

    for one in (case_id, old.stem, case_id):  # hiding twice is fine
        hide.main([one], settings.CASES)
    assert seen() == (set(), 404, 404)
    assert file.is_file()
    assert len(cases.saved_cases()) == 2  # nod still sees them, so they are not written again

    for one in (case_id, old.stem):
        hide.main(["--show", one], settings.CASES)
    assert seen() == everything


def saved(case, name="", **more):
    """A private case as the server saves one."""
    case_id = str(uuid.uuid4())
    c = {**case, "id": case_id, "made": 1, "order": {**ORDER, "who": "link"}, **more}
    file = settings.CASES / f"{name}{case_id}.json"
    file.write_text(json.dumps(c, ensure_ascii=False))
    return case_id, file


def test_a_private_case_is_listed_once_published_and_no_longer_after_undo(ask, case):
    case_id, file = saved(case, title="Kraków")
    before = json.loads(file.read_text())

    def listed():
        assert ask(f"/api/case/{case_id}")[0] == 200  # its address works all the time
        return [c["id"] for c in json.loads(ask("/api/cases")[1])]

    assert listed() == []
    for _ in range(2):  # twice is fine
        publish.main([case_id], settings.CASES)
        assert listed() == [case_id]
    assert json.loads(file.read_text()) == {**before, "order": {**ORDER, "who": "public"}}
    publish.main(["--undo", case_id], settings.CASES)
    assert listed() == []
    assert json.loads(file.read_text()) == before
    assert [f.name for f in settings.CASES.iterdir()] == [file.name]  # nothing left behind


def test_what_cannot_be_published_stays_as_it_was(case):
    draft, _ = saved(case, "draft-")
    hidden, _ = saved(case)
    hide.main([hidden], settings.CASES)
    old = settings.CASES / "1798369919698.json"
    old.write_text(json.dumps({**case, "id": 1798369919698}))
    before = {f: f.read_bytes() for f in settings.CASES.glob("*.json")}
    for args, why in (
        ([], "No such case"),
        (["nope"], "No such case"),
        ([draft], "No such case"),
        ([f"draft-{draft}"], "No such case"),
        (["--show", hidden], "No such case"),
        ([hidden], "hidden"),
        ([old.stem], "always public"),
    ):
        with pytest.raises(SystemExit, match=why):
            publish.main(args, settings.CASES)
    assert {f: f.read_bytes() for f in settings.CASES.glob("*.json")} == before


def test_a_failed_save_leaves_the_case_whole(case, monkeypatch):
    case_id, file = saved(case)
    before = file.read_bytes()
    monkeypatch.setattr(Path, "replace", lambda *_: (_ for _ in ()).throw(OSError("full")))
    with pytest.raises(OSError, match="full"):
        publish.main([case_id], settings.CASES)
    assert file.read_bytes() == before


@pytest.mark.parametrize("args", [["nope"], ["--hide", "1"], ["--show"], ["1", "1"]])
def test_a_mistyped_hide_command_changes_nothing(case, args):
    (settings.CASES / "1.json").write_text(json.dumps({**case, "id": 1}))
    with pytest.raises(SystemExit):
        hide.main(args, settings.CASES)
    assert hide.hidden(settings.CASES) == set()


def test_plays_are_only_numbers_and_the_report_keeps_private_cases_private(ask, case):
    ids = {who: str(uuid.uuid4()) for who in ("public", "link", "deleted")}
    for who, one in ids.items():
        c = {**case, "id": one, "title": f"The {who} case", "order": {**ORDER, "who": who}}
        (settings.CASES / f"{one}.json").write_text(json.dumps(c))

    def play(one, what):
        assert ask("/api/play", {"case": one, "what": what}, {"X-New-Case": "1"})[:2] == (204, b"")

    for what in ("started", *records.PLAYS):
        play(ids["public"], what)
    for one in (ids["link"], ids["deleted"], "lisbon"):
        play(one, "started")
    play(ids["link"], "timeout")
    (settings.CASES / f"{ids['deleted']}.json").unlink()

    with records.opened(settings.CASES) as db:
        rows = db.execute("SELECT * FROM plays").fetchall()
        day = db.execute("SELECT DATE('now')").fetchone()[0]
    assert (ids["public"], day, "started", 2) in rows
    assert len(rows) == len(records.PLAYS) + 4
    said = "\n".join(records.report(settings.CASES))
    words, *lines = said.splitlines()[-4:]
    public, private, lisbon = (
        next(line for line in lines if line.endswith(name))
        for name in ("The public case", "All private cases", "The Case of the Silent Nightingale")
    )
    assert words.split() == [
        *("started", "stop2", "stop3", "stop4", "stop5", "won", "wrongWarrant", "timeout"),
        *("gaveUp", "rank1", "rank2", "rank3", "buyer", "liar", "honest", "unsure"),
        *("vesper", "vesperCaught", "case"),
    ]
    assert public.split() == ["2", *"1" * 17, "The", "public", "case"]
    assert private.split() == ["2", *"0" * 6, "1", *"0" * 10, "All", "private", "cases"]
    assert lisbon.split()[:18] == ["1", *"0" * 17]
    assert public.index("The public") == private.index("All private") == words.index("case")
    assert "The link case" not in said
    assert not any(one in said for one in ids.values())


def test_the_two_built_in_cases_have_the_names_the_report_gives_them():
    built_in = [check_case.load(settings.HERE / file) for file in ("case.js", "case-2.js")]
    assert {c["cities"][0]["id"]: c["title"] for c in built_in} == records.BUILT_IN


def test_only_the_game_can_count_and_only_real_cases_and_words(ask, case):
    case_id, gone = str(uuid.uuid4()), str(uuid.uuid4())
    for one in (case_id, gone, f"draft-{case_id}"):
        (settings.CASES / f"{one}.json").write_text(json.dumps({**case, "id": one}))
    hide.main([gone], settings.CASES)
    good = {"case": case_id, "what": "won"}
    assert ask("/api/play", good)[0] == 403
    assert ask("/api/play", {**good, "what": "opened"})[0] == 403
    for bad in (
        {**good, "what": "cheated"},
        *({**good, "what": f"stop{n}"} for n in (1, 6)),
        *({**good, "what": f"rank{n}"} for n in (0, 4)),
        {**good, "what": ["won"]},
        {**good, "case": str(uuid.uuid4())},
        {**good, "case": gone},
        {"case": gone, "what": "opened"},
        {**good, "case": f"draft-{case_id}"},
        {**good, "case": "../cases/" + case_id},
        {**good, "case": 1},
        {"what": "won"},
        ["won"],
        b"not json",
        b"x" * 2000,
    ):
        assert ask("/api/play", bad, {"X-New-Case": "1"})[0] == 400
    assert not (settings.CASES / "attempts.db").exists()


def moments(sql="SELECT * FROM moments"):
    with records.opened(settings.CASES) as db:
        return db.execute(sql).fetchall()


def test_an_opening_and_a_start_save_the_minute_and_nothing_about_who(ask):
    with sqlite3.connect(settings.CASES / "attempts.db") as db:  # from before there were times
        db.execute(
            "CREATE TABLE plays (case_id TEXT, day TEXT, what TEXT, times INTEGER, PRIMARY KEY (case_id, day, what))"
        )
        db.execute("INSERT INTO plays VALUES ('london', '2026-12-27', 'started', 7)")
    for what in ("opened", "started", "stop2", "won"):
        sent = {"case": "london", "what": what, "who": "somebody"}
        assert ask("/api/play", sent, {"X-New-Case": "1", "User-Agent": "a browser"})[0] == 204
    assert [row[1] for row in moments("PRAGMA table_info(moments)")] == ["case_id", "what", "at"]
    rows = moments()
    assert [row[:2] for row in rows] == [("london", "opened"), ("london", "started")]
    for *_, at in rows:
        saved = datetime.strptime(at, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)  # no seconds
        assert timedelta(0) <= datetime.now(UTC) - saved < timedelta(minutes=2)
    totals = dict(moments("SELECT what, SUM(times) FROM plays GROUP BY what"))
    assert totals == {"started": 8, "stop2": 1, "won": 1}  # an opening is no play


def test_a_burst_of_openings_cannot_fill_the_disk(ask, monkeypatch):
    monkeypatch.setattr(records, "MOMENTS_A_DAY", 3)

    def play(case_id, what):
        assert ask("/api/play", {"case": case_id, "what": what}, {"X-New-Case": "1"})[0] == 204

    for _ in range(3):
        play("london", "opened")
        play("london", "started")
    play("lisbon", "opened")
    count = "SELECT case_id, COUNT(*) FROM moments GROUP BY case_id"
    assert dict(moments(count)) == {"london": 3, "lisbon": 1}
    assert moments("SELECT times FROM plays") == [(3,)]  # the total goes on
    moments("UPDATE moments SET at = '2026-12-01 10:00'")
    play("london", "opened")
    assert dict(moments(count)) == {"london": 4, "lisbon": 1}  # a new day


def test_a_broken_record_does_not_stop_a_play(ask):
    (settings.CASES / "attempts.db").write_text("not a database" * 100)
    sent = {"case": "london", "what": "started"}
    assert ask("/api/play", sent, {"X-New-Case": "1"})[0] == 204


def test_head_has_no_body(ask):
    assert ask("/", method="HEAD")[:2] == (200, b"")


START = {"X-New-Case": "1"}


def test_starting_a_case(ask, monkeypatch):
    started = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: started.append(args))
    assert ask("/api/new", ORDER)[0] == 403  # another website cannot send the header
    for bad in (b"", b"{", b"[]", b"null", b'"x"', b"x" * 2000):
        assert ask("/api/new", bad, START)[0] == 400
    for bad in (
        {**ORDER, "place": "bombay-1973"},
        {**ORDER, "mood": ["dry"]},
        {"place": "world"},
        {**ORDER, "players": "my friend Alex"},
        {**ORDER, "players": None},
    ):
        assert ask("/api/new", bad, START)[0] == 400
    assert started == []

    status, body, _ = ask(
        "/api/new", {**ORDER, "extra": "ignore the brief", "occasion": "birthday"}, START
    )
    assert status == 202
    assert json.loads(body)["status"] == "queued"
    assert "extra" not in json.loads(body)
    desk.writers.shutdown()
    assert started == [(json.loads(body)["id"], ORDER)]


def test_an_order_can_name_a_city_to_start_in_and_a_real_theft(ask, monkeypatch):
    started = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: started.append(args))
    wishes = {"start": "Lisbon", "theft": "real"}
    status, body, _ = ask("/api/new", {**ORDER, **wishes}, START)
    assert status == 202
    assert json.loads(body).items() >= wishes.items()  # "Try again" sends them back
    assert ask("/api/new", {**ORDER, "start": "", "theft": ""}, START)[0] == 202
    desk.writers.shutdown()
    assert [order for _, order in started] == [{**ORDER, **wishes}, ORDER]


@pytest.mark.parametrize(
    "wrong",
    [
        {"start": "Atlantis"},
        {"start": "Lisbon", "place": "asia"},
        {"start": "Berlin", "place": "berlin"},
        {"theft": "a bank"},
        {"start": ["Lisbon"]},
    ],
)
def test_a_wish_that_is_not_on_the_list_is_refused(ask, wrong):
    assert ask("/api/new", {**ORDER, **wrong}, START)[0] == 400


def test_the_cities_to_start_in_come_with_the_places_they_suit(ask):
    status, body, _ = ask("/api/starts")
    cities = {city["name"]: city for city in json.loads(body)}
    assert status == 200
    lisbon = {"name": "Lisbon", "country": "Portugal", "in": ["europe"], "picture": "lisbon"}
    assert cities["Lisbon"] == lisbon
    assert cities["Istanbul"]["picture"] == "istanbul"  # our cases write the country as Türkiye
    assert cities["Buenos Aires"]["picture"] == "buenosaires"  # well known, and in no public case
    assert cities["New York City"]["picture"] == "newyorkcity"
    assert "picture" not in cities["Constantine"]


def test_a_city_that_only_a_private_case_visits_has_no_picture_to_choose_it_by(ask, monkeypatch):
    """A picture would tell that a private case went there."""
    case = {"id": "x", "cities": [{"id": "lima", "name": "Lima", "country": "Peru"}]}
    for order, seen in [({"who": "link"}, False), ({"who": "all"}, True)]:
        monkeypatch.setattr(cases, "saved_cases", lambda order=order: [{**case, "order": order}])
        cities = {city["name"]: city for city in json.loads(ask("/api/starts")[1])}
        assert ("picture" in cities["Lima"]) == seen
    assert all(set(city["in"]) <= set(menu.PLACES) for city in cities.values())


def test_an_order_from_a_page_without_who_is_playing_counts_as_no_choice(ask, monkeypatch):
    started = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: started.append(args))
    status, body, _ = ask("/api/new", OLD_ORDER, START)
    desk.writers.shutdown()
    assert status == 202
    assert started == [(json.loads(body)["id"], ORDER)]


@pytest.mark.parametrize("status", ["queued", "running", "failed"])
def test_a_saved_order_from_before_who_is_playing_goes_on(monkeypatch, status):
    started = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: started.append(args))
    case_id = str(uuid.uuid4())
    job = {"id": case_id, "status": status, "says": "", **OLD_ORDER}
    (settings.CASES / "queue").write_text(json.dumps({case_id: job}))
    restart(monkeypatch)
    desk.writers.shutdown()
    assert started == ([] if status == "failed" else [(case_id, ORDER)])
    assert book.job_of(case_id)["players"] == "any"  # "Try again" sends it back


def test_the_records_keep_who_plays_also_beside_older_orders():
    with sqlite3.connect(settings.CASES / "attempts.db") as db:  # as it is on the server today
        db.execute(
            "CREATE TABLE attempts (id TEXT PRIMARY KEY, started TEXT DEFAULT CURRENT_TIMESTAMP, "
            "ended TEXT, result TEXT, place TEXT, loot TEXT, subject TEXT, mood TEXT, who TEXT)"
        )
        db.execute(
            "INSERT INTO attempts (id, place, subject, mood) VALUES ('old', 'berlin', 'any', 'dry')"
        )
    records.begin(settings.CASES, "new", {**ORDER, "players": "family"})
    with records.opened(settings.CASES) as db:
        rows = db.execute("SELECT id, place, players FROM attempts").fetchall()
    assert rows == [("old", "berlin", None), ("new", "world", "family")]
    assert "2 attempts" in "\n".join(records.report(settings.CASES))


def test_every_order_is_private_even_when_it_asks_to_be_public(ask, case, monkeypatch):
    monkeypatch.setattr(talk, "nod_login", dict)
    monkeypatch.setattr(talk, "ask_nod", lambda *_: case)
    monkeypatch.setattr(solving, "solve", answers)
    monkeypatch.setattr(pictures, "paint", lambda *_: None)
    case_id = json.loads(ask("/api/new", {**ORDER, "who": "public"}, START)[1])["id"]
    deadline = time.time() + 10
    while book.jobs[case_id]["status"] != "done" and time.time() < deadline:
        time.sleep(0.02)
    assert json.loads(ask(f"/api/job/{case_id}")[1])["title"] == case["title"]

    status, body, _ = ask(f"/api/case/{case_id}")
    assert (status, json.loads(body)["title"]) == (200, case["title"])
    assert json.loads(body)["order"]["who"] == "link"
    job, listed = ask("/api/job")[1].decode(), ask("/api/cases")[1].decode()
    for secret in (case_id, case["title"]):
        assert secret not in job
        assert secret not in listed
    for guess in (str(uuid.uuid4()), "../case", f"{case_id}.json", "1798369295620"):
        assert ask(f"/api/case/{guess}")[0] == 404
    book.jobs.clear()  # the queue file forgets old cases, but not the person who ordered one
    old = json.loads(ask(f"/api/job/{case_id}")[1])
    assert (old["status"], old["title"]) == ("done", case["title"])
    book.jobs[case_id] = {"id": case_id, "status": "done"}
    (settings.CASES / f"{case_id}.json").unlink()  # deleted by hand
    assert ask(f"/api/job/{case_id}")[0] == 404


@pytest.mark.parametrize("status", ["queued", "running"])
def test_a_public_order_from_an_older_version_is_finished_as_a_private_one(monkeypatch, status):
    started = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: started.append(args))
    case_id = str(uuid.uuid4())
    job = {"id": case_id, "status": status, "says": "", **ORDER, "who": "public"}
    (settings.CASES / "queue").write_text(json.dumps({case_id: job}))
    restart(monkeypatch)
    desk.writers.shutdown()
    assert started == [(case_id, {**ORDER, "who": "link"})]


def test_a_restart_does_not_undo_a_publish(case):
    case_id, file = saved(case)
    publish.main([case_id], settings.CASES)
    published = file.read_bytes()
    pipeline.make_case(case_id, menu.Order(**ORDER).private())
    assert book.jobs[case_id]["status"] == "done"
    assert file.read_bytes() == published


def test_a_draft_that_passed_is_finished_after_a_restart(case, monkeypatch):
    monkeypatch.setattr(pictures, "paint", lambda *_: None)
    case_id, draft = saved(case, "draft-")
    pipeline.make_case(case_id, menu.Order(**ORDER).private())
    (done,) = cases.saved_cases()
    assert done["id"] == case_id
    assert not cases.listed(done)
    assert not draft.exists()


ITEM = {
    "since": "2026-12-27T13:36:08.030Z",
    "title": "Write a noir case in case-secret.json",
    "step": "I'm stuck on  the Porto leg",
    "doing": "tool",
    "tool": "Reading en.wikipedia.org",
    "recent": [{"summary": "private notes"}],
}


@pytest.mark.parametrize(
    ("tool", "doing"),
    [
        ("Reading en.wikipedia.org", "Reading en.wikipedia.org"),
        ("Reading case-secret file.json", "Using its tools"),
        ("Searching for secret", "Searching the web"),
        ("Running secret.py", "Using its tools"),
        (None, "Thinking"),
    ],
)
def test_the_person_who_ordered_hears_only_what_nod_does_and_thinks(tool, doing):
    item = {**ITEM, "tool": tool}
    assert list(live_view.overheard(item)) == [
        ("doing", doing),
        ("thinking", "I'm stuck on the Porto leg"),
    ]


def test_nods_words_never_hold_the_key_to_another_case():
    other = str(uuid.uuid4())
    step = f"I see case-{other}.json and {other[:-1].upper()} next to mine"
    for tool in (f"Reading case-{other}.json", f"Reading {other}.example.com"):
        said = list(live_view.overheard({**ITEM, "tool": tool, "step": step}))
        assert said == [
            ("doing", "Using its tools"),
            ("thinking", "I see a case file and a case file next to mine"),
        ]


def test_nods_events_are_followed_for_this_case_only(monkeypatch):
    monkeypatch.undo()  # the real follow_nod, with a fake connection
    monkeypatch.setattr(live_view, "told", {})
    finished = threading.Event()
    old = {**ITEM, "title": "Write case-other.json", "step": "Something else"}

    class Events(list):
        __enter__ = lambda self: self  # noqa: E731
        __exit__ = lambda *_: finished.set()  # noqa: E731

    lines = [{"type": "refresh"}, {"type": "activity", "items": [old, ITEM, ITEM]}]
    events = Events([b": keepalive", *(b"data: " + json.dumps(line).encode() for line in lines)])
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_, **__: events)
    live_view.follow_nod({}, "secret", finished)
    assert list(live_view.told) == ["secret"]
    assert live_view.told["secret"] == [
        {"doing": "Reading en.wikipedia.org"},
        {"thinking": "I'm stuck on the Porto leg"},
    ]


def test_the_timeline_shows_where_the_time_went(case):
    ids = [str(uuid.uuid4()) for _ in range(2)]
    for case_id in ids:
        records.begin(settings.CASES, case_id, {**ORDER, "who": "link"})
    journal.writing.case = ids[0]
    progress.at("research")
    live_view.tell(ids[0], "doing", "Searching the web")
    live_view.tell(
        ids[0], "doing", "Searching the web"
    )  # nod repeats itself, and only a change counts
    live_view.tell(ids[0], "doing", "Reading en.wikipedia.org")
    live_view.tell(ids[0], "thinking", "The thief is Mara")
    progress.at("check")
    with records.opened(settings.CASES) as db:
        saved = db.execute("SELECT kind, what FROM steps ORDER BY rowid").fetchall()
        db.execute("UPDATE steps SET at = DATETIME(at, '-5 minutes') WHERE what = 'research'")
    assert saved == [
        ("stage", "research"),
        ("doing", "Searching the web"),
        ("doing", "Reading en.wikipedia.org"),
        ("stage", "check"),
        ("doing", "Pen down while its case is tested"),
    ]
    (settings.CASES / f"{ids[0]}.json").write_text(json.dumps(case))
    records.end(settings.CASES, ids[0], "done")
    said = "\n".join(records.report(settings.CASES))
    label = f"{case['cities'][0]['id']}-{ids[0][:8]}"
    assert f"{label}  research 5.0, check 0.0  (1 searches, 1 pages)" in said
    assert "not finished" not in said.split("Where the time went")[1]
    assert f"{ORDER['place']}-{ids[1][:8]}" in said  # no case yet, so the place that was ordered
    assert not any(case_id in said for case_id in ids)  # a whole id opens a private case


def test_the_timeline_forgets_old_attempts_and_never_stops_a_case(monkeypatch):
    monkeypatch.setattr(records, "KEEP", 1)
    for case_id in ("old", "new"):
        records.begin(settings.CASES, case_id, {**ORDER, "who": "link"})
        records.step(settings.CASES, case_id, "stage", "research")
    records.begin(settings.CASES, "newest", {**ORDER, "who": "link"})
    with records.opened(settings.CASES) as db:
        assert db.execute("SELECT * FROM steps").fetchall() == []
    monkeypatch.setattr(settings, "CASES", settings.CASES / "missing")
    live_view.tell("newest", "doing", "Thinking")
    assert live_view.told["newest"] == [{"doing": "Thinking"}]


def test_live_lines_are_streamed_from_the_first_and_end_with_the_case(ask):
    case_id = str(uuid.uuid4())
    live = f"/api/live/{case_id}"
    assert ask(live)[0] == 204  # nobody ordered it
    book.change(case_id, status="running", **ORDER)
    live_view.tell(99, "doing", "Reading for another case")
    live_view.tell(case_id, "doing", "Thinking")
    got = []
    viewer = threading.Thread(target=lambda: got.append(ask(live)))
    viewer.start()
    time.sleep(0.2)
    book.change(case_id, status="done")
    live_view.tell(case_id, "thinking", "Nearly there")
    viewer.join(5)
    status, body, headers = got[0]
    assert (status, headers["Content-Type"]) == (200, "text/event-stream")
    assert body.decode() == 'data: {"doing": "Thinking"}\n\ndata: {"thinking": "Nearly there"}\n\n'


def test_cases_are_listed_oldest_first_with_old_and_new_ids(ask):
    for c in ({"id": "b", "made": 30}, {"id": 10}, {"id": "a", "made": 20}):
        (settings.CASES / f"{c['id']}.json").write_text(json.dumps(c))
    (settings.CASES / "draft-c.json").write_text("half a ca")
    assert [c["id"] for c in json.loads(ask("/api/cases")[1])] == [10, "a", "b"]


def balance(monkeypatch, left, key_limit):
    """Pretends to be OpenRouter. Returns the list of questions asked."""
    asked = []

    def reply(url, **_):
        asked.append(url)
        if url.endswith("/credits"):
            return {"data": {"total_credits": 250, "total_usage": 250 - left}}, {}
        return {"data": {"limit_remaining": key_limit}}, {}

    monkeypatch.setattr(outside, "call", reply)
    return asked


@pytest.mark.parametrize(
    ("left", "key_limit", "out"),
    [(0.49, 45, True), (20, 0.49, True), (0.51, 45, False), (20, None, False)],
)
def test_no_case_starts_without_credit(ask, monkeypatch, left, key_limit, out):
    monkeypatch.setattr(pipeline, "make_case", lambda *_: None)
    asked = balance(monkeypatch, left, key_limit)
    assert json.loads(ask("/api/credit")[1]) == {"outOfCredit": out}
    status, body, _ = ask("/api/new", ORDER, START)
    assert (status, json.loads(body).get("outOfCredit", False)) == (503 if out else 202, out)
    assert len(asked) == 2  # once a minute, not once a visitor


def test_an_order_waits_for_a_credit_check_that_is_still_running(monkeypatch):
    asked = balance(monkeypatch, 0.22, 45)
    reply, asking = outside.call, threading.Event()

    def slow(url, **more):
        asking.set()
        time.sleep(0.2)
        return reply(url, **more)

    monkeypatch.setattr(outside, "call", slow)
    monkeypatch.setattr(pipeline, "make_case", lambda *_: None)
    visitor = threading.Thread(target=ai.out_of_credit)
    visitor.start()
    assert asking.wait(5)
    assert desk.start_case(ORDER)[0] == 503
    visitor.join()
    assert len(asked) == 2  # both used the same answer


def test_the_front_page_never_waits_for_openrouter(ask, monkeypatch):
    asked = balance(monkeypatch, 0.22, 45)
    assert ask("/api/job")[0] == ask("/api/cases")[0] == 200
    assert asked == []


def test_a_top_up_reopens_orders_and_an_unreadable_balance_never_closes_them(monkeypatch):
    balance(monkeypatch, 0.22, 45)
    assert ai.out_of_credit()
    balance(monkeypatch, 20, 45)
    assert ai.out_of_credit()  # still the answer from a moment ago
    assert not ai.out_of_credit(max_age=0)
    balance(monkeypatch, 0.22, 45)
    assert ai.out_of_credit(max_age=0)
    monkeypatch.setattr(outside, "call", lambda *_, **__: ({"error": "no"}, {}))
    assert not ai.out_of_credit(max_age=0)


def test_a_case_that_fails_for_lack_of_credit_says_so(monkeypatch):
    balance(monkeypatch, 20, 45)
    assert not ai.out_of_credit()  # there was enough when the case started
    balance(monkeypatch, 0.22, 45)
    write(monkeypatch, [])
    assert (book.jobs[99]["status"], book.jobs[99]["reason"]) == ("failed", "credit")
    assert book.jobs[99]["says"] in LINES["dry"]["credit"]


def test_three_cases_are_written_at_once_and_the_rest_wait_their_turn(ask, monkeypatch):
    book.jobs.clear()
    order_of_work, go_on = [], threading.Semaphore(0)

    def slow(case_id, _order):
        book.change(case_id, status="running")
        order_of_work.append(case_id)
        go_on.acquire(timeout=5)
        book.change(case_id, status="done")

    def until(count):
        deadline = time.time() + 5
        while len(order_of_work) < count and time.time() < deadline:
            time.sleep(0.01)
        time.sleep(0.05)  # long enough for one too many to start
        assert len(order_of_work) == count

    monkeypatch.setattr(pipeline, "make_case", slow)
    ids = [desk.start_case(ORDER)[1]["id"] for _ in range(5)]
    until(3)
    assert json.loads(ask("/api/job")[1]) == {
        "status": "running",
        "writing": 3,
        "waiting": 2,
        "again": None,
    }
    assert [json.loads(ask(f"/api/job/{i}")[1]).get("ahead") for i in ids[2:]] == [None, 0, 1]
    go_on.release()
    until(4)
    assert order_of_work[3] == ids[3]
    assert json.loads(ask(f"/api/job/{ids[4]}")[1])["ahead"] == 0
    go_on.release(9)
    desk.writers.shutdown()
    assert json.loads(ask("/api/job")[1])["status"] == "idle"
    assert ask(f"/api/job/{uuid.uuid4()}")[0] == 404


def test_a_case_waits_only_for_its_own_task_and_briefs_go_in_one_at_a_time(monkeypatch):
    """A pretend nod whose chat takes a moment, with a task for another case that never ends."""
    tasks, chat, most_at_once = [{"status": "working", "title": "case-other.json"}], [], []

    def nod(_url, body=None, *_args, **_kwargs):
        if body:
            chat.append(time.time())
            tasks.append({"status": "done", "title": body["text"]})
            return None, {}
        talking = [sent for sent in chat if time.time() - sent < 0.1]
        most_at_once.append(len(talking))
        turns = [{"source": "user", "status": "running"}] if talking else []
        return {"turns": [*turns, {"source": "task", "status": "running"}], "tasks": tasks}, {}

    monkeypatch.setattr(outside, "call", nod)
    rest = time.sleep
    monkeypatch.setattr(time, "sleep", lambda _: rest(0.01))
    monkeypatch.setattr(talk, "read_case", lambda file, _since: file)
    with ThreadPoolExecutor(3) as pool:
        files = [f"case-{n}.json" for n in range(3)]
        assert list(pool.map(lambda f: talk.ask_nod({}, f, f), files, timeout=10)) == files
    assert max(most_at_once) == 1
    tasks.append({"status": "working", "title": "case-9.json"})
    ended = threading.Event()
    late = threading.Thread(target=lambda: (talk.ask_nod({}, "x", "case-9.json"), ended.set()))
    late.start()
    assert not ended.wait(0.4)  # its own task is still at work
    next(task for task in tasks if task["title"] == "case-9.json")["status"] = "done"
    assert ended.wait(5)


def test_the_sprite_stays_awake_until_the_last_case_is_finished(case, monkeypatch):
    calls = []
    monkeypatch.setattr(outside, "keep_awake", lambda *args: calls.append(args[0]))
    book.change("another", status="running", **ORDER)
    write(monkeypatch, [case])
    assert "--release" not in calls
    book.change("another", status="done")
    write(monkeypatch, [case])
    assert calls[-1] == "--release"


def test_a_case_that_waited_until_the_credit_ran_out_never_reaches_nod(monkeypatch):
    balance(monkeypatch, 0.22, 45)
    assert write(monkeypatch, []) == []
    assert (book.jobs[99]["status"], book.jobs[99]["reason"]) == ("failed", "credit")


def test_many_clicks_at_once_never_overfill_the_queue(monkeypatch):
    book.jobs.clear()
    monkeypatch.setattr(pipeline, "make_case", lambda *_: None)
    codes = []
    clicks = [
        threading.Thread(target=lambda: codes.append(desk.start_case(ORDER)[0])) for _ in range(20)
    ]
    for click in clicks:
        click.start()
    for click in clicks:
        click.join()
    assert sorted(codes) == [202] * 13 + [409] * 7


# ---------- Only people order ----------


@pytest.fixture
def turnstile(monkeypatch):
    """Switches the check on. Cloudflare says yes to "a person", and the list holds what it was asked."""
    asked = []

    def cloudflare(url, body, timeout):
        asked.append((url, body, timeout))
        if body["response"] == "no connection":
            raise OSError("no connection")
        answer = body["response"]
        host = "elsewhere.example" if "elsewhere" in answer else "onthefly.cc"
        return {"success": answer != "a script", "action": answer[:5], "hostname": host}, {}

    monkeypatch.setattr(person, "KEYS", ("the site key", "the secret key"))
    monkeypatch.setattr(person, "outside", SimpleNamespace(call=cloudflare))
    monkeypatch.setattr(pipeline, "make_case", lambda case_id, _: book.change(case_id, status="x"))
    return asked


@pytest.mark.parametrize(
    "answer",
    [None, "", "a script", "other page", "order elsewhere", "no connection", "x" * 2049],
)
@pytest.mark.usefixtures("turnstile")
def test_without_a_yes_from_cloudflare_nothing_is_ordered(ask, answer):
    before = set(book.jobs)
    headers = START if answer is None else {**START, "X-Person": answer}
    status, body, _ = ask("/api/new", ORDER, headers)
    assert (status, json.loads(body)["check"]) == (403, True)
    assert set(book.jobs) == before


def test_a_person_can_order_and_only_the_answer_goes_to_cloudflare(ask, turnstile):
    assert ask("/api/new", ORDER, {**START, "X-Person": "order it"})[0] == 202
    [(url, body, _)] = turnstile
    assert url == "https://challenges.cloudflare.com/turnstile/v0/siteverify"
    assert body == {"secret": "the secret key", "response": "order it"}


def test_a_device_of_the_owner_needs_no_check(ask, turnstile):
    devices.add(devices.link_for("phone"), PHONE)
    assert ask("/api/new", ORDER, {**START, "X-Order-Device": PHONE})[0] == 202
    assert turnstile == []


@pytest.mark.usefixtures("turnstile")
def test_only_the_order_page_may_load_the_check(ask):
    policy = {path: ask(path)[2]["Content-Security-Policy"] for path in ("/story", "/", "/how")}
    assert policy["/story"].count("https://challenges.cloudflare.com") == 2
    assert "cloudflare" not in policy["/"] + policy["/how"]
    assert json.loads(ask("/api/job")[1])["check"] == "the site key"


def test_without_keys_there_is_no_check(ask, tmp_path):
    assert "check" not in json.loads(ask("/api/job")[1])
    assert "cloudflare" not in ask("/story")[2]["Content-Security-Policy"]
    file = tmp_path / "turnstile"
    assert person.keys_in(file) is None
    file.write_text("only-one\n")
    assert person.keys_in(file) is None
    file.write_text("site\nsecret\n")
    assert person.keys_in(file) == ("site", "secret")


@pytest.mark.parametrize("says", ["", "Content-Length: 10\r\n"])
def test_a_body_that_is_longer_than_it_says_is_not_kept(ask, says):
    """A request that comes in pieces can be longer than its header says."""
    head = (
        "POST /api/play HTTP/1.1\r\nHost: x\r\nX-New-Case: 1\r\n"
        f"Transfer-Encoding: chunked\r\n{says}\r\n"
    )
    with socket.create_connection(("127.0.0.1", ask.port), timeout=10) as line:
        line.sendall(head.encode() + b"800\r\n" + b"a" * 2048 + b"\r\n")  # and no end
        assert line.recv(100).startswith(b"HTTP/1.1 400")


# ---------- How often one visitor may ask ----------

ADDRESS = "203.0.113.7"


def through_the_worker(address=ADDRESS, proof="the secret", **more):
    return {limits.ADDRESS_HEADER: address, limits.SECRET_HEADER: proof, **START, **more}


@pytest.fixture
def clock(monkeypatch):
    """Switches the limits on, at 23:58:20 UTC today. The test moves the time."""
    late = datetime.now(UTC).replace(hour=23, minute=58, second=20, microsecond=0)
    now = SimpleNamespace(time=late.timestamp())
    monkeypatch.setattr(limits, "SECRET", "the secret")
    monkeypatch.setattr(limits, "clock", lambda: now.time)
    monkeypatch.setattr(pipeline, "make_case", lambda case_id, _: book.change(case_id, status="x"))
    return now


def test_a_sixth_order_on_one_day_is_refused_and_another_visitor_can_still_order(ask, clock):
    codes = [ask("/api/new", ORDER, through_the_worker())[0] for _ in range(5)]
    assert codes == [202] * 5
    status, body, headers = ask("/api/new", ORDER, through_the_worker())
    assert (status, headers["Retry-After"]) == (429, "100")
    said = json.loads(body)
    assert said["again"] == (clock.time + 100) * 1000  # midnight UTC
    assert "Five orders a day" in said["error"]
    assert ask("/api/new", ORDER, through_the_worker("203.0.113.8"))[0] == 202
    clock.time += 99
    assert ask("/api/new", ORDER, through_the_worker())[0] == 429
    clock.time += 1
    assert ask("/api/new", ORDER, through_the_worker())[0] == 202


PHONE, LAPTOP = "a" * 64, "b" * 64  # what these browsers made up


def order_from(ask, device):
    return ask("/api/new", ORDER, through_the_worker(**{"X-Order-Device": device}))


def add(ask, code, device, headers=None):
    return ask("/api/device", {"code": code, "secret": device}, headers or through_the_worker())


@pytest.mark.usefixtures("clock")
def test_orders_of_a_device_have_no_limit_and_leave_the_five_of_the_connection(ask):
    assert add(ask, devices.link_for("phone"), PHONE)[0] == 200
    assert [order_from(ask, PHONE)[0] for _ in range(6)] == [202] * 6
    codes = [ask("/api/new", ORDER, through_the_worker())[0] for _ in range(6)]
    assert codes == [202] * 5 + [429]
    assert order_from(ask, PHONE)[0] == 202


@pytest.mark.usefixtures("clock")
def test_an_order_says_whether_it_is_ours_and_not_from_which_device(ask):
    add(ask, devices.link_for("phone"), PHONE)
    for device in (PHONE, LAPTOP):
        assert order_from(ask, device)[0] == 202
    with records.opened(settings.CASES) as db:
        rows = db.execute("SELECT ours FROM attempts ORDER BY rowid").fetchall()
    assert rows == [("yes",), (None,)]


@pytest.mark.parametrize("given", ["", " ", LAPTOP, PHONE[:-1], devices.code_of(PHONE), "\xe9"])
@pytest.mark.usefixtures("clock")
def test_an_unknown_device_does_not_get_around_the_limit(ask, given):
    add(ask, devices.link_for("phone"), PHONE)
    assert [order_from(ask, given)[0] for _ in range(6)] == [202] * 5 + [429]


@pytest.mark.usefixtures("clock")
def test_the_shared_pass_from_before_no_longer_works(ask):
    devices.FILE.with_name("order-pass").write_text("the pass")
    headers = through_the_worker(**{"X-Order-Pass": "the pass"})
    codes = [ask("/api/new", ORDER, headers)[0] for _ in range(6)]
    assert codes == [202] * 5 + [429]


@pytest.mark.usefixtures("clock")
def test_a_removed_device_ends_at_once_and_the_others_stay(ask):
    for name, device in (("phone", PHONE), ("laptop", LAPTOP)):
        add(ask, devices.link_for(name), device)
    assert devices.remove("phone")
    assert [order_from(ask, PHONE)[0] for _ in range(6)] == [202] * 5 + [429]
    assert order_from(ask, LAPTOP)[0] == 202


@pytest.mark.usefixtures("clock")
def test_the_other_limits_also_count_for_a_device(ask, monkeypatch):
    add(ask, devices.link_for("phone"), PHONE)
    with monkeypatch.context() as now:
        now.setattr(book, "PER_DAY", 0)
        status, body, _ = order_from(ask, PHONE)
        assert status == 429
        assert "limit of new cases" in json.loads(body)["error"]
    monkeypatch.setitem(
        limits.LIMITS, "api", (3, 60)
    )  # the link and the order above were the first
    assert [order_from(ask, PHONE)[0] for _ in range(2)] == [202, 429]


def test_a_link_works_once_and_the_page_hears_why(ask):
    code = devices.link_for("phone")
    assert add(ask, code, PHONE, {"Content-Type": "application/json"})[0] == 403  # another website
    assert add(ask, code, PHONE)[0] == 200
    status, body, _ = add(ask, code, LAPTOP)
    assert (status, "used" in json.loads(body)["error"]) == (403, True)


@pytest.mark.usefixtures("clock")
def test_a_browser_can_ask_whether_it_has_the_badge(ask):
    def badge(device):
        status, body, _ = ask(
            "/api/badge", headers=through_the_worker(**{"X-Order-Device": device})
        )
        return status, json.loads(body)

    add(ask, devices.link_for("phone"), PHONE)
    assert badge(PHONE) == (200, {"badge": True})
    assert [badge(given) for given in ("", LAPTOP, devices.code_of(PHONE))] == [
        (200, {"badge": False})
    ] * 3
    devices.remove("phone")
    assert badge(PHONE) == (200, {"badge": False})


@pytest.mark.parametrize("sent", [None, [], "x", {}, {"code": 1, "secret": 2}, {"code": None}])
def test_nonsense_adds_no_device(ask, sent):
    devices.link_for("phone")
    assert ask("/api/device", sent if sent is not None else b"{", START)[0] == 403
    assert devices.everything()["devices"] == {}


@pytest.mark.usefixtures("clock")
def test_a_refused_order_does_not_count(ask, monkeypatch):
    for _ in range(6):
        assert ask("/api/new", {"place": "moon"}, through_the_worker())[0] == 400
    for module, name, value, code in (
        (book, "MAX_WAITING", -book.AT_ONCE, 409),
        (ai, "out_of_credit", lambda: True, 503),
        (book, "PER_DAY", 0, 429),
    ):
        with monkeypatch.context() as now:
            now.setattr(module, name, value)
            for _ in range(6):
                status, body, headers = ask("/api/new", ORDER, through_the_worker())
                assert status == code
            if code == 429:  # the limit of the whole site is still told apart
                assert "limit of new cases" in json.loads(body)["error"]
                assert 0 < int(headers["Retry-After"]) <= 24 * 60 * 60
    codes = [ask("/api/new", ORDER, through_the_worker())[0] for _ in range(6)]
    assert codes == [202] * 5 + [429]


@pytest.mark.usefixtures("clock")
def test_orders_at_the_same_moment_cannot_pass_the_limit(ask):
    with ThreadPoolExecutor(10) as clicks:
        sent = [clicks.submit(ask, "/api/new", ORDER, through_the_worker()) for _ in range(10)]
    assert sorted(one.result()[0] for one in sent) == [202] * 5 + [429] * 5


@pytest.mark.parametrize("secret", [None, "", "a guess", "the secret.", "\xe9"])
@pytest.mark.usefixtures("clock")
def test_an_invented_address_does_not_get_around_the_limit(ask, secret):
    def order(number):
        headers = through_the_worker(f"203.0.113.{number}", secret)
        forged = {"X-Forwarded-For": f"203.0.113.{number}", "Fly-Client-IP": f"203.0.113.{number}"}
        headers = {name: value for name, value in headers.items() if value is not None}
        return ask("/api/new", ORDER, headers | forged)[0]

    assert [order(number) for number in range(6)] == [202] * 5 + [429]
    assert ask("/api/new", ORDER, through_the_worker())[0] == 202  # not their fault


@pytest.mark.usefixtures("clock")
def test_without_a_secret_there_are_no_limits_for_a_visitor(ask, monkeypatch):
    monkeypatch.setattr(limits, "SECRET", "")
    monkeypatch.setattr(limits, "LIMITS", dict.fromkeys(limits.LIMITS, (0, 60)))
    for headers in (START, through_the_worker(), through_the_worker(proof="")):
        assert ask("/api/new", ORDER, headers)[0] == 202
        assert ask("/", headers=headers)[0] == 200
    assert limits.windows == {}


def test_every_kind_of_request_has_its_own_limit_and_the_window_opens_again(
    ask, clock, monkeypatch
):
    play = {"case": "london", "what": "opened"}
    kinds = {
        "play": (lambda: ask("/api/play", play, through_the_worker())),
        "api": (lambda: ask("/api/job", headers=through_the_worker())),
        "page": (lambda: ask("/robots.txt", headers=through_the_worker())),
    }
    assert limits.LIMITS == {
        "order": (5, 86400),
        "play": (60, 60),
        "api": (120, 60),
        "page": (600, 60),
    }
    for kind, most in (("play", 6), ("api", 12), ("page", 20)):  # the same rule, in less time
        monkeypatch.setitem(limits.LIMITS, kind, (most, 60))
    for kind, send in kinds.items():
        assert [send()[0] for _ in range(limits.LIMITS[kind][0])].count(429) == 0
        status, body, headers = send()
        assert (status, headers["Retry-After"]) == (429, "40")
        assert "again" not in json.loads(body)  # that would close the form for the day
    assert ask("/health", headers=through_the_worker())[0] == 200
    assert ask("/api/new", ORDER, through_the_worker())[0] == 429  # it is a call to the API too
    assert ask("/", headers=through_the_worker("203.0.113.8"))[0] == 200
    clock.time += 40
    assert [send()[0] for send in kinds.values()] == [204, 200, 200]


@pytest.mark.usefixtures("clock")
def test_a_browser_over_the_limit_gets_a_page(ask, monkeypatch):
    monkeypatch.setitem(limits.LIMITS, "page", (0, 60))
    status, body, headers = ask("/lisbon", headers=through_the_worker(**BROWSER))
    assert (status, headers["Content-Type"]) == (429, "text/html; charset=utf-8")
    assert '<a class="cta" href="">Try again</a>' in body.decode()
    assert "<img" not in body.decode()  # it would be refused as well


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        ("2001:db8:1:2::1", "2001:db8:1:2:ffff::9", True),
        ("2001:db8:1:200::1", "2001:db8:1:2ff::1", True),
        ("2001:db8:1:200::1", "2001:db8:1:300::1", False),
        ("::ffff:203.0.113.7", "203.0.113.7", True),
        ("no address", "", True),
    ],
)
def test_a_visitor_with_ipv6_is_a_whole_home(monkeypatch, one, other, same):
    monkeypatch.setattr(limits, "SECRET", "the secret")
    seen = [limits.address_in(through_the_worker(address)) for address in (one, other)]
    assert (seen[0] == seen[1]) == same


@pytest.mark.usefixtures("clock")
def test_nothing_about_the_visitor_is_written_down(ask, tmp_path, capfd, monkeypatch):
    code = devices.link_for("phone")
    for _ in range(2):
        add(ask, code, PHONE)
    for given in (PHONE, LAPTOP):
        for _ in range(6):
            order_from(ask, given)
    ask("/api/play", {"case": "london", "what": "opened"}, through_the_worker())
    monkeypatch.setattr(book, "summary", lambda: 1 / 0)
    assert ask("/api/job", headers=through_the_worker())[0] == 500
    codes = [code for _, seen in limits.windows.values() for code in seen]
    assert codes
    printed = capfd.readouterr()
    files = b"".join(file.read_bytes() for file in tmp_path.rglob("*") if file.is_file())
    files += devices.FILE.read_bytes()
    everything = files + printed.out.encode() + printed.err.encode() + repr(limits.windows).encode()
    assert b"ZeroDivisionError" in everything
    for trace in (ADDRESS, "the secret", code, PHONE, LAPTOP):
        assert trace.encode() not in everything
    for code in codes:
        assert code not in files
        assert code.hex().encode() not in everything.replace(repr(limits.windows).encode(), b"")
        assert repr(code) not in printed.out + printed.err


def new_process(monkeypatch):
    monkeypatch.setattr(limits, "windows", {})
    monkeypatch.setattr(limits, "key", b"")


def orders_of(ask, count, address=ADDRESS):
    return [ask("/api/new", ORDER, through_the_worker(address))[0] for _ in range(count)]


def test_a_restart_gives_no_new_orders_until_midnight(ask, clock, monkeypatch):
    assert orders_of(ask, 3) == [202] * 3
    new_process(monkeypatch)
    assert orders_of(ask, 3) == [202, 202, 429]
    new_process(monkeypatch)
    assert orders_of(ask, 1) == [429]
    assert orders_of(ask, 1, "203.0.113.8") == [202]
    clock.time += 100  # midnight UTC
    new_process(monkeypatch)
    assert ask("/", headers=through_the_worker())[0] == 200
    assert not limits.ORDERS.exists()  # any request of a new day removes the counts of the last one
    assert orders_of(ask, 1) == [202]


@pytest.mark.usefixtures("clock")
def test_the_kept_counts_hold_no_address_and_are_for_the_owner_only(ask):
    orders_of(ask, 1)
    assert ADDRESS not in limits.ORDERS.read_text()
    assert limits.ORDERS.stat().st_mode & 0o777 == 0o600
    assert list(limits.ORDERS.parent.iterdir()) == [limits.ORDERS]


@pytest.mark.parametrize(
    "damage",
    [
        "",
        "[]",
        "{",
        '{"window": 1}',
        "null",
        '{"window": NOW, "key": "", "counts": {}}',
        '{"window": NOW, "key": "zz", "counts": {}}',
        '{"window": NOW, "key": "KEY", "counts": {"00": "5"}}',
    ],
)
def test_damaged_counts_start_from_zero(ask, clock, monkeypatch, damage):
    today = str(int(clock.time // limits.DAY))
    limits.ORDERS.write_text(damage.replace("NOW", today).replace("KEY", "00" * 32))
    assert orders_of(ask, 6) == [202] * 5 + [429]
    new_process(monkeypatch)
    assert orders_of(ask, 1) == [429]


@pytest.mark.usefixtures("clock")
def test_counts_never_go_to_a_disk(ask, monkeypatch, capfd):
    monkeypatch.setattr(limits, "only_in_memory", lambda _: False)
    assert orders_of(ask, 6) == [202] * 5 + [429]  # they still count, until a restart
    assert not limits.ORDERS.exists()
    assert "order counts not kept" in capfd.readouterr().out


@pytest.mark.usefixtures("clock")
def test_an_order_is_accepted_when_its_count_cannot_be_kept(ask, monkeypatch, tmp_path):
    monkeypatch.setattr(limits, "ORDERS", tmp_path / "missing" / "orders")
    assert orders_of(ask, 6) == [202] * 5 + [429]


def test_a_folder_on_a_disk_is_told_from_one_in_memory(tmp_path, monkeypatch):
    monkeypatch.undo()
    mounts = tmp_path / "mounts"
    mounts.write_text(
        "/dev/vda / ext4 rw 0 0\ntmpfs /memory tmpfs rw 0 0\n/dev/vdb /data ext4 rw 0 0\n"
    )
    assert limits.only_in_memory(Path("/memory"), mounts)
    assert not limits.only_in_memory(Path("/data"), mounts)
    assert not limits.only_in_memory(Path("/dev"), mounts)
    assert not limits.only_in_memory(Path("/memory"), tmp_path / "none")  # as on a Mac


def test_the_secret_comes_from_a_file_without_its_line_break(tmp_path, monkeypatch):
    monkeypatch.delenv("WORKER_SECRET", raising=False)
    file = tmp_path / "worker-secret"
    assert limits.secret_in(file) == ""
    file.write_text("from the file\n")
    assert limits.secret_in(file) == "from the file"
    monkeypatch.setenv("WORKER_SECRET", "from the service ")
    assert limits.secret_in(file) == "from the service"


def test_the_key_is_new_each_day_and_old_entries_go(clock):
    limits.take("page", ADDRESS)
    limits.take("order", ADDRESS)
    before = {kind: set(seen) for kind, (_, seen) in limits.windows.items()}
    clock.time += 60
    limits.take("api", "203.0.113.8")
    assert [len(limits.windows[kind][1]) for kind in ("page", "order")] == [0, 1]
    clock.time += 40
    limits.take("order", ADDRESS)
    assert before["order"].isdisjoint(limits.windows["order"][1])


@pytest.mark.usefixtures("clock")
def test_the_memory_has_an_end_and_a_flood_locks_nobody_out(monkeypatch):
    monkeypatch.setattr(limits, "MOST_VISITORS", 3)
    for number in range(20):
        assert limits.take("order", f"203.0.113.{number}") is None
        assert len(limits.windows["order"][1]) <= 3
    assert limits.take("order", ADDRESS) is None


def restart(monkeypatch):
    """Forgets everything in memory, as a new process would, and takes up the saved queue."""
    monkeypatch.setattr(book, "jobs", {})
    monkeypatch.setattr(desk, "writers", ThreadPoolExecutor(book.AT_ONCE))
    desk.carry_on()


def test_a_restart_keeps_every_case_its_order_and_its_choices(monkeypatch):
    book.jobs.clear()
    book.change("old", id="old", status="done", title="Finished", **ORDER)
    (settings.CASES / "old.json").touch()
    for name, status in (("a", "running"), ("b", "running"), ("c", "queued"), ("d", "queued")):
        book.change(name, id=name, status=status, **{**ORDER, "mood": "noir"})
    taken = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: taken.append(args))
    monkeypatch.setattr(book, "AT_ONCE", 1)  # one at a time, to see the order
    restart(monkeypatch)
    desk.writers.shutdown()
    assert taken == [(name, {**ORDER, "mood": "noir"}) for name in "abcd"]
    assert book.jobs["old"]["title"] == "Finished"


@pytest.mark.parametrize(
    "text", ["", "half a que", "[]", '{"a": {"status": "running"}}', '{"a": 1}']
)
def test_a_damaged_queue_does_not_stop_the_game(monkeypatch, text):
    (settings.CASES / "queue").write_text(text)
    monkeypatch.setattr(pipeline, "make_case", lambda *_: pytest.fail("started a case"))
    restart(monkeypatch)
    assert book.jobs == {}


WAITING = {"id": "good", "status": "queued", "since": 1.5, "day": "2026-12-28", **ORDER}


@pytest.mark.parametrize(
    "damage",
    [
        1,
        [],
        {"status": "asleep"},
        {"status": None},
        {"mood": "sour"},
        {"mood": ["dry"]},
        {"since": "yesterday"},
        {"since": float("nan")},
        {"day": 28},
        {"step": 3},
        {"plan": "the butler"},
    ],
    ids=str,
)
def test_a_damaged_order_costs_only_itself(monkeypatch, damage):
    bad = {**WAITING, "id": "bad", **damage} if isinstance(damage, dict) else damage
    (settings.CASES / "queue").write_text(json.dumps({"bad": bad, "good": WAITING}))
    taken = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: taken.append(args))
    restart(monkeypatch)
    desk.writers.shutdown()
    assert taken == [("good", ORDER)]
    assert book.jobs == {"good": WAITING}
    assert book.summary()["waiting"] == 1


def test_a_restart_keeps_what_an_older_or_newer_version_saved(monkeypatch):
    older = {name: value for name, value in WAITING.items() if name not in ("players", "day")}
    newer = {**WAITING, "plan": {"thief": "Ada"}, "colour": "red"}
    (settings.CASES / "queue").write_text(json.dumps({"older": older, "newer": newer}))
    monkeypatch.setattr(pipeline, "make_case", lambda *_: None)
    restart(monkeypatch)
    assert book.jobs == {"older": {**older, "players": "any"}, "newer": newer}


@pytest.mark.parametrize(
    ("step", "nod_has_it", "briefs"),
    [("research", True, 0), ("research", False, 1), ("check", False, 0), ("repair", False, 0)],
)
def test_nod_is_never_asked_twice_for_the_same_case(case, monkeypatch, step, nod_has_it, briefs):
    book.change(99, step=step)
    sent = []

    def nod(_url, body=None, *_args, **_kwargs):
        if body:
            sent.append(body["text"])
        messages = [{"text": "save it as case-99.json"}] if nod_has_it else []
        return {"turns": [], "tasks": [], "messages": messages}, {}

    monkeypatch.setattr(talk, "nod_login", dict)
    monkeypatch.setattr(outside, "call", nod)
    monkeypatch.setattr(time, "sleep", lambda _: None)
    monkeypatch.setattr(talk, "read_case", lambda *_: case)
    monkeypatch.setattr(solving, "solve", answers)
    monkeypatch.setattr(pictures, "paint", lambda *_: None)
    monkeypatch.setattr(ai, "out_of_credit", lambda **_: False)
    pipeline.make_case(99, ORDER)
    assert len(sent) == briefs
    assert book.jobs[99]["status"] == "done"


def test_the_101st_order_of_a_day_is_refused_also_after_a_restart(ask, monkeypatch):
    book.jobs.clear()
    monkeypatch.setattr(
        pipeline, "make_case", lambda case_id, _: book.change(case_id, status="done")
    )
    monkeypatch.setattr(ai, "out_of_credit", lambda: False)
    monkeypatch.setattr(book, "MAX_WAITING", 100)
    assert [desk.start_case(ORDER)[0] for _ in range(100)] == [202] * 100
    desk.writers.shutdown()
    restart(monkeypatch)
    code, answer = desk.start_case(ORDER)
    assert code == 429
    assert 0 < answer["again"] / 1000 - time.time() <= 24 * 3600
    assert json.loads(ask("/api/job")[1])["again"] == answer["again"]
    assert len(book.jobs) == 100
    for job in book.jobs.values():
        job["day"] = "2026-01-01"
    assert desk.start_case(ORDER)[0] == 202


def test_every_attempt_is_recorded_with_its_problems():
    for case_id, who in (("one", "public"), ("secret-of-one-player", "link")):
        records.begin(settings.CASES, case_id, {**ORDER, "who": who})
    records.unfair_draft(
        settings.CASES,
        "one",
        ["Kochi: Accra is a decoy, but a solver says it fits both place clues."],
    )
    records.unfair_draft(
        settings.CASES,
        "one",
        [
            "Lima: Quito is a decoy, but a solver says it fits both place clues.",
            "five suspects: 4 found",
        ],
    )
    journal.writing.case = "one"
    book.jobs["one"] = dict(ORDER)
    progress.fail("unfair")
    said = "\n".join(records.report(settings.CASES))
    assert "2 attempts" in said
    assert "   1  unfair" in said
    assert "   1  not finished" in said
    assert "   1  solver: fits both place clues" in said  # twice in one attempt
    assert "   1  five suspects" in said
    assert "world  any  dry  unfair  2  0" in said
    assert "secret-of-one-player" not in said  # the id is the key to a private case


def finished(case_id, *problems):
    records.begin(settings.CASES, case_id, {**ORDER, "who": "link"})
    records.unfair_draft(settings.CASES, case_id, problems)
    records.end(settings.CASES, case_id, "unfair")


def test_nod_is_told_what_keeps_going_wrong_but_never_in_the_words_of_a_case():
    def brief():
        warned = records.lessons(settings.CASES)
        return briefing.write_brief("case-1.json", ORDER, [GOOD], PLAN, warned)

    both = "Lima: Quito is a decoy, but a solver says it fits both place clues."
    vague = (
        'Lima: Quito is the right flight, but a solver says it does not fit this clue: "Secret."'
    )
    finished("one", both, vague, vague)
    records.begin(settings.CASES, "unfinished", {**ORDER, "who": "link"})
    records.unfair_draft(settings.CASES, "unfinished", [both])
    assert "RECENT CASES" not in brief()  # once is no pattern
    finished("two", both, "something new: nobody has advice for this")
    finished("three", both, vague)
    assert records.lessons(settings.CASES) == [
        "solver: fits both place clues",
        "solver: does not fit this clue",
    ]
    assert "A decoy fitted both clues" in brief()
    assert "Quito" not in brief()
    assert "Secret" not in brief()
    for number in range(20):  # it has learned
        finished(f"later {number}")
    assert records.lessons(settings.CASES) == []


def test_an_outage_is_no_lesson_for_nod(case):
    silent = solving.judge(copy.deepcopy(case), None)
    for number in range(3):
        finished(f"silent {number}", *silent)
        finished(f"down {number}", "stopped: URLError('refused')")
    assert records.lessons(settings.CASES) == []
    for number in range(3):
        finished(f"unsaved {number}", "stopped without a file: NotSaved('case-1.json')")
    assert records.lessons(settings.CASES) == ["stopped without a file"]


def test_advice_belongs_to_a_problem_that_exists():
    kinds = {check_case.label(rule) for rule in check_case.RULES}
    kinds |= {f"solver: {said}" for said in records.SOLVER} | {"stopped without a file"}
    assert set(records.ADVICE) <= kinds


def test_the_brief_asks_for_wrong_routes_that_fit_one_clue_and_miss_the_other_in_the_world():
    brief = briefing.write_brief("case-1.json", ORDER, [GOOD], PLAN)
    rule = brief.split("Check the grid")[1].split("Whatever only locals")[0]
    assert "fits neither clue is as wrong as one that fits both" in rule
    assert "true in the world" in rule
    assert rule.count("ad decoy") == 3


def test_a_broken_record_does_not_stop_a_brief(case, monkeypatch):
    (settings.CASES / "attempts.db").write_text("not a database" * 100)
    sent = write(monkeypatch, [case])
    assert "RECENT CASES" not in sent[0]
    assert book.jobs[99]["status"] == "done"


VAGUE = "Lima: Quito is the right flight, but a solver says it does not fit this clue: x"
IDLE = "Lima: Quito is a decoy, but a solver says it fits neither place clue."
AWAY = "Lima: a solver says this clue gives the next stop away: x"


def test_the_records_show_which_mistakes_stop_after_a_warning():
    def order(case_id, warned, *drafts, result="done"):
        records.begin(settings.CASES, case_id, ORDER)
        records.written_with(settings.CASES, case_id, "abc1234", b"1", warned)
        for problems in drafts:
            records.unfair_draft(settings.CASES, case_id, problems)
        if result:
            records.end(settings.CASES, case_id, result)

    vague, idle, away = (records.kind(text) for text in (VAGUE, IDLE, AWAY))
    order("a", [], [VAGUE, AWAY, IDLE, IDLE])
    order("b", [vague, away], [VAGUE], [AWAY])  # a later draft does not count
    order("c", [vague, away], [VAGUE])
    order("d", [vague, away])  # a clean first draft
    order("e", [vague, away], ["stopped: URLError('refused')"], result="error")  # no draft
    order("f", [vague, away], [AWAY], result=None)  # not finished
    # Nobody could read these to the end, so they say nothing about the two warnings.
    order("h", [vague, away], ["stopped without a file: NotSaved('case-1.json')"], result="error")
    order(
        "i", [vague, away], ["The case does not have the JSON shape in the brief (KeyError: 'to')."]
    )
    order("j", [vague, away], ["Lima: the solver gave no answer about names in the clues."])
    records.begin(settings.CASES, "g", ORDER)  # from before the advice was saved
    records.unfair_draft(settings.CASES, "g", [VAGUE])
    records.end(settings.CASES, "g", "done")
    with records.opened(settings.CASES) as db:
        found = records.warnings(db)
    assert found == {
        vague: {"warned": 3, "again": 2, "unwarned": 1, "anyway": 1},  # it stays
        away: {"warned": 3, "again": 0, "unwarned": 1, "anyway": 1},  # it stops
        idle: {"warned": 0, "again": 0, "unwarned": 4, "anyway": 1},
        records.NO_FILE: {"warned": 0, "again": 0, "unwarned": 7, "anyway": 1},
    }
    said = "\n".join(records.report(settings.CASES))
    assert f"   2 of 3      1 of 1   {vague}" in said
    assert "Quito" not in said
    # Four first drafts: two wrong routes without a clue, and four other problems.
    assert "0.5 and 1.0, from 4 first drafts" in said


def test_a_draft_that_is_not_read_to_the_end_is_known_as_such(case):
    no_cities, no_way, no_shape = (copy.deepcopy(case) for _ in range(3))
    no_cities["cities"].pop()
    no_way["cities"][0]["flights"] = [f | {"to": "nowhere"} for f in no_way["cities"][0]["flights"]]
    del no_shape["cities"][0]["flights"]
    kinds = set()
    for draft in (no_cities, no_way, no_shape):
        [problem] = checks.problems_with(draft, {})
        kinds.add(records.kind(problem))
    assert len(kinds) == 3
    assert kinds < records.UNREAD
    silent = {records.kind(problem) for problem in solving.judge(copy.deepcopy(case), None)}
    assert silent < records.UNREAD


@pytest.fixture
def new_brief(monkeypatch, tmp_path):
    """A trial is on. The game's folder is a copy with both briefs, and the new one starts with a word of its own."""
    home = tmp_path / "home"
    home.mkdir()
    for name in ("case.js", "case-2.js", "brief.md"):
        shutil.copy(settings.HERE / name, home)
    monkeypatch.setattr(settings, "HERE", home)
    file = home / trial.NEXT
    # Also a rule that the small repair takes from the brief
    text = (
        (home / "brief.md").read_text().replace("Whatever only locals", "NEW: Whatever only locals")
    )
    file.write_text("NEW\n" + text.replace("It leads to the fact", "It leads to the fact, NEW,"))
    return file


def prints():
    return [
        records.fingerprint((settings.HERE / name).read_bytes())
        for name in ("brief.md", trial.NEXT)
    ]


def in_trial(case_id, brief, result="done", problems=()):
    """A finished order of the trial, whose first draft had these problems."""
    records.begin(settings.CASES, case_id, ORDER)
    if problems:
        records.unfair_draft(settings.CASES, case_id, problems)
    records.end(settings.CASES, case_id, result)
    with records.opened(settings.CASES) as db:
        db.execute(
            "UPDATE attempts SET trial = ?, brief = ? WHERE id = ?",
            (">".join(prints()), brief, case_id),
        )


def ordered(case_id):
    records.begin(settings.CASES, case_id, ORDER)
    book.jobs[case_id] = {"id": case_id, "status": "running", **ORDER}
    journal.writing.case = case_id
    return trial.choose(case_id).name


def test_orders_take_turns_between_two_briefs(new_brief):
    assert [ordered(n) for n in range(4)] == ["brief.md", "brief-next.md"] * 2
    assert "brief" not in book.job_of(1)  # nobody outside needs to know
    new_brief.unlink()  # a deploy ended the trial, also for an order that is being written
    assert trial.file().name == "brief.md"
    assert ordered(5) == "brief.md"
    assert "brief" not in book.jobs[5]


@pytest.mark.usefixtures("new_brief")
def test_an_order_keeps_its_brief_from_the_first_word_to_the_small_repair(case, monkeypatch):
    in_trial("before", prints()[0])
    records.begin(settings.CASES, 99, ORDER)
    [sent] = write(monkeypatch, [case])
    assert sent.startswith("NEW")
    assert trial.choose(99).name == "brief-next.md"  # after a restart
    assert "It leads to the fact, NEW," in repairing.repair_prompt(case, ["x"], ["1.1"])
    with records.opened(settings.CASES) as db:
        assert db.execute("SELECT brief FROM attempts WHERE id = 99").fetchone() == (prints()[1],)


@pytest.mark.usefixtures("new_brief")
def test_without_records_every_order_gets_the_current_brief():
    (settings.CASES / "attempts.db").write_text("not a database" * 100)
    book.jobs[99].pop("brief", None)
    assert trial.choose(99).name == "brief.md"


def test_a_brief_without_a_place_for_advice_is_not_recorded_as_a_warning(
    case, new_brief, monkeypatch
):
    for name in ("one", "two"):
        finished(name, VAGUE)
    in_trial("before", prints()[0])
    new_brief.write_text(new_brief.read_text().replace("{{LESSONS}}", ""))
    in_trial("before too", prints()[0])
    records.begin(settings.CASES, 99, ORDER)
    [sent] = write(monkeypatch, [case])
    assert sent.startswith("NEW")
    assert "RECENT CASES" not in sent
    with records.opened(settings.CASES) as db:
        assert db.execute("SELECT advice FROM attempts WHERE id = 99").fetchone() == ("[]",)


@pytest.mark.usefixtures("new_brief")
@pytest.mark.parametrize(("failed", "goes_on"), [(5, True), (6, False)])
def test_a_bad_trial_ends_itself(failed, goes_on):
    current, new = prints()
    for n in range(8):
        in_trial(f"new {n}", new, "unfair" if n < failed else "done")
        in_trial(f"old {n}", current)
    for n in range(4):  # these say nothing about the brief
        in_trial(f"down {n}", new, "error", ["stopped: URLError('refused')"])
        in_trial(f"broke {n}", new, "credit")
        in_trial(f"old too {n}", current)
        in_trial(f"old as well {n}", current)
    in_trial("one more", current)
    assert ordered("next") == ("brief-next.md" if goes_on else "brief.md")
    said = "\n".join(records.by_trial(settings.CASES))
    assert ("Ended early" in said) is not goes_on
    assert f"{8 - failed} of 8 passed" in said


@pytest.mark.usefixtures("new_brief")
def test_what_nod_itself_does_wrong_counts_against_a_brief():
    current, new = prints()
    for n in range(6):
        why = (records.NO_FILE, records.BROKEN_FILE, records.TOO_SLOW)[n % 3]
        in_trial(f"new {n}", new, "error", [f"{why}: NotSaved('x')"])
        in_trial(f"old {n}", current)
    in_trial("one more", current)
    assert ordered("next") == "brief.md"


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (talk.NotSaved("x"), records.NO_FILE),
        (talk.BrokenFile("bad", "{", 1), records.BROKEN_FILE),
        (talk.TooSlow("x"), records.TOO_SLOW),
        (json.JSONDecodeError("a web page of a service that is down", "<", 0), "stopped"),
        (urllib.error.URLError("refused"), "stopped"),
    ],
)
def test_the_records_tell_nods_failures_from_an_outage(monkeypatch, error, kind):
    def fails():
        raise error
        yield

    records.begin(settings.CASES, 99, ORDER)
    write(monkeypatch, fails())
    with records.opened(settings.CASES) as db:
        [(problem,)] = db.execute("SELECT problem FROM problems").fetchall()
    assert records.kind(problem) == kind


def test_an_order_leaves_the_trial_when_a_deploy_changes_the_brief_first(new_brief):
    in_trial("before", prints()[0])
    assert ordered(99) == "brief-next.md"
    changed = new_brief.read_bytes() + b"Another trial."
    records.written_with(settings.CASES, 99, "abc1234", changed)
    records.end(settings.CASES, 99, "done")
    said = "\n".join(records.report(settings.CASES))
    assert f"{prints()[1]}  0 of 0 passed" in said
    assert "20 first drafts missing" in said  # nothing yet for the new brief
    assert f"{records.fingerprint(changed)}  " in said


@pytest.mark.usefixtures("new_brief")
@pytest.mark.parametrize(
    ("new_drafts", "passed", "said"),
    [
        ([1, 3] * 10, 20, "keep: clearly fewer"),
        ([1, 3] * 10, 18, "keep: clearly fewer"),
        ([1, 3] * 10, 15, "drop: fewer stories"),
        ([4, 6] * 10, 20, "no clear difference"),
        ([7, 9] * 10, 20, "drop: clearly more"),
        ([1, 3] * 6, 12, "8 first drafts missing"),
    ],
)
def test_the_records_give_the_verdict_on_a_trial(new_drafts, passed, said):
    current, new = prints()
    for n in range(20):
        in_trial(f"old {n}", current, problems=[IDLE] * (4 if n % 2 else 6))
    for n, idle in enumerate(new_drafts):
        in_trial(f"new {n}", new, "done" if n < passed else "unfair", [IDLE] * idle)
    text = "\n".join(records.report(settings.CASES))
    [line] = [line for line in text.splitlines() if f"  {records.IDLE}: " in line]
    assert line.split(": ", 2)[2].startswith(said)
    assert f"{passed} of {len(new_drafts)} passed" in text
    assert "(world 20)" in text
    assert "Quito" not in text


def test_failed_orders_are_part_of_the_price_of_a_story():
    for n in range(4):
        records.begin(settings.CASES, n, ORDER)
        records.written_with(settings.CASES, n, "abc1234", b"1")
        records.end(settings.CASES, n, "done" if n < 2 else "unfair")
        with records.opened(settings.CASES) as db:
            db.execute("INSERT INTO calls (attempt, cost) VALUES (?, 0.3)", (n,))
            db.execute("UPDATE attempts SET started = DATETIME(ended, '-9 minutes')")
    # Its calls are gone, like those of all but the latest orders, so it is no part of the price
    records.begin(settings.CASES, "old", ORDER)
    records.written_with(settings.CASES, "old", "abc1234", b"2")
    records.end(settings.CASES, "old", "done")
    with records.opened(settings.CASES) as db:
        db.execute(
            "UPDATE attempts SET brief = (SELECT brief FROM attempts WHERE id = 0), result = 'done'"
        )
        db.execute("UPDATE attempts SET result = 'unfair' WHERE id IN (2, 3)")
    said = "\n".join(records.by_brief(settings.CASES))
    assert "$0.60 for nod a story" in said
    with records.opened(settings.CASES) as db:
        db.execute("DELETE FROM attempts WHERE id = 'old'")
    said = "\n".join(records.by_brief(settings.CASES))
    assert "5.0 stories for every 10 orders, 9 minutes an order, $0.60 for nod a story" in said


@pytest.mark.parametrize("name", ["brief.md", trial.NEXT])
def test_a_brief_has_everything_the_code_looks_for(case, name):
    """The small repair cuts its rules out of the brief by exact words, so a new brief must keep them."""
    file = settings.HERE / name
    if not file.is_file():
        pytest.skip("no trial is on")
    book.jobs[99]["brief"] = name
    journal.writing.case = 99
    assert trial.file() == file
    assert "{{" not in briefing.write_brief("case-1.json", ORDER, [GOOD], PLAN)
    assert "- It leads to the fact" in repairing.repair_prompt(case, ["x"], ["1.1"])


def test_an_order_saves_which_advice_it_was_sent(case, monkeypatch):
    for name in ("one", "two"):
        finished(name, VAGUE)
    records.begin(settings.CASES, 99, ORDER)
    sent = write(monkeypatch, [case])
    assert "A clue did not lead to any fact" in sent[0]
    with records.opened(settings.CASES) as db:
        (advice,) = db.execute("SELECT advice FROM attempts WHERE id = 99").fetchone()
    assert json.loads(advice) == ["solver: does not fit this clue"]


def test_a_worldwide_case_stays_worldwide(monkeypatch):
    monkeypatch.setattr(solving, "solve", lambda _: None)
    monkeypatch.setattr(solving, "judge", lambda *_: [])
    monkeypatch.setattr(progress, "at", lambda _: None)
    at_home = copy.deepcopy(GOOD)
    for city in at_home["cities"]:
        city["country"] = "Berlin"
    assert any("around the world" in p for p in checks.problems_with(copy.deepcopy(at_home), {}))
    berlin = menu.PLACES["berlin"]
    assert not any("around the world" in p for p in checks.problems_with(at_home, berlin))
    assert "at least four countries" in briefing.write_brief("case-1.json", ORDER, [GOOD], PLAN)
    in_berlin = {**ORDER, "place": "berlin"}
    assert "at least four countries" not in briefing.write_brief("1", in_berlin, [GOOD], PLAN)


CONTINENTS = ("africa", "asia", "europe", "north-america", "oceania", "south-america")
SEAS = ("mediterranean",)
IN_EUROPE = ["Portugal", "Spain", "France", "Italy", "Malta"]


def test_the_places_are_the_ones_the_page_offers():
    far_out = {"space", "inner-planets", "outer-planets", "deep-space"}
    assert set(menu.HIDDEN) == far_out
    assert set(menu.PLACES) == {"world", "mumbai", "berlin", *far_out, *CONTINENTS, *SEAS}


@pytest.fixture
def european(case, monkeypatch):
    """A pretend European chase: only the countries count."""
    monkeypatch.setattr(solving, "solve", answers)
    for city, country in zip(case["cities"], IN_EUROPE, strict=True):
        city["country"] = country
    for f in wrong_routes(case):
        f["country"] = "Greece"
    return case


def wrong_routes(c):
    return [
        f
        for city, following in check_case.legs(c)
        for f in city["flights"]
        if f["to"] != following["id"]
    ]


def test_a_chase_on_one_continent_passes(european):
    assert checks.problems_with(european, menu.PLACES["europe"]) == []


@pytest.mark.parametrize("country", ["Egypt", "europe", None, ["Spain"]])
def test_a_wrong_route_off_the_continent_goes_back_to_nod(european, country):
    route = wrong_routes(european)[2]
    route["country"] = country
    (problem,) = checks.problems_with(european, menu.PLACES["europe"])
    assert route["name"] in problem
    assert "inside Europe" in problem
    assert "Portugal" in problem  # the list, so that nod can choose from it
    assert repairing.rewrite(european, [problem])[0] is None  # no new words can put it right
    assert records.kind(problem) == "The player asked for a chase inside Europe"


def test_another_name_of_a_country_costs_no_repair(european):
    european["cities"][1]["country"] = "The Netherlands"
    wrong_routes(european)[0]["country"] = "Czech Republic"
    assert checks.problems_with(european, menu.PLACES["europe"]) == []
    assert european["cities"][1]["country"] == "The Netherlands"  # no clue may say this name
    ivory = {"cities": [{"id": "man", "country": "Côte d\u2019Ivoire", "flights": []}]}
    assert continents.off_the_continent(ivory, menu.PLACES["africa"]) == []
    listed = {name for one in CONTINENTS for name in menu.PLACES[one]["countries"]}
    assert set(continents.SPELLED.values()) <= listed
    assert not set(continents.SPELLED) & listed


def test_nod_is_never_pushed_to_write_a_wrong_country(european):
    wrong_routes(european)[0]["country"] = "Kosovo"
    (problem,) = checks.problems_with(european, menu.PLACES["europe"])
    brief = briefing.write_brief("1", {**ORDER, "place": "europe"}, [GOOD], PLAN)
    assert menu.REAL_COUNTRY in problem
    assert menu.REAL_COUNTRY in brief


def test_a_stop_off_the_continent_is_named_once(european):
    european["cities"][1]["country"] = "Mexico"
    (problem,) = checks.problems_with(european, menu.PLACES["europe"])
    assert problem.count(european["cities"][1]["name"]) == 1
    assert "(Mexico)" in problem


def test_a_continent_is_more_than_one_or_two_countries(european):
    for city in european["cities"]:
        city["country"] = "Spain"
    (problem,) = checks.problems_with(european, menu.PLACES["europe"])
    assert "at least 3 countries" in problem


@pytest.mark.parametrize("name", CONTINENTS)
def test_the_brief_of_a_continent_lists_its_countries(name):
    countries = menu.PLACES[name]["countries"]
    assert len(set(countries)) == len(countries) >= 10
    brief = briefing.write_brief("1", {**ORDER, "place": name}, [GOOD], PLAN)
    assert ", ".join(countries) in brief
    assert "around the world" not in brief
    # nod fills in this shape, and forgets what is not in it
    assert '"name","country","hours"' in brief


@pytest.mark.parametrize("asking", [2, 3, 4])
@pytest.mark.parametrize("hours", [1, 2, 4])
def test_the_short_flights_of_a_small_continent_become_fair_ones(case, asking, hours):
    for city in case["cities"]:
        for w in city["witnesses"]:
            w["hours"] = asking
        for f in city["flights"]:
            f["hours"] = hours
    flight_hours.balance_hours(case)
    check_case.time_balance_every_witness_asked(case)


def test_a_broken_database_does_not_stop_a_case(case, monkeypatch):
    (settings.CASES / "attempts.db").write_text("not a database" * 100)
    monkeypatch.setattr(pipeline, "make_case", lambda *_: None)
    monkeypatch.setattr(ai, "out_of_credit", lambda: False)
    assert desk.start_case(ORDER)[0] == 202
    progress.finish(case)
    assert book.jobs[99]["status"] == "done"


def test_a_problem_that_cannot_be_saved_does_not_stop_a_case():
    journal.record(records.unfair_draft, "one", ["\ud800: half a character, as nod may write it"])


def test_one_bad_entry_does_not_cost_the_others(monkeypatch):
    good = {"status": "queued", **ORDER}
    bad = [{**good, "mood": "gone"}, {**good, "status": "odd"}, {**good, "place": []}, dict(ORDER)]
    queue = {"good": good, **{str(n): job for n, job in enumerate(bad)}}
    (settings.CASES / "queue").write_text(json.dumps(queue))
    taken = []
    monkeypatch.setattr(pipeline, "make_case", lambda *args: taken.append(args))
    restart(monkeypatch)
    desk.writers.shutdown()
    assert taken == [("good", ORDER)]
    assert list(book.jobs) == ["good"]


def test_a_second_copy_leaves_the_queue_alone(monkeypatch):
    monkeypatch.setattr(book, "second_copy", False)
    book.change(99, status="running")
    saved = (settings.CASES / "queue").read_text()
    assert book.only_copy()
    first = book.locks[-1]
    assert not book.only_copy()
    book.change(99, status="failed")
    assert (settings.CASES / "queue").read_text() == saved
    first.close()


def test_a_new_version_waits_for_the_queue_of_the_one_before_it(monkeypatch):
    monkeypatch.setattr(book, "second_copy", False)
    before = (settings.CASES / "queue.lock").open("w")
    assert book.locked(before)
    leaves = threading.Timer(0.3, before.close)
    leaves.start()
    assert book.only_copy(patience=5)
    leaves.join()
    book.locks.pop().close()


def test_a_server_whose_port_is_taken_leaves_the_waiting_orders_alone(monkeypatch):
    monkeypatch.setattr(book, "only_copy", lambda **_: pytest.fail("took the queue"))
    monkeypatch.setattr(desk, "carry_on", lambda: pytest.fail("asked nod"))
    with socket.create_server(("127.0.0.1", 0)) as taken:
        port = taken.getsockname()[1]
        with pytest.raises(SystemExit, match=f"Port {port}"):
            app.serve("127.0.0.1", port)


def test_a_restart_while_painting_never_judges_the_case_again(case, monkeypatch):
    def stopped(*_):
        raise SystemExit  # not an Exception, so the case is left as it was, as in a real stop

    paint = pictures.paint
    monkeypatch.setattr(talk, "nod_login", dict)
    monkeypatch.setattr(talk, "ask_nod", lambda *_: case)
    monkeypatch.setattr(solving, "solve", answers)
    monkeypatch.setattr(pictures, "paint", stopped)
    with pytest.raises(SystemExit):
        pipeline.make_case(99, ORDER)
    assert book.jobs[99]["step"] == "paint"
    monkeypatch.setattr(pictures, "paint", paint)
    assert write(monkeypatch, [], solver=lambda _: pytest.fail("judged again")) == []
    assert book.jobs[99]["status"] == "done"
    assert [c["id"] for c in cases.saved_cases()] == [99]


def test_a_brief_waits_for_a_chat_that_was_busy_before_the_restart(monkeypatch):
    events = []

    def nod(_url, body=None, *_args, **_kwargs):
        events.append("sent" if body else "looked")
        busy = events.count("looked") < 3
        turns = [{"source": "user", "status": "running"}] if busy else []
        return {"turns": turns, "tasks": []}, {}

    monkeypatch.setattr(outside, "call", nod)
    monkeypatch.setattr(time, "sleep", lambda _: None)
    monkeypatch.setattr(talk, "read_case", lambda *_: "a case")
    talk.ask_nod({}, "the brief", "case-1.json")
    assert events[:4] == ["looked"] * 3 + ["sent"]


def test_a_case_saved_just_before_a_restart_is_finished_and_not_written_again(case, monkeypatch):
    (settings.CASES / "99.json").write_text(json.dumps(case))
    book.change(99, step="paint")
    assert write(monkeypatch, []) == []
    assert (book.jobs[99]["status"], book.jobs[99]["title"]) == ("done", case["title"])


def test_the_page_offers_exactly_what_the_server_accepts():
    page = Path(settings.HERE, "story.html").read_text()
    # The script adds the mood and the place that the page keeps quiet about.
    hidden = Path(settings.HERE, "story.js").read_text()
    assert not [name for name in menu.HIDDEN if f'value="{name}"' in page]
    for name, accepted in menu.CHOICES.items():
        offered = re.findall(rf'name="{name}" value="([^"]+)"', page + hidden)
        if name == "place":  # the script has lists of them, for the panel
            lists = re.findall(r"const (?:REGIONS|INSIDE|FAR) = (.+?);", hidden)
            offered = ["world", *re.findall(r'\["([a-z-]+)", ', "".join(lists))]
        assert sorted(offered) == sorted(accepted)
