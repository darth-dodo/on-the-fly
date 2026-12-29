"""A live trial: while brief-next.md exists, orders take turns between it and brief.md. records.py gives the verdict."""

import records

from onthefly.orders import book
from onthefly.shared import journal, settings

CURRENT, NEXT = "brief.md", "brief-next.md"


def file():
    """The brief that the order being written got. The current one if a deploy has ended the trial since."""
    name = book.jobs.get(getattr(journal.writing, "case", ""), {}).get("brief")
    return settings.HERE / (NEXT if name == NEXT and (settings.HERE / NEXT).is_file() else CURRENT)


def choose(case_id):
    """Saved with the job, so a restart does not change it. Without readable records everybody gets the current brief."""
    if (settings.HERE / NEXT).is_file() and "brief" not in book.jobs[case_id]:
        prints = [
            records.fingerprint((settings.HERE / name).read_bytes()) for name in (CURRENT, NEXT)
        ]
        with book.starting:  # two cases that start together must not both take the same turn
            its_turn = journal.record(records.take_turn, case_id, *prints)
            book.change(case_id, brief=NEXT if its_turn else CURRENT)
    return file()
