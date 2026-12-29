"""The talk with nod, the AI agent that writes the drafts."""

import fcntl
import json
import os
import re
import time
from contextlib import contextmanager
from pathlib import Path

from onthefly.shared import journal, outside, settings


def nod_login():
    key = (settings.NOD_DATA / "access-key").read_text().strip()
    _, headers = outside.call(settings.NOD + "/api/access", {"key": key}, {"Origin": settings.NOD})
    return {"Origin": settings.NOD, "Cookie": headers["Set-Cookie"].split(";")[0]}


class NotSaved(Exception):
    """nod stopped without saving the file."""


class BrokenFile(json.JSONDecodeError):
    """nod saved a file that cannot be read."""


class TooSlow(RuntimeError):
    """nod's time ran out."""


CARRY_ON = (
    "Yes, continue. Nobody is here to answer questions, so make every choice yourself. "
    "If a stop or decoy is hard to support, swap it for an easier one. "
    "Never invent a fact, but save your best version even if a decoy is not settled: "
    "the checks come next, and you can fix what they find. Finish when `{file}` is saved."
)
SAVE_AGAIN = (
    "`{file}` is not valid JSON: {error}. Most often a quotation mark inside a text is missing its backslash. "
    "Correct that in the whole file, change nothing else, and save it again under the same name."
)


@contextmanager
def nods_ear():
    """nod's chat merges messages that arrive together, so briefs go in one at a time. A file, so other scripts wait too."""
    with (settings.NOD_DATA / "chat.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def chatting(state):
    return any(
        turn.get("source") != "task" and turn.get("status") in ("running", "queued", "pending")
        for turn in state["turns"]
    )


def ask_nod(session, message, file, sent=False):
    """nod's chat gives each case a task of its own, and tasks run side by side. So this waits for this file's task only.

    sent means that nod got the message before a restart, so it is not sent again.
    """

    def at_work(state):
        return any(
            task["status"] in ("queued", "working") and file in json.dumps(task)
            for task in state["tasks"]
        )

    since = 0 if sent else time.time()
    deadline = time.time() + 15 * 60
    text = message
    problem: Exception
    for _ in range(3):
        with nods_ear():
            if not sent:
                # Before a restart another brief may have gone in. This also stops a brief whose time has run out.
                wait_while(chatting, session, deadline)
                outside.call(settings.NOD + "/api/messages", {"text": text}, session)
            sent = False
            wait_while(chatting, session, deadline)
        wait_while(at_work, session, deadline)
        try:
            return read_case(file, since)
        except NotSaved as error:
            journal.log("nod stopped without saving")
            problem, text = error, CARRY_ON.format(file=file)
        except BrokenFile as error:
            journal.log("nod saved a broken file:", error)
            problem, text = error, SAVE_AGAIN.format(file=file, error=error)
    raise problem


def wait_while(busy, session, deadline):
    while time.time() < deadline:
        time.sleep(4)
        state, _ = outside.call(settings.NOD + "/api/state", headers=session)
        if not busy(state):
            return
    raise TooSlow("nod took more than 15 minutes.")


def read_case(file, since):
    found = []
    # Links are skipped, so nod cannot point this at a file outside its workspace.
    for folder, _, names in os.walk(settings.NOD_DATA / "workspaces"):
        path = Path(folder, file)
        if file in names and not path.is_symlink():
            info = path.stat()
            if info.st_size < 200_000 and info.st_mtime >= since - 2:
                found.append((info.st_mtime, path))
    if not found:
        raise NotSaved(file)
    try:
        return json.loads(without_dashes(max(found)[1].read_text(encoding="utf-8")))
    except json.JSONDecodeError as error:
        raise BrokenFile(error.msg, error.doc, error.pos) from error


def without_dashes(text):
    return re.sub("\\s*[\u2013\u2014]\\s*", ", ", text)
