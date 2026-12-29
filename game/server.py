"""Starts the game. Run: python3 server.py   (nod must be running to write new cases)

The code is in the folder onthefly, one package for each domain.
"""

import os
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path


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

from onthefly import desk  # noqa: E402
from onthefly.orders import book  # noqa: E402
from onthefly.shared import settings  # noqa: E402
from onthefly.web.old_server import Handler  # noqa: E402

if __name__ == "__main__":
    settings.CASES.mkdir(exist_ok=True)
    port = int(os.environ.get("PORT", "8080"))
    print(f"On the Fly: http://localhost:{port}", flush=True)
    web = ThreadingHTTPServer((os.environ.get("HOST", "127.0.0.1"), port), Handler)
    if book.only_copy():
        desk.carry_on()
    try:
        web.serve_forever()
    except KeyboardInterrupt:
        os._exit(0)  # without waiting for the writers: the queue is saved
