"""How many orders become a story when our code builds the route? The last test before players get the new engine.

uv run evals/orders.py                        shows what a run costs. Calls nobody
uv run evals/orders.py --limit 9              writes 20 stories, starts none that could go over that many dollars
uv run evals/orders.py --limit 1 --orders 2   the first two only
uv run evals/orders.py --limit 1 --space      one story for each part of space that has a table of places
uv run evals/orders.py --limit 3.30 --cities  ten stories inside Berlin and ten inside Mumbai
uv run evals/orders.py --limit 9 --engine nod    the same orders the way nod does it alone

It talks to the nod on this computer (`run-nod.sh`), never to the one of the live game. Each story goes the whole way
of an order but for the pictures. At the limit every story stops, but one that nod is writing is still paid. The cost is what the OpenRouter key has used in that time, so nothing else may use
the key meanwhile. The stories stay in a folder of their own outside the repo. The report names no clue."""

import shutil
import tempfile
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import common
import records
from onthefly.orders import book, menu
from onthefly.shared import ai, settings
from onthefly.writing import pictures, pipeline, talk
from tables import used

EACH = 0.5  # dollars for one story at most. With 0.35 two running stories once went 11 cents over the limit
AT_ONCE = 2
REST = ("africa", "world", "europe", "asia", "south-america", "world", "africa", "north-america")
WHERE = [
    *("world", "europe", "asia", "africa", "north-america", "south-america", "oceania"),
    *("world", "europe", "asia", *REST, "oceania", "europe"),
]


def turn(choices, n):
    names = [name for name in choices if name not in menu.HIDDEN]
    return names[n % len(names)]


EXAMPLES = [
    {
        "id": f"{n + 1}. {place}",
        "order": {
            "place": place,
            "loot": turn(menu.LOOT, n),
            "subject": turn(menu.SUBJECTS, n),
            "mood": turn(menu.MOODS, n),
            "players": turn(menu.PLAYERS, n),
        },
    }
    for n, place in enumerate(WHERE)
]


SPACE = [
    {
        "id": f"{n}. {place}",
        "order": {
            "place": place,
            "loot": "any",
            "subject": "any",
            "mood": "space",
            "players": "any",
        },
    }
    for n, place in enumerate((name for name in menu.HIDDEN if name != "space"), 1)
]

CITIES = [
    {
        "id": f"{n + 1}. {('berlin', 'mumbai')[n % 2]}",
        "order": {
            "place": ("berlin", "mumbai")[n % 2],
            "loot": turn(menu.LOOT, n),
            "subject": turn(menu.SUBJECTS, n),
            "mood": turn(menu.MOODS, n),
            "players": turn(menu.PLAYERS, n),
        },
    }
    for n in range(20)
]


def story(example):
    """Writes one story. Its row says how it ended and what was wrong on the way, by kind."""
    case_id, since = str(uuid.uuid4()), time.time()
    order = menu.Order(**example["order"]).private()
    book.change(case_id, status="running", since=since, **order)
    records.begin(settings.CASES, case_id, order)
    pipeline.make_case(case_id, order)
    job = book.jobs[case_id]
    with records.opened(settings.CASES) as db:
        steps = db.execute(
            "SELECT kind, what FROM steps WHERE attempt = ? AND kind != 'doing'", (case_id,)
        ).fetchall()
        drafts: dict[int, list] = {}
        for draft, problem in db.execute(
            "SELECT draft, problem FROM problems WHERE attempt = ? ORDER BY rowid", (case_id,)
        ):
            drafts.setdefault(draft, []).append(records.kind(problem))
    return {
        **example,
        "result": "story" if job["status"] == "done" else job.get("reason", "error"),
        "minutes": round((time.time() - since) / 60, 1),
        "repairs": [what for kind, what in steps if kind == "repair"],
        "problems": list(drafts.values()),
    }


def stopped(call, start, limit):
    """`call`, which refuses once the key has used up the limit. What is already on its way, such as the story that nod
    is writing, still gets paid. Without this one story once took 20 minutes and went 21 cents over (2 January 2027)."""

    def asked(*args, **kwargs):
        if used() - start >= limit:
            raise RuntimeError(f"the limit of ${limit:.2f} was reached")
        return call(*args, **kwargs)

    return asked


def run_all(examples, limit, folder):
    before = ai.chat, talk.ask_nod
    start = used()
    ai.chat, talk.ask_nod = (stopped(call, start, limit) for call in before)
    try:
        return run_orders(examples, limit, folder, start)
    finally:
        ai.chat, talk.ask_nod = before


def run_orders(examples, limit, folder, start):
    settings.CASES = folder
    pictures.paint = lambda *_: None  # they cost money and say nothing about the puzzle

    def one(example):
        spent = used() - start
        if spent + EACH * min(AT_ONCE, len(examples)) > limit:
            return {**example, "result": "not run", "spent": round(spent, 2)}
        row = story(example)
        print(line(row), f"${used() - start:.2f} so far", flush=True)
        return row

    with ThreadPoolExecutor(AT_ONCE) as pool:
        rows = list(pool.map(one, examples))
    time.sleep(20)  # OpenRouter counts the last calls a little later
    return {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": common.version(),
        "engine": settings.ENGINE,
        "limit": limit,
        "cost": round(used() - start, 4),
        "examples": rows,
    }


def line(row):
    return (
        f"{row['result']:8} {row['id']}, {row.get('minutes', 0)} minutes, "
        f"{len(row.get('repairs', ()))} repairs"
    )


def summary(report):
    rows = report["examples"]
    counts = Counter(row["result"] for row in rows)
    ran = len(rows) - counts["not run"]
    times = sorted(row["minutes"] for row in rows if row["result"] == "story")
    return "\n".join(
        [
            *map(line, rows),
            "",
            f"{counts['story']} of {ran} orders became a story, engine {report['engine']}",
            *(f"  {n} {result}" for result, n in counts.items() if result != "story"),
            f"Minutes: {times[len(times) // 2]} in the middle, {times[-1]} at most"
            if times
            else "",
            f"Cost: ${report['cost']:.2f}. Commit: {report['commit']}",
        ]
    )


def main(argv=None):
    parser = common.parser_for("Writes whole stories and counts how many pass.")
    parser.add_argument("--orders", type=int, default=20, help="how many, 20 unless you say so")
    parser.add_argument("--start", type=int, default=1, help="the first order to run")
    parser.add_argument("--engine", choices=("table", "nod"), default="table")
    other = parser.add_mutually_exclusive_group()
    other.add_argument("--space", action="store_true", help="the hidden places instead")
    other.add_argument("--cities", action="store_true", help="Berlin and Mumbai instead")
    said = parser.parse_args(argv)
    chosen = (SPACE if said.space else CITIES if said.cities else EXAMPLES)[said.start - 1 :][
        : said.orders
    ]
    if common.may_run(parser, said.limit, chosen, EACH):
        settings.ENGINE = said.engine
        folder = Path(tempfile.gettempdir()) / f"stories-{datetime.now(UTC):%Y%m%dT%H%M%S}"
        folder.mkdir()
        # The stories of the site, so that the new ones avoid their places and jokes
        for file in (common.ROOT / "game/cases").glob("*.json"):
            shutil.copy(file, folder)
        print(f"Stories: {folder}", flush=True)
        report = run_all(chosen, said.limit, folder)
        print("\n" + summary(report))
        common.save(report, "orders")


if __name__ == "__main__":
    main()
