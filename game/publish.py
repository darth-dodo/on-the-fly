"""Puts a finished private case on the site for everyone, at once and without a deploy.

python3 publish.py <id>         publishes one
python3 publish.py --undo <id>  makes it private again. Whoever has its address can still open it,
                                and one that is also in the repo is public again after the next deploy

Publish only your own cases: a private one belongs to the player who ordered it.
"""

import json
import sys
from pathlib import Path

from check_case import load
from hide import hidden

CASES = Path(__file__).resolve().parent / "cases"


def main(args, cases):
    *option, case_id = args or [""]
    names = {file.stem for file in cases.glob("*.json") if not file.name.startswith("draft-")}
    if option not in ([], ["--undo"]) or case_id not in names:
        sys.exit(f"No such case or option.\n{__doc__}")
    file = cases / f"{case_id}.json"
    c = load(file)
    if "order" not in c:
        sys.exit("This case came with the game, so it is always public.")
    if case_id in hidden(cases):
        sys.exit("This case is hidden. Bring it back first: python3 hide.py --show <id>")
    c["order"]["who"] = "link" if option else "public"
    part = file.with_suffix(".part")  # in one step, so nobody ever reads half a file
    part.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")
    part.replace(file)
    print("private" if option else "public ", c["title"])


if __name__ == "__main__":
    main(sys.argv[1:], CASES)
