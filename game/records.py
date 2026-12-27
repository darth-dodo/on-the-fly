"""The database: which cases are hidden, and how every attempt at a new case went.

python3 records.py   prints how many attempts passed, why the others failed, and the last ten
"""

import re
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from pathlib import Path

CASES = Path(__file__).resolve().parent / "cases"
SCHEMA = """
CREATE TABLE IF NOT EXISTS hidden (id TEXT PRIMARY KEY, since TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS attempts (
  id TEXT PRIMARY KEY, started TEXT DEFAULT CURRENT_TIMESTAMP, ended TEXT, result TEXT,
  place TEXT, loot TEXT, subject TEXT, mood TEXT, who TEXT);
CREATE TABLE IF NOT EXISTS problems (attempt TEXT, draft INTEGER, problem TEXT);
"""
# The solver's sentences start with a city, so they are grouped by what they say.
SOLVER = (
    "gives the next stop away",
    "gave no answer",
    "does not fit this clue",
    "fits both place clues",
)


def database(cases):
    """On the Sprite it has a folder of its own, made by install_release.sh, that deploys never copy over."""
    own = cases.parents[2] / "on-the-fly-data"
    return (own if own.is_dir() else cases) / "cases.db"


@contextmanager
def opened(cases):
    with closing(sqlite3.connect(database(cases))) as db, db:
        db.executescript(SCHEMA)
        yield db


def begin(cases, case_id, order):
    with opened(cases) as db:
        db.execute(
            "INSERT INTO attempts (id, place, loot, subject, mood, who) VALUES (?, ?, ?, ?, ?, ?)",
            (case_id, *(order[name] for name in ("place", "loot", "subject", "mood", "who"))),
        )


def unfair_draft(cases, case_id, problems):
    with opened(cases) as db:
        (draft,) = db.execute(
            "SELECT COALESCE(MAX(draft), 0) + 1 FROM problems WHERE attempt = ?", (case_id,)
        ).fetchone()
        db.executemany(
            "INSERT INTO problems VALUES (?, ?, ?)", [(case_id, draft, text) for text in problems]
        )


def end(cases, case_id, result):
    with opened(cases) as db:
        db.execute(
            "UPDATE attempts SET ended = CURRENT_TIMESTAMP, result = ? WHERE id = ? AND ended IS NULL",
            (result, case_id),
        )


def kind(problem):
    said = next((words for words in SOLVER if words in problem), None)
    return f"solver: {said}" if said else re.split(r":| \(", problem)[0]


def report(cases):
    """Without case ids, because the id of a private case is its key."""
    with opened(cases) as db:
        attempts = db.execute(
            "SELECT started, place, subject, mood, COALESCE(result, 'not finished'), "
            "(SELECT COALESCE(MAX(draft), 0) FROM problems WHERE attempt = id), "
            "ROUND((JULIANDAY(ended) - JULIANDAY(started)) * 1440) FROM attempts ORDER BY started, rowid"
        ).fetchall()
        # A problem that comes back after a repair counts once.
        found = {
            (attempt, kind(problem))
            for attempt, problem in db.execute("SELECT attempt, problem FROM problems")
        }
    yield f"{len(attempts)} attempts"
    for result, count in Counter(a[4] for a in attempts).most_common():
        yield f"{count:4}  {result}"
    if found:
        yield "\nProblems, by the number of attempts that had them"
        for name, count in Counter(name for _, name in found).most_common():
            yield f"{count:4}  {name}"
    if attempts:
        yield "\nThe last ten: started (UTC), place, subject, mood, result, unfair drafts, minutes with waiting"
        for *start, result, drafts, minutes in attempts[-10:]:
            yield "  ".join(
                [*start, result, str(drafts), "-" if minutes is None else f"{minutes:.0f}"]
            )


if __name__ == "__main__":
    print("\n".join(report(CASES)))
