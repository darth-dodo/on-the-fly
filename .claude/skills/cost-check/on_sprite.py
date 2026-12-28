"""The half of cost_check.py that runs on the Sprite: adds up what the records and the live log know about costs.

python3 on_sprite.py <cases>   prints totals as JSON. Never an id, a title or the text of an error: an id opens a private story.
"""

import json
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path


def live_log():
    found = subprocess.run(
        ["sprite-env", "services", "logs", "http", "--lines", "5000"],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return json.loads(found.stdout)["events"]


def in_log(events):
    """When the log begins, and what the second AI and the pictures cost since then."""
    spent, times = [], []
    for event in events:
        at = f"{datetime.fromtimestamp(event['at_ms'] / 1000, UTC):%Y-%m-%d %H:%M:%S}"
        times.append(at)
        named = re.search(r"\+00:00 ([0-9a-f]{8}) ", event["data"])
        case_id = named and named[1]
        if cost := re.search(r" solver cost ([\d.]+)\s*$", event["data"]):
            spent.append((case_id, at, "check", float(cost[1])))
        spent += [
            (case_id, at, "picture", float(cost))
            for cost in re.findall(r": \$([\d.]+), total \$", event["data"])
        ]
    return min(times, default=None), spent


def collect(cases, log=live_log):
    missing = []

    def part(name, read, otherwise):
        try:
            return read()
        except Exception as error:  # its text can hold an id
            missing.append(f"{name} ({type(error).__name__})")
            return otherwise

    def ask(sql):
        """Plain and short: while this reads, the game waits only a moment before it gives up noting a call."""
        with closing(sqlite3.connect(f"file:{cases / 'attempts.db'}?mode=ro", uri=True)) as db:
            return db.execute(sql).fetchall()

    calls = part(
        "nod's calls",
        lambda: ask("SELECT attempt, at, cost FROM calls WHERE cost IS NOT NULL"),
        [],
    )
    repairs = part(
        "small repairs",
        lambda: ask(
            "SELECT attempt, at, what FROM steps WHERE kind = 'repair' AND what LIKE 'small call%$%'"
        ),
        [],
    )
    log_since, logged = part("the live log", lambda: in_log(log()), (None, []))
    # Read last, so every story named above is in it.
    orders = part("attempts", lambda: ask("SELECT id, started, ended, result FROM attempts"), None)
    writing = [(case_id, started) for case_id, started, ended, _ in orders or [] if not ended]
    done = [(started, ended) for _, started, ended, _ in orders or [] if ended]
    open_ids = {name for case_id, _ in writing for name in (case_id, case_id[:8])}

    def call(case_id, at, cost):
        """A call often names no story, above all the first ones. It belongs to the orders when one was being written."""
        if case_id or any(started <= at <= ended for started, ended in done):
            return at, "nod", cost, case_id in open_ids
        ordered = any(started <= at for _, started in writing)
        return at, "nod" if ordered else "other", cost, ordered

    # When, what for, dollars, and whether its story is still being written.
    spent = [
        *(call(*one) for one in calls),
        *(
            (at, "repair", float(what.rsplit("$", 1)[1]), case_id in open_ids)
            for case_id, at, what in repairs
        ),
        *((at, kind, cost, case_id in open_ids) for case_id, at, kind, cost in logged),
    ]

    def window(since, *kinds):
        """What finished orders cost since then. One that is still being written is no attempt yet."""
        if orders is None or since is None:
            return None
        results = [result for _, _, ended, result in orders if ended and ended >= since]
        return {
            "since": since,
            "attempts": len(results),
            "passed": results.count("done"),
            "cost": sum(
                c for at, kind, c, still in spent if kind in kinds and at >= since and not still
            ),
        }

    days: Counter = Counter()
    for at, kind, cost, _ in spent:
        days[at[:10], kind] += cost
    return {
        "attempts": window(min((started for _, started, *_ in orders or []), default=None)),
        "nod": window(min((at for _, at, _ in calls), default=None), "nod", "repair"),
        "log": window(log_since, "check", "picture"),
        "pictures": part(
            "the pictures' total",
            lambda: json.loads((cases.parent / ".art" / "spend.json").read_text()),
            None,
        ),
        "days": sorted([day, kind, cost] for (day, kind), cost in days.items()),
        "missing": missing,
    }


if __name__ == "__main__":
    print(json.dumps(collect(Path(sys.argv[1]))))
