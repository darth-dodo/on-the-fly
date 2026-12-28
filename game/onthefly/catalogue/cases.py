"""The finished cases: which exist, which are public, and which can be played."""

import re
from datetime import UTC, datetime

import records
from check_case import load
from hide import hidden
from pydantic import BaseModel, ConfigDict, field_validator

from onthefly.shared import journal, settings


def deleted(case_id, job):
    """clean.py took its file. An order of today stays until tomorrow, because it counts for the limit of the day."""
    return (
        job["status"] == "done"
        and job.get("day") != f"{datetime.now(UTC):%F}"
        and not (settings.CASES / f"{case_id}.json").is_file()
    )


ID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
ANY_ID = re.compile(rf"{ID}|\d{{13}}")  # the oldest cases are numbered by the time they were made


def finished(case_id):
    """The case with this id, or None. The id becomes a file name, so whoever asks has checked it."""
    file = settings.CASES / f"{case_id}.json"
    return load(file) if file.is_file() else None


def saved_cases():
    """Every finished case, private ones included, oldest first."""
    made = [load(f) for f in settings.CASES.glob("*.json") if not f.name.startswith("draft-")]
    return sorted(
        made, key=lambda c: c.get("made") or c["id"]
    )  # the first cases used their time as id


def listed(c):
    """Everything ordered is private until publish.py makes it public."""
    return c.get("order", {}).get("who") != "link"


def public_cases():
    """The generated cases on the site, oldest first."""
    gone = hidden(settings.CASES)
    return [c for c in saved_cases() if listed(c) and str(c["id"]) not in gone]


def most_played():
    """Ids of the public cases somebody started, the most played first, then the newest. The built-in ones are the oldest.
    Without the numbers, and never another id, because the id of a private case is its key."""
    times = journal.record(records.started) or {}
    ids = [*(str(c["id"]) for c in reversed(public_cases())), *records.BUILT_IN]
    return sorted((one for one in ids if one in times), key=lambda one: -times[one])


def playable(case_id):
    """The id becomes a file name, so it is checked first."""
    return case_id in records.BUILT_IN or (
        bool(ANY_ID.fullmatch(case_id))
        and (settings.CASES / f"{case_id}.json").is_file()
        and case_id not in hidden(settings.CASES)
    )


class Play(BaseModel):
    """What the page may tell us about playing: a case that exists, and one of our own words."""

    model_config = ConfigDict(strict=True)

    case: str
    what: str

    @field_validator("case")
    @classmethod
    def exists(cls, case_id):
        if not playable(case_id):
            raise ValueError("no such case")
        return case_id

    @field_validator("what")
    @classmethod
    def is_our_word(cls, what):
        if what not in (*records.PLAYS, *records.MOMENTS):
            raise ValueError("no such word")
        return what
