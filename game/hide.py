"""Takes a case off the site or brings it back. Works at once, without a deploy. The case's file is never touched.

python3 hide.py              lists every generated case with its id
python3 hide.py <id>         hides one
python3 hide.py --show <id>  brings it back
"""

import sqlite3
import sys
from contextlib import closing

from check_case import load
from records import CASES, database, opened


def hidden(cases):
    """Ids of the hidden cases."""
    file = database(cases)
    if not file.is_file():
        return set()
    with closing(sqlite3.connect(file)) as db:
        return {case_id for (case_id,) in db.execute("SELECT id FROM hidden")}


def mark(cases, case_id, hide):
    with opened(cases) as db:
        change = (
            "INSERT OR IGNORE INTO hidden (id) VALUES (?)"
            if hide
            else "DELETE FROM hidden WHERE id = ?"
        )
        db.execute(change, (case_id,))


def main(args, cases):
    titles = {
        file.stem: load(file)["title"]
        for file in sorted(cases.glob("*.json"))
        if not file.name.startswith("draft-")
    }
    if args:
        *option, case_id = args
        if option not in ([], ["--show"]) or case_id not in titles:
            sys.exit(f"No such case or option: {' '.join(args)}\n{__doc__}")
        mark(cases, case_id, hide=not option)
    gone = hidden(cases)
    for case_id, title in titles.items():
        print("hidden" if case_id in gone else "shown ", case_id, title)


if __name__ == "__main__":
    main(sys.argv[1:], CASES)
