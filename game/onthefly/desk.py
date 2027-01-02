"""Takes orders and hands them to the writers, also after a restart."""

import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import limits
import records
from pydantic import ValidationError

from onthefly.catalogue import cases
from onthefly.orders import book, menu
from onthefly.shared import ai, journal, sentry
from onthefly.writing import pipeline

writers = ThreadPoolExecutor(book.AT_ONCE)


def carry_on():
    """Takes up the saved queue after a restart. nod kept writing in the meantime."""
    try:
        saved = book.saved()
    except FileNotFoundError:
        return
    except (OSError, ValueError, AttributeError) as error:
        journal.log("queue not readable:", repr(error))
        return sentry.report(error)
    book.jobs.update((c, job) for c, job in saved.items() if not cases.deleted(c, job))
    for case_id in [*book.with_status("running"), *book.with_status("queued")]:
        writers.submit(pipeline.make_case, case_id, menu.Order(**book.jobs[case_id]).private())


def start_case(order, visitor=None, sent_by_person=lambda: True, ours=False):
    try:
        order = menu.Order.model_validate(order).private()
    except ValidationError:
        return 400, {"error": "Choose one answer from each list."}
    if not sent_by_person():
        return 403, {
            "error": "We could not see that a person sent this order. Please try again.",
            "check": True,
        }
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
        journal.record(records.begin, case_id, order, ours)
        writers.submit(pipeline.make_case, case_id, order)
        return 202, book.job_of(case_id)  # the only time the address of a case is given out
