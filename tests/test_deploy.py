"""Runs the real deploy scripts against a pretend Sprite: a folder, two ports and stand-ins for Fly's commands."""

import json
import os
import shutil
import signal
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SAVED = "prototype/cases/saved-by-a-player.json"

# exec runs the rest of the line here instead of on the Sprite.
FLYCTL = """#!/bin/sh
while [ "$1" != -- ]; do shift; done
shift
exec "$@"
"""
# Restarts the game from the live folder. Waits until the old one has gone, as the Sprite does.
SPRITE_ENV = """#!/bin/sh
[ "$3" = http ] || exit 0
echo restart >> "$SPRITE_HOME/restarts"
old=$(cat "$SPRITE_HOME/pid" 2>/dev/null) && kill "$old" 2>/dev/null
while [ -n "$old" ] && kill -0 "$old" 2>/dev/null; do /bin/sleep 0.05; done
cd "$SPRITE_HOME/on-the-fly/prototype"
HOST=127.0.0.1 PORT=$LIVE_PORT nohup python3 server.py >/dev/null 2>&1 &
echo $! > "$SPRITE_HOME/pid"
"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Sprite:
    def __init__(self, tmp):
        self.home, self.repo, tools = tmp / "home", tmp / "repo", tmp / "tools"
        for folder in (self.home, tools):
            folder.mkdir()
        for name, text in {
            "flyctl": FLYCTL,
            "sprite-env": SPRITE_ENV,
            "sleep": "#!/bin/sh\nexec /bin/sleep 0.1\n",
        }.items():
            (tools / name).write_text(text)
            (tools / name).chmod(0o755)
        for folder in ("prototype", "scripts", "themes"):
            shutil.copytree(
                ROOT / folder,
                self.repo / folder,
                ignore=shutil.ignore_patterns("__pycache__", ".art", "commit.txt", "deploying"),
            )
        port = free_port()
        self.site = f"http://localhost:{port}"
        self.env = {
            **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            "PATH": f"{tools}:{os.environ['PATH']}",
            "SPRITE_HOME": str(self.home),
            "LIVE_PORT": str(port),
            "SPARE_PORT": str(free_port()),
            "SITE": self.site,
        }
        self.git("init", "-q", "-b", "main")
        self.first = self.commit()
        # The first version goes live by hand, and a player's case is saved on it.
        shutil.copytree(self.repo, self.home / "on-the-fly", ignore=shutil.ignore_patterns(".git"))
        (self.live / "prototype/commit.txt").write_text(self.first)
        shutil.copy(next((self.live / "prototype/cases").glob("*.json")), self.live / SAVED)
        self.restart()

    @property
    def live(self):
        return self.home / "on-the-fly"

    def git(self, *args):
        who = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
        done = subprocess.run(
            ["git", *who, *args],
            cwd=self.repo,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    def commit(self, **swaps):
        """Commits the repo after replacing text in server.py."""
        file = self.repo / "prototype/server.py"
        text = file.read_text()
        for old, new in swaps.values():
            assert text.count(old) == 1
            text = text.replace(old, new)
        file.write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "version")
        return self.git("rev-parse", "HEAD")

    def restart(self):
        subprocess.run(["sprite-env", "services", "restart", "http"], env=self.env, check=True)
        for _ in range(100):
            if self.version():
                return
            time.sleep(0.05)
        raise AssertionError("the pretend Sprite did not start")

    def version(self):
        try:
            with urllib.request.urlopen(self.site + "/health", timeout=5) as reply:
                return json.load(reply)["commit"]
        except OSError:
            return None

    def deploy(self, **env):
        return subprocess.run(
            ["sh", "scripts/deploy.sh"],
            cwd=self.repo,
            env={**self.env, **env},
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def restarts(self):
        return (self.home / "restarts").read_text().count("restart")

    def open_and_safe(self):
        return (self.live / SAVED).is_file() and not (self.live / "prototype/deploying").exists()


@pytest.fixture
def sprite(tmp_path):
    made = Sprite(tmp_path)
    yield made
    os.kill(int((made.home / "pid").read_text()), signal.SIGKILL)


def test_a_good_version_goes_live(sprite):
    second = sprite.commit()
    done = sprite.deploy()
    assert done.returncode == 0, done.stdout + done.stderr
    assert sprite.version() == second
    assert sprite.open_and_safe()


def test_a_version_that_does_not_start_changes_nothing(sprite):
    sprite.commit(broken=("import base64\n", "raise SystemExit\n"))
    done = sprite.deploy()
    assert done.returncode != 0
    assert "Nothing was changed" in done.stdout
    assert (sprite.version(), sprite.restarts()) == (sprite.first, 1)
    assert sprite.open_and_safe()


def test_a_version_that_fails_only_when_live_is_rolled_back(sprite):
    port = sprite.env["LIVE_PORT"]
    sprite.commit(
        broken=(
            "import base64\n",
            f"import base64\nimport os as o\nif o.environ['PORT'] == '{port}': raise SystemExit\n",
        )
    )
    done = sprite.deploy()
    assert done.returncode != 0
    assert "The previous version is live again" in done.stdout
    assert sprite.version() == sprite.first
    assert sprite.open_and_safe()


def test_a_version_the_public_cannot_reach_is_rolled_back(sprite):
    sprite.commit()
    done = sprite.deploy(SITE=f"http://localhost:{free_port()}")
    assert done.returncode != 0
    assert "The public site does not work" in done.stdout
    assert "The previous version is live again" in done.stdout
    assert sprite.version() == sprite.first
    assert sprite.open_and_safe()


def test_a_deploy_waits_for_a_story_to_finish(sprite):
    server = sprite.live / "prototype/server.py"
    writing = (
        'jobs = {"a": {"status": "running", "who": "public"}}\n'
        "threading.Timer(3, jobs.clear).start()\n"
    )
    code = server.read_text()
    assert "\njobs = {}" in code
    server.write_text(code.replace("\njobs = {}", "\n" + writing, 1))
    sprite.restart()
    began = time.time()
    second = sprite.commit()
    done = sprite.deploy()
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Waiting for a case to be finished" in done.stdout
    assert time.time() - began > 2
    assert sprite.version() == second


def test_an_older_version_never_replaces_a_newer_one(sprite):
    second = sprite.commit()
    assert sprite.deploy().returncode == 0
    sprite.git("checkout", "-q", sprite.first)
    done = sprite.deploy()
    assert done.returncode == 0
    assert "already live" in done.stdout
    assert sprite.version() == second
