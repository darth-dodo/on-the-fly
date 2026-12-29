"""How many broken clues does the small repair make fair again? Run it before and after a change to the repair, the solver, the clue rules or a model.

uv run evals/repairs.py               shows the examples and what a run costs. Calls nobody
uv run evals/repairs.py --limit 0.60  runs them, spends at most about that many dollars, and saves the result

Each example in repairs.json is one leg of a public case with one or two clues broken on purpose. The rest of the
leg stays as it was, also the line after a wrong turn, which still speaks of the old clue."""

import json

import common
from check_case import failures, legs, load, place
from common import EASY, FAIR, NO_RESULT, ROOT, clashes, one_leg
from onthefly.fairness import solving
from onthefly.shared import journal
from onthefly.writing import repairing

EXAMPLES = common.HERE / "repairs.json"
EACH = 0.02  # dollars for one example: a repair of about 1.2 cents, the solver, and the question about real life

GAVE_UP = "gave up"
REFUSED = "refused"
MEANING = {
    **common.MEANING,
    GAVE_UP: "the model said that no words can save the leg",
    REFUSED: "the new words broke a rule twice, or were missing",
}


def broken(example):
    """The whole case with this example's clues put in."""
    c = load(ROOT / "game/cases" / f"{example['case']}.json")
    clues = place(c["cities"][example["leg"] - 1])
    for n, words in example["clues"].items():
        clues[int(n) - 1].update(words)
    return c


def known_problems(example):
    """What is wrong with it, in the words our rules and `judge` use. No AI call: the answers are in the example."""
    c = broken(example)
    problems = failures(c)
    if "fits" in example:
        alone = one_leg(c, example["leg"])
        [(city, _)] = legs(alone)
        facts = {f["name"]: f["facts"] for f in city["flights"]}
        answer = {
            "fits": {
                name: [n and facts[name][n - 1] for n in fit]
                for name, fit in example["fits"].items()
            },
            "outside": [example.get("outside"), None],
            "givesAway": False,
        }
        problems += solving.judge(alone, [answer])
    return c, problems


def outcome(better, todo, problems):
    """`problems` are those after the repair, or None when nobody could judge it."""
    if better is None:
        return GAVE_UP if any("no new words can make this leg fair" in p for p in todo) else REFUSED
    return NO_RESULT if problems is None else common.verdict(problems)


def run(example, purse):
    """Repairs one example once and judges it. Never raises, so one bad call does not lose the others."""
    journal.writing.case = example["id"]
    leg = example["leg"]
    row = {"id": example["id"], "broken": example["broken"]}
    problems, clash, words = None, None, None
    try:
        c, known = known_problems(example)
        better, todo = repairing.rewrite(c, known)
        if better is not None:
            words = [
                {"role": w["role"], "says": w["says"]} for w in place(better["cities"][leg - 1])
            ]
            alone = one_leg(better, leg)
            problems = failures(better) + solving.objections(alone)
        result = outcome(better, todo, problems)
        # A lost call looks like a refused answer, but says nothing about the repair.
        if result == REFUSED and example["id"] in purse.failed:
            result = NO_RESULT
    except Exception as error:
        result, problems = NO_RESULT, [repr(error)]
    if result in (FAIR, EASY):
        try:
            clash = clashes(alone)
        except Exception:
            clash = None  # the repair itself was judged, so its result stands
    return row | {
        "result": result,
        "clashes": clash,
        "words": words,
        "problems": [str(p) for p in problems or []],
        "cost": round(purse.by_example[example["id"]], 5),
    }


def main(argv=None):
    parser = common.parser_for("Tests the small repair on clues broken on purpose.")
    limit = parser.parse_args(argv).limit
    examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
    if common.may_run(parser, limit, examples, EACH):
        report = common.run_all(run, examples, limit)
        print(common.summary(report, MEANING))
        common.save(report, "repairs")


if __name__ == "__main__":
    main()
