"""How every attempt at a new case went, and how often each case is played, solved and lost.

Kept apart from the hidden cases in cases.db, so nothing that goes wrong here can bring one back.

python3 records.py   prints how many attempts passed, why the others failed, the last ten, and the plays
"""

import re
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from pathlib import Path

from check_case import load

CASES = Path(__file__).resolve().parent / "cases"
SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
  id TEXT PRIMARY KEY, started TEXT DEFAULT CURRENT_TIMESTAMP, ended TEXT, result TEXT,
  place TEXT, loot TEXT, subject TEXT, mood TEXT, who TEXT);
CREATE TABLE IF NOT EXISTS problems (attempt TEXT, draft INTEGER, problem TEXT);
CREATE TABLE IF NOT EXISTS plays (
  case_id TEXT, day TEXT, what TEXT, times INTEGER, PRIMARY KEY (case_id, day, what));
"""
# In case.js and case-2.js, so they have no file here.
BUILT_IN = {
    "london": "The Heavy Luggage Affair",
    "lisbon": "The Case of the Silent Nightingale",
}
# The solver's sentences start with a city, so they are grouped by what they say.
SOLVER = (
    "gives the next stop away",
    "gave no answer",
    "does not fit this clue",
    "fits both place clues",
)
# What nod is told about a problem that keeps coming back. Always our own words: a draft holds text from web pages
# and belongs to a private case, so it must never reach another one.
ADVICE = {
    "solver: does not fit this clue": "A clue did not point to the next stop. Rest each one on a fact that is widely "
    "known about that very stop, and let the witness say it plainly. An old town, a quiet hall or a nice view fits "
    "anywhere, and a detail that only one web page mentions helps nobody.",
    "solver: fits both place clues": "A decoy fitted both clues. Before you save, try every decoy against both clues, "
    "like a player who wants to go there. If you cannot name the fact that rules it out, take another decoy.",
    "solver: gives the next stop away": "A clue named the next stop, its country or its people. Do not do "
    "that in any form, not even as an adjective.",
    "route arrivals and witnesses": "A witness talked too long, or a field was missing or wrong. Count the words of every "
    "witness, 29 at most, and compare every field with the JSON shape.",
    "no quote names the next city its country or a flight option": "A witness named the next stop or a flight option. "
    "Search every witness for those names before you save.",
    "person clues agree with the gang table": "A person clue left out its value, called the thief he or she, or a "
    "witness mentioned the looks or tastes of somebody else. Check each one against the list.",
    "https source for every city with place clues": "A fact had no source. Give every place clue its page in `learned`.",
    "stopped without a file": "The file was not saved. Save your best version early and improve it: checks and repairs follow.",
}


@contextmanager
def opened(cases, wait=5):
    with closing(sqlite3.connect(cases / "attempts.db", timeout=wait)) as db, db:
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


PLAYS = ("started", "won", "wrongWarrant", "timeout")  # the last three as game.js calls them


def play(cases, case_id, what):
    """Only a number per case and day, so nothing here is about a player."""
    with opened(cases, wait=0.2) as db:  # a flood of plays must not hold up new cases
        db.execute(
            "INSERT INTO plays VALUES (?, DATE('now'), ?, 1) "
            "ON CONFLICT DO UPDATE SET times = times + 1",
            (case_id, what),
        )


def plays(cases):
    """Private cases are one line together: a title could tell who ordered it."""
    totals: dict[str, Counter] = {}
    with opened(cases) as db:
        rows = db.execute("SELECT case_id, what, SUM(times) FROM plays GROUP BY case_id, what")
        for case_id, what, times in rows.fetchall():
            file = cases / f"{case_id}.json"
            c = load(file) if file.is_file() else {}
            public = c and c.get("order", {}).get("who") != "link"
            built_in = case_id in BUILT_IN
            name = c["title"] if public else BUILT_IN[case_id] if built_in else "All private cases"
            totals.setdefault(name, Counter())[what] += times
    if totals:
        yield "\nPlays: started, solved, wrong name, out of time"
        for name, count in sorted(totals.items(), key=lambda one: -one[1]["started"]):
            yield "  ".join([*(f"{count[what]:4}" for what in PLAYS), name])


def kind(problem):
    said = next((words for words in SOLVER if words in problem), None)
    return f"solver: {said}" if said else re.split(r":| \(", problem)[0]


def lessons(cases, attempts=20, most=3):
    """Advice on the problems that came back most in the latest finished attempts. One bad case is no pattern."""
    with opened(cases) as db:
        rows = db.execute(
            "SELECT attempt, problem FROM problems WHERE attempt IN (SELECT id FROM attempts "
            "WHERE ended IS NOT NULL ORDER BY ended DESC, rowid DESC LIMIT ?)",
            (attempts,),
        ).fetchall()
    kinds = {(attempt, kind(problem)) for attempt, problem in rows}
    counts = Counter(name for _, name in kinds if name in ADVICE)
    return [ADVICE[name] for name, count in counts.most_common(most) if count > 1]


def report(cases):
    """Without case ids, because the id of a private case is its key."""
    with opened(cases) as db:
        attempts = db.execute(
            "SELECT started, place, subject, mood, COALESCE(result, 'not finished'), "
            "(SELECT COALESCE(MAX(draft), 0) FROM problems WHERE attempt = id AND problem NOT LIKE 'stopped%'), "
            "ROUND((JULIANDAY(ended) - JULIANDAY(started)) * 1440) FROM attempts ORDER BY started, rowid"
        ).fetchall()
        # A problem that comes back after a repair counts once.
        found = {
            (attempt, kind(problem))
            for attempt, problem in db.execute(
                "SELECT attempt, problem FROM problems WHERE attempt IN (SELECT id FROM attempts)"
            )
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
    yield from plays(cases)


if __name__ == "__main__":
    print("\n".join(report(CASES)))
