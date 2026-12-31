"""The evals add up right without any AI call: every answer here is written by hand."""

import json
import re
import urllib.error

import brief
import check_case
import common
import pytest
import records
import repairs
import sceptic
from check_case import NO_ANSWER
from onthefly.shared import ai, journal, settings
from onthefly.writing import checks, repairing

EXAMPLES = json.loads(repairs.EXAMPLES.read_text(encoding="utf-8"))
BY_ID = {example["id"]: example for example in EXAMPLES}
ACCRA = BY_ID["accra-anniversary"]
ORIGINAL = [
    w["says"]
    for w in check_case.place(
        check_case.load(common.ROOT / "game/cases" / f"{ACCRA['case']}.json")["cities"][0]
    )
]
FITS = {"Accra": [1, 2], "Lagos": [1, None], "Dakar": [None, 2]}


def solved(fits):
    """The solver's answer for the leg to Accra, with the number of the fact for each clue."""
    flights = check_case.legs(repairs.broken(ACCRA))[0][0]["flights"]
    facts = {f["name"]: f["facts"] for f in flights}
    quotes = {name: [n and facts[name][n - 1] for n in fit] for name, fit in fits.items()}
    return json.dumps([{"fits": quotes, "outside": [None, None], "givesAway": False}])


def real(**both):
    return json.dumps({name: [name in both] * 2 for name in FITS} | {"Accra": [True, True]})


@pytest.fixture
def models(monkeypatch):
    """Pretends to be all three models. Each says the same every time, and a call costs one cent."""
    said = {
        "repair": json.dumps({"1.1": ORIGINAL[0], "1.2": ORIGINAL[1]}),
        "solve": solved(FITS),
        "real": real(),
        "cost": 0.01,
        "asked": [],
    }

    def chat(_model, _effort, *turns, **_label):
        which = next(
            name
            for name, start in (
                ("repair", "You repair"),
                ("solve", "You are testing"),
                ("real", "Two"),
            )
            if turns[0].startswith(start)
        )
        said["asked"].append(which)
        if isinstance(said[which], Exception):
            raise said[which]
        return said[which], said["cost"]

    monkeypatch.setattr(ai, "chat", chat)
    return said


def one(limit=1.0, examples=(ACCRA,)):
    report = common.run_all(repairs.run, list(examples), limit)
    return report["examples"][0], report


def test_the_examples_are_public_and_their_cases_are_fair_without_them():
    assert len(BY_ID) == len(EXAMPLES)
    for case_id in {example["case"] for example in EXAMPLES}:
        c = check_case.load(common.ROOT / "game/cases" / f"{case_id}.json")
        assert c.get("order", {}).get("who") != "link"
        assert check_case.failures(c) == []


@pytest.mark.parametrize("example", EXAMPLES, ids=list(BY_ID))
def test_each_example_is_broken_in_the_way_it_says_and_a_small_repair_may_fix_it(example):
    c, problems = repairs.known_problems(example)
    words = {
        "fits nothing": "fits neither place clue",
        "fits both": "fits both place clues",
        "same fact twice": "both clues rest on the same fact",
        "needs local knowledge": "needs knowledge that is not on the screen",
        "copies a fact": "is in the clue and also in the name or facts",
        "copies a fact in the role": "is in the clue and also in the name or facts",
        "names the place": "names Santo Domingo",
    }[example["broken"]]
    assert any(words in p for p in problems)
    assert all(p.kind != NO_ANSWER for p in problems)
    if "fits" in example:
        assert check_case.failures(c) == []  # only the solver could notice
        names = {f["name"] for f in c["cities"][example["leg"] - 1]["flights"]}
        assert names == example["fits"].keys()
    if example["broken"] == "fits nothing":
        assert checks.forgivable(problems)
    wanted = repairing.blamed(c, problems)
    assert wanted
    assert {name.split(".")[0] for name in wanted} == {str(example["leg"])}


@pytest.mark.parametrize(
    ("change", "result"),
    [
        ({}, common.FAIR),
        ({"solve": solved(FITS | {"Lagos": [None, None]})}, common.EASY),
        ({"solve": solved(FITS | {"Lagos": [1, 2]})}, common.UNFAIR),
        ({"solve": "I cannot."}, common.NO_RESULT),
        ({"solve": TimeoutError()}, common.NO_RESULT),
        ({"repair": '{"1.1": null, "1.2": null}'}, repairs.GAVE_UP),
        ({"repair": '{"1.1": "Off to Accra, they said."}'}, repairs.REFUSED),
        ({"repair": "Sorry."}, repairs.REFUSED),
        ({"repair": TimeoutError()}, common.NO_RESULT),
    ],
)
def test_each_way_a_repair_can_end_has_its_own_name(models, change, result):
    models.update(change)
    row, report = one()
    assert row["result"] == result
    assert report["cost"] == pytest.approx(row["cost"])
    assert f"1 {result}:" in common.summary(report, repairs.MEANING)


def test_the_solver_sees_only_the_repaired_leg(models):
    row, _ = one()
    assert models["asked"] == ["repair", "solve", "real"]
    assert [w["says"] for w in row["words"]] == ORIGINAL


def test_a_clash_with_real_life_is_counted_and_changes_no_result(models):
    models["real"] = real(Lagos=True)
    row, report = one()
    assert (row["result"], row["clashes"]) == (common.FAIR, ["Lagos"])
    assert "not a failure: 1 of 1 that were asked" in common.summary(report, repairs.MEANING)

    for unusable in ("No idea.", '{"Accra": [true, true]}', TimeoutError()):
        models["real"] = unusable
        row, report = one()
        assert (row["result"], row["clashes"]) == (common.FAIR, None)
        assert "not a failure: 0 of 0 that were asked" in common.summary(report, repairs.MEANING)


def test_the_limit_stops_the_run_and_what_was_not_judged_does_not_count(models, monkeypatch):
    monkeypatch.setattr(common, "AT_ONCE", 1)
    _, report = one(0.03, [ACCRA, ACCRA | {"id": "second"}])
    assert [row["result"] for row in report["examples"]] == [common.FAIR, common.NO_RESULT]
    assert len(models["asked"]) == 3
    assert "limit of $0.03" in report["stopped"]
    assert "Fair or easy: 1 of 1 that were judged" in common.summary(report, repairs.MEANING)


def test_a_call_without_a_price_still_counts_against_the_limit(models):
    models["cost"] = None
    _, report = one()
    assert report["cost"] == pytest.approx(3 * common.UNKNOWN)


def test_a_refused_key_stops_the_run_and_costs_nothing(models):
    models["repair"] = urllib.error.HTTPError("", 401, "", None, None)
    _, report = one()
    assert (report["stopped"], report["cost"]) == ("OpenRouter answered 401", 0)
    assert models["asked"] == ["repair"]


def test_the_command_says_the_cost_first_and_runs_only_with_a_limit(
    models, monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(common, "RESULTS", tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "none")
    repairs.main([])
    assert re.match(
        rf"{len(EXAMPLES)} examples, about \$0\.\d\d for a run", capsys.readouterr().out
    )
    assert models["asked"] == []
    assert list(tmp_path.iterdir()) == []

    with pytest.raises(SystemExit):
        repairs.main(["--limit", "0"])
    monkeypatch.setattr(repairs, "EXAMPLES", tmp_path / "one.json")
    repairs.EXAMPLES.write_text(json.dumps([ACCRA]), encoding="utf-8")
    kept = ai.chat, journal.record, journal.log
    repairs.main(["--limit", "1"])
    assert (ai.chat, journal.record, journal.log) == kept
    [file] = tmp_path.glob("*-repairs.json")
    saved = json.loads(file.read_text(encoding="utf-8"))
    assert saved["commit"]
    assert len(saved["models"]) == 3
    assert saved["examples"][0]["result"] == common.FAIR


# ---------- The brief ----------


LEGS = json.loads(brief.EXAMPLES.read_text(encoding="utf-8"))


def public_leg(case_id, leg):
    """A leg of a public case, as an example and as the answer a perfect writer would give."""
    c = check_case.load(common.ROOT / "game/cases" / f"{case_id}.json")
    city, following = check_case.legs(c)[leg - 1]
    flights = [{k: v for k, v in f.items() if k not in ("to", "hours")} for f in city["flights"]]
    for f in flights:
        f.setdefault("country", "Somewhere")
    witnesses = [{"role": w["role"], "says": w["says"]} for w in check_case.place(city)]
    example = {
        "id": "leg",
        "from": city["name"],
        "to": following["name"],
        "country": following["country"],
    }
    return example, {"flights": flights, "witnesses": witnesses}


LEG, PERFECT = public_leg(ACCRA["case"], ACCRA["leg"])


def written(models, monkeypatch, answer, **said):
    models.update(said)
    other = ai.chat

    def chat(model, effort, *turns, task="other"):
        if not turns[0].startswith("You write"):
            return other(model, effort, *turns, task=task)
        assert model == brief.WRITER
        return answer, 0.01

    monkeypatch.setattr(ai, "chat", chat)
    report = common.run_all(brief.writer("THE RULES"), [LEG], 1.0) | {
        "brief": "today",
        "advice": [],
    }
    return report["examples"][0], brief.summary(report)


@pytest.mark.parametrize("leg", [1, 2, 3, 4])
def test_a_fair_leg_stays_fair_in_the_host_case(leg):
    example, answer = public_leg(ACCRA["case"], leg)
    c = brief.grafted(example, json.dumps(answer))
    assert check_case.failures(c) == []
    [(here, following)] = check_case.legs(common.one_leg(c, 1))
    assert (here["name"], following["name"]) == (example["from"], example["to"])
    assert "setting" not in c


def test_the_brief_gives_its_rules_filled_in_and_advice_only_when_asked():
    before = settings.HERE
    rules = brief.rules()
    assert before == settings.HERE
    assert rules.startswith("CLUE RULES")
    assert "each decoy fits exactly ONE clue" in rules
    assert "{{" not in rules
    assert "RECENT CASES" not in rules
    warned = brief.rules(warned=brief.ADVICE)
    assert warned.startswith(rules)  # nothing else differs
    assert [records.ADVICE[name] in warned for name in brief.ADVICE] == [True] * 3
    asked = brief.prompt(LEGS[0], rules)
    assert rules in asked
    assert LEGS[0]["to"] in asked


def test_an_older_brief_is_read_from_its_commit(monkeypatch):
    old = "Hello {{THIEF}}\nCLUE RULES\n1. Never say {{LIES}}.\n{{LESSONS}}\nNo em dashes or en dashes."
    asked = []

    def git(*args):
        asked.append(args)
        return "game/server.py\ngame/brief.txt" if args[0] == "ls-tree" else old

    monkeypatch.setattr(common, "git", git)
    home = settings.HERE
    assert re.fullmatch(r'CLUE RULES\n1\. Never say "liar", .*\.', brief.rules("abc"))
    assert asked[-1] == ("show", "abc:game/brief.txt")
    assert home == settings.HERE


def test_a_written_leg_is_judged_like_a_first_draft(models, monkeypatch):
    row, text = written(models, monkeypatch, json.dumps(PERFECT))
    assert (row["result"], row["idle"], row["clashes"]) == (common.FAIR, 0, [])
    assert models["asked"] == ["solve", "real"]  # no repair
    assert "Wrong routes that fit no clue: 0 of 2" in text


def test_wrong_routes_without_a_clue_are_counted_also_when_the_leg_has_other_faults(
    models, monkeypatch
):
    fits = FITS | {"Lagos": [None, None]}
    row, text = written(models, monkeypatch, json.dumps(PERFECT), solve=solved(fits))
    assert (row["result"], row["idle"]) == (common.EASY, 1)
    assert "Wrong routes that fit no clue: 1 of 2" in text

    row, _ = written(
        models, monkeypatch, json.dumps(PERFECT), solve=solved(fits | {"Accra": [1, None]})
    )
    assert (row["result"], row["idle"]) == (common.UNFAIR, 1)


@pytest.mark.parametrize(
    "answer",
    [
        "Sorry.",
        "{}",
        '{"flights": [], "witnesses": []}',
        json.dumps(PERFECT | {"flights": PERFECT["flights"][:2]}),
        json.dumps(PERFECT).replace("Accra", "Abuja"),
    ],
)
def test_an_answer_that_is_no_leg_counts_against_the_brief(models, monkeypatch, answer):
    row, text = written(models, monkeypatch, answer)
    assert (row["result"], row["idle"]) == (brief.UNUSABLE, None)
    assert models["asked"] == []
    assert "Fair or easy: 0 of 1 that were judged" in text


def test_a_leg_without_facts_breaks_a_rule_and_is_not_sent_to_the_solver(models, monkeypatch):
    flights = [{k: v for k, v in f.items() if k != "facts"} for f in PERFECT["flights"]]
    row, _ = written(models, monkeypatch, json.dumps(PERFECT | {"flights": flights}))
    assert (row["result"], row["idle"]) == (common.UNFAIR, None)
    assert models["asked"] == []


def test_a_solver_without_an_answer_says_nothing_about_the_brief(models, monkeypatch):
    for useless in ("I cannot.", TimeoutError()):
        row, text = written(models, monkeypatch, json.dumps(PERFECT), solve=useless)
        assert (row["result"], row["idle"]) == (common.NO_RESULT, None)
        assert "Fair or easy: 0 of 0 that were judged" in text


def test_the_brief_command_needs_a_limit_and_saves_which_brief_it_used(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(common, "RESULTS", tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "none")
    brief.main([])
    assert capsys.readouterr().out.startswith(f"{len(LEGS)} examples, about $0.20 for a run")
    assert list(tmp_path.iterdir()) == []

    monkeypatch.setattr(
        brief, "rules", lambda commit, warned: f"THE RULES of {commit}, {len(warned)}"
    )
    monkeypatch.setattr(ai, "chat", lambda *_, **__: ("Sorry.", 0.001))
    brief.main(["--limit", "1", "--commit", "abc", "--advice"])
    [file] = tmp_path.glob("*-brief.json")
    saved = json.loads(file.read_text(encoding="utf-8"))
    assert saved["brief"] == "abc"
    assert saved["advice"] == [records.ADVICE[name] for name in brief.ADVICE]
    assert "Brief: abc, with advice" in capsys.readouterr().out
    assert len(saved["examples"]) == len(LEGS)


def test_the_legs_to_write_are_different_places():
    places = [leg[end] for leg in LEGS for end in ("from", "to")]
    assert len(set(places)) == len(places) == 2 * len(LEGS)


SCEPTIC = json.loads(sceptic.EXAMPLES.read_text(encoding="utf-8"))
ROUTES = {
    "id": "one",
    "kind": "story",
    "story": "A",
    "from": "Riverton",
    "right": "Accra",
    "says": ["a", "b"],
    "wrong": {"Lagos": {"fits": "yes", "why": "c"}, "Dakar": {"fits": "no"}},
}


def test_every_example_of_the_sceptic_can_be_asked_and_says_why_a_route_fits():
    assert len({example["id"] for example in SCEPTIC}) == len(SCEPTIC)
    for example in SCEPTIC:
        assert len(example["says"]) == len(example["wrong"]) == 2
        assert example["right"] not in example["wrong"]
        for route in example["wrong"].values():
            assert route["fits"] in ("yes", "no", "unsure")
            assert (route["fits"] == "no") != bool(route.get("why"))


def test_the_second_look_sees_only_named_routes_and_can_clear_them(monkeypatch):
    asked = []

    def chat(_model, _effort, prompt, **_label):
        asked.append(prompt)
        if "sceptic" in prompt:
            yes = [{"fact": "f", "fits": True}] * 2
            return json.dumps({"Accra": yes, "Lagos": yes, "Dakar": yes}), 0.01
        stands = '"place": "Lagos"' in prompt
        return json.dumps(
            {"clues": [{"fits": True, "against": ""}, {"fits": stands, "against": "x"}]}
        ), 0.01

    monkeypatch.setattr(ai, "chat", chat)
    report = common.run_all(sceptic.run, [ROUTES], 1)
    [row] = report["examples"]
    assert (row["named"], row["kept"], len(asked)) == (["Dakar", "Lagos"], ["Lagos"], 3)
    assert "Accra" not in "".join(asked[1:])
    assert report["cost"] == pytest.approx(0.03)
    assert "Stories with a false alarm: 0 of 1" in sceptic.summary(report, [ROUTES])


def test_an_answer_in_another_shape_is_no_verdict(monkeypatch):
    answer = json.dumps({name: [{"fact": "f", "fits": "yes"}] * 2 for name in FITS})
    monkeypatch.setattr(ai, "chat", lambda *_, **__: (answer, 0.01))
    report = common.run_all(sceptic.run, [ROUTES], 1)
    assert report["examples"][0]["kept"] is None
    assert "Without a usable answer: 1" in sceptic.summary(report, [ROUTES])


@pytest.mark.parametrize(
    ("story", "planted", "alarms", "good"),
    [(3, 10, 1, True), (2, 10, 1, False), (3, 9, 1, False), (3, 10, 2, False)],
)
def test_the_rule_for_the_sceptic(story, planted, alarms, good):
    count = {"story yes": [story, 4], "planted yes": [planted, 15]}
    assert sceptic.good_enough(count, set(range(alarms)), 14) is good
