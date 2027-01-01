"""Runs the real deploy scripts against a pretend Sprite: a folder, two ports and stand-ins for Fly's commands."""

import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import sysconfig
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from check_case import legs, load
from test_twists import draft

ROOT = Path(__file__).parent.parent
SAVED = "game/cases/saved-by-a-player.json"
GOOD = load(ROOT / "game/case-2.js")
NO_CASES = (
    "for c in saved_cases() if listed(c) and",
    "for c in [] if listed(c) and",
)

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
# Like the real one: a folder with a Python of its own that finds the packages. UV says what goes wrong.
UV = f"""#!/bin/sh
echo "$*" >> "$SPRITE_HOME/installs"
[ "$UV" != "no connection" ] || exit 1
while [ "$1" != --python ]; do shift; done
"$2" -m venv --without-pip "$UV_PROJECT_ENVIRONMENT"
[ "$UV" != "cut off" ] || exec kill -9 $PPID
echo "{sysconfig.get_path("purelib")}" > "$(echo "$UV_PROJECT_ENVIRONMENT"/lib/python*/site-packages)/found.pth"
"""


def swap(game, old, new):
    """Replaces a text that stands once in the server's code, whichever file that is."""
    files = [game / "server.py", *(game / "onthefly").rglob("*.py")]
    [file] = [file for file in files if old in file.read_text()]
    text = file.read_text()
    assert text.count(old) == 1
    file.write_text(text.replace(old, new))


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
            "uv": UV,
            "sleep": "#!/bin/sh\nexec /bin/sleep 0.5\n",  # shorter than real, but a busy machine needs seconds to start a version
        }.items():
            (tools / name).write_text(text)
            (tools / name).chmod(0o755)
        for folder in ("game", "scripts", "themes"):
            shutil.copytree(
                ROOT / folder,
                self.repo / folder,
                ignore=shutil.ignore_patterns(
                    "__pycache__", ".art", "commit.txt", "venv.txt", "queue*", "*.db*"
                ),
            )
        for name in ("pyproject.toml", "uv.lock"):
            shutil.copy(ROOT / name, self.repo)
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
        # It still has the folder's old name, and the Sprite's service starts there.
        old = (self.live / "game").rename(self.live / "prototype")
        (old / "commit.txt").write_text(self.first)
        shutil.copy(next((old / "cases").glob("*.json")), old / "cases" / Path(SAVED).name)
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
        """Commits the repo after replacing text in the server's code."""
        for old, new in swaps.values():
            swap(self.repo / "game", old, new)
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
            timeout=120,
            check=False,
        )

    def new_lock(self, text):
        with (self.repo / "uv.lock").open("a") as lock:
            lock.write(f"# {text}\n")
        return self.commit()

    def packages(self):
        """The folders with packages, and the one that the live version runs with."""
        pid = (self.home / "pid").read_text().strip()
        python = subprocess.run(
            ["ps", "-ww", "-o", "command=", "-p", pid], capture_output=True, text=True, check=True
        )
        named = self.live / "game/venv.txt"
        live = Path(named.read_text().strip()) if named.is_file() else None
        assert python.stdout.split()[0] == (f"{live}/bin/python" if live else "python3")
        return {folder.name for folder in (self.home / "venvs").glob("*")}, live and live.name

    def installs(self):
        file = self.home / "installs"
        return len(file.read_text().splitlines()) if file.is_file() else 0

    def restarts(self):
        return (self.home / "restarts").read_text().count("restart")

    def saved(self):
        return (self.live / "prototype/cases" / Path(SAVED).name).is_file()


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
    assert sprite.saved()


@pytest.mark.parametrize(("drops", "live"), [(1, True), (3, False)])
def test_a_dropped_upload_is_tried_again_and_never_released(sprite, drops, live):
    flyctl = sprite.home.parent / "tools/flyctl"
    tries = sprite.home / "tries"
    flyctl.write_text(
        f"""#!/bin/sh
case "$*" in *--stdin*)
  echo try >> "{tries}"
  if [ "$(grep -c try "{tries}")" -le {drops} ]; then
    while [ "$1" != -- ]; do shift; done
    shift
    head -c 100000 | "$@" # tar itself must notice the cut
    exit
  fi ;;
esac
"""
        + FLYCTL.removeprefix("#!/bin/sh\n")
    )
    second = sprite.commit()
    done = sprite.deploy()
    assert (done.returncode == 0) == live, done.stdout + done.stderr
    assert tries.read_text().count("try") == (2 if live else 3)
    assert sprite.version() == (second if live else sprite.first)
    assert sprite.restarts() == (2 if live else 1)


class Turnstile(BaseHTTPRequestHandler):
    """Cloudflare, which knows one secret key."""

    def log_message(self, *_):
        pass

    def do_POST(self):
        asked = self.rfile.read(int(self.headers["Content-Length"])).decode()
        known = asked == "secret=right&response=none"
        self.send_response(200)
        self.end_headers()
        error = "invalid-input-response" if known else "invalid-input-secret"
        self.wfile.write(json.dumps({"success": False, "error-codes": [error]}).encode())


def test_a_deploy_switches_the_check_for_people_on_and_off(sprite):
    cloudflare = ThreadingHTTPServer(("127.0.0.1", 0), Turnstile)
    threading.Thread(target=cloudflare.serve_forever, daemon=True).start()
    there = f"http://127.0.0.1:{cloudflare.server_port}"
    file = sprite.home / "turnstile"

    def deploy(value, where=there):
        sprite.commit()
        sprite.env.update(TURNSTILE_SITE="site", TURNSTILE_VERIFY=where)
        return sprite.deploy(TURNSTILE_SECRET=value)

    def check():
        with urllib.request.urlopen(sprite.site + "/api/job", timeout=5) as reply:
            return json.load(reply).get("check")

    try:
        done = deploy("wrong")
        assert done.returncode == 1
        assert "Nothing was changed" in done.stdout
        assert (sprite.version(), file.exists()) == (sprite.first, False)

        done = deploy("right\n")
        assert done.returncode == 0, done.stdout + done.stderr
        assert "right" not in done.stdout + done.stderr
        assert (file.read_text().split(), file.stat().st_mode & 0o777) == (["site", "right"], 0o600)
        assert check() == "site"

        assert deploy("").returncode == 0  # a deploy without the key leaves it as it is
        assert check() == "site"
        assert deploy("off").returncode == 0
        assert check() is None
        assert deploy("right", "http://127.0.0.1:9").returncode == 0  # Cloudflare is away
        assert check() == "site"
    finally:
        cloudflare.shutdown()
        cloudflare.server_close()


def test_the_old_folder_is_renamed_and_later_deploys_still_work(sprite):
    second = sprite.commit()
    assert sprite.deploy().returncode == 0
    assert (sprite.live / "prototype").readlink() == Path("game")
    assert (sprite.live / SAVED).is_file()

    port = sprite.env["LIVE_PORT"]
    fails_live = (
        f"import base64\nimport os as o\nif o.environ['PORT'] == '{port}': raise SystemExit\n"
    )
    sprite.commit(broken=("import base64\n", fails_live))
    done = sprite.deploy()
    assert "The previous version is live again" in done.stdout
    assert sprite.version() == second

    third = sprite.commit(fixed=(fails_live, "import base64\n"))
    done = sprite.deploy()
    assert done.returncode == 0, done.stdout + done.stderr
    assert sprite.version() == third
    assert (sprite.live / SAVED).is_file()


def test_a_hidden_case_stays_hidden_after_a_deploy(sprite):
    def shown():
        with urllib.request.urlopen(sprite.site + "/api/cases", timeout=5) as reply:
            return {str(c["id"]) for c in json.load(reply)}

    before = shown()
    gone = min(before)
    hide = [sys.executable, sprite.live / "prototype/hide.py", gone]
    subprocess.run(hide, check=True, capture_output=True)
    assert shown() == before - {gone}  # at once, without a restart
    sprite.commit()
    assert sprite.deploy().returncode == 0
    assert shown() == before - {gone}


def test_a_trial_of_a_new_brief_ends_with_the_deploy_that_drops_its_file(sprite):
    live = sprite.live / "prototype/brief-next.md"
    file = sprite.repo / "game/brief-next.md"
    file.write_text("new")
    sprite.commit()
    assert sprite.deploy().returncode == 0
    assert live.read_text() == "new"
    file.unlink()
    sprite.commit()
    assert sprite.deploy().returncode == 0
    assert not live.exists()
    back = ["sh", sprite.live / "scripts/install_release.sh", "--back"]
    subprocess.run(back, env=sprite.env, check=True, capture_output=True)
    assert live.read_text() == "new"  # going back brings the trial back too


def test_a_version_that_does_not_start_changes_nothing(sprite):
    sprite.commit(broken=("import base64\n", "raise SystemExit\n"))
    done = sprite.deploy()
    assert done.returncode != 0
    assert done.stdout.count("Nothing was changed") == 1  # and it is not tried again
    assert (sprite.version(), sprite.restarts()) == (sprite.first, 1)
    assert sprite.saved()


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
    assert sprite.saved()


def test_a_version_the_public_cannot_reach_is_rolled_back(sprite):
    sprite.commit()
    done = sprite.deploy(SITE=f"http://localhost:{free_port()}")
    assert done.returncode != 0
    assert "The public site does not work" in done.stdout
    assert "The previous version is live again" in done.stdout
    assert sprite.version() == sprite.first
    assert sprite.saved()


@pytest.mark.parametrize("fault", ["wrong commit", "missing script", "no cases"])
def test_a_public_site_that_only_half_works_is_rolled_back(sprite, fault):
    """The game is healthy on the Sprite, but the public check must notice what a player would."""
    if fault == "wrong commit":  # only visitors from outside get the wrong answer
        curl = sprite.home.parent / "tools/curl"
        curl.write_text(
            '#!/bin/sh\ncase "$*" in *http://*) exec /usr/bin/curl -H "x-public: 1" "$@" ;; esac\n'
            'exec /usr/bin/curl "$@"\n'
        )
        curl.chmod(0o755)
    sprite.commit(
        broken={
            "wrong commit": (
                'def health():\n    return answers.Json({"status": "ok", "commit": settings.COMMIT})',
                (
                    "def health(request: Request):\n"
                    '    commit = settings.COMMIT if "x-public" not in request.headers else "0"\n'
                    '    return answers.Json({"status": "ok", "commit": commit})'
                ),
            ),
            "missing script": (
                "name = pages.PAGES.get(url) or",
                'name = pages.PAGES.get(url, "gone" if url == "/score.js" else "") or',
            ),
            "no cases": NO_CASES,
        }[fault]
    )
    done = sprite.deploy()
    assert done.returncode != 0
    assert "The public site does not work" in done.stdout
    assert sprite.version() == sprite.first
    assert sprite.saved()


class PretendNod(BaseHTTPRequestHandler):
    """nod and the solver in one. nod saves its cases only once it is let go."""

    def log_message(self, *_):
        pass

    def answer(self, body):
        body = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Set-Cookie", "in=1; Path=/")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/api/state":
            return self.send_error(404)
        nod = self.server
        let_go = nod.let_go.is_set()
        with nod.saving:  # each file is written once, before nod calls it done
            for file in nod.briefs if let_go else ():
                if not (nod.data / "workspaces" / file).exists():
                    (nod.data / "workspaces" / file).write_text(json.dumps(nod.briefs[file]))
        status = "done" if let_go else "working"
        self.answer({"turns": [], "tasks": [{"status": status, "title": f} for f in nod.briefs]})

    def do_POST(self):
        text = self.rfile.read(int(self.headers["Content-Length"])).decode()
        if self.path == "/api/messages":
            text = json.loads(text)["text"]
            file = re.search(r"case-[0-9a-f-]{36}\.json", text)[0]
            assert file not in self.server.briefs  # each brief once
            clues = re.findall(r"^City \d: .* about (\w+) and says `(.+?)(?: hair)?`", text, re.M)
            thief = re.search(r"THE THIEF IS: (\w+)", text)[1]
            self.server.briefs[file] = draft({"thief": thief, "clues": clues})
        elif self.path == "/chat/completions":
            fair = [
                {
                    "givesAway": False,
                    "fits": {
                        f["name"]: [
                            f["facts"][0],
                            f["facts"][1] if f["to"] == following["id"] else None,
                        ]
                        for f in city["flights"]
                    },
                }
                for city, following in legs(GOOD)
            ]
            return self.answer({"choices": [{"message": {"content": json.dumps(fair)}}]})
        self.answer({})


@pytest.fixture
def nod(tmp_path):
    made = ThreadingHTTPServer(("127.0.0.1", 0), PretendNod)
    made.data, made.briefs, made.let_go = tmp_path / "nod-data", {}, threading.Event()
    made.saving = threading.Lock()
    (made.data / "workspaces").mkdir(parents=True)
    (made.data / "access-key").write_text("key")
    threading.Thread(target=made.serve_forever, daemon=True).start()
    yield made
    made.shutdown()


@pytest.mark.parametrize("bad", [False, True], ids=["good version", "rolled back"])
def test_a_deploy_neither_waits_for_stories_nor_loses_one(sprite, nod, bad):
    here = f"http://127.0.0.1:{nod.server_port}"
    sprite.env.update(
        NOD_URL=here, OPENROUTER_BASE_URL=here, NOD_DATA_ROOT=str(nod.data), OPENROUTER_API_KEY="x"
    )
    hurry = {
        "rest": ("time.sleep(4)", "time.sleep(0.1)"),
        "tries": ("TRIES = 300_000", "TRIES = 30_000"),
    }
    for old, new in hurry.values():
        swap(sprite.live / "prototype", old, new)
    sprite.restart()

    def ask(path, body=None):
        headers = {"X-New-Case": "1", "Content-Type": "application/json"}
        data = body and json.dumps(body).encode()
        with urllib.request.urlopen(
            urllib.request.Request(sprite.site + path, data, headers), timeout=5
        ) as reply:
            return json.load(reply)

    def until(true):
        deadline = time.time() + 40
        while not true():
            assert time.time() < deadline, ask("/api/job")
            time.sleep(0.05)

    order = {"place": "world", "loot": "any", "subject": "any", "mood": "dry", "who": "public"}
    ids = [ask("/api/new", order)["id"] for _ in range(4)]
    until(lambda: len(nod.briefs) == 3)
    second = sprite.commit(**hurry, **({"broken": NO_CASES} if bad else {}))
    done = sprite.deploy()
    assert (done.returncode != 0) == bad, done.stdout + done.stderr
    assert sprite.version() == (sprite.first if bad else second)
    until(lambda: ask("/api/job")["writing"] == 3)
    assert ask(f"/api/job/{ids[3]}")["ahead"] == 0
    assert len(nod.briefs) == 3
    nod.let_go.set()
    until(lambda: ask("/api/job")["status"] == "idle")
    assert [ask(f"/api/job/{i}")["status"] for i in ids] == ["done"] * 4
    assert sorted(nod.briefs) == sorted(f"case-{i}.json" for i in ids)
    assert [ask(f"/api/case/{i}")["id"] for i in ids] == ids
    assert not set(ids) & {
        c["id"] for c in ask("/api/cases")
    }  # private, even when asked to be public


def test_an_older_version_never_replaces_a_newer_one(sprite):
    second = sprite.commit()
    assert sprite.deploy().returncode == 0
    sprite.git("checkout", "-q", sprite.first)
    done = sprite.deploy()
    assert done.returncode == 0
    assert "already live" in done.stdout
    assert sprite.version() == second


def test_packages_are_installed_once_for_each_lock_file_and_old_ones_go(sprite):
    used = []
    for lock in ("a", "a", "b", "c"):
        if lock not in used:
            sprite.new_lock(lock)
        else:
            sprite.commit()
        done = sprite.deploy()
        assert done.returncode == 0, done.stdout + done.stderr
        folders, live = sprite.packages()
        used += [lock] if lock not in used else []
        assert live in folders
        assert (len(folders), sprite.installs()) == (min(len(used), 2), len(used))
        assert sprite.version()  # the process that the service started, now with another Python
    command = (sprite.home / "installs").read_text().splitlines()[0]
    assert {"--frozen", "--no-dev", "--no-build"} <= set(command.split())


def test_packages_that_cannot_be_installed_change_nothing(sprite):
    sprite.commit()
    done = sprite.deploy(UV="no connection")
    assert "The packages could not be installed. Nothing was changed." in done.stdout
    assert (sprite.version(), sprite.restarts()) == (sprite.first, 1)
    assert sprite.saved()


def test_an_install_that_was_cut_off_is_made_again(sprite):
    second = sprite.commit()
    assert sprite.deploy(UV="cut off").returncode != 0
    [half] = (sprite.home / "venvs").iterdir()
    assert not (half / "complete").exists()
    assert sprite.version() == sprite.first
    assert sprite.deploy().returncode == 0
    assert (half / "complete").exists()
    assert sprite.version() == second


def test_going_back_needs_no_connection_and_brings_the_old_packages(sprite):
    second = sprite.new_lock("a")
    assert sprite.deploy().returncode == 0
    _, before = sprite.packages()
    port = sprite.env["LIVE_PORT"]
    fails_live = (
        f"import base64\nimport os as o\nif o.environ['PORT'] == '{port}': raise SystemExit\n"
    )
    swap(sprite.repo / "game", "import base64\n", fails_live)
    sprite.new_lock("b")
    done = sprite.deploy()
    assert "The previous version is live again" in done.stdout
    assert (sprite.version(), sprite.packages()[1]) == (second, before)
    assert sprite.installs() == 2  # one for each version, none to go back


class Blocks(BaseHTTPRequestHandler):
    """Cloudflare when it takes a visitor for a bot."""

    def do_GET(self):
        self.send_response(403)
        self.send_header("cf-mitigated", "challenge")
        self.send_header("cf-ray", "abc-TXL")
        self.end_headers()

    def log_message(self, *args):
        pass


def test_a_failed_check_says_what_the_site_answered():
    def check(site):
        return subprocess.run(
            ["sh", ROOT / "scripts/check_site.sh", site],
            check=False,
            env={**os.environ, "CHECK_SECONDS": "0"},
            capture_output=True,
            text=True,
        )

    with ThreadingHTTPServer(("127.0.0.1", 0), Blocks) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        site = f"http://127.0.0.1:{server.server_port}"
        done = check(site)
        server.shutdown()
    assert done.returncode == 1
    assert f"{site}/health does not answer: curl 22, HTTP 403," in done.stdout
    assert 'cf-mitigated "challenge", cf-ray "abc-TXL"' in done.stdout
    assert "curl 7, HTTP 000" in check(f"http://127.0.0.1:{free_port()}").stdout
