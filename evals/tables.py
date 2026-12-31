"""Can nod fill in a table of places from which code can choose a fair puzzle? Step 4.3 of openspec/changes/code-builds-the-puzzle.

uv run evals/tables.py                       shows what a run costs. Calls nobody
uv run evals/tables.py --limit 1.50          asks nod for four tables, starts none after that many dollars, and saves the result
uv run evals/tables.py --limit 3.50 --tables 10    the same with ten tables

It talks to the nod on this computer (`run-nod.sh`), never to the one of the live game. nod gets one order after the
other, every second one with helpers. Code opens each page and keeps an answer only if its quote is there. If no
four fair legs are found, nod is asked once for what is missing. The cost is what the OpenRouter key has used in that
time, so nothing else may use the key meanwhile."""

import os
import time
import uuid
from collections import Counter
from datetime import UTC, datetime
from functools import cache

import common
from onthefly.fairness import choosing
from onthefly.orders import menu
from onthefly.shared import outside, settings
from onthefly.writing import tables, talk

EACH = 0.30  # dollars for one table: nod's part of an order today, a guess for this
FOUR, FEW, NO_RESULT, NOT_RUN = "four legs", "too few", "no result", "not run"
MEANING = {
    FOUR: "code found four fair legs",
    FEW: "it did not, also after one more question",
    NO_RESULT: "nod stopped, was too slow, or saved nothing that can be read",
    NOT_RUN: "the limit was reached",
}
EXAMPLES = [
    {"id": f"{place}, {'with' if helpers else 'without'} helpers", "place": place, "helpers": helpers}
    for place in ("europe", "asia", "africa", "south-america", "world")
    for helpers in (False, True)
]  # fmt: skip


def used():
    """The dollars that the key has used so far."""
    headers = {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]}
    return outside.call(settings.OPENROUTER + "/key", headers=headers)[0]["data"]["usage"]


def where(place):
    if place == "world":
        return "They lie all over the world."
    theme = menu.PLACES[place]
    return (
        f"All of them lie in {theme['name']}, in these countries: {', '.join(theme['countries'])}."
    )


def run(example, session, page):
    file = f"table-{uuid.uuid4()}.json"
    again = False
    message = tables.brief(file, where(example["place"]), example["helpers"])
    while True:
        places = tables.places_in(talk.ask_nod(session, message, file))
        table, refused = tables.checked(places, page)
        puzzle = choosing.choose(table)
        if puzzle or again:
            break
        again, message = True, tables.ask_again(file, tables.gaps(table))
    return {
        "result": FOUR if puzzle else FEW,
        "asked again": again,
        "places": len(places),
        "answers": sum(len(p["answers"]) for p in places),
        "kept": sum(len(p["answers"]) for p in table["places"]),
        "refused": refused,
        "table": places,
    }


def run_all(examples, limit):
    session, page = talk.nod_login(), cache(outside.wikipedia)
    start = used()
    rows = []
    for example in examples:
        before, since = used(), time.time()
        row = {**example, "problem": ""}
        if before - start >= limit:
            row["result"] = NOT_RUN
        else:
            try:
                row |= run(example, session, page)
            except Exception as error:  # one table that fails must not lose the others
                row |= {"result": NO_RESULT, "problem": repr(error)}
            row |= {"cost": used() - before, "minutes": round((time.time() - since) / 60, 1)}
            print(line(row), flush=True)
        rows.append(row)
    return {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": common.version(),
        "limit": limit,
        "cost": round(used() - start, 4),
        "examples": rows,
    }


def line(row):
    if "kept" not in row:
        return f"{row['result']:10} {row['id']} {row['problem']}".rstrip()
    return (
        f"{row['result']:10} {row['id']}: {row['places']} places, {row['kept']} of {row['answers']} answers hold, "
        f"${row['cost']:.2f}, {row['minutes']} minutes"
        + (", asked again" if row["asked again"] else "")
    )


def summary(report):
    rows = report["examples"]
    counts = Counter(row["result"] for row in rows)
    whys = Counter(why for row in rows for *_, why in row.get("refused", ()))
    return "\n".join(
        [
            *map(line, rows),
            "",
            *(f"  {counts[name]:2} {name}: {text}" for name, text in MEANING.items()),
            "Refused answers: "
            + (", ".join(f"{n} {why}" for why, n in whys.most_common()) or "none"),
            f"Cost: ${report['cost']:.2f}. Commit: {report['commit']}",
        ]
    )


def main(argv=None):
    parser = common.parser_for("Asks nod for tables of places, and checks every answer.")
    parser.add_argument("--tables", type=int, default=4, help="how many, 4 unless you say so")
    said = parser.parse_args(argv)
    chosen = EXAMPLES[: said.tables]
    if common.may_run(parser, said.limit, chosen, EACH):
        if any("list" in q and not outside.wikipedia(q["list"]) for q in tables.QUESTIONS.values()):
            parser.error("Wikipedia cannot be opened from here, so no answer could be checked")
        report = run_all(chosen, said.limit)
        print("\n" + summary(report))
        common.save(report, "tables")


if __name__ == "__main__":
    main()
