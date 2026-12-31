"""How every attempt at a new case went, how often each case is played, solved and lost, and when it was opened.

Kept apart from the hidden cases in cases.db, so nothing that goes wrong here can bring one back.

python3 records.py   prints how many attempts passed, why the others failed, the last ten, and the plays
"""

import hashlib
import json
import re
import sqlite3
import statistics
from collections import Counter
from contextlib import closing, contextmanager, suppress
from itertools import chain
from pathlib import Path

from check_case import load

CASES = Path(__file__).resolve().parent / "cases"
SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
  id TEXT PRIMARY KEY, started TEXT DEFAULT CURRENT_TIMESTAMP, ended TEXT, result TEXT,
  place TEXT, loot TEXT, subject TEXT, mood TEXT, who TEXT);
CREATE TABLE IF NOT EXISTS problems (attempt TEXT, draft INTEGER, problem TEXT);
CREATE TABLE IF NOT EXISTS steps (attempt TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP, kind TEXT, what TEXT);
CREATE TABLE IF NOT EXISTS calls (
  attempt TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP, model TEXT, status INTEGER, seconds REAL,
  sent INTEGER, cached INTEGER, written INTEGER, cost REAL);
CREATE TABLE IF NOT EXISTS plays (
  case_id TEXT, day TEXT, what TEXT, times INTEGER, PRIMARY KEY (case_id, day, what));
CREATE TABLE IF NOT EXISTS moments (case_id TEXT, what TEXT, at TEXT);
CREATE INDEX IF NOT EXISTS moments_of_case ON moments (case_id, at);
"""
# For a database from before "Who is playing?", the version of the brief, the advice and the trials. Its older orders keep them empty.
ADDED = tuple(
    f"ALTER TABLE attempts ADD COLUMN {name} TEXT"
    for name in ("players", "release", "brief", "advice", "trial")
)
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
    "fits neither place clue",
    "rest on the same fact",
)
# What nod is told about a problem that keeps coming back. Always our own words: a draft holds text from web pages
# and belongs to a private case, so it must never reach another one.
ADVICE = {
    "solver: does not fit this clue": "A clue did not lead to any fact of the next stop. Before you save, "
    "point to the fact in `facts` that solves each clue. A player who reads only that fact must be able to say: that fits. "
    "The player has never been there: no line numbers, districts or opening years, and what used to be there only if a fact says it.",
    "solver: fits both place clues": "A decoy fitted both clues. Before you save, try every decoy against both clues, "
    "like a player who wants to go there. If its own `facts` do not rule it out, take another decoy.",
    "solver: fits neither place clue": "A decoy fitted no clue at all. One of its `facts` must fit exactly one clue.",
    "three short facts for every route option": "A route option had no proper `facts`. Every option on every leg "
    "needs exactly 3, one for each question of the grid, each 10 words at most.",
    "no clue repeats a fact or names a line": "A clue used a word of a fact or of an option's name, so the player could "
    "compare words instead of thinking. Search every fact for the words of the clue, its role included, before you save.",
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
        for column in ADDED:
            with suppress(sqlite3.OperationalError):  # it is there already
                db.execute(column)
        yield db


KEEP = 200  # attempts with a timeline
LET_THROUGH = (
    "let through: a wrong route fits no clue"  # a step of a case that is fair all the same
)

SAVED, LOST = "last chance: saved", "last chance: lost"  # how many tries it took comes after these


def begin(cases, case_id, order):
    with opened(cases) as db:
        db.execute(
            "INSERT INTO attempts (id, place, loot, subject, mood, players, who) "
            "VALUES (:id, :place, :loot, :subject, :mood, :players, :who)",
            {**order, "id": case_id},
        )
        db.execute(
            "DELETE FROM steps WHERE attempt NOT IN "
            "(SELECT id FROM attempts ORDER BY rowid DESC LIMIT ?)",
            (KEEP,),
        )
        db.execute(
            "DELETE FROM calls WHERE at < (SELECT MIN(started) FROM "
            "(SELECT started FROM attempts ORDER BY rowid DESC LIMIT ?))",
            (KEEP,),
        )


def fingerprint(brief):
    return hashlib.sha256(brief).hexdigest()[:8]


def written_with(cases, case_id, release, brief, warned=()):
    """Which version of the game sent nod its brief, a fingerprint of brief.md, and the kinds of problems it was
    warned about, so pass rates can be compared and we see whether a warning helps. An order leaves its trial
    if a deploy changed the brief before nod got it.

    The solver's and the small repair's words are in onthefly, so for them the release counts."""
    with opened(cases) as db:
        db.execute(
            "UPDATE attempts SET release = :release, brief = :brief, advice = :advice, "
            "trial = CASE WHEN INSTR(trial, :brief) THEN trial END WHERE id = :id",
            {
                "release": release,
                "brief": fingerprint(brief),
                "advice": json.dumps(list(warned)),
                "id": case_id,
            },
        )


def being_written(db, mentioned):
    running = {row[0] for row in db.execute("SELECT id FROM attempts WHERE ended IS NULL")}
    return next((case_id for case_id in mentioned if case_id in running), None)


def trace(cases, mentioned, task):
    """The label of an AI call. OpenRouter can pass it on to a tracing service, so it never holds an id, only a hash
    that cannot be turned back into one. `mentioned` is as in call()."""
    with opened(cases, wait=0.2) as db:
        case_id = being_written(db, mentioned)
        release, brief = db.execute(
            "SELECT release, brief FROM attempts WHERE id = ?", (case_id,)
        ).fetchone() or (None, None)
    label = {
        "trace_id": case_id and hashlib.sha256(str(case_id).encode()).hexdigest()[:32],
        "trace_name": "case" if case_id else "no case",
        "generation_name": task,
        "environment": "production" if release else "local" if case_id else None,
        "release": release,
        "brief": brief,
    }
    return {name: value for name, value in label.items() if value}


def call(cases, mentioned, answer, usage):
    """One call nod made to its AI, in numbers only. `mentioned` are the case ids in it, the most frequent first:
    nod may see files of older cases too, so it goes to the first one that is being written. A best guess when several are."""
    model, status, seconds = answer
    read = usage.get("prompt_tokens_details") or usage.get("input_tokens_details") or {}
    with opened(cases, wait=0.2) as db:
        db.execute(
            "INSERT INTO calls (attempt, model, status, seconds, sent, cached, written, cost) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                being_written(db, mentioned),
                model,
                status,
                round(seconds, 1),
                usage.get("prompt_tokens", usage.get("input_tokens")),
                read.get("cached_tokens"),
                usage.get("completion_tokens", usage.get("output_tokens")),
                usage.get("cost"),
            ),
        )


def spent(db, attempt):
    """An answer without a token count broke off, so it counts as failed.
    A long call has 100,000 tokens or more: from there Haiku 5.5 costs five times as much."""
    calls, failed, tokens, cached, long, cost = db.execute(
        "SELECT COUNT(*), COUNT(*) FILTER (WHERE status != 200 OR sent IS NULL), "
        "COALESCE(SUM(sent + written), 0), COALESCE(100.0 * SUM(cached) / SUM(sent), 0), "
        "COUNT(*) FILTER (WHERE sent >= 100000), COALESCE(SUM(cost), 0) FROM calls WHERE attempt IS ?",
        (attempt,),
    ).fetchone()
    return calls and (
        f"{calls} AI calls, {failed} failed, {tokens:,} tokens, {cached:.0f}% cached, {long} long, ${cost:.2f}"
    )


def step(cases, case_id, kind, what):
    """A stage of the case, or what nod turned to. Never its thoughts: they may tell who did it."""
    with opened(cases, wait=0.2) as db:
        db.execute(
            "INSERT INTO steps (attempt, kind, what) VALUES (?, ?, ?)", (case_id, kind, what)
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


# As game.js calls them. Each is a total of its own: a word that says two things at once would link them.
PLAYS = (
    *("started", "stop2", "stop3", "stop4", "stop5", "won", "wrongWarrant", "timeout"),
    *("gaveUp", "rank1", "rank2", "rank3", "buyer", "liar", "honest", "unsure"),
)


# These also save when it happened. "opened" is the page of the case, which is no play, so it has no total.
MOMENTS = ("opened", "started")
MOMENTS_A_DAY = 500  # for each case, about 70 kB, so a script cannot fill the disk


def play(cases, case_id, what):
    """A number per case and day, and for MOMENTS the time to the minute. Nothing here is about a player."""
    with opened(cases, wait=1) as db:  # an ending sends up to four words at once
        if what in PLAYS:
            db.execute(
                "INSERT INTO plays VALUES (?, DATE('now'), ?, 1) "
                "ON CONFLICT DO UPDATE SET times = times + 1",
                (case_id, what),
            )
        if what in MOMENTS:
            db.execute(
                "INSERT INTO moments SELECT ?, ?, STRFTIME('%Y-%m-%d %H:%M', 'now') "
                "WHERE (SELECT COUNT(*) FROM moments WHERE case_id = ? AND at >= DATE('now')) < ?",
                (case_id, what, case_id, MOMENTS_A_DAY),
            )


def started(cases):
    """How often each case was started, private ones too, so this must never leave the server as it is."""
    if not (cases / "attempts.db").is_file():  # looking must not create it
        return {}
    with opened(cases, wait=0.2) as db:
        return dict(
            db.execute(
                "SELECT case_id, SUM(times) FROM plays WHERE what = 'started' GROUP BY case_id"
            )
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
        yield "\nPlays"
        yield "  ".join([*(f"{what:>4}" for what in PLAYS), "case"])
        for name, count in sorted(totals.items(), key=lambda one: -one[1]["started"]):
            yield "  ".join([*(f"{count[what]:{max(4, len(what))}}" for what in PLAYS), name])


def kind(problem):
    said = next((words for words in SOLVER if words in problem), None)
    names = r":| \(|(?<=^The thief must be) |(?<=^The stops or routes) "  # what follows can name a private stop
    return f"solver: {said}" if said else re.split(names, problem)[0]


def forget(cases, case_id):
    """Of a deleted case only the kind of each problem stays, and that nod read a page, not which one."""
    with opened(cases) as db:
        db.create_function("kind", 1, kind)
        db.execute("UPDATE problems SET problem = kind(problem) WHERE attempt = ?", (case_id,))
        db.execute(
            "UPDATE steps SET what = 'Reading a page' WHERE attempt = ? AND what LIKE 'Reading %'",
            (case_id,),
        )


def lessons(cases, attempts=20, most=3):
    """The kinds of problems that came back most in the latest finished attempts, for ADVICE. One bad case is no pattern."""
    with opened(cases) as db:
        rows = db.execute(
            "SELECT attempt, problem FROM problems WHERE attempt IN (SELECT id FROM attempts "
            "WHERE ended IS NOT NULL ORDER BY ended DESC, rowid DESC LIMIT ?)",
            (attempts,),
        ).fetchall()
    kinds = {(attempt, kind(problem)) for attempt, problem in rows}
    counts = Counter(name for _, name in kinds if name in ADVICE)
    return [name for name, count in counts.most_common(most) if count > 1]


# How nod itself can fail, not a service that is down
NO_FILE = "stopped without a file"
BROKEN_FILE = "stopped with a broken file"
TOO_SLOW = "stopped after 15 minutes"
# With one of these the first draft was not read to the end, so a mistake that is missing may still be in it.
UNREAD = {
    NO_FILE,
    BROKEN_FILE,
    TOO_SLOW,
    "solver: gave no answer",
    "The case does not have the JSON shape in the brief",
    "The case needs five cities, with three flights from each of the first four.",
    "A city has no flight to the next stop.",
    "No fair set of flight hours exists for these witness hours.",
}


def first_drafts(db):
    """The kinds of problems in the first draft of each finished order, one for each row. Only it shows what the
    brief did, because later drafts had repairs. After a crash or an outage nothing is known about the draft.
    One gap: a solver that broke down next to a failed rule leaves no trace, so its mistakes look absent."""
    drafts: dict[str, list] = {
        attempt: [] for (attempt,) in db.execute("SELECT id FROM attempts WHERE ended IS NOT NULL")
    }
    for attempt, problem in db.execute("SELECT attempt, problem FROM problems WHERE draft = 1"):
        if attempt in drafts:
            drafts[attempt].append(kind(problem))
    return {attempt: kinds for attempt, kinds in drafts.items() if "stopped" not in kinds}


def warnings(db):
    """For each problem we have advice on: first drafts after a warning and without one, and how many had it.
    Only orders that saved their advice count. It reads only, so the skills can use it too."""
    if "advice" not in {column[1] for column in db.execute("PRAGMA table_info(attempts)")}:
        return {}
    drafts = first_drafts(db)
    found: dict[str, dict[str, int]] = {}
    for attempt, advice in db.execute(
        "SELECT id, advice FROM attempts WHERE advice IS NOT NULL"
    ).fetchall():
        if attempt not in drafts:
            continue
        unread = not UNREAD.isdisjoint(drafts[attempt])
        for name in ADVICE:
            if unread and name != NO_FILE:
                continue
            one = found.setdefault(name, {"warned": 0, "again": 0, "unwarned": 0, "anyway": 0})
            warned, happened = name in json.loads(advice), name in drafts[attempt]
            one["warned" if warned else "unwarned"] += 1
            one["again" if warned else "anyway"] += happened
    return {name: one for name, one in found.items() if one["warned"] or one["anyway"]}


def repairs(db, case_id):
    """Which way each draft was repaired. nod's part costs what it called until the next check. A small call notes its own cost."""
    rows = db.execute(
        "SELECT what, (SELECT SUM(cost) FROM calls WHERE attempt = steps.attempt AND at BETWEEN steps.at AND "
        "COALESCE((SELECT MIN(later.at) FROM steps AS later WHERE later.attempt = steps.attempt "
        "AND later.kind = 'stage' AND later.rowid > steps.rowid), CURRENT_TIMESTAMP)) "
        "FROM steps WHERE attempt = ? AND kind = 'repair' ORDER BY rowid",
        (case_id,),
    )
    return ", ".join(f"nod ${cost:.4f}" if what == "nod" and cost else what for what, cost in rows)


def label(cases, case_id, place):
    """Where the case starts and the part of its id the server's log shows. The whole id opens a private case."""
    file = cases / f"{case_id}.json"
    start = load(file)["cities"][0]["id"] if file.is_file() else place
    return f"{start}-{case_id[:8]}"


def timeline(cases):
    with opened(cases) as db:
        attempts = db.execute(
            "SELECT id, place, ended IS NULL FROM attempts WHERE id IN (SELECT attempt FROM steps) ORDER BY started, rowid"
        ).fetchall()[-10:]
        if attempts:
            yield "\nWhere the time went, in minutes, and how often nod turned to a search or a page"
        for case_id, place, unfinished in attempts:
            stages = db.execute(
                "SELECT what, SUM(JULIANDAY(until) - JULIANDAY(at)) * 1440 FROM (SELECT rowid AS n, what, at, "
                "LEAD(at, 1, (SELECT COALESCE(ended, CURRENT_TIMESTAMP) FROM attempts WHERE id = attempt)) "
                "OVER (ORDER BY rowid) AS until FROM steps WHERE attempt = ? AND kind = 'stage') "
                "GROUP BY what ORDER BY MIN(n)",
                (case_id,),
            ).fetchall()
            searches, pages = db.execute(
                "SELECT COUNT(*) FILTER (WHERE what LIKE 'Search%'), COUNT(*) FILTER (WHERE what LIKE 'Reading %') "
                "FROM steps WHERE attempt = ? AND kind = 'doing'",
                (case_id,),
            ).fetchone()
            times = ", ".join(f"{what} {minutes:.1f}" for what, minutes in stages)
            yield (
                f"{label(cases, case_id, place)}  {times}  ({searches} searches, {pages} pages)"
                + ("  not finished" if unfinished else "")
            )
            if line := spent(db, case_id):
                yield f"      {line}"
            if line := repairs(db, case_id):
                yield f"      repairs: {line}"
        if line := spent(db, None):
            yield f"Calls that belong to no case: {line}"


def by_brief(cases):
    """The pass rate of each version of the brief, oldest first."""
    with opened(cases) as db:
        rows = db.execute(
            "SELECT brief, MIN(started), GROUP_CONCAT(DISTINCT COALESCE(release, 'local')), "
            "COUNT(*) FILTER (WHERE result = 'done'), COUNT(*), "
            "AVG((JULIANDAY(ended) - JULIANDAY(started)) * 1440), "
            # Only the latest orders keep their calls, so the price counts only the stories of those
            "(SELECT SUM(cost) FROM calls JOIN attempts AS a ON a.id = attempt WHERE a.brief = attempts.brief AND a.ended IS NOT NULL), "
            "COUNT(*) FILTER (WHERE result = 'done' AND id IN (SELECT attempt FROM calls)) FROM attempts "
            "WHERE brief IS NOT NULL AND ended IS NOT NULL GROUP BY brief ORDER BY MIN(started)"
        ).fetchall()
        briefs = dict(db.execute("SELECT id, brief FROM attempts"))
        first: dict[str, list] = {}
        for attempt, kinds in first_drafts(db).items():
            if UNREAD.isdisjoint(kinds):
                first.setdefault(briefs[attempt], []).append(kinds)
    if rows:
        yield "\nPassed, by version of the brief: first order (UTC), passed, releases"
        yield "Then for each first draft: wrong routes that fit no clue, and other problems. Fewer is better"
        for brief, since, releases, passed, ended, minutes, cost, priced in rows:
            yield f"{brief}  {since}  {passed} of {ended}  {releases}"
            story = f"${cost / priced:.2f} for nod" if priced and cost else "no price"
            yield f"      {10 * passed / ended:.1f} stories for every 10 orders, {minutes:.0f} minutes an order, {story} a story"
            if drafts := first.get(brief):
                kinds = Counter(chain(*drafts))
                idle = kinds.pop(IDLE, 0)
                yield f"      {idle / len(drafts):.1f} and {kinds.total() / len(drafts):.1f}, from {len(drafts)} first drafts"


FIRST, ENOUGH = 8, 2  # a trial ends when at most 2 of its first 8 finished orders pass
EACH = 20  # readable first drafts for each brief before there is a verdict
IDLE = "solver: fits neither place clue"


def take_turn(cases, case_id, current, new):
    """Whether this order gets the new brief: the one with fewer orders so far, and the current one when both have the same."""
    trial = f"{current}>{new}"
    with opened(cases, wait=1) as db:
        if ended_early(finished(db, trial)[new]):
            return False
        orders = dict(
            db.execute(
                "SELECT brief, COUNT(*) FROM attempts WHERE trial = ? GROUP BY brief", (trial,)
            )
        )
        its_turn = orders.get(new, 0) < orders.get(current, 0)
        db.execute(
            "UPDATE attempts SET trial = ?, brief = ? WHERE id = ?",
            (trial, new if its_turn else current, case_id),
        )
    return its_turn


def finished(db, trial):
    """For each of the two briefs its finished orders, the first to end first: id, passed, place.

    An outage or missing credit says nothing about a brief. No file, a broken one or no end in 15 minutes does."""
    db.create_function("kind", 1, kind)
    orders: dict[str, list] = {brief: [] for brief in trial.split(">")}
    for case_id, brief, passed, place in db.execute(
        "SELECT id, brief, result = 'done', place FROM attempts WHERE trial = ? AND (result IN ('done', 'unfair') "
        "OR result = 'error' AND EXISTS (SELECT 1 FROM problems WHERE attempt = attempts.id AND kind(problem) IN (?, ?, ?))) "
        "ORDER BY ended, attempts.rowid",
        (trial, NO_FILE, BROKEN_FILE, TOO_SLOW),
    ):
        orders[brief].append((case_id, passed, place))
    return orders


def ended_early(orders):
    """Certain as soon as too many have failed, so it does not wait for the eighth."""
    return sum(not passed for _, passed, _ in orders[:FIRST]) >= FIRST - ENOUGH


def verdict(old, new, behind):
    """`old` and `new` are the numbers of each first draft, `behind` how many fewer of 20 orders passed with the new brief."""
    missing = max(EACH - len(old), EACH - len(new))
    if missing > 0:
        return f"{missing} first drafts missing"
    less = statistics.mean(old) - statistics.mean(new)
    unsure = 2 * (statistics.variance(old) / len(old) + statistics.variance(new) / len(new)) ** 0.5
    if behind > 2:
        return "drop: fewer stories"
    if less > unsure:
        return "keep: clearly fewer"
    if -less > unsure:
        return "drop: clearly more"
    return "no clear difference: drop, unless the change only took something out"


def by_trial(cases):
    """The two briefs of each trial beside each other. Totals and places only."""
    with opened(cases) as db:
        trials = [
            trial
            for (trial,) in db.execute(
                "SELECT trial FROM attempts WHERE trial IS NOT NULL GROUP BY trial ORDER BY MIN(started)"
            )
        ]
        drafts = {
            attempt: Counter(kinds)
            for attempt, kinds in first_drafts(db).items()
            if UNREAD.isdisjoint(kinds)
        }
        found = {trial: finished(db, trial) for trial in trials}
    for trial, orders in found.items():
        current, new = trial.split(">")
        yield f"\nTrial of the brief {new} against {current}"
        read = {}
        for brief in (current, new):
            ended = orders[brief]
            read[brief] = [drafts[case_id] for case_id, *_ in ended if case_id in drafts]
            places = Counter(place for *_, place in ended).most_common()
            yield (
                f"{brief}  {sum(passed for _, passed, _ in ended)} of {len(ended)} passed, {len(read[brief])} first drafts"
                f"  ({', '.join(f'{place} {n}' for place, n in places)})"
            )
        if ended_early(orders[new]):
            yield f"Ended early: at most {ENOUGH} of the first {FIRST} orders with {new} can pass. All orders get {current}"
            continue
        rate = {
            brief: sum(passed for _, passed, _ in ended) / len(ended) if ended else 0
            for brief, ended in orders.items()
        }
        behind = round(20 * (rate[current] - rate[new]), 6)
        yield "For each first draft, then the verdict. Only the number that was named before the trial decides"
        for name in (
            "all problems",
            *sorted({kind for draft in chain(*read.values()) for kind in draft}),
        ):
            old, now = (
                [draft.total() if name == "all problems" else draft[name] for draft in read[brief]]
                for brief in (current, new)
            )
            averages = " ".join(
                f"{statistics.mean(one):5.1f}" if one else "    -" for one in (old, now)
            )
            yield f"{averages}  {name}: {verdict(old, now, behind)}"


def by_warning(cases):
    """Whether nod still makes a mistake in its first draft after the brief warned it."""
    with opened(cases) as db:
        found = warnings(db)
    if found:
        yield "\nFirst drafts that had a problem although nod was warned, and without a warning"
        for name, n in sorted(found.items(), key=lambda one: -one[1]["warned"]):
            yield f"{n['again']:4} of {n['warned']:<3} {n['anyway']:4} of {n['unwarned']:<3} {name}"


def report(cases):
    """Never with a whole case id, because the id of a private case is its key."""
    with opened(cases) as db:
        attempts = db.execute(
            "SELECT id, started, place, subject, mood, COALESCE(result, 'not finished'), "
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
        (let_through,) = db.execute(
            "SELECT COUNT(*) FROM steps WHERE what = ?", (LET_THROUGH,)
        ).fetchone()
        last = {
            end: db.execute(
                "SELECT COUNT(*) FROM steps WHERE what LIKE ?", (end + "%",)
            ).fetchone()[0]
            for end in (SAVED, LOST)
        }
    yield f"{len(attempts)} attempts"
    for result, count in Counter(a[5] for a in attempts).most_common():
        yield f"{count:4}  {result}"
    if let_through:
        yield f"{let_through:4}  {LET_THROUGH}"
    for end, count in last.items():
        if count:
            yield f"{count:4}  {end}"
    if found:
        yield "\nProblems, by the number of attempts that had them"
        for name, count in Counter(name for _, name in found).most_common():
            yield f"{count:4}  {name}"
    if attempts:
        yield "\nThe last ten: case, started (UTC), place, subject, mood, result, unfair drafts, minutes with waiting"
        for case_id, *start, result, drafts, minutes in attempts[-10:]:
            yield "  ".join(
                [
                    label(cases, case_id, start[1]),
                    *start,
                    result,
                    str(drafts),
                    "-" if minutes is None else f"{minutes:.0f}",
                ]
            )
    yield from by_brief(cases)
    yield from by_trial(cases)
    yield from by_warning(cases)
    yield from timeline(cases)
    yield from plays(cases)


if __name__ == "__main__":
    print("\n".join(report(CASES)))
