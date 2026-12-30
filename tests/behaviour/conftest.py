"""Starts the game as its own process, on a copy of its files, and talks to it only over HTTP.

START_SERVER is the command that starts it. It runs in a folder that holds `game` and `themes`, and gets
its settings from the environment, so another server can run the same scenarios.

Known limit: the scenarios about the daily limit can fail in a run that crosses midnight UTC.
"""

import contextlib
import http.client
import json
import os
import random
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest
from stand_ins import Nod, OpenRouter, Sentry

REPO = Path(__file__).resolve().parents[2]
START_SERVER = os.environ.get("START_SERVER", shlex.join([sys.executable, "game/server.py"]))


def free_port():
    """Below the ports that a computer hands out by itself. The stand-ins of a suite that runs at the same time get
    one of those, and could take ours before the game does. They would then answer in its place."""
    while True:
        port = random.randrange(20_000, 32_000)
        with socket.socket() as probe, contextlib.suppress(OSError):
            probe.bind(("127.0.0.1", port))
            return port


class Game:
    def __init__(self, folder, env):
        self.folder, self.env, self.process = folder, env, None
        self.log = folder / "server.log"

    def put(self, name, text):
        """Files are only set up before the server starts."""
        assert not self.process
        file = self.folder / "game/cases" / name
        file.parent.mkdir(exist_ok=True)
        file.write_text(text)

    def start(self):
        self.port = str(free_port())
        with self.log.open("a") as log:
            self.process = subprocess.Popen(
                shlex.split(START_SERVER),
                cwd=self.folder,
                env={**self.env, "PORT": self.port},
                stdout=log,
                stderr=log,
                start_new_session=True,
            )
        self.wait_for(self.answers, "the server to start")

    def answers(self):
        assert self.process.poll() is None, self.log.read_text()
        try:
            return self.send("/health").code == 200
        except OSError:
            return False

    def stop(self):
        """Without a warning, as in a crash. The whole group, because START_SERVER may start the server through another program."""
        if self.process:
            with contextlib.suppress(ProcessLookupError, PermissionError):  # it ended by itself
                os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait()

    def forget(self):
        """Its counts of the orders are outside the folder, in the computer's memory."""
        for file in Path("/dev/shm").glob(f"*{str(self.folder.resolve()).replace('/', '-')}*"):  # noqa: S108
            file.unlink()

    def ask_to_stop(self):
        """As a new version does. Returns how many seconds it took."""
        asked = time.monotonic()
        self.process.terminate()
        self.process.wait(30)
        return time.monotonic() - asked

    def open(self, path, method="GET", headers=None, body=None):
        """The answer as it came: nothing is followed, unpacked or read, and the connection stays open."""
        if not self.process:
            self.start()
        web = http.client.HTTPConnection("127.0.0.1", int(self.port), timeout=20)
        web.request(method, path, body, headers or {})
        return web, web.getresponse()

    def raw(self, *request, **more):
        web, reply = self.open(*request, **more)
        with contextlib.closing(web):
            return SimpleNamespace(code=reply.status, headers=reply.headers, body=reply.read())

    def request(self, path, body=None, headers=None):
        return urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            None if body is None else json.dumps(body).encode(),
            headers or {},
        )

    def send(self, *request):
        try:
            with urllib.request.urlopen(self.request(*request), timeout=20) as reply:
                return SimpleNamespace(code=reply.status, text=reply.read().decode())
        except urllib.error.HTTPError as error:
            with error:
                return SimpleNamespace(code=error.code, text=error.read().decode())

    def ask(self, *request):
        """The server starts with the first question, after everything has been set up."""
        if not self.process:
            self.start()
        return self.send(*request)

    def read(self, path):
        reply = self.ask(path)
        assert reply.code == 200, (path, reply)
        return json.loads(reply.text)

    def lines(self, path, until):
        """The live lines, up to the first one of this kind."""
        seen, deadline = [], time.monotonic() + 30
        with urllib.request.urlopen(self.request(path), timeout=20) as reply:
            for line in reply:  # a quiet server still sends a sign of life every 15 seconds
                assert time.monotonic() < deadline, f"Only these live lines came: {seen}"
                if line.startswith(b"data: "):
                    seen.append(json.loads(line[6:]))
                    if until in seen[-1]:
                        break
        return seen

    def wait_for(self, true, what, seconds=30):
        deadline = time.monotonic() + seconds  # far more than needed, also on a slow machine
        while not true():
            assert time.monotonic() < deadline, f"Waited for {what}\n{self.log.read_text()}"
            time.sleep(0.05)


@pytest.fixture
def example():
    """A fair case that is part of the page. nod's stand-in hands in cases like it."""
    source = (REPO / "game/case-2.js").read_text(encoding="utf-8")
    return json.loads(source[source.index("{") : source.rindex("}") + 1])


@pytest.fixture
def nod(tmp_path, example):
    made = Nod(tmp_path / "nod", example)
    yield made
    made.close()


@pytest.fixture
def openrouter(example):
    made = OpenRouter(example)
    yield made
    made.close()


@pytest.fixture
def sentry():
    made = Sentry()
    yield made
    made.close()


@pytest.fixture
def game(tmp_path, nod, openrouter):
    folder = tmp_path / "copy"
    # Without the cases, databases and settings of a game that was played here.
    leave = shutil.ignore_patterns(
        "cases", ".art", ".env*", "commit.txt", "venv.txt", "__pycache__"
    )
    for name in ("game", "themes"):
        shutil.copytree(REPO / name, folder / name, ignore=leave)
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),  # nothing of the person who runs this
        "HOST": "127.0.0.1",
        "NOD_URL": nod.address,
        "NOD_DATA_ROOT": str(nod.folder),
        "OPENROUTER_BASE_URL": openrouter.address,
        "OPENROUTER_API_KEY": "",
    }
    made = Game(folder, env)
    yield made
    made.stop()
    made.forget()
    shutil.rmtree(folder / "game/assets")  # 13 MB. The rest helps to find out why a scenario failed
