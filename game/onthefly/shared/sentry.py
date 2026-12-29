"""Tells Sentry about errors, so that somebody hears of them. Off without the address of a project.

An error's own words can quote a case, nod or a path with the id of a private case. So only its type, a code and the
places in the code are sent, with the version, the stage and the first 8 characters of the case. Nothing about a visitor.
Nobody waits for Sentry: a thread of its own sends, and what does not fit in its queue is dropped.
"""

import errno
import json
import os
import queue
import socket
import ssl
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
AGAIN = 5 * 60  # the same, when it did not arrive
MOST_KINDS = 30  # different errors in an hour, so at most this many messages arrive in it
MOST_WAITING = 20
MOST_FRAMES = 50
MOST_CAUSES = 10

clock = time.monotonic
lock = threading.Lock()  # guards heard and sender
# Each error to when it may be sent again, and how often it was kept back until then
heard: dict[tuple, list] = {}
sender: threading.Thread | None = None
waiting: queue.Queue = queue.Queue(MOST_WAITING)


def target():
    """Where to send, and the key for it. A wrong setting may never stop the game, and is not printed."""
    try:
        dsn = os.environ.get("SENTRY_DSN")  # an empty one switches it off, whatever the file says
        if dsn is None:
            dsn = FILE.read_text() if FILE.exists() else ""
        dsn = dsn.strip()
        if not dsn:
            return None
        parts = urllib.parse.urlsplit(dsn)
        project = parts.path.strip("/")
        usable = parts.scheme in ("http", "https") and parts.username and project.isdigit()
        if usable and parts.port != 0:  # reading a wrong port raises a ValueError
            host = parts.netloc.rpartition("@")[2]
            return f"{parts.scheme}://{host}/api/{project}/envelope/", parts.username
    except (OSError, ValueError):
        pass
    journal.log("Sentry is off, because its address cannot be used")
    return None


TARGET = target()


def code_of(error):
    """All we take from the error itself, because a number quotes nobody. Python lets words stand in its place."""
    if isinstance(error, urllib.error.HTTPError):
        return f"HTTP {error.code}" if isinstance(error.code, int) else ""
    if isinstance(error, (ssl.SSLError, socket.gaierror)):  # they count in their own way
        return ""
    if isinstance(error, OSError) and isinstance(error.errno, int):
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
    with lock:
        if key in heard:
            again, count = heard[key]
            if now < again:
                heard[key][1] += 1
                return None
        else:
            if len(heard) >= MOST_KINDS:
                for old in [one for one, (again, _) in heard.items() if now >= again]:
                    del heard[old]
            if len(heard) >= MOST_KINDS:
                return None
            count = 0
        heard[key] = [now + QUIET, 0]
        return count


def missed(key, count):
    """It did not arrive, so it counts as kept back and may go again soon."""
    with lock:
        if key in heard:
            heard[key] = [clock() + AGAIN, heard[key][1] + count + 1]


def wake_sender():
    """Starts the thread that sends, also when it could not start before or has died."""
    global sender
    with lock:
        if not (sender and sender.is_alive()):
            fresh = threading.Thread(target=send_all, daemon=True)
            fresh.start()
            sender = fresh


def message(causes, count):
    case, stage = (getattr(journal.writing, name, None) for name in ("case", "stage"))
    tags = {"case": case and str(case)[:8], "stage": case and stage}
    return {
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


def report(error):
    """Hands the error to the sender and returns at once. Never raises, because it is called where something just broke."""
    if not TARGET:
        return
    try:
        causes = described(error)
        key = key_of(causes)
        count = kept_back(key)
        if count is None:
            return
        try:
            wake_sender()
            waiting.put_nowait((TARGET, message(causes, count), key, count))
        except Exception:
            missed(key, count)
            raise
    except queue.Full:
        journal.log("Sentry is too slow, so an error was not sent")
    except Exception as problem:
        journal.log("Sentry was not told:", type(problem).__name__)


def send_all():
    while True:
        where, event, key, count = waiting.get()
        try:
            send(where, event)
        except Exception as problem:  # its words could hold the address
            missed(key, count)
            journal.log("Sentry did not take an error:", type(problem).__name__, code_of(problem))
        finally:
            waiting.task_done()


class NoDetour(urllib.request.HTTPRedirectHandler):
    """A redirect would take the key to another address and leave the error behind, so it counts as a failure."""

    def redirect_request(self, *_):
        return None


opener = urllib.request.build_opener(NoDetour)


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
    with opener.open(request, timeout=10):
        pass
