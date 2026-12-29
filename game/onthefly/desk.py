"""Takes orders and hands them to the writers, also after a restart."""

import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import limits
import records

from onthefly.catalogue import cases
from onthefly.orders import book, menu
from onthefly.shared import ai, journal, settings
from onthefly.writing import pipeline

writers = ThreadPoolExecutor(book.AT_ONCE)


def carry_on():
    """Takes up the saved queue after a restart. nod kept writing in the meantime."""
    try:
        saved = json.loads((settings.CASES / "queue").read_text(encoding="utf-8")).items()
        saved = {
            case_id: menu.ADDED | job
            for case_id, job in saved
            if book.intact(job) and not cases.deleted(case_id, job)
        }
    except FileNotFoundError:
        return
    except (OSError, ValueError, AttributeError) as error:
        return journal.log("queue not readable:", repr(error))
    book.jobs.update(saved)
    for case_id in [*book.with_status("running"), *book.with_status("queued")]:
        writers.submit(pipeline.make_case, case_id, menu.order_of(book.jobs[case_id]))


def start_case(order, visitor=None):
    order = menu.ADDED | order if isinstance(order, dict) else {}
    if not all(
        isinstance(order.get(name), str) and order[name] in accepted
        for name, accepted in menu.CHOICES.items()
    ):
        return 400, {"error": "Choose one answer from each list."}
    order = menu.order_of(order)
    if ai.out_of_credit():
        return 503, {"error": "nod is out of credit.", "outOfCredit": True}
    with book.starting:  # two clicks at once cannot both take the last place
        if again := book.full_until():
            return 429, {
                "error": "nod has reached its limit of new cases for today.",
                "again": again,
            }
        if len(book.with_status("running", "queued")) >= book.AT_ONCE + book.MAX_WAITING:
            return 409, {"error": "nod's queue is full. Please try again in a few minutes."}
        if wait := limits.take("order", visitor):  # last, so only an accepted order counts
            return 429, {
                "error": "Five orders a day from one connection is all the ribbon in nod's typewriter can take.",
                "again": round(limits.clock() + wait) * 1000,
            }
        case_id = str(uuid.uuid4())  # random, so nobody can guess the address of a case
        day = f"{datetime.now(UTC):%F}"
        book.change(case_id, id=case_id, status="queued", since=time.time(), day=day, **order)
        journal.record(records.begin, case_id, order)
        writers.submit(pipeline.make_case, case_id, order)
        return 202, book.job_of(case_id)  # the only time the address of a case is given out
