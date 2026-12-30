"""The numbers for the morning briefing. Poirot runs this. It reads only, orders nothing and asks no AI.

python3 bureau/morning.py

Every source stands alone: one that cannot be read is named, and the rest still counts. Totals only, so no id,
title or place of a case.
"""

import re
import subprocess
import sys
from datetime import UTC, datetime

from shared import CASE_ID, REPO, SITE, output, remember, remembered

SMALL = 20  # orders. With fewer, a number is a small sample
CLOSE = 20  # stories. A spending cap that covers fewer is close
RECORDS = "/home/sprite/on-the-fly/game/records.py"
PASSED, FAILED = ("done",), ("unfair", "error", "credit")


def blocks(text):
    """The parts of records.py's report by their first line. Only the parts that are named below are ever used:
    the others show places, titles or the start of a case's id."""
    return {part.split("\n", 1)[0]: part.split("\n")[1:] for part in text.strip().split("\n\n")}


def counted(lines):
    found = (re.fullmatch(r" *(\d+)  (.+)", line) for line in lines)
    return {one[2]: int(one[1]) for one in found if one}


def orders(parts, today):
    first, lines = next(iter(parts.items()))
    if not re.fullmatch(r"\d+ attempts", first):
        raise ValueError
    results = counted(lines)
    total = {
        "passed": sum(results.get(name, 0) for name in PASSED),
        "failed": sum(results.get(name, 0) for name in FAILED),
    }
    # The first report of a day is kept, so a second run on that day compares with the same one.
    days = remembered("morning")
    before = max((day for day in days if day < today), default=None)
    if today not in days:
        remember("morning", {day: days[day] for day in days if day == before} | {today: total})
    new = {name: total[name] - days[before][name] for name in total} if before else total
    if min(new.values()) < 0:  # the records were made anew
        before, new = None, total
    yield (
        f"Since the report of {before}:" if before else "No earlier report, so totals of all time:"
    )
    yield f"  {new['passed']} passed, {new['failed']} failed{small(sum(new.values()))}"
    yield f"All time: {total['passed']} passed, {total['failed']} failed"
    if problems := counted(parts.get("Problems, by the number of attempts that had them", [])):
        yield "Most common problems of all time, by orders:"
        yield from (f"  {count} {private(name)}" for name, count in list(problems.items())[:3])


def private(name):
    """One kind of problem names the continent somebody chose."""
    return name.split(" inside ")[0]


def small(orders):
    return f" (a small sample, under {SMALL} orders)" if orders < SMALL else ""


def trial(parts):
    """The newest trial. The briefs are called old and new, because their fingerprints look like the start of an id."""
    names = [name for name in parts if name.startswith("Trial of the brief ")]
    if not names:
        yield "No trial of nod's brief"
        return
    new, old = names[-1].removeprefix("Trial of the brief ").split(" against ")
    waiting = done = False
    yield "Trial of nod's brief, new against old:"
    for line in parts[names[-1]]:
        passed = re.match(r"(\w+)  (\d+) of (\d+) passed, (\d+) first drafts", line)
        if passed and passed[1] in (old, new):
            name = "new" if passed[1] == new else "old"
            yield f"  {name}: {passed[2]} of {passed[3]} passed{small(int(passed[3]))}, {passed[4]} first drafts"
        elif line.startswith("Ended early"):
            yield "  VERDICT: ended early, because too few orders with the new brief can pass"
        elif verdict := re.fullmatch(r" *([\d.]+|-) +([\d.]+|-)  (.+): (.+)", line):
            waiting, done = waiting or "missing" in verdict[4], True
            yield f"  {private(verdict[3])}: {verdict[4]} (old {verdict[1]}, new {verdict[2]} for each first draft)"
    if done and not waiting:
        yield "  VERDICT: there are enough orders. Only the number that was named before the trial decides"


def money():
    text = output(sys.executable, ".claude/skills/cost-check/cost_check.py", "--no-page")
    # What the days and kinds of spending cost is for the page, not for a briefing.
    yield from (line for line in text.split("\n\nAI spending")[0].splitlines() if line)
    for name, stories in re.findall(
        r"^  (\S.*?) *\$.* covers about (\d+) more stories", text, re.M
    ):
        if int(stories) < CLOSE:
            yield f"CLOSE: {name} covers fewer than {CLOSE} more stories"


def site():
    done = subprocess.run(
        ["sh", "scripts/check_site.sh", SITE],
        capture_output=True, text=True, timeout=300, check=False, cwd=REPO,
    )  # fmt: skip
    yield "The site works" if done.returncode == 0 else "THE SITE DOES NOT WORK"


def deploy():
    last = remembered("deploys")
    yield f"{last['said']} (looked at {last['at']})" if last else "Marple has not looked yet"


def told(name, read):
    yield f"\n{name}"
    try:
        lines = list(read())
    except Exception as error:  # whatever it is, the other sources still count
        lines = [f"COULD NOT BE READ ({type(error).__name__})"]
    yield from (CASE_ID.sub("(left out)", line) for line in lines)


def report(today):
    yield f"The numbers of {today}"
    parts = {}

    def records():
        parts.update(
            blocks(output("fly", "sprites", "exec", "-s", "on-the-fly", "--", "python3", RECORDS))
        )
        yield from orders(parts, today)
        yield from trial(parts)

    yield from told("Orders and nod's trial", records)
    yield from told("Money", money)
    yield from told("Site", site)
    yield from told("Last deploy", deploy)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit("This script takes no arguments")
    print("\n".join(report(f"{datetime.now(UTC).astimezone():%Y-%m-%d}")))
