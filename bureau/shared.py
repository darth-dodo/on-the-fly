"""What the three scripts of the Detective bureau share."""

import json
import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SITE = "https://onthefly.cc"
# What a script remembers until the next time. Outside the repo, and not one of the bots' folders.
MEMORY = Path(os.environ.get("BUREAU_MEMORY") or Path.home() / ".detective-bureau")
# The id of a case, or its first 8 characters as the records and the log show them.
CASE_ID = re.compile(r"(?<![0-9a-z])[0-9a-f]{8}(?![0-9a-z])|[0-9a-f]{32}", re.IGNORECASE)


def output(*command, seconds=120):
    """Raises when it fails. The words of a failure are never shown: they could hold a key or the id of a case."""
    return subprocess.run(
        command, capture_output=True, text=True, timeout=seconds, check=True, cwd=REPO
    ).stdout


def remembered(name):
    try:
        found = json.loads((MEMORY / f"{name}.json").read_text())
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def remember(name, what):
    MEMORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    draft = MEMORY / f"{name}.part"
    draft.write_text(json.dumps(what))
    draft.replace(MEMORY / f"{name}.json")
