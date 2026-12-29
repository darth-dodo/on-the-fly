"""Prints what the records say about one order. Reads only. Runs on the Sprite, which gets this file as its input:

python3 - <first 8 characters of its id>

Never prints the whole id: it opens a private story.
"""

import re
import sqlite3
import sys
from pathlib import Path

LIVE = "/home/sprite/on-the-fly/game/cases"
REST = re.compile(r"([0-9a-f]{8})-[0-9a-f]{4}-[0-9a-f-]*")


def told(cases, start):
    if not re.fullmatch("[0-9a-f]{8}", start):
        sys.exit("Give the 8 characters after the name of the place.")
    db = sqlite3.connect(f"file:{cases / 'attempts.db'}?mode=ro", uri=True, timeout=10)
    found = db.execute(
        "SELECT id, started, ended, COALESCE(result, 'not finished') FROM attempts WHERE id LIKE ?",
        (start + "%",),
    ).fetchall()
    if len(found) != 1:
        sys.exit(f"{len(found)} orders start with {start}.")
    case_id, started, ended, result = found[0]
    lines = [f"{result}, started {started}, ended {ended or 'not yet'} (UTC)"]
    for draft, problem in db.execute(
        "SELECT draft, problem FROM problems WHERE attempt = ? ORDER BY rowid", (case_id,)
    ):
        lines.append(f"draft {draft}: {problem}")
    for at, kind, what in db.execute(
        "SELECT at, kind, what FROM steps WHERE attempt = ? AND kind != 'doing' ORDER BY rowid",
        (case_id,),
    ):
        lines.append(f"{at}  {kind}: {what}")
    for status, count in db.execute(
        "SELECT status || CASE WHEN sent IS NULL THEN ', without a full answer' ELSE '' END AS told, COUNT(*) "
        "FROM calls WHERE attempt = ? GROUP BY told",
        (case_id,),
    ):
        lines.append(f"{count} AI calls with status {status}")
    db.close()
    return REST.sub(r"\1", "\n".join(lines))


if __name__ == "__main__":
    print(told(Path(LIVE), sys.argv[1] if len(sys.argv) > 1 else ""))
