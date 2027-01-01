"""Runs the real deploy of the Worker against a pretend Cloudflare: one server, and stand-ins for wrangler and npm."""

import json
import os
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
PAGES = (
    "/",
    "/health",
    "/how",
    "/privacy",
    "/whats-new",
    "/suspects",
    "/flynn",
    "/postcards",
    "/take-home",
    "/story",
)

# The Worker that is live is a line in the file "live": its version and its tag.
NPX = """#!/bin/sh
echo "$2 $3" >> "$CLOUD/calls"
case "$2 $3" in
  "deployments status") echo "{\\"versions\\": [{\\"version_id\\": \\"$(cut -d' ' -f1 "$CLOUD/live")\\"}]}" ;;
  "versions view") echo "{\\"annotations\\": {\\"workers/tag\\": \\"$(cut -d' ' -f2 "$CLOUD/live")\\"}}" ;;
  "secret list") cat "$CLOUD/secrets" ;;
  "deploy --tag") [ "$WRANGLER" != fails ] || exit 1
    echo "new $4" > "$CLOUD/live"
    cp ../game/assets/share.jpg "$CLOUD/share.jpg" ;;
  "rollback old") echo "old " > "$CLOUD/live" ;;
  *) echo "unknown: $*"; exit 2 ;;
esac
"""


class Cloudflare(BaseHTTPRequestHandler):
    """The Sprite, onthefly.cc and its address without https, told apart by the first part of the path."""

    def do_GET(self):
        cloud = self.server.cloud
        where, path = self.path[1:].split("/", 1)
        path = "/" + path.split("?")[0]
        headers, body = {}, b'{"id": 1}'
        broken = "new" in (cloud / "live").read_text() and self.server.new_is_broken
        if where == "sprite":
            status, body = 200, json.dumps({"status": "ok", "commit": self.server.commit}).encode()
        elif where == "plain":
            status, headers = 301, {"Location": f"{self.server.site}{path}"}
        elif self.server.down or broken:
            status = 500
        elif self.server.challenges and (path in PAGES or path.startswith("/api/")):
            status, headers = 403, {"cf-mitigated": "challenge"}
        elif path == "/assets/share.jpg":
            status, body = 200, (cloud / "share.jpg").read_bytes()
        else:
            status = 404 if "no-such" in path else 200
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


class Deploy:
    def __init__(self, tmp, server):
        self.server, self.cloud, self.repo = server, tmp / "cloud", tmp / "repo"
        tools = tmp / "tools"
        for folder in (
            self.cloud,
            tools,
            self.repo / "scripts",
            self.repo / "cloudflare",
            self.repo / "game/assets",
        ):
            folder.mkdir(parents=True)
        for name, text in {"npx": NPX, "npm": "#!/bin/sh\n", "sleep": "#!/bin/sh\n"}.items():
            (tools / name).write_text(text)
            (tools / name).chmod(0o755)
        for name in ("deploy_worker.sh", "check_site.sh"):
            shutil.copy(ROOT / "scripts" / name, self.repo / "scripts")
        (self.cloud / "live").write_text("old \n")
        (self.cloud / "share.jpg").write_text("old picture")
        (self.cloud / "secrets").write_text('[{"name": "WORKER_SECRET"}]')
        here = f"http://127.0.0.1:{server.server_port}"
        server.cloud, server.site = self.cloud, f"{here}/site"
        server.down = server.new_is_broken = server.challenges = False
        self.env = {
            **{k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "CLOUDFLARE_"))},
            "PATH": f"{tools}:{os.environ['PATH']}",
            "CLOUD": str(self.cloud),
            "SPRITE_SITE": f"{here}/sprite",
            "SITE": server.site,
            "PLAIN_SITE": f"{here}/plain",
            "CHECK_SECONDS": "0",
            "CI": "true",
            "CLOUDFLARE_API_TOKEN": "x",
            "WRANGLER": "works",
        }
        self.git("init", "-q", "-b", "main")
        self.commit("game/assets/share.jpg", "new picture")

    def git(self, *args):
        who = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
        return subprocess.run(
            ["git", *who, *args],
            cwd=self.repo,
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def commit(self, file, text):
        """Commits a file. The game itself is live at once."""
        (self.repo / file).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "version")
        self.server.commit = self.git("rev-parse", "HEAD")

    def run(self, **env):
        (self.cloud / "calls").write_text("")
        done = subprocess.run(
            ["sh", "scripts/deploy_worker.sh"],
            cwd=self.repo,
            env={**self.env, **env},
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        return done.returncode, done.stdout + done.stderr

    def live(self):
        return (self.cloud / "live").read_text().split()[0]

    def deploys(self):
        return (self.cloud / "calls").read_text().count("deploy --tag")


@pytest.fixture
def worker(tmp_path):
    with ThreadingHTTPServer(("127.0.0.1", 0), Cloudflare) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield Deploy(tmp_path, server)
        server.shutdown()


@pytest.mark.parametrize("challenges", [False, True])
def test_a_merge_puts_the_worker_live_and_the_next_one_without_changes_does_not(worker, challenges):
    worker.server.challenges = challenges  # as Cloudflare does with GitHub's machines
    code, said = worker.run()
    assert (code, worker.live(), worker.deploys()) == (0, "new", 1), said
    assert ("only files are checked" in said) == challenges
    worker.commit("game/server.py", "other code")
    code, said = worker.run()
    assert (code, worker.deploys()) == (0, 0), said
    assert "stays as it is" in said
    worker.commit("cloudflare/worker.mjs", "other code")
    assert worker.run()[0] == 0
    assert worker.deploys() == 1


@pytest.mark.parametrize("challenges", [False, True])
def test_a_worker_that_breaks_the_site_is_taken_back(worker, challenges):
    worker.server.challenges, worker.server.new_is_broken = challenges, True
    code, said = worker.run()
    assert (code, worker.live(), worker.deploys()) == (1, "old", 1), said
    assert "going back to old" in said
    assert "DOES NOT WORK" not in said


def test_a_deploy_that_fails_halfway_goes_back(worker):
    code, said = worker.run(WRANGLER="fails")
    assert (code, worker.live()) == (1, "old"), said
    assert "rollback old" in (worker.cloud / "calls").read_text()


@pytest.mark.parametrize(
    ("trouble", "code", "says"),
    [
        ("no token", 0, "CLOUDFLARE_API_TOKEN is missing"),
        ("no secret", 1, "has no WORKER_SECRET"),
        ("site is down", 1, "does not work already"),
        ("newer game", 0, "The Worker was not changed"),
        ("older game", 1, "The Worker was not changed"),
    ],
)
def test_nothing_is_deployed_when_something_is_wrong_before(worker, trouble, code, says):
    env = {}
    if trouble == "no token":
        env["CLOUDFLARE_API_TOKEN"] = ""
    elif trouble == "no secret":
        (worker.cloud / "secrets").write_text("[]")
    elif trouble == "site is down":
        worker.server.down = True
    else:
        first = worker.server.commit
        worker.commit("game/server.py", "newer")
        if trouble == "newer game":
            worker.git("checkout", "-q", first)
        else:
            worker.server.commit = first
    done, said = worker.run(**env)
    assert (done, worker.live(), worker.deploys()) == (code, "old", 0), said
    assert says in said
