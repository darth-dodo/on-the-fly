"""Runs the scheduled check with a stand-in for gh, so no real issue is touched."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from test_deploy import free_port

ROOT = Path(__file__).parent.parent
# Remembers whether an issue is open in the file "open", and every other command in "log".
GH = """#!/bin/sh
cd "$(dirname "$0")"
[ ! -e broken ] || exit 1
case $2 in
  list) cat open 2>/dev/null; exit 0 ;;
  create) echo 7 > open ;;
  close) rm open ;;
esac
echo "$@" >> log
"""


@pytest.fixture
def watch(tmp_path):
    for name, text in {"gh": GH, "sleep": "#!/bin/sh\n"}.items():
        (tmp_path / name).write_text(text)
        (tmp_path / name).chmod(0o755)

    def run(site):
        done = subprocess.run(
            ["sh", ROOT / "scripts/watch_site.sh"],
            env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "SITE": site},
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        log = tmp_path / "log"
        said = log.read_text() if log.exists() else ""
        log.unlink(missing_ok=True)
        return done.returncode, said

    run.folder = tmp_path
    return run


@pytest.fixture
def site():
    port = free_port()
    env = {**os.environ, "HOST": "127.0.0.1", "PORT": str(port)}
    server = subprocess.Popen(
        [sys.executable, ROOT / "prototype/server.py"], env=env, stdout=subprocess.DEVNULL
    )
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.05)
    yield f"http://localhost:{port}"
    server.kill()
    server.wait()


def test_an_outage_has_one_issue_from_start_to_finish(watch, site):
    down = f"http://localhost:{free_port()}"
    assert watch(site) == (0, "")

    code, said = watch(down)
    assert code == 1
    assert said.startswith(
        "issue create --title Scheduled check: the live site is down --label bug"
    )
    assert f"{down}/health does not answer" in said

    code, said = watch(down)
    assert code == 1
    assert said.startswith("issue comment 7 --body Still down.")
    assert "create" not in said

    code, said = watch(site)
    assert code == 0
    assert said.startswith("issue close 7 --comment The site works again.")
    assert watch(site) == (0, "")


def test_nothing_is_opened_when_github_cannot_be_asked(watch):
    (watch.folder / "broken").touch()
    code, said = watch(f"http://localhost:{free_port()}")
    assert (code != 0, said) == (True, "")
