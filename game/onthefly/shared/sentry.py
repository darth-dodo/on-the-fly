"""Tells Sentry about errors, so that somebody hears of them. Off without the address of a project.

An error's own words can quote a case, nod or a path with the id of a private case. So only its type, a code and the
places in the code are sent, with the version, the stage and the first 8 characters of the case. Nothing about a visitor.
Nobody waits for Sentry: a thread of its own sends, and what does not fit in its queue is dropped.
"""

import errno
import json
import os
import queue
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import UTC, datetime
from pathlib import Path

from onthefly.shared import journal, settings

# Beside the folder of the game, /home/sprite/sentry-dsn on the Sprite, where a deploy never touches it.
FILE = settings.HERE.parent.parent / "sentry-dsn"
QUIET = 60 * 60  # seconds until the same error is sent again
MOST_KINDS = 30  # different errors in that time, so at most this many messages an hour
MOST_WAITING = 20
MOST_FRAMES = 50
MOST_CAUSES = 10

clock = time.monotonic
lock = threading.Lock()  # guards heard and sender
# Each error to when it was sent, and how often it was kept back since
heard: dict[tuple, list] = {}
sender: threading.Thread | None = None
waiting: queue.Queue = queue.Queue(MOST_WAITING)


def target():
    """Where to send, and the key for it. A wrong setting may never stop the game, and is not printed."""
    try:
        dsn = (os.environ.get("SENTRY_DSN") or (FILE.read_text() if FILE.exists() else "")).strip()
        if not dsn:
            return None
        parts = urllib.parse.urlsplit(dsn)
        project = parts.path.strip("/")
        if parts.scheme in ("http", "https") and parts.username and project.isdigit():
            host = parts.netloc.rpartition("@")[2]
            return f"{parts.scheme}://{host}/api/{project}/envelope/", parts.username
    except (OSError, ValueError):
        pass
    journal.log("Sentry is off, because its address cannot be used")
    return None


TARGET = target()


def code_of(error):
    """All we take from the error itself, because a code quotes nobody."""
    if isinstance(error, urllib.error.HTTPError):
        return f"HTTP {error.code}"
    if isinstance(error, OSError) and error.errno:
        return errno.errorcode.get(error.errno, str(error.errno))
    return ""


def frame(place):
    file, ours = Path(place.filename), False
    if file.is_relative_to(settings.HERE):
        file, ours = file.relative_to(settings.HERE), True
    elif "site-packages" in file.parts:
        file = Path(*file.parts[file.parts.index("site-packages") + 1 :])
    else:
        file = Path(file.name)
    return {
        "filename": str(file),
        "function": place.name,
        "lineno": place.lineno,
        "in_app": ours,
    }


def described(error):
    """The error and what led to it, the oldest first."""
    causes: list[dict] = []
    while error and len(causes) < MOST_CAUSES:  # a chain can be a circle
        # Without the lines of code, so nothing is read from the disk here.
        places = traceback.StackSummary.extract(
            traceback.walk_tb(error.__traceback__), limit=-MOST_FRAMES, lookup_lines=False
        )
        cause = {"type": type(error).__name__, "value": code_of(error)}
        if places:
            cause["stacktrace"] = {"frames": [frame(place) for place in places]}
        causes.append(cause)
        error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
    return causes[::-1]


def key_of(causes):
    """The same for the same kind of error on the same way through our code."""
    return tuple(
        (
            cause["type"],
            cause["value"],
            *(
                (place["filename"], place["lineno"])
                for place in cause.get("stacktrace", {"frames": []})["frames"]
                if place["in_app"]
            ),
        )
        for cause in causes
    )


def kept_back(key):
    """How often this error was not sent since the last time, or None if it is not sent now either."""
    now = clock()
    if key in heard:
        sent, count = heard[key]
        if now - sent < QUIET:
            heard[key][1] += 1
            return None
    else:
        if len(heard) >= MOST_KINDS:
            for old in [one for one, (sent, _) in heard.items() if now - sent >= QUIET]:
                del heard[old]
        if len(heard) >= MOST_KINDS:
            return None
        count = 0
    heard[key] = [now, 0]
    return count


def report(error):
    """Hands the error to the sender and returns at once. Never raises, because it is called where something just broke."""
    global sender
    if not TARGET:
        return
    try:
        causes = described(error)
        with lock:
            count = kept_back(key_of(causes))
            if count is None:
                return
            if not sender:
                sender = threading.Thread(target=send_all, daemon=True)
                sender.start()
        case, stage = (getattr(journal.writing, name, None) for name in ("case", "stage"))
        tags = {"case": case and str(case)[:8], "stage": case and stage}
        event = {
            "event_id": uuid.uuid4().hex,
            "timestamp": datetime.now(UTC).isoformat(),
            "platform": "python",
            "level": "error",
            "release": settings.COMMIT,
            "environment": "production" if settings.COMMIT else "local",
            "tags": {name: value for name, value in tags.items() if value},
            "extra": {"kept back": count},
            "exception": {"values": causes},
        }
        waiting.put_nowait((TARGET, event))
    except queue.Full:
        journal.log("Sentry is too slow, so an error was not sent")
    except Exception as problem:
        journal.log("Sentry was not told:", type(problem).__name__)


def send_all():
    while True:
        where, event = waiting.get()
        try:
            send(where, event)
        except Exception as problem:  # its words could hold the address
            journal.log("Sentry did not take an error:", type(problem).__name__, code_of(problem))
        finally:
            waiting.task_done()


def send(where, event):
    address, key = where
    parts = ({"event_id": event["event_id"]}, {"type": "event"}, event)
    request = urllib.request.Request(
        address,
        "\n".join(map(json.dumps, parts)).encode(),
        {
            "Content-Type": "application/x-sentry-envelope",
            "X-Sentry-Auth": f"Sentry sentry_version=7, sentry_key={key}, sentry_client=on-the-fly/1",
        },
    )
    with urllib.request.urlopen(request, timeout=10):
        pass
