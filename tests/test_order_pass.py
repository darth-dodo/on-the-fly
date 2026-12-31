"""The skill that replaces the pass for orders, with a Sprite that is only a folder."""

import os
import re
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / ".claude/skills/order-pass/order_pass.sh"
LINK = re.compile(r"https://onthefly\.cc/story#pass=([0-9a-f]{64})")


@pytest.fixture
def run(tmp_path):
    """Runs the script. `fly` runs its command here, and `pbcopy` writes to a file."""
    tools = tmp_path / "bin"
    tools.mkdir()
    (tmp_path / "sprite").mkdir()

    def tool(name, text):
        (tools / name).write_text("#!/bin/sh\n" + text)
        (tools / name).chmod(0o755)

    tool("fly", 'while [ "$1" != -- ]; do shift; done; shift; exec "$@"\n')
    tool("pbcopy", f"cat > '{tmp_path}/clipboard'\n")

    def script(*words, fly=None, path=f"{tools}:{os.environ['PATH']}"):
        if fly:
            tool("fly", fly)
        env = {"PATH": path, "SPRITE_HOME": str(tmp_path / "sprite")}
        return subprocess.run(
            ["/bin/sh", str(SCRIPT), *words], env=env, capture_output=True, text=True, check=False
        )

    return script


@pytest.fixture
def saved(tmp_path):
    return tmp_path / "sprite" / "order-pass"


def test_a_new_pass_replaces_the_old_one_and_only_the_clipboard_gets_it(run, saved, tmp_path):
    saved.write_text("the old pass\n")
    done = run("new")
    assert done.returncode == 0, done.stderr
    value = saved.read_text().strip()
    assert LINK.fullmatch((tmp_path / "clipboard").read_text())[1] == value
    assert value not in done.stdout + done.stderr
    assert saved.stat().st_mode & 0o777 == 0o600
    assert list(saved.parent.iterdir()) == [saved]


def test_the_link_of_the_same_pass_can_be_had_again(run, saved):
    run("new")
    before = saved.read_text()
    done = run("link", "--show")
    assert LINK.search(done.stdout)[1] == before.strip()
    assert saved.read_text() == before


def test_without_a_pass_there_is_no_link(run, saved):
    done = run("link", "--show")
    assert done.returncode == 1
    assert not LINK.search(done.stdout)
    assert not saved.exists()


def test_the_pass_can_end_without_a_new_one(run, saved):
    run("new")
    assert run("end").returncode == 0
    assert not saved.exists()


@pytest.mark.parametrize("words", [(), ("--show",), ("renew",), ("new", "--shwo")])
def test_a_word_it_does_not_know_changes_nothing(run, saved, words):
    saved.write_text("the old pass\n")
    assert run(*words).returncode == 2
    assert saved.read_text() == "the old pass\n"


def test_nothing_changes_when_there_is_no_clipboard(run, saved):
    saved.write_text("the old pass\n")
    done = run("new", path="/nowhere")
    assert done.returncode == 1
    assert "--show" in done.stderr
    assert saved.read_text() == "the old pass\n"


@pytest.mark.parametrize("words", [("new",), ("link",), ("end",)])
def test_a_failed_connection_is_no_success(run, tmp_path, words):
    done = run(*words, fly="echo not logged in >&2; exit 1\n")
    assert done.returncode == 1
    assert "not logged in" in done.stderr
    assert not (tmp_path / "clipboard").exists()


def test_a_pass_that_could_not_be_made_leaves_the_old_one(run, saved, tmp_path):
    saved.write_text("the old pass\n")
    (tmp_path / "bin" / "openssl").write_text("#!/bin/sh\necho short\n")
    (tmp_path / "bin" / "openssl").chmod(0o755)
    assert run("new").returncode == 1
    assert saved.read_text() == "the old pass\n"
