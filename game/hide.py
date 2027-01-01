"""Takes a case off the site or brings it back. Works at once, without a deploy. The case's file is never touched.

python3 hide.py              lists every generated case with its id
python3 hide.py <id>         hides one
python3 hide.py --show <id>  brings it back
"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from check_case import load

CLEAR = (
    "Its link is closed. Cloudflare can show it on the home page for up to 12 hours more. To end that now: "
    "dash.cloudflare.com, onthefly.cc, Caching, Configuration, Purge Everything."
)
CASES = Path(__file__).resolve().parent / "cases"


def hidden(cases):
    """Ids of the hidden cases. Never creates the database: a deploy tries the new version in a folder
    that is then copied over the live one, so an empty database made there would replace the real one."""
    file = cases / "cases.db"
    if not file.is_file():
        return set()
    with closing(sqlite3.connect(file)) as db:
        return {case_id for (case_id,) in db.execute("SELECT id FROM hidden")}


def mark(cases, case_id, hide):
    with closing(sqlite3.connect(cases / "cases.db")) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS hidden (id TEXT PRIMARY KEY, since TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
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
        if not option:
            print(CLEAR)
    gone = hidden(cases)
    for case_id, title in titles.items():
        print("hidden" if case_id in gone else "shown ", case_id, title)


if __name__ == "__main__":
    main(sys.argv[1:], CASES)
