"""Prints how the stories are played and which private ones were made. Reads only, and asks no AI.

python3 stats.py            asks the Sprite, by sending it this file
python3 stats.py <cases>    reads a local folder of cases

Never prints the title, an id or the stops of a private story: an id opens it, and a title could tell who ordered it.
The place somebody chose, such as Berlin, is shown.
"""

import json
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

LIVE = "/home/sprite/on-the-fly/game/cases"
BUILT_IN = {
    "london": "The Heavy Luggage Affair",
    "lisbon": "The Case of the Silent Nightingale",
}
ENDINGS = {"won": "won", "wrongWarrant": "wrong arrest", "timeout": "out of time"}
MORE = {
    **{f"stop{n}": f"reached stop {n}" for n in range(2, 6)},
    **{f"rank{n}": f"rank {n}" for n in range(1, 4)},
    "buyer": "caught the buyer too",
    "liar": "named the liar",
    "honest": "blamed an honest witness",
    "unsure": "could not tell who lied",
}


def played(count):
    if not count:
        return "not played yet"
    ended = [f"{count[word]} {name}" for word, name in ENDINGS.items() if count[word]]
    open_ = count["started"] - sum(count[word] for word in ENDINGS)
    if open_ > 0:
        ended.append(f"{open_} without an ending")
    more = [f"{count[word]} {name}" for word, name in MORE.items() if count[word]]
    return f"{count['started']} started: {', '.join(ended)}" + (
        f" ({', '.join(more)})" if more else ""
    )


def hidden(cases):
    if not (cases / "cases.db").is_file():
        return set()
    db = sqlite3.connect(f"file:{cases / 'cases.db'}?mode=ro", uri=True, timeout=10)
    found = {row[0] for row in db.execute("SELECT id FROM hidden")}
    db.close()
    return found


def stats(cases):
    db = sqlite3.connect(f"file:{cases / 'attempts.db'}?mode=ro", uri=True, timeout=10)
    plays: dict[str, Counter] = {}
    for case_id, what, times in db.execute(
        "SELECT case_id, what, SUM(times) FROM plays GROUP BY case_id, what"
    ):
        plays.setdefault(case_id, Counter())[what] = times
    (since,) = db.execute("SELECT MIN(day) FROM plays").fetchone()
    orders = {
        row[0]: row[1:]
        for row in db.execute(
            "SELECT id, started, result, ROUND((JULIANDAY(ended) - JULIANDAY(started)) * 1440), "
            "(SELECT SUM(cost) FROM calls WHERE attempt = id), "
            "(SELECT COALESCE(MAX(draft), 0) FROM problems WHERE attempt = id AND problem NOT LIKE 'stopped%') FROM attempts"
        )
    }
    db.close()
    taken_off = hidden(cases)
    public, private = dict(BUILT_IN), {}
    for file in cases.glob("*.json"):
        if not file.name.startswith("draft-"):
            c = json.loads(file.read_text())
            order = c.get("order", {})
            if order.get("who") == "link":
                private[file.stem] = order
            else:
                public[file.stem] = c["title"]

    yield f"Plays are counted since {since or 'now: nobody has played yet'}. Stops, ranks, buyer and liar only since 28 December 2026, 11:26 Berlin."
    yield "\nPublic stories"
    for case_id in sorted(public, key=lambda one: -plays.get(one, Counter())["started"]):
        yield f"  {public[case_id]}{' (hidden)' if case_id in taken_off else ''}: {played(plays.get(case_id))}"

    total = sum((plays.get(one, Counter()) for one in private), Counter())
    yield f"\nPrivate stories: {len(private)} saved, {played(total)}"
    for case_id in sorted(private, key=lambda one: orders.get(one, ("",))[0]):
        order = private[case_id]
        started, _, minutes, cost, drafts = orders.get(case_id, (None,) * 5)
        chosen = ", ".join(str(order.get(key, "?")) for key in ("place", "loot", "subject", "mood"))
        off = "  (hidden)" if case_id in taken_off else ""
        yield f"  {f'{started} UTC' if started else 'before the records'}  {chosen}{off}"
        made = [
            f"{minutes:.0f} minutes" if minutes is not None else "",
            f"${cost:.2f} for nod" if cost else "",
            f"unfair drafts: {drafts}" if drafts else "",
        ]
        yield "      " + "; ".join([*filter(None, made), played(plays.get(case_id))])

    results = Counter(row[1] or "not finished" for row in orders.values())
    yield f"\nOrders since the records began: {len(orders)}"
    for result, number in results.most_common():
        yield f"  {number} {result}"
    gone = sum(
        row[1] == "done" and one not in private and one not in public for one, row in orders.items()
    )
    if gone:
        yield f"  {gone} finished stories were deleted since"
    if lost := sum(
        (count for one, count in plays.items() if one not in {*public, *private}), Counter()
    ):
        yield f"  Plays of deleted stories: {played(lost)}"


def ask_the_sprite():
    done = subprocess.run(
        ["fly", "sprites", "exec", "-s", "on-the-fly", "--stdin", "--", "python3", "-", LIVE],
        input=Path(__file__).read_text(),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if done.returncode:
        sys.exit(f"The Sprite said: {(done.stderr or done.stdout).strip()[-400:]}")
    print(done.stdout.strip())


if __name__ == "__main__":
    if len(sys.argv) > 1:
        try:
            print("\n".join(stats(Path(sys.argv[1]))))
        except Exception as error:  # its text can hold the name of a file, which is the id
            sys.exit(f"The records could not be read: {type(error).__name__}")
    else:
        ask_the_sprite()
