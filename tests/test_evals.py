"""The evals add up right without any AI call: every answer here is written by hand."""

import json
import re
import urllib.error

import check_case
import pytest
import repairs
from check_case import NO_ANSWER
from onthefly.shared import ai, journal
from onthefly.writing import checks, repairing

EXAMPLES = json.loads(repairs.EXAMPLES.read_text(encoding="utf-8"))
BY_ID = {example["id"]: example for example in EXAMPLES}
ACCRA = BY_ID["accra-anniversary"]
ORIGINAL = [
    w["says"]
    for w in check_case.place(
        repairs.load(repairs.ROOT / "game/cases" / f"{ACCRA['case']}.json")["cities"][0]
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
    report = repairs.run_all(list(examples), limit)
    return report["examples"][0], report


def test_the_examples_are_public_and_their_cases_are_fair_without_them():
    assert len(BY_ID) == len(EXAMPLES)
    for case_id in {example["case"] for example in EXAMPLES}:
        c = check_case.load(repairs.ROOT / "game/cases" / f"{case_id}.json")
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
        ({}, repairs.FAIR),
        ({"solve": solved(FITS | {"Lagos": [None, None]})}, repairs.EASY),
        ({"solve": solved(FITS | {"Lagos": [1, 2]})}, repairs.UNFAIR),
        ({"solve": "I cannot."}, repairs.NO_RESULT),
        ({"solve": TimeoutError()}, repairs.NO_RESULT),
        ({"repair": '{"1.1": null, "1.2": null}'}, repairs.GAVE_UP),
        ({"repair": '{"1.1": "Off to Accra, they said."}'}, repairs.REFUSED),
        ({"repair": "Sorry."}, repairs.REFUSED),
        ({"repair": TimeoutError()}, repairs.NO_RESULT),
    ],
)
def test_each_way_a_repair_can_end_has_its_own_name(models, change, result):
    models.update(change)
    row, report = one()
    assert row["result"] == result
    assert report["cost"] == pytest.approx(row["cost"])
    assert f"1 {result}:" in repairs.summary(report)


def test_the_solver_sees_only_the_repaired_leg(models):
    row, _ = one()
    assert models["asked"] == ["repair", "solve", "real"]
    assert [w["says"] for w in row["words"]] == ORIGINAL


def test_a_clash_with_real_life_is_counted_and_changes_no_result(models):
    models["real"] = real(Lagos=True)
    row, report = one()
    assert (row["result"], row["clashes"]) == (repairs.FAIR, ["Lagos"])
    assert "not a failure: 1 of 1 that were asked" in repairs.summary(report)

    for unusable in ("No idea.", '{"Accra": [true, true]}', TimeoutError()):
        models["real"] = unusable
        row, report = one()
        assert (row["result"], row["clashes"]) == (repairs.FAIR, None)
        assert "not a failure: 0 of 0 that were asked" in repairs.summary(report)


def test_the_limit_stops_the_run_and_what_was_not_judged_does_not_count(models, monkeypatch):
    monkeypatch.setattr(repairs, "AT_ONCE", 1)
    _, report = one(0.03, [ACCRA, ACCRA | {"id": "second"}])
    assert [row["result"] for row in report["examples"]] == [repairs.FAIR, repairs.NO_RESULT]
    assert len(models["asked"]) == 3
    assert "limit of $0.03" in report["stopped"]
    assert "Fair or easy: 1 of 1 that were judged" in repairs.summary(report)


def test_a_call_without_a_price_still_counts_against_the_limit(models):
    models["cost"] = None
    _, report = one()
    assert report["cost"] == pytest.approx(3 * repairs.UNKNOWN)


def test_a_refused_key_stops_the_run_and_costs_nothing(models):
    models["repair"] = urllib.error.HTTPError("", 401, "", None, None)
    _, report = one()
    assert (report["stopped"], report["cost"]) == ("OpenRouter answered 401", 0)
    assert models["asked"] == ["repair"]


def test_the_command_says_the_cost_first_and_runs_only_with_a_limit(
    models, monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(repairs, "RESULTS", tmp_path)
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
    assert saved["examples"][0]["result"] == repairs.FAIR
