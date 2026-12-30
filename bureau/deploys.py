"""Did the newest version of the game go live? Marple runs this every six hours. It reads only.

python3 bureau/deploys.py

The first line says what to do: SEND a message, or stay QUIET. One problem is sent once, and once more when it is
solved. It counts as sent when post.py has sent a message that names its commit.
"""

import json
import re
import sys
from datetime import UTC, datetime, timedelta

from shared import SITE, output, remember, remembered

NEWEST = "https://api.github.com/repos/darth-dodo/on-the-fly/commits/main"
AGAIN = (
    "--retry",
    "3",
    "--retry-delay",
    "5",
    "--retry-all-errors",
)  # the Sprite may have to wake up
GRACE = timedelta(minutes=45)  # the checks and the deploy may still run


def newest():
    found = json.loads(output("curl", "-sf", "-m", "20", *AGAIN, NEWEST))
    sha, date = found["sha"], found["commit"]["committer"]["date"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError
    return sha, datetime.fromisoformat(date)


def live():
    """The commit that answers, or none."""
    try:
        commit = json.loads(output("curl", "-sf", "-m", "20", *AGAIN, f"{SITE}/health"))["commit"]
    except Exception:  # not answering is an answer here
        return None
    return commit if re.fullmatch(r"[0-9a-f]{40}", str(commit)) else None


def works(commit):
    try:
        output("sh", "scripts/check_site.sh", SITE, commit, seconds=300)
    except Exception:  # the same
        return False
    return True


def look(before, now):
    """What to tell, and what to remember. `open` is a problem that is not solved yet, or whose end was not sent yet."""
    good, problem = before.get("good"), before.get("open")
    keep = {"good": good, "open": problem}
    try:
        commit, merged = newest()
    except Exception:  # it has many ways to fail, and one answer
        return "QUIET", "GitHub did not answer, so the last deploy could not be checked", keep
    short = commit[:7]
    if commit == good and not problem:
        return "QUIET", f"Nothing new since {short}, which went live", keep
    if now - merged < GRACE:
        return "QUIET", f"{short} is younger than 45 minutes, so it may still be on its way", keep

    running = live()
    if running == commit and works(commit):
        if problem and problem["sent"]:
            problem = {"kind": "solved", "commit": short, "sent": False}
        elif problem and problem["kind"] != "solved":
            problem = None  # nobody heard of it, so nobody has to hear that it is over
        said = f"{short} is live and the site works"
        keep = {"good": commit, "open": problem}
        return ("SEND", f"Solved: {said}", keep) if problem else ("QUIET", said, keep)

    if running == commit:
        said = f"{short} is live, but the site does not work"
    else:
        shows = f"shows {running[:7]}" if running else "does not say which version it is"
        said = f"The newest version is not live: main is at {short}, the site {shows}"
    if problem and problem["kind"] == "broken" and problem["sent"]:  # its signs can change
        return "QUIET", f"{said}. This was sent already", keep
    problem = {"kind": "broken", "commit": short, "sent": False}
    return "SEND", f"{said}. Next: the skill deploy-trouble", {"good": good, "open": problem}


def confirm(message):
    """post.py calls this after it sent a message."""
    state = remembered("deploys")
    problem = state.get("open")
    if problem and problem["commit"] in message:
        problem["sent"] = True
        state["open"] = None if problem["kind"] == "solved" else problem
        remember("deploys", state)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit("This script takes no arguments")
    now = datetime.now(UTC)
    word, said, state = look(remembered("deploys"), now)
    remember("deploys", state | {"said": said, "at": f"{now.astimezone():%Y-%m-%d %H:%M}"})
    print(f"{word}\n{said}")
