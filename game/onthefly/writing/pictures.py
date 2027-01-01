"""The pictures of a finished case."""

import hashlib
import subprocess
import sys
import threading

from onthefly.shared import journal, settings

painting = threading.Lock()  # make_art.py keeps one ledger


def cover_of(c):
    """The name of the cover, used like the id of a place: `city-` and `card-` stand before it. Letters only, like those.
    A hash, because the name lands in the log, and the id of a private case must not."""
    digest = hashlib.sha256(str(c["id"]).encode()).hexdigest()[:20]
    return "cover" + digest.translate(str.maketrans("0123456789", "ghijklmnop"))


def paint(c, theme):
    """Draws the places that have no picture yet, and a cover that only this case has."""
    # With the name, or a bridge with two towers in Berlin becomes Tower Bridge.
    scenes = [
        f"city-{city['id']}={city['name']}, {city['country']}. {city.get('scene') or ''}"[:500]
        for city in c["cities"]
    ]
    if theme.get("wrongScene"):
        scenes.append(f"{c['words']['wrongPicture']}={theme['wrongScene']}")
    start = c["cities"][0]
    cover = cover_of(c)
    # The name alone misled the painter: for the painting "The Lantern Over Sion Lane" it drew a street lamp.
    loot = c.get("order", {}).get("loot", "any")
    kind = "" if loot == "any" else f"A {loot}: "
    # Last, because a case can do without it: then the picture of the first place is its cover.
    scenes.append(
        f"city-{cover}={kind}{c['stolen']}. Behind it: {start['name']}, {start['country']}"[:500]
    )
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
    if (settings.HERE / f"assets/city-{cover}.jpg").is_file():
        c["cover"] = cover
