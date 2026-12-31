"""Can AI write one clue at a time for legs that code has chosen? Step 3.2 of openspec/changes/code-builds-the-puzzle.

uv run evals/clues.py               shows what a run costs. Calls nobody
uv run evals/clues.py --limit 0.60  runs it, spends at most about that many dollars, and saves the result

Code chooses five puzzles from `places.json`, always the same ones: 20 legs with their routes and facts. AI writes the
two place clues of each, with three tries for a clue, and sees the clues that earlier puzzles have for the same
question. A finished leg is then judged once more from the start, by the rules and the solver that judge a draft by
nod, so that `brief.py` can be compared with it. The rule: 12 of 20 must be fair, and a person reads the clues for
sameness. Fewer: we stop."""

import json
import threading
from collections import defaultdict

import brief
import common
from check_case import failures, place
from common import NO_RESULT, UNFAIR, clashes, one_leg
from onthefly.fairness import choosing, solving
from onthefly.shared import journal
from onthefly.writing import one_clue, repairing

TABLE = common.HERE / "places.json"
PUZZLES = 5
EACH = 0.015  # dollars for one leg, as in the first run
MEANING = common.MEANING | {UNFAIR: "a clue failed three times, or the last look still objects"}


def examples():
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    found = []
    for seed in range(PUZZLES):
        puzzle = choosing.choose(table, seed)
        here = puzzle.start
        for n, leg in enumerate(puzzle.legs, 1):
            flights = choosing.board(table, leg)
            found.append(
                {
                    "puzzle": seed + 1,
                    "id": f"{seed + 1}.{n} {here} to {leg.stop}",
                    "from": here,
                    "to": leg.stop,
                    "country": flights[0]["country"],
                    "asks": [clue.question for clue in leg.clues],
                    "flights": flights,
                }
            )
            here = leg.stop
    return found


def blank(example):
    """The host case with this leg as its first one, before its clues are written."""
    leg = {"flights": example["flights"], "witnesses": [repairing.NEUTRAL] * 2}
    return brief.grafted(example, json.dumps(leg))


def written(example, used):
    """The row of one leg for the report."""
    journal.writing.case = example["id"]
    row: dict = {"id": example["id"], "asks": example["asks"], "clashes": None, "problems": []}
    try:
        c, row["tries"] = one_clue.write_leg(blank(example), 0, used)
        if c is None:
            return row | {"result": UNFAIR, "problems": row["tries"][-1]["wrong"]}
        alone = one_leg(c, 1)
        row["clues"] = [{"role": w["role"], "says": w["says"]} for w in place(alone["cities"][0])]
        problems = failures(c) + solving.objections(alone)
        row |= {"result": common.verdict(problems), "problems": [str(p) for p in problems]}
    except Exception as error:
        return row | {"result": NO_RESULT, "problems": [repr(error)]}
    if row["result"] != NO_RESULT:
        try:
            row["clashes"] = clashes(alone)
        except Exception:
            row["clashes"] = None  # the leg itself was judged, so its result stands
    return row


def writer(examples):
    """What `run_all` calls for each leg. It waits for the earlier puzzles, because the writer is shown their clues."""
    done = {example["id"]: threading.Event() for example in examples}
    past: defaultdict[str, list] = defaultdict(list)  # the clues about each question

    def run(example, _purse):
        for earlier in examples:
            if earlier["puzzle"] < example["puzzle"]:
                done[earlier["id"]].wait()
        try:
            row = written(example, [list(past[question]) for question in example["asks"]])
            for question, clue in zip(example["asks"], row.get("clues", ()), strict=False):
                past[question].append(clue)
            return row
        finally:
            done[example["id"]].set()

    return run


def summary(report):
    tries = [len(row["tries"]) for row in report["examples"] if "clues" in row]
    more = [f"Tries for the two clues of a finished leg: {sum(tries)} for {len(tries)} legs"]
    read = [
        f"{row['id']}, {' and '.join(row['asks'])}\n"
        + "\n".join(f'  {clue["role"]}: "{clue["says"]}"' for clue in row["clues"])
        for row in report["examples"]
        if "clues" in row
    ]
    return "\n".join([*read, "", common.summary(report, MEANING, more)])


def main(argv=None):
    parser = common.parser_for("Tests the writer of single clues on legs that code has chosen.")
    said = parser.parse_args(argv)
    chosen = examples()
    if common.may_run(parser, said.limit, chosen, EACH):
        report = common.run_all(writer(chosen), chosen, said.limit)
        print(summary(report))
        common.save(report, "clues")


if __name__ == "__main__":
    main()
