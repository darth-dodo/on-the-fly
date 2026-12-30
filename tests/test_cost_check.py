"""The cost-check skill adds up right, gives nothing private away, and survives what is missing."""

import importlib.util
import json
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
import records

SKILL = Path(__file__).resolve().parents[1] / ".claude/skills/cost-check"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SKILL / f"{name}.py")
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check, on_sprite = load("cost_check"), load("on_sprite")

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
KEY = "11111111-2222-3333-4444-555555555555"
BAD = "22222222-2222-3333-4444-555555555555"
OPEN = "33333333-2222-3333-4444-555555555555"
ORDER = {
    "place": "secretcity",
    "loot": "any",
    "subject": "art",
    "mood": "noir",
    "players": "any",
    "who": "link",
}
BILL = {"today": 5.0, "month": 20.0, "limit": 50, "bought": 100, "used": 97.0}
SECRETS = (KEY, KEY[:8], BAD[:8], OPEN[:8], "secretcity", "sk-or-secret", "secret-title")


def logged(at, data):
    return {"at_ms": datetime.fromisoformat(f"{at}+00:00").timestamp() * 1000, "data": data}


LOG = [
    logged("2027-03-09 09:00:00", "started secret-title sk-or-secret"),
    logged("2027-03-10 08:04:00", f"2027-03-10T08:04:00+00:00 {KEY[:8]} solver cost 0.02\n"),
    logged("2027-03-10 08:05:00", f"{KEY[:8]} pictures: city-secretcity: $0.0100, total $0.2\ntitle: $0.0300, total $0.23"),
]  # fmt: skip


@pytest.fixture
def cases(tmp_path):
    """One story passed and one did not, both today, and a third is being written."""
    (tmp_path / "cases").mkdir()
    (tmp_path / ".art").mkdir()
    (tmp_path / ".art/spend.json").write_text("0.5")
    for case_id in (KEY, BAD, OPEN):
        records.begin(tmp_path / "cases", case_id, ORDER)
    with sqlite3.connect(tmp_path / "cases/attempts.db") as db:
        for case_id, hour, result in ((KEY, "08", "done"), (BAD, "10", "unfair")):
            db.execute(
                "UPDATE attempts SET started = ?, ended = ?, result = ? WHERE id = ?",
                (f"2027-03-10 {hour}:00:00", f"2027-03-10 {hour}:10:00", result, case_id),
            )
        db.execute("UPDATE attempts SET started = '2027-03-10 11:50:00' WHERE id = ?", (OPEN,))
        db.executemany(
            "INSERT INTO calls (attempt, at, status, cost) VALUES (?, ?, 200, ?)",
            [
                (KEY, "2027-03-10 08:01:00", 0.5),
                (None, "2027-03-10 08:02:00", 0.1),  # while a story was written
                (BAD, "2027-03-10 10:01:00", 0.3),
                (None, "2027-03-10 09:00:00", 2.0),  # while none was
                (OPEN, "2027-03-10 11:55:00", 0.7),
                (KEY, "2027-03-10 08:03:00", None),
            ],
        )
        db.execute(
            "INSERT INTO steps VALUES (?, '2027-03-10 08:03:30', 'repair', 'small call $0.0400')",
            (KEY,),
        )
        db.execute("INSERT INTO steps VALUES (?, '2027-03-10 10:03:30', 'repair', 'nod')", (BAD,))
    return tmp_path / "cases"


def shown(sprite, bill=BILL, server=None, missing=()):
    data = check.figures(sprite, bill, server, list(missing), NOW)
    return data, "\n".join(check.text(data)), check.stats.page(data, SKILL / "page.html")


def test_a_story_costs_what_the_rejected_ones_cost_too(cases):
    before = (cases / "attempts.db").read_bytes()
    data, text, _ = shown(on_sprite.collect(cases, lambda: LOG))
    assert (cases / "attempts.db").read_bytes() == before
    # nod 0.5 + 0.1 + 0.3 and the repair 0.04, then the second AI 0.02 and pictures 0.04. The open story waits.
    assert data["story"] == pytest.approx(1.0)
    assert data["attempt"] == pytest.approx(0.5)
    assert "a small sample, under 20 attempts" in text
    assert "50%, 1 of 2" in text


def test_the_cap_with_the_fewest_stories_left_is_first(cases):
    data, text, _ = shown(on_sprite.collect(cases, lambda: LOG), server={"spent": 4.9, "limit": 5})
    assert [cap["name"] for cap in data["caps"]] == [
        "OpenRouter credit",
        "OpenRouter key",
        "Fly server",
        "Pictures",
    ]
    assert data["first"]["name"] == "OpenRouter credit"
    assert data["first"]["covers"] == pytest.approx(3)
    assert "Fly server        $  4.90   98% of $5.00 (estimated" in text


def test_what_the_records_miss_is_shown_and_the_days_add_up_to_the_bill(cases):
    data, text, _ = shown(on_sprite.collect(cases, lambda: LOG))
    unknown = {day: cost for day, kind, cost in data["days"] if kind == "unknown"}
    assert unknown == {"": pytest.approx(15), "2027-03-10": pytest.approx(1.3)}
    assert sum(cost for *_, cost in data["days"]) == pytest.approx(BILL["month"])
    assert "On the bill, but not in our records  $16.30" in text


def test_a_bill_that_lags_behind_is_told(cases):
    late = {**BILL, "today": 1.0, "month": 1.0}
    data, text, _ = shown(on_sprite.collect(cases, lambda: LOG), late)
    assert not [one for one in data["days"] if one[1] == "unknown"]
    assert "Our records hold $2.70 more than the bill" in text


@pytest.mark.parametrize("today", [1.0, 19.5])
def test_only_the_records_are_compared_with_the_bill(cases, today):
    """Today can lag behind, or the earlier days, while the month holds much more than the records."""
    with sqlite3.connect(cases / "attempts.db") as db:
        db.execute("INSERT INTO calls (at, cost) VALUES ('2027-03-09 10:00:00', 3)")
    data, text, _ = shown(on_sprite.collect(cases, lambda: LOG), {**BILL, "today": today})
    assert data["over"] == 0
    assert "more than the bill" not in text
    assert sum(cost for *_, cost in data["days"]) == pytest.approx(BILL["month"])
    assert all(cost > 0 for *_, cost in data["days"])


@pytest.mark.parametrize(("spent", "told"), [(3.7, False), (3.8, True)])
def test_a_nearly_full_server_is_told_next_to_the_first_cap(cases, spent, told):
    sprite = on_sprite.collect(cases, lambda: LOG)
    data, text, _ = shown(sprite, server={"spent": spent, "limit": 5})
    assert ("Of the caps counted in stories, OpenRouter credit runs out first" in text) != told
    assert "OpenRouter credit pays for about 3 more stories" in text
    assert (data["server"] is not None) == told
    assert ("The server is at 76% of its cap" in text) == told


def test_no_cap_is_called_first_without_the_bill(cases):
    data, *_ = shown(on_sprite.collect(cases, lambda: LOG), bill=None)
    assert data["first"] is None


def test_a_log_without_a_passed_story_is_said_to_be_missing(cases):
    """Its costs cannot be divided by the stories, so they must not be said to be counted."""
    log = [logged("2027-03-10 10:05:00", f"2027-03-10T10:05:00+00:00 {BAD[:8]} solver cost 0.02")]
    data, text, _ = shown(on_sprite.collect(cases, lambda: log))
    assert data["story"] == pytest.approx(0.94)
    assert data["log"] is None
    assert "without the second AI and pictures" in text


def test_a_story_being_written_is_not_in_the_cost_yet(cases):
    with sqlite3.connect(cases / "attempts.db") as db:
        db.execute("INSERT INTO calls (at, cost) VALUES ('2027-03-10 11:56:00', 0.6)")
        db.execute(
            "INSERT INTO steps VALUES (?, '2027-03-10 11:57:00', 'repair', 'small call $0.3000')",
            (OPEN,),
        )
    line = f"2027-03-10T11:58:00+00:00 {OPEN[:8]} solver cost 0.4"
    sprite = on_sprite.collect(cases, lambda: [*LOG, logged("2027-03-10 11:58:00", line)])
    assert shown(sprite)[0]["story"] == pytest.approx(1.0)
    assert sum(cost for *_, cost in sprite["days"]) == pytest.approx(3.7 + 0.6 + 0.3 + 0.4)


def test_last_month_is_not_in_this_months_days(cases):
    with sqlite3.connect(cases / "attempts.db") as db:
        db.execute("INSERT INTO calls (at, cost) VALUES ('2027-02-28 10:00:00', 9)")
    data, *_ = shown(on_sprite.collect(cases, lambda: LOG))
    assert sum(cost for *_, cost in data["days"]) == pytest.approx(BILL["month"])


def test_nothing_private_leaves_the_sprite(cases):
    sprite = on_sprite.collect(cases, lambda: LOG)
    _, text, page = shown(sprite)
    for secret in SECRETS:
        assert secret not in json.dumps(sprite) + text + page
    for word in ("http:", "https:", "src=", '"DATA"'):
        assert word not in page


@pytest.mark.parametrize(
    ("table", "story"), [("attempts", None), ("calls", None), ("steps", pytest.approx(0.96))]
)
def test_a_missing_table_only_takes_its_own_figures_away(cases, table, story):
    with sqlite3.connect(cases / "attempts.db") as db:
        db.execute(f"DROP TABLE {table}")
    sprite = on_sprite.collect(cases, lambda: LOG)
    assert "(OperationalError)" in sprite["missing"][0]
    data, text, _ = shown(sprite, missing=sprite["missing"])
    assert data["story"] == story
    assert (data["first"] is None) == (story is None)  # without it, only some caps can be compared
    assert sprite["missing"][0] in text
    assert "OpenRouter credit" in text
    assert "Pictures" in text


def test_no_database_and_no_log(tmp_path):
    def broken():
        raise OSError(f"/cases/{KEY}.json sk-or-secret")

    sprite = on_sprite.collect(tmp_path / "cases", broken)
    data, text, page = shown(sprite, missing=sprite["missing"])
    assert "the live log (OSError)" in data["missing"]
    assert data["story"] is None
    assert "AI cost per playable story  not known" in text
    for secret in SECRETS:
        assert secret not in text + page


def test_empty_tables_and_nothing_at_all(tmp_path):
    with records.opened(tmp_path):
        pass
    sprite = on_sprite.collect(tmp_path, list)
    assert sprite["missing"] == ["the pictures' total (FileNotFoundError)"]
    for each in (sprite, None):
        data, text, _ = shown(each, bill=None)
        assert data["caps"] == []
        assert data["first"] is None
        assert "AI cost per playable story  not known" in text


@pytest.mark.parametrize(("options", "pages"), [([], 1), (["--no-page"], 0)])
def test_a_failing_source_never_prints_its_error(tmp_path, options, pages):
    """A pretend fly that fails with a secret, and a browser that does nothing."""
    fly = tmp_path / "fly"
    fly.write_text(f"#!/bin/sh\necho {KEY} sk-or-secret\necho {KEY} sk-or-secret >&2\nexit 1\n")
    fly.chmod(0o755)
    done = subprocess.run(
        [sys.executable, str(SKILL / "cost_check.py"), *options],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": f"{tmp_path}:/usr/bin:/bin", "TMPDIR": str(tmp_path), "BROWSER": "true"},
    )
    assert done.returncode == 0, done.stderr
    assert (
        "Could not be read: the records (SystemExit), OpenRouter (CalledProcessError)"
        in done.stdout
    )
    made = [page.read_text() for page in tmp_path.glob("cost-check-*/cost-check.html")]
    assert len(made) == pages
    for secret in SECRETS:
        assert secret not in done.stdout + done.stderr + "".join(made)


@pytest.mark.parametrize("script", ["cost-check/on_sprite.py", "story-stats/stats.py"])
def test_the_half_for_the_sprite_runs_without_a_file(cases, script):
    """It is sent there over stdin, where it has no name and no neighbours."""
    done = subprocess.run(
        [sys.executable, "-", str(cases)],
        input=(SKILL.parent / script).read_text(),
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(Path(records.__file__).parent)},
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["attempts" if "sprite" in script else "orders"]
