"""What nod is doing right now, for the player who ordered the case."""

import json
import re
import threading
import urllib.error
import urllib.request

import records

from onthefly.shared import journal, settings

news = threading.Condition()
told: dict[str, list] = {}  # case id to its lines, oldest first
seats = threading.BoundedSemaphore(50)  # each viewer holds a thread


CASE_FILE = re.compile(
    r"(?:draft-|case-)*[0-9a-f]{8}[-_][0-9a-f_-]+(?:\.json)?", re.I
)  # or a part of an id
PAGE = re.compile(r"Reading ([a-z0-9-]+(?:\.[a-z0-9-]+)+)")


def tell(case_id, kind, text):
    with news:
        lines = told.setdefault(case_id, [])
        if text != next((line[kind] for line in reversed(lines) if kind in line), None):
            lines.append({kind: text})
            news.notify_all()
        else:
            return
    if kind == "doing":
        journal.record(records.step, case_id, kind, text)


def overheard(item):
    """The two things the person who ordered may see. nod's events also hold our brief and file names, so nothing else passes."""
    tool = item.get("tool") or ""
    page = PAGE.fullmatch(tool)
    if page and not CASE_FILE.search(tool):
        yield "doing", f"Reading {page[1]}"
    elif tool.startswith("Search"):
        yield "doing", "Searching the web"
    else:
        yield "doing", "Using its tools" if tool else "Thinking"
    if item.get("step"):
        # nod may see the files of other cases, and an id is the key to a private one.
        yield "thinking", CASE_FILE.sub("a case file", " ".join(item["step"].split()))[:200]


def follow_nod(session, case_id, finished):
    """Passes on nod's activity on this case until the case is finished. A failure here never stops the case."""
    while not finished.is_set():
        try:
            request = urllib.request.Request(settings.NOD + "/api/events", headers=session)
            with urllib.request.urlopen(
                request, timeout=40
            ) as events:  # nod sends a line every 15 s
                for line in events:
                    if finished.is_set():
                        return
                    if not line.startswith(b"data:"):
                        continue
                    for item in json.loads(line[5:]).get("items", []):
                        # nod names each task after the file it was asked to save.
                        if f"case-{case_id}" in (item.get("title") or ""):
                            for kind, text in overheard(item):
                                tell(case_id, kind, text)
        except Exception as error:
            journal.log("live events:", repr(error))
        finished.wait(3)
