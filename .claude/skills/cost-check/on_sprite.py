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

# A call often names no story, above all the first ones. It belongs to the orders when one was being written.
CALLS = """
SELECT at, cost, EXISTS (
  SELECT 1 FROM attempts a WHERE a.id = c.attempt
  OR (c.attempt IS NULL AND c.at BETWEEN a.started AND COALESCE(a.ended, '9'))),
  EXISTS (SELECT 1 FROM attempts a WHERE a.id = c.attempt AND a.ended IS NULL)
FROM calls c WHERE cost IS NOT NULL
"""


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
        if cost := re.search(r" solver cost ([\d.]+)\s*$", event["data"]):
            spent.append((at, "check", float(cost[1])))
        spent += [
            (at, "picture", float(cost))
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

    def ask(sql, *values):
        with closing(sqlite3.connect(f"file:{cases / 'attempts.db'}?mode=ro", uri=True)) as db:
            return db.execute(sql, values).fetchall()

    def finished(since):
        """An order that is still being written is no attempt yet."""
        return ask(
            "SELECT COUNT(*), COUNT(*) FILTER (WHERE result = 'done') FROM attempts WHERE ended >= ?",
            since,
        )[0]

    def window(since, kinds, unfinished=0):
        attempts, passed = finished(since)
        cost = sum(cost for at, kind, cost in spent if kind in kinds and at >= since)
        return {"since": since, "attempts": attempts, "passed": passed, "cost": cost - unfinished}

    calls = part("nod's calls", lambda: ask(CALLS), [])
    repairs = part(
        "small repairs",
        lambda: ask(
            "SELECT at, what FROM steps WHERE kind = 'repair' AND what LIKE 'small call%$%'"
        ),
        [],
    )
    log_since, logged = part("the live log", lambda: in_log(log()), (None, []))
    spent = [
        *((at, "nod" if ordered else "other", cost) for at, cost, ordered, _ in calls),
        *((at, "repair", float(what.rsplit("$", 1)[1])) for at, what in repairs),
        *logged,
    ]
    unfinished = sum(cost for _, cost, _, writing in calls if writing)
    calls_since = min((at for at, *_ in calls), default=None)
    days: Counter = Counter()
    for at, kind, cost in spent:
        days[at[:10], kind] += cost
    return {
        "attempts": part(
            "attempts",
            lambda: dict(
                zip(
                    ("since", "attempts", "passed"),
                    (ask("SELECT MIN(started) FROM attempts")[0][0], *finished("")),
                    strict=True,
                )
            ),
            None,
        ),
        "nod": part(
            "attempts since then", lambda: window(calls_since, ("nod", "repair"), unfinished), None
        )
        if calls_since
        else None,
        "log": part("attempts in the log", lambda: window(log_since, ("check", "picture")), None)
        if log_since
        else None,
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
