"""Starts the game. Run: uv run --no-dev python game/server.py   (nod must be running to write new cases)

On the Sprite the command is python3 server.py, because use_its_packages finds the packages there.

The code is in the folder onthefly, one package for each domain.
"""

import os
import sys
from pathlib import Path

WEB_PART = os.environ.get("WEB_PART", "fastapi")  # or "old", until that one is removed


def use_its_packages():
    """On the Sprite, starts again with the Python that has the packages of this version. install_release.sh names it.

    The process stays the same, so the service and its start command do not change."""
    note = Path(__file__).resolve().parent / "venv.txt"
    if not note.is_file():
        return  # on a developer's computer, where `uv run` has chosen the right Python already
    folder = note.read_text().strip()
    if Path(sys.prefix).resolve() == Path(folder).resolve():
        return
    if os.environ.get("SWITCHED_TO") == folder:
        sys.exit(f"{folder} is not a Python with packages")  # and not again and again
    os.environ["SWITCHED_TO"] = folder
    python = f"{folder}/bin/python"  # twice, because Python finds its packages by the name it was called with
    os.execv(python, [python, *sys.argv])  # noqa: S606


if __name__ == "__main__":
    use_its_packages()

from onthefly.shared import settings  # noqa: E402

if __name__ == "__main__":
    settings.CASES.mkdir(exist_ok=True)
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8080"))
    print(f"On the Fly: http://localhost:{port}", flush=True)
    if WEB_PART == "fastapi":
        from onthefly.web.app import serve
    else:
        from onthefly.web.old_server import serve
    serve(host, port)
