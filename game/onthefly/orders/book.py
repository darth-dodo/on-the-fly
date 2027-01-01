"""The order book: every order, its place in the line and its state. Saved with each change."""

import fcntl
import json
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import ConfigDict, ValidationError
from voice import remark

from onthefly.orders import menu
from onthefly.shared import files, journal, sentry, settings

AT_ONCE = 3
MAX_WAITING = 10  # every order costs money, so the queue has an end
PER_DAY = 100  # for the whole site, about $42
jobs: dict[str, dict] = {}  # case id to job, oldest order first


starting = threading.Lock()


saving = threading.Lock()
second_copy = False
locks: list = []  # kept open, because closing the file gives the lock up


def change(case_id, **more):
    """Every change is saved, so a restart loses nothing. The file sits beside the cases, which deploys never touch."""
    with saving:
        jobs[case_id] = {**jobs.get(case_id, {}), **more}
        if second_copy:
            return
        try:
            files.save(settings.CASES / "queue", json.dumps(dict(list(jobs.items())[-200:])))
        except OSError as error:
            journal.log("queue not saved:", repr(error))
            sentry.report(error)


def locked(file):
    try:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def only_copy(patience=0):
    """False when another game already works on this folder's queue. The lock lasts as long as this process.

    Tries for `patience` seconds, because the version before this one may still be on its way out."""
    global second_copy
    locks.append((settings.CASES / "queue.lock").open("w"))
    deadline = time.monotonic() + patience
    while not locked(locks[-1]):
        if time.monotonic() >= deadline:
            second_copy = True
            journal.log(
                "Another copy of the game is running here, so this one leaves the queue alone"
            )
            break
        time.sleep(0.1)
    return not second_copy


class Job(menu.Order):
    """An order as it is saved. What another version of the game added stays in it."""

    model_config = ConfigDict(extra="allow", allow_inf_nan=False)

    status: Literal["queued", "running", "done", "failed"]
    since: int | float | None = None  # kept as it is, because it chooses Flynn's line
    day: str | None = None
    step: str | None = None
    plan: dict | None = None
    route: dict | None = None  # the case that our code has built so far, before nod's words
    real: dict | None = None  # the real theft that inspires the story. Empty if none was found
    brief: str | None = None  # its file, if the order is part of a trial


def saved():
    """The jobs of the last run. One that is damaged, or has a choice we dropped, costs only itself."""
    entries = json.loads((settings.CASES / "queue").read_text(encoding="utf-8")).items()
    intact = {}
    for case_id, job in entries:
        try:
            intact[case_id] = Job.model_validate(job).model_dump(exclude_none=True)
        except ValidationError as problem:  # its own words would quote the plan
            places = {".".join(map(str, error["loc"])) for error in problem.errors()}
            journal.log("left out of the queue:", case_id[:8], *sorted(places))
            sentry.report(problem)
    return intact


def full_until():
    """When new cases are possible again, in milliseconds, or None if they are now. A day ends at midnight UTC.

    Counts the saved queue, not the database, so the limit holds after a restart and without the database.
    """
    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    ordered = sum(job.get("day") == f"{today:%F}" for job in list(jobs.values()))
    return (today + timedelta(days=1)).timestamp() * 1000 if ordered >= PER_DAY else None


def with_status(*wanted):
    return [case_id for case_id, job in list(jobs.items()) if job["status"] in wanted]


def summary():
    """What anyone may know: how busy nod is."""
    now, waiting = with_status("running"), with_status("queued")
    status = "running" if now or waiting else "idle"
    return {
        "status": status,
        "writing": len(now),
        "waiting": len(waiting),
        "again": full_until(),
    }


def job_of(case_id):
    waiting = with_status("queued")
    ahead = {"ahead": waiting.index(case_id)} if case_id in waiting else {}
    # The plan and the route are the solution, the real theft is for the ending, and which brief it got is our business
    hidden = ("plan", "brief", "route", "real")
    job = {key: value for key, value in jobs[case_id].items() if key not in hidden}
    if job["status"] in ("queued", "running") and "since" in job:  # else its line is saved
        step = job.get("step", "queued")
        job["says"] = remark(job["mood"], step, case_id, job["since"], time.time())
    return {**job, **ahead}
