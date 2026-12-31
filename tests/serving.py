"""The real server in a thread of the test, so a test can look into its memory. The scenarios start it as a program."""

import socket
import threading
from contextlib import contextmanager

import uvicorn
from onthefly.web import app


@contextmanager
def running():
    """Gives the port."""
    server = uvicorn.Server(app.configured())
    with socket.create_server(("127.0.0.1", 0)) as web:
        thread = threading.Thread(target=server.run, args=([web],), daemon=True)
        thread.start()
        yield web.getsockname()[1]
        server.should_exit = True
        thread.join(5)
