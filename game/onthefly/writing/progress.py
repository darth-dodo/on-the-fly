"""Moves a case from step to step, up to its end."""

import random
import time

import records
from voice import LINES

from onthefly.orders import book
from onthefly.shared import journal, outside
from onthefly.writing import live_view


def at(step):
    """Moves this thread's case to a step and lets nod comment on it."""
    outside.keep_awake("--for", "1h")  # again at each step: all of them together can take longer
    journal.writing.stage = step
    book.change(journal.writing.case, status="running", step=step, since=time.time())
    journal.log(step)
    journal.record(records.step, journal.writing.case, "stage", step)
    if step not in ("research", "repair"):
        live_view.tell(journal.writing.case, "doing", "Pen down while its case is tested")


def fail(reason):
    says = random.choice(LINES[book.jobs[journal.writing.case]["mood"]][reason])
    book.change(journal.writing.case, status="failed", says=says, reason=reason)
    journal.record(records.end, journal.writing.case, reason)


def finish(c):
    says = random.choice(LINES[book.jobs[journal.writing.case]["mood"]]["done"])
    book.change(journal.writing.case, status="done", title=c["title"], says=says)
    journal.record(records.end, journal.writing.case, "done")
    journal.log("done", journal.writing.case)
