"""The log, and the records of attempts. Neither may ever stop a case."""

import threading
from datetime import UTC, datetime

from onthefly.shared import settings

# .case is the id of the case this thread is writing, .stage how far it is
writing = threading.local()


def log(*parts):
    case = [str(writing.case)[:8]] if hasattr(writing, "case") else []
    print(datetime.now(UTC).isoformat(timespec="seconds"), *case, *parts, flush=True)


def record(what, *details):
    """Keeps the history of attempts, or reads it. A case must never fail because this did."""
    try:
        return what(settings.CASES, *details)
    except Exception as error:
        log("record of attempts:", repr(error))
