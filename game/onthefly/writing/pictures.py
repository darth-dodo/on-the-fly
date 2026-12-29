"""The pictures of a finished case."""

import subprocess
import sys
import threading

from onthefly.shared import journal, settings

painting = threading.Lock()  # make_art.py keeps one ledger


def paint(c, theme):
    # With the name, or a bridge with two towers in Berlin becomes Tower Bridge.
    scenes = [
        f"city-{city['id']}={city['name']}, {city['country']}. {city.get('scene') or ''}"[:500]
        for city in c["cities"]
    ]
    if theme.get("wrongScene"):
        scenes.append(f"{c['words']['wrongPicture']}={theme['wrongScene']}")
    # Missing pictures only leave a plain panel, so a failure here does not lose the case.
    try:
        done = subprocess.run(
            [sys.executable, settings.HERE / "make_art.py", *scenes],
            capture_output=True,
            text=True,
            timeout=6 * 60,
            check=False,
        )
        journal.log("pictures:", done.stdout, done.stderr)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        journal.log("pictures:", repr(error))
