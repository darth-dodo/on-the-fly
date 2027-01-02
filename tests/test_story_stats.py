"""The story-stats skill counts right, and never gives a private story away."""

import importlib.util
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
import records
from onthefly.fairness import invented

SKILL = Path(__file__).resolve().parents[1] / ".claude/skills/story-stats/stats.py"
spec = importlib.util.spec_from_file_location("story_stats", SKILL)
assert spec
assert spec.loader
stats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stats)

KEY = "11111111-2222-3333-4444-555555555555"
GONE = "99999999-2222-3333-4444-555555555555"
ORDER = {
    "place": "berlin",
    "loot": "any",
    "subject": "art",
    "mood": "noir",
    "players": "friends",
    "who": "link",
}


@pytest.fixture
def data(tmp_path):
    def save(case_id, title, order):
        c = {"title": title, "order": order, "cities": [{"id": "secretcity"}]}
        if case_id == KEY:
            c["made"] = 1798451990123  # 2026-12-28 09:59:50 UTC
        (tmp_path / f"{case_id}.json").write_text(json.dumps(c))

    save(KEY, "Secret Title", ORDER)
    save("1798369295620", "Open Title", {**ORDER, "who": "public"})
    for case_id in (KEY, GONE):
        records.begin(tmp_path, case_id, ORDER)
        records.end(tmp_path, case_id, "done")
        records.play(tmp_path, case_id, "started")
    for what in ("started", "stop2", "started", "won", "started", "gaveUp"):
        records.play(tmp_path, "1798369295620", what)
    records.play(tmp_path, KEY, "timeout")
    with records.opened(tmp_path) as db:
        db.executemany(
            "INSERT INTO moments VALUES (?, ?, ?)",
            [
                (GONE, "opened", "2026-12-28 12:00"),
                (KEY, "opened", "2026-12-28 12:01"),
                (KEY, "opened", "2026-12-29 07:30"),
                (KEY, "started", "2027-01-05 07:31"),
            ],
        )
    before = (tmp_path / "attempts.db").read_bytes()
    data = stats.collect(tmp_path)
    assert (tmp_path / "attempts.db").read_bytes() == before
    return data


@pytest.fixture
def report(data):
    return "\n".join(stats.text(data))


def test_a_private_story_is_counted_but_not_given_away(report):
    assert "Private stories: 1 saved, 1 started: 1 out of time" in report
    assert "berlin, any, art, noir, friends" in report
    for secret in ("Secret", "secretcity", KEY, KEY[:8], GONE[:8]):
        assert secret not in report


def test_public_plays_are_told_by_title(report):
    assert (
        "Open Title: 3 started: 1 won, 1 given up, 1 without an ending (1 reached stop 2)" in report
    )
    assert "The Heavy Luggage Affair: not played yet" in report


def test_it_tells_when_a_story_was_created_and_opened(data, report):
    assert "Openings are counted since 2026-12-28 12:00 UTC" in report
    private = "created 2026-12-28 09:59 UTC, first opened 2026-12-28 12:01 UTC, last opened 2026-12-29 07:30 UTC"
    assert private in report
    # The first cases used their time as id. The page gets the minute, because the whole number is the id.
    assert "created 2026-12-27 11:01 UTC, no opening counted" in report
    assert "1798369295620" not in report + stats.page(data)
    assert "created: not known, no opening counted" in report  # built in


def test_records_from_before_the_openings_can_be_read(tmp_path):
    records.begin(tmp_path, KEY, ORDER)
    with sqlite3.connect(tmp_path / "attempts.db") as db:
        db.execute("DROP TABLE moments")
    assert "Openings are not counted yet" in "\n".join(stats.text(stats.collect(tmp_path)))


def test_orders_from_before_who_plays_can_be_read(tmp_path):
    records.begin(tmp_path, KEY, ORDER)
    old = {key: ORDER[key] for key in ("place", "loot", "subject", "mood", "who")}
    (tmp_path / f"{KEY}.json").write_text(json.dumps({"title": "Secret Title", "order": old}))
    with sqlite3.connect(tmp_path / "attempts.db") as db:
        db.execute("ALTER TABLE attempts DROP COLUMN players")
    data = stats.collect(tmp_path)
    assert data["private"][0]["chosen"] == "berlin, any, art, noir, any"
    assert data["orders"][0]["chosen"] == "berlin, any, art, noir, any"
    assert data["orders"][0]["result"] == "not finished"


def test_deleted_stories_still_count(report):
    assert "1 finished stories were deleted since" in report
    assert "Plays of deleted stories: 1 started: 1 without an ending" in report


def test_it_knows_every_word_the_game_counts():
    assert {"started", *stats.ENDINGS, *stats.MORE} == set(records.PLAYS)


def test_an_error_hides_the_id(tmp_path):
    records.begin(tmp_path, KEY, ORDER)
    (tmp_path / f"{KEY}.json").symlink_to(tmp_path / "gone")
    done = subprocess.run(
        [sys.executable, str(SKILL), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
        env={"PYTHONPATH": str(Path(records.__file__).parent)},
    )
    assert done.returncode == 1
    assert "FileNotFoundError" in done.stderr
    assert KEY not in done.stdout + done.stderr


def test_a_hidden_story_is_marked(tmp_path):
    (tmp_path / "open.json").write_text(json.dumps({"title": "Open Title"}))
    records.begin(tmp_path, KEY, ORDER)
    with sqlite3.connect(tmp_path / "cases.db") as db:
        db.execute("CREATE TABLE hidden (id TEXT)")
        db.execute("INSERT INTO hidden VALUES ('open')")
    assert "Open Title (hidden): not played yet" in "\n".join(stats.text(stats.collect(tmp_path)))


def test_the_page_shows_every_ending_apart(data):
    page = stats.page(data)
    for word, name in stats.ENDINGS.items():
        assert f'["{word}", ' in page
        assert f'"{name}"]' in page
        assert f's.n("{word}")' in page


def test_the_page_gives_nothing_away_and_loads_nothing(data):
    page = stats.page(data)
    assert "Open Title" in page
    assert '"DATA"' not in page
    for secret in ("Secret", "secretcity", KEY, KEY[:8], GONE[:8], "http:", "https:", "src="):
        assert secret not in page


def test_a_title_cannot_end_the_script(data):
    data["public"][0]["title"] = "</script><img>"
    assert "</script><img>" not in stats.page(data)


def test_problems_are_told_by_kind_only(tmp_path):
    records.begin(tmp_path, KEY, ORDER)
    records.unfair_draft(
        tmp_path,
        KEY,
        [
            "Secretcity: X is a decoy, but a solver says it fits neither place clue.",
            "stopped: OSError",
        ],
    )
    data = stats.collect(tmp_path)
    assert data["problems"] == [("solver: fits neither place clue", 1)]


def test_a_stop_in_the_wrong_world_is_not_named(tmp_path):
    stop = {"id": "a", "name": "Secretcity", "country": "Secretland", "flights": []}
    problems = invented.misplaced({"invented": "Secretland", "cities": [stop]})
    assert "Secretcity" in problems[0]
    records.begin(tmp_path, KEY, ORDER)
    records.unfair_draft(tmp_path, KEY, problems)
    data = stats.collect(tmp_path)
    assert ("The stops or routes", 1) in data["problems"]
    assert '"The stops or routes": "' in stats.page(data)  # in plain words
    assert "Secret" not in "\n".join(stats.text(data)) + stats.page(data)


def test_it_shows_whether_a_warning_helped(tmp_path):
    problem = "Secretcity: X is a decoy, but a solver says it fits neither place clue."
    kind = records.kind(problem)
    for case_id, warned in ((KEY, [kind]), (GONE, [])):
        records.begin(tmp_path, case_id, ORDER)
        records.written_with(tmp_path, case_id, "abc1234", b"1", warned)
        records.end(tmp_path, case_id, "done")
    records.unfair_draft(tmp_path, GONE, [problem])
    records.play(tmp_path, GONE, "started")
    data = stats.collect(tmp_path)
    report = "\n".join(stats.text(data))
    # Deleted stories belong to the orders above, not to the list of warnings.
    assert report.index("Plays of deleted stories") < report.index(f"  0 of 1, 1 of 1: {kind}")
    assert "Secretcity" not in json.dumps(data["warnings"])


def test_records_from_before_the_warnings_can_be_read(tmp_path):
    records.begin(tmp_path, KEY, ORDER)
    with sqlite3.connect(tmp_path / "attempts.db") as db:
        db.execute("ALTER TABLE attempts DROP COLUMN advice")
    assert stats.collect(tmp_path)["warnings"] == []


def test_only_players_since_the_launch_are_counted(tmp_path):
    for case_id, ours, started in (
        (KEY, False, "2027-01-02 00:00:00"),
        (GONE, True, "2027-01-03 10:00:00"),
        ("old", False, "2027-01-01 23:59:59"),
        ("older", False, "2026-12-30 12:00:00"),
    ):
        records.begin(tmp_path, case_id, ORDER, ours)
        (tmp_path / f"{case_id}.json").write_text(json.dumps({"title": "Secret", "order": ORDER}))
        with records.opened(tmp_path) as db:
            db.execute("UPDATE attempts SET started = ? WHERE id = ?", (started, case_id))
    with records.opened(tmp_path) as db:
        db.executemany(
            "INSERT INTO plays VALUES (?, ?, 'started', ?)",
            [
                ("old", "2027-01-01", 7),
                ("old", "2027-01-02", 2),
                (KEY, "2027-01-02", 1),
                ("older", "2026-12-31", 4),
            ],
        )
        db.execute("INSERT INTO moments VALUES ('old', 'opened', '2027-01-01 10:00')")

    data = stats.collect(tmp_path, stats.LAUNCH)
    assert [one["started"] for one in data["orders"]] == ["2027-01-02 00:00:00"]
    # An older story that somebody plays now is still a play. One that nobody does is left out.
    chosen = "berlin, any, art, noir, friends"
    assert [(one["chosen"], one["plays"]["started"]) for one in data["private"]] == [
        (f"{chosen} (ordered before the launch)", 2),
        (chosen, 1),
    ]
    assert data["openings_since"] is None
    report = "\n".join(stats.text(data))
    assert "Left out: 11 chases and 2 orders from before, and 1 orders of our own since" in report
    assert "Orders since the launch: 1" in report

    everything = stats.collect(tmp_path)
    assert len(everything["orders"]) == len(everything["private"]) == 4
    assert sum(one["plays"].get("started", 0) for one in everything["private"]) == 14
    assert f"{chosen} (our own order)" in [one["chosen"] for one in everything["private"]]


def test_orders_from_before_ours_were_marked_can_be_read(tmp_path):
    records.begin(tmp_path, KEY, ORDER)
    with sqlite3.connect(tmp_path / "attempts.db") as db:
        db.execute("ALTER TABLE attempts DROP COLUMN ours")
    assert len(stats.collect(tmp_path, stats.LAUNCH)["orders"]) == 1
