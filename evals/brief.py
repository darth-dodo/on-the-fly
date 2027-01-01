"""How good are the legs that the rules in nod's brief lead to? Run it before and after a change to the brief.

uv run evals/brief.py                             shows what a run costs. Calls nobody
uv run evals/brief.py --limit 0.40                runs it, spends at most about that many dollars, and saves the result
uv run evals/brief.py --limit 0.40 --commit d237547    the same with the brief of an older commit
uv run evals/brief.py --limit 0.40 --advice       the same with the advice nod gets after mistakes in earlier orders

nod's model writes 20 single legs in one call each: two wrong routes, the facts and the two place clues. Our rules and
the solver judge them as they judge a first draft. This leaves out nod itself, its research and all repairs, so it
compares two briefs and does not say how many orders will pass."""

import copy
import json
import os
import tempfile
from pathlib import Path

import common
import records
from check_case import FITS_NOTHING, TRAITS, claims, failures, in_words, load, person, place
from common import NO_RESULT, ROOT, clashes, one_leg
from onthefly.fairness import solving
from onthefly.shared import ai, journal, settings
from onthefly.writing import briefing, checks, talk

EXAMPLES = common.HERE / "brief.json"
WRITER = os.environ.get("WRITER_MODEL", "anthropic/claude-haiku-5.5")  # the one nod uses
EACH = 0.01  # dollars for one leg: writing it, the solver, and the question about real life
# A fair public case. Each new leg takes the place of its first one, so all 15 rules can judge the leg.
HOST = ROOT / "game/cases/98c1e6ca-62e1-45e9-8f83-0f5acef2dafc.json"

# The most common problems in the 20 orders before 29 December 2026, so what nod is warned about then. Fixed, or two runs could not be compared.
ADVICE = (
    "solver: fits neither place clue",
    "solver: does not fit this clue",
    "no clue repeats a fact or names a line",
)

UNUSABLE = "unusable"
MEANING = {**common.MEANING, UNUSABLE: "the answer did not have the shape that was asked for"}


class Unusable(Exception):
    """The model's answer is not a leg."""


def rules(commit=None, warned=()):
    """The clue rules as nod gets them, filled in by the game's own code. The advice stands right after them."""
    c = load(HOST)
    plan = {
        "thief": c["thief"],
        "suspects": [s["id"] for s in c["suspects"]],
        "twist": c["twist"],
        "clues": [claims(c, person(city))[0] for city in c["cities"]],
    }
    order = {"place": "world", "loot": "any", "subject": "any", "mood": "dry", "players": "any"}
    now = settings.HERE
    with tempfile.TemporaryDirectory() as folder:
        if commit:  # the file was called brief.txt once
            names = common.git("ls-tree", "--name-only", commit, "game/").splitlines()
            old = next(name for name in names if Path(name).stem == "brief")
            Path(folder, "brief.md").write_text(
                common.git("show", f"{commit}:{old}"), encoding="utf-8"
            )
            settings.HERE = Path(folder)
        try:
            brief = briefing.write_brief("case.json", order, [], plan, warned)
        finally:
            settings.HERE = now
    return brief[brief.index("CLUE RULES") : brief.index("No em dashes or en dashes")].strip()


def prompt(example, brief):
    taboo = sorted({in_words(t, s[t]) for s in load(HOST)["suspects"] for t in TRAITS})
    return (
        "You write for a detective game. A thief travels from city to city, and witnesses hint at the next stop. Below are "
        "the rules for a whole case. Write only one leg of it: "
        f"the witnesses stand in {example['from']}, and the next stop is {example['to']}, {example['country']}. Choose the "
        "two decoys yourself, and write the facts of all three options and the two `place` clues. Follow every rule that is "
        "about these. Ignore what is about the thief, person clues, endings, `learned` and files. You cannot open pages, so "
        "use only facts you are sure of. Never mention: "
        + ", ".join(taboo)
        + ".\n\n"
        + brief
        + "\n\n"
        "No em dashes or en dashes. Reply with JSON only, the next stop first:\n"
        '{"flights": [{"name", "country", "facts": [3 strings]}, {"name", "country", "facts", "wrongLine"}, '
        '{"name", "country", "facts", "wrongLine"}], "witnesses": [{"role", "says"}, {"role", "says"}]}'
    )


def grafted(example, text):
    """The host case with the new leg as its first one."""
    c = copy.deepcopy(load(HOST))
    here, following = c["cities"][:2]
    try:
        said = json.loads(talk.without_dashes(text[text.index("{") : text.rindex("}") + 1]))
        flights = [
            {key: f[key] for key in ("name", "country", "facts", "wrongLine") if key in f}
            for f in said["flights"]
        ]
        witnesses = [{"role": w["role"], "says": w["says"]} for w in said["witnesses"]]
        ids = [checks.plain_id(f["name"]) for f in flights]
    except Exception as error:  # any shape can arrive
        raise Unusable(repr(error)) from error
    goal = checks.plain_id(example["to"])
    if len(flights) != 3 or len(witnesses) != 2 or ids.count(goal) != 1:
        raise Unusable("not three options with the next stop among them, and two witnesses")
    old = {f["to"] == following["id"]: f["hours"] for f in here["flights"]}
    for f, place_id in zip(flights, ids, strict=True):
        right = place_id == goal
        f |= {"to": place_id, "hours": old[right]}
        if right:
            f["name"] = example["to"]
            f.pop("wrongLine", None)
    for w, new in zip(place(here), witnesses, strict=True):
        w.update(new)
    here.update(id=checks.plain_id(example["from"]), name=example["from"], country="Elsewhere")
    here["flights"] = flights
    following.update(id=goal, name=example["to"], country=example["country"])
    c.pop("setting", None)  # the host plays inside one city, the leg does not
    return c


def writer(brief):
    """What `run_all` calls for each example."""

    def run(example, _purse):
        journal.writing.case = example["id"]
        row: dict = {
            "id": example["id"],
            "clashes": None,
            "idle": None,
            "leg": None,
            "problems": [],
        }
        try:
            text, _ = ai.chat(WRITER, "medium", prompt(example, brief), task="eval")
            c = grafted(example, text)
            alone = one_leg(c, 1)
            here = alone["cities"][0]
            row["leg"] = {
                "flights": here["flights"],
                "witnesses": [{"role": w["role"], "says": w["says"]} for w in place(here)],
            }
            problems = failures(c)
            # Without three facts for each option there is nothing for the solver to judge.
            if all(
                isinstance(f.get("facts"), list) and all(isinstance(x, str) for x in f["facts"])
                for f in here["flights"]
            ):
                problems += solving.objections(alone)
                row["idle"] = sum(p.kind == FITS_NOTHING for p in problems)
            row |= {"result": common.verdict(problems), "problems": [str(p) for p in problems]}
        except Unusable as error:
            return row | {"result": UNUSABLE, "problems": [str(error)]}
        except Exception as error:
            return row | {"result": NO_RESULT, "problems": [repr(error)]}
        if row["result"] == NO_RESULT:
            row["idle"] = None
        elif row["idle"] is not None:
            try:
                row["clashes"] = clashes(alone)
            except Exception:
                row["clashes"] = None  # the leg itself was judged, so its result stands
        return row

    return run


def summary(report):
    idle = [row["idle"] for row in report["examples"] if row["idle"] is not None]
    more = [f"Wrong routes that fit no clue: {sum(idle)} of {2 * len(idle)}"]
    advice = "with" if report["advice"] else "without"
    return f"Brief: {report['brief']}, {advice} advice\n" + common.summary(report, MEANING, more)


def main(argv=None):
    parser = common.parser_for("Tests the clue rules in nod's brief on single legs.")
    parser.add_argument("--commit", help="use the brief of this commit instead of today's")
    parser.add_argument(
        "--advice", action="store_true", help="add the advice on the most common mistakes"
    )
    said = parser.parse_args(argv)
    warned = ADVICE if said.advice else ()
    examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
    if common.may_run(parser, said.limit, examples, EACH):
        brief = rules(said.commit, warned)
        report = common.run_all(writer(brief), examples, said.limit)
        report["brief"] = said.commit or report["commit"]
        report["advice"] = [records.ADVICE[name] for name in warned]
        print(summary(report))
        common.save(report, "brief")


if __name__ == "__main__":
    main()
