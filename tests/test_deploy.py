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
            "CHECK_SECONDS": "1",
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


@pytest.mark.parametrize("fault", ["wrong commit", "missing script", "no cases"])
def test_a_public_site_that_only_half_works_is_rolled_back(sprite, fault):
    """The game is healthy on the Sprite, but the public check must notice what a player would."""
    server = {
        "wrong commit": (
            '"commit": COMMIT',
            '"commit": COMMIT if "x-public" not in self.headers else "0"',
        ),
        "missing script": (
            "name = PAGES.get(url, url[1:])",
            'name = PAGES.get(url, url[1:].replace("score.js", "gone"))',
        ),
        "no cases": (
            "return self.reply(200, [c for c in saved_cases() if listed(c)])",
            "return self.reply(200, [])",
        ),
    }[fault]
    sprite.commit(broken=server)
    if fault == "wrong commit":  # only visitors from outside get the wrong answer
        curl = sprite.home.parent / "tools/curl"
        curl.write_text(
            '#!/bin/sh\ncase "$*" in *http://*) exec /usr/bin/curl -H "x-public: 1" "$@" ;; esac\nexec /usr/bin/curl "$@"\n'
        )
        curl.chmod(0o755)
    done = sprite.deploy()
    assert done.returncode != 0
    assert "The public site does not work" in done.stdout
    assert sprite.version() == sprite.first
    assert sprite.open_and_safe()


def test_orders_stay_paused_until_the_public_site_is_checked(sprite):
    """Also when the pause has run out by the time the deploy goes back."""
    seen = sprite.home / "paused-at-restart"
    tool = sprite.home.parent / "tools/sprite-env"
    pause = sprite.live / "prototype/deploying"
    tool.write_text(
        tool.read_text().replace(
            "echo restart", f'[ -e "{pause}" ] && echo yes >> "{seen}"\necho restart', 1
        )
    )
    check = sprite.repo / "scripts/check_site.sh"
    check.write_text(
        check.read_text().replace(
            "set -u\n", f'set -u\n[ -e "{pause}" ] && echo yes >> "{seen}"\nrm -f "{pause}"\n', 1
        )
    )
    sprite.commit()
    assert sprite.deploy(SITE=f"http://localhost:{free_port()}").returncode != 0
    # at the restart, at the public check, and at the restart that goes back
    assert seen.read_text().split() == ["yes"] * 3
    assert sprite.open_and_safe()


def test_a_game_that_does_not_say_what_it_is_doing_is_not_restarted(sprite):
    server = sprite.live / "prototype/server.py"
    text = server.read_text()
    broken = text.replace(
        'if url == "/api/job":\n',
        'if url == "/api/job" and time.time() < UNTIL:\n            return self.reply(500, {})\n        if url == "/api/job":\n',
        1,
    )
    server.write_text(broken.replace("job = {", "UNTIL = time.time() + 3\njob = {", 1))
    sprite.restart()
    began = time.time()
    sprite.commit()
    done = sprite.deploy()
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Waiting for a case to be finished" in done.stdout
    assert time.time() - began > 2


def test_an_unknown_live_version_is_not_replaced(sprite):
    (sprite.live / "prototype/commit.txt").write_text("a" * 40)
    sprite.restart()
    sprite.commit()
    done = sprite.deploy()
    assert done.returncode != 0
    assert "may be newer" in done.stdout
    assert sprite.version() == "a" * 40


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
        'job = {"status": "running"}\n'
        'threading.Timer(3, lambda: globals().update(job={"status": "idle"})).start()\n'
    )
    server.write_text(server.read_text().replace('job = {"status": "idle"}\n', writing, 1))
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
