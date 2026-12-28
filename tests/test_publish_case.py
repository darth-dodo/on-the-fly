"""The scripts of the publish-case skill must not show the id of a private case: it is the key."""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1] / ".claude/skills/publish-case/case.py"
spec = importlib.util.spec_from_file_location("publish_case", SKILL)
assert spec
assert spec.loader
case = importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)

KEY = "11111111-2222-3333-4444-555555555555"
CASE = {"id": KEY, "title": "A", "cities": [], "suspects": [], "thief": "x", "order": {}}


def test_an_error_of_the_sprite_hides_the_key(monkeypatch):
    failed = subprocess.CompletedProcess([], 1, "", f"cannot run publish.py {KEY}")
    monkeypatch.setattr(case, "run_there", lambda *_: failed)
    with pytest.raises(SystemExit) as stop:
        case.on_sprite("python3", "publish.py", KEY)
    assert KEY not in str(stop.value)


def test_a_sprite_that_does_not_answer_hides_the_key(monkeypatch):
    def slow(command, _):
        raise subprocess.TimeoutExpired(command, 60)

    monkeypatch.setattr(case, "run_there", slow)
    with pytest.raises(SystemExit) as stop:
        case.on_sprite("python3", "publish.py", KEY)
    assert KEY not in str(stop.value)
    assert stop.value.__suppress_context__


def test_the_key_is_never_saved_in_the_repo():
    folder = case.ROOT / "never"
    with pytest.raises(SystemExit, match="outside the repo"):
        case.collect(CASE, folder, "")
    assert not folder.exists()


def test_only_the_checked_case_is_published(monkeypatch, tmp_path):
    (tmp_path / "case.json").write_text(json.dumps(CASE))
    monkeypatch.setattr(case, "on_sprite", lambda *_: pytest.fail("published"))
    for live in ([], [{**CASE, "thief": "y"}], [{**CASE, "id": "other"}]):
        monkeypatch.setattr(case, "ordered", lambda live=live: live)
        with pytest.raises(SystemExit, match="not the case that was checked"):
            case.publish(tmp_path, undo=False)


def test_a_fact_is_shown_with_its_sentence():
    text = "The park is large and green. It opened in 1848 as the first public park. Dogs are welcome here."
    assert "1848" in case.closest("The park opened in 1848.", text)[0]
