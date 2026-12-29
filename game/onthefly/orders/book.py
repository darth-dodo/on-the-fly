"""The order book: every order, its place in the line and its state. Saved with each change."""

import fcntl
import json
import threading
import time
from datetime import UTC, datetime, timedelta

from voice import remark

from onthefly.orders import menu
from onthefly.shared import files, journal, settings

AT_ONCE = 3
MAX_WAITING = 10  # every order costs money, so the queue has an end
PER_DAY = 30  # for the whole site, about $13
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


def intact(job):
    """A newer version may have dropped a choice."""
    return (
        isinstance(job, dict)
        and job.get("status") in ("queued", "running", "done", "failed")
        and all(
            (menu.ADDED | job).get(name) in list(accepted)
            for name, accepted in menu.CHOICES.items()
        )
    )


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
    job = {key: value for key, value in jobs[case_id].items() if key != "plan"}  # the solution
    if job["status"] in ("queued", "running") and "since" in job:  # else its line is saved
        step = job.get("step", "queued")
        job["says"] = remark(job["mood"], step, case_id, job["since"], time.time())
    return {**job, **ahead}
