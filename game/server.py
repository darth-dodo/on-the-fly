"""Starts the game. Run: python3 server.py   (nod must be running to write new cases)

The code is in the folder onthefly, one package for each domain.
"""

import os
from http.server import ThreadingHTTPServer

from onthefly import desk
from onthefly.orders import book
from onthefly.shared import settings
from onthefly.web.old_server import Handler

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
