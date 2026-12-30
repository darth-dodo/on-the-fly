"""The scripts of the Detective bureau report what matters, give no private case away and send nothing twice.

They run as their own processes, with stand-ins for fly, curl and the keychain. Only Slack is replaced in here."""

import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import deploys
import morning
import post
import pytest
import records
import shared

ROOT = Path(__file__).resolve().parents[1]
KEY = "11111111-2222-3333-4444-555555555555"
NEW, OLD = "a" * 40, "b" * 40
NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
ORDER = {"place": "secretcity", "loot": "any", "subject": "art", "mood": "noir", "players": "any", "who": "link"}  # fmt: skip
HOOK = "https://hooks.slack.com/services/T0/B0/verysecret"


@pytest.fixture(autouse=True)
def memory(tmp_path, monkeypatch):
    monkeypatch.setattr(shared, "MEMORY", tmp_path / "memory")
    return tmp_path / "memory"


@pytest.fixture
def cases(tmp_path):
    """Two orders of a trial that ended, one of them passed, both private."""
    folder = tmp_path / "cases"
    folder.mkdir()
    for number, result in enumerate(("done", "unfair")):
        case_id = f"{number}{KEY[1:]}"
        records.begin(folder, case_id, ORDER)
        records.take_turn(folder, case_id, "aaaa1111", "bbbb2222")
        if result == "unfair":
            records.unfair_draft(
                folder, case_id, [f"solver: secret-title gives the next stop away {KEY}"]
            )
        records.end(folder, case_id, result)
    return folder


def numbers(cases, monkeypatch, day="2027-03-10", broken=()):
    def output(*command, **_):
        if command[0] in broken:
            raise subprocess.CalledProcessError(1, command, output=f"{KEY} sk-or-secret")
        if command[0] == "fly":
            assert command[-2:] == ("python3", "/home/sprite/on-the-fly/game/records.py")
            return "\n".join(records.report(cases))
        assert command[-1] == "--no-page"
        return (
            "On the Fly, March 2027 so far (UTC)\n\nAI cost per playable story  $0.62\n\nCaps\n"
            "  OpenRouter credit $ 90.00   90% of $100.00, covers about 16 more stories (measured)\n"
            "  Pictures          $  0.50   10% of $5.00, covers about 90 more stories (measured)\n"
            "\nAI spending this month by day\n  2027-03-09  $1.00"
        )

    monkeypatch.setattr(morning, "output", output)
    monkeypatch.setattr(morning, "site", lambda: ["The site works"])
    return "\n".join(morning.report(day))


def test_the_first_report_gives_totals_and_the_next_one_what_is_new(cases, monkeypatch):
    text = numbers(cases, monkeypatch)
    assert "No earlier report, so totals of all time:\n  1 passed, 1 failed (a small sample" in text
    assert text == numbers(cases, monkeypatch), "a second run on the same day says the same"
    records.begin(cases, "33333333-2222", ORDER)
    records.end(cases, "33333333-2222", "done")
    text = numbers(cases, monkeypatch, "2027-03-13")
    assert "Since the report of 2027-03-10:\n  1 passed, 0 failed" in text
    assert "All time: 2 passed, 1 failed" in text


def test_the_numbers_never_show_a_part_of_an_id_a_title_or_a_place(cases, monkeypatch):
    text = numbers(cases, monkeypatch)
    everything = "\n".join(records.report(cases))
    for secret in ("01111111", "secretcity", "aaaa1111"):
        assert secret in everything  # the records do show it
        assert secret not in text
    assert "secret-title" not in text
    assert not shared.CASE_ID.search(text)
    assert "old: 1 of 1 passed (a small sample, under 20 orders), 1 first drafts" in text
    assert "new: 0 of 1 passed" in text
    assert "all problems: 19 first drafts missing" in text
    assert "VERDICT" not in text


def test_a_verdict_of_a_trial_is_told():
    parts = {
        "3 attempts": [],
        "Trial of the brief bbbb2222 against aaaa1111": [
            "aaaa1111  12 of 25 passed, 20 first drafts  (berlin 25)",
            "bbbb2222  14 of 25 passed, 20 first drafts  (berlin 25)",
            "For each first draft, then the verdict. Only the number that was named before the trial decides",
            "  5.0   3.0  all problems: keep: clearly fewer",
        ],
    }
    text = "\n".join(morning.trial(parts))
    assert "all problems: keep: clearly fewer (old 5.0, new 3.0 for each first draft)" in text
    assert "VERDICT: there are enough orders" in text
    assert "small sample" not in text
    assert "berlin" not in text
    early = {"Trial of the brief b against a": ["Ended early: at most 2 of the first 8 orders with b can pass."]}  # fmt: skip
    assert "VERDICT: ended early" in "\n".join(morning.trial(early))
    assert list(morning.trial({"0 attempts": []})) == ["No trial of nod's brief"]


@pytest.mark.parametrize(("broken", "there"), [("fly", "$0.62"), (sys.executable, "1 passed")])
def test_a_source_that_fails_is_named_and_the_rest_counts(cases, monkeypatch, broken, there):
    text = numbers(cases, monkeypatch, broken=[broken])
    assert text.count("COULD NOT BE READ (CalledProcessError)") == 1
    assert there in text
    assert "The site works" in text
    assert "sk-or-secret" not in text


def test_only_a_cap_for_fewer_than_20_stories_is_close(cases, monkeypatch):
    text = numbers(cases, monkeypatch)
    assert "CLOSE: OpenRouter credit covers fewer than 20 more stories" in text
    assert "CLOSE: Pictures" not in text
    assert "2027-03-09" not in text  # the days are for the page


def test_the_continent_somebody_chose_stays_private(cases, monkeypatch):
    records.unfair_draft(cases, KEY, ["The player asked for a chase inside Oceania: X"])
    text = numbers(cases, monkeypatch)
    assert "1 The player asked for a chase" in text
    assert "Oceania" not in text


@pytest.mark.parametrize(
    ("code", "said"), [("0", "The site works"), ("1", "THE SITE DOES NOT WORK")]
)
def test_the_site_is_checked(tmp_path, monkeypatch, code, said):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/check_site.sh").write_text(f"exit {code}")
    monkeypatch.setattr(morning, "REPO", tmp_path)
    assert list(morning.site()) == [said]


def test_records_that_were_made_anew_give_totals(cases, monkeypatch, memory):
    memory.mkdir()
    (memory / "morning.json").write_text('{"2027-03-09": {"passed": 90, "failed": 80}}')
    assert "No earlier report, so totals of all time:" in numbers(cases, monkeypatch)


# Deploys


class World:
    """What GitHub, the site and its check say."""

    def __init__(self, monkeypatch):
        self.newest, self.age, self.live, self.works, self.asked = NEW, 60, NEW, True, []
        monkeypatch.setattr(deploys, "output", self.output)

    def output(self, *command, **_):
        self.asked.append(command[-1])
        if command[-1] == deploys.NEWEST and self.newest:
            date = f"{NOW - timedelta(minutes=self.age):%Y-%m-%dT%H:%M:%SZ}"
            return json.dumps({"sha": self.newest, "commit": {"committer": {"date": date}}})
        if command[-1].endswith("/health") and self.live:
            return json.dumps({"status": "ok", "commit": self.live})
        if command[:3] == ("sh", "scripts/check_site.sh", "https://onthefly.cc") and self.works:
            assert command[3] == self.newest  # it must be this version that works
            return ""
        raise subprocess.CalledProcessError(1, command)

    def look(self):
        self.asked.clear()
        word, said, state = deploys.look(shared.remembered("deploys"), NOW)
        shared.remember("deploys", state)
        return word, said


@pytest.fixture
def world(monkeypatch):
    return World(monkeypatch)


def test_a_good_deploy_is_quiet_and_then_the_site_is_left_alone(world):
    assert world.look() == ("QUIET", "aaaaaaa is live and the site works")
    assert world.look()[0] == "QUIET"
    assert world.asked == [deploys.NEWEST]


def test_a_new_merge_gets_45_minutes(world):
    world.live, world.age = OLD, 44
    assert world.look()[0] == "QUIET"
    assert world.asked == [deploys.NEWEST]
    world.age = 46
    word, said = world.look()
    assert word == "SEND"
    assert "main is at aaaaaaa, the site shows bbbbbbb. Next: the skill deploy-trouble" in said


def test_one_problem_is_sent_once_and_once_more_when_it_is_solved(world):
    world.live = OLD
    assert world.look()[0] == "SEND"
    assert world.look()[0] == "SEND", "it was not sent yet, so it is not forgotten"
    deploys.confirm("something else, for example the briefing")
    assert world.look()[0] == "SEND"
    deploys.confirm("The newest version aaaaaaa is not live")
    assert world.look()[0] == "QUIET"
    world.live = NEW
    word, said = world.look()
    assert (word, said) == ("SEND", "Solved: aaaaaaa is live and the site works")
    deploys.confirm(said)
    assert world.look()[0] == "QUIET"
    assert world.asked == [deploys.NEWEST]


def test_a_problem_nobody_heard_of_needs_no_message_when_it_is_over(world):
    world.live = OLD
    world.look()
    world.live = NEW
    assert world.look()[0] == "QUIET"


@pytest.mark.parametrize(("live", "works", "said"), [
    (NEW, False, "aaaaaaa is live, but the site does not work"),
    (None, True, "the site does not say which version it is"),
])  # fmt: skip
def test_a_site_that_does_not_work_is_a_problem(world, live, works, said):
    world.live, world.works = live, works
    word, told = world.look()
    assert word == "SEND"
    assert said in told


def test_an_outage_whose_signs_change_is_still_one_problem(world):
    world.works = False
    _, said = world.look()
    deploys.confirm(said)
    for live, works in ((None, True), (NEW, False), (OLD, True)):
        world.live, world.works = live, works
        assert world.look()[0] == "QUIET"


def test_without_github_there_is_no_alert_and_nothing_is_forgotten(world):
    world.live = OLD
    world.look()
    before, world.newest = shared.remembered("deploys"), None
    assert world.look() == (
        "QUIET",
        "GitHub did not answer, so the last deploy could not be checked",
    )
    assert shared.remembered("deploys") == before


# Messages


class Slack:
    def __init__(self, monkeypatch, status=200):
        self.sent, self.status, self.address = [], status, HOOK
        monkeypatch.setattr(post, "send", self.send)
        monkeypatch.setattr(post.subprocess, "run", self.keychain)

    def send(self, path, message):
        assert path == "/services/T0/B0/verysecret"
        self.sent.append(message)
        if self.status is None:
            raise OSError(HOOK)
        return self.status

    def keychain(self, command, **_):
        assert command[0] == "security"
        if not self.address:
            raise subprocess.CalledProcessError(44, command)
        return subprocess.CompletedProcess(command, 0, f"{self.address}\n", "")


@pytest.fixture
def slack(monkeypatch):
    return Slack(monkeypatch)


def written(tmp_path, message):
    (tmp_path / "message.txt").write_text(message)
    return tmp_path


@pytest.mark.parametrize("message", [
    "Nothing needs you today.\nOrders: 6 passed, 2 failed. Site works: https://onthefly.cc",
    "aaaaaaa is not live. The run: https://github.com/darth-dodo/on-the-fly/actions/runs/52614719897",
    "Look at onthefly.cc/how, please, or at `https://onthefly.cc/suspects`.",
])  # fmt: skip
def test_a_good_message_is_sent_once(tmp_path, slack, message):
    assert post.main(written(tmp_path, message)) is None
    assert slack.sent == [message]
    assert "no message.txt" in post.main(tmp_path)
    assert slack.sent == [message]


@pytest.mark.parametrize("message", [
    "", "  \n", "a" * 1501, "line\n" * 11,
    f"The case {KEY} failed", f"The case {KEY[:8]} failed", f"berlin-{KEY[:8]}", f"CASE {KEY.upper()}",
    "draft_ABCDEF12", KEY.replace("-", ""), NEW,
    f"https://onthefly.cc/{KEY}", "https://onthefly.cc/london", "ONTHEFLY.CC/api/cases",
    "onthefly.cc:443/london", "onthefly.cc./london",
    "https://on-the-fly-canvf.sprites.app/some-case",
])  # fmt: skip
def test_a_message_that_could_give_a_case_away_is_refused(tmp_path, slack, message):
    said = post.main(written(tmp_path, message))
    assert said.endswith("Nothing was sent")
    assert slack.sent == []
    assert KEY[:8] not in said
    assert "london" not in said


def test_a_link_to_another_file_is_refused(tmp_path, slack):
    (tmp_path / "login").write_text("a secret")
    (tmp_path / "message.txt").symlink_to(tmp_path / "login")
    assert "Nothing was sent" in post.main(tmp_path)
    assert slack.sent == []


@pytest.mark.parametrize("address", [None, "https://evil.example/services/T0/B0/verysecret", "verysecret"])  # fmt: skip
def test_without_the_right_address_nothing_is_sent(tmp_path, slack, address):
    slack.address = address
    said = post.main(written(tmp_path, "Nothing needs you today."))
    assert "bureau/README.md" in said
    assert "verysecret" not in said
    assert slack.sent == []


@pytest.mark.parametrize(("status", "said"), [(404, "with 404"), (None, "(OSError)")])
def test_a_message_slack_did_not_take_stays_and_the_address_is_not_shown(tmp_path, slack, status, said):  # fmt: skip
    slack.status = status
    answer = post.main(written(tmp_path, "aaaaaaa is not live"))
    assert said in answer
    assert "verysecret" not in answer
    assert (tmp_path / "message.txt").is_file()


@pytest.mark.usefixtures("slack")
def test_sending_an_alert_marks_it_as_sent(tmp_path, world):
    world.live = OLD
    _, said = world.look()
    assert post.main(written(tmp_path, said)) is None
    assert world.look()[0] == "QUIET"


def test_slack_cannot_be_made_to_call_everybody(monkeypatch):
    asked = {}

    class Connection:
        def __init__(self, host, timeout):
            asked.update(host=host, timeout=timeout)

        def request(self, method, path, body, headers):
            asked.update(method=method, path=path, text=json.loads(body)["text"], headers=headers)

        def getresponse(self):
            return type("Answer", (), {"status": 200})

        def close(self):
            asked["closed"] = True

    monkeypatch.setattr(post.http.client, "HTTPSConnection", Connection)
    assert post.send("/services/x", "<!channel> a & b") == 200
    assert asked["text"] == "&lt;!channel&gt; a &amp; b"
    assert (asked["host"], asked["method"], asked["closed"]) == ("hooks.slack.com", "POST", True)


# The real scripts, with stand-ins for the commands they call


@pytest.fixture
def run(tmp_path):
    tools = tmp_path / "tools"
    tools.mkdir()
    health = json.dumps({"status": "ok", "commit": OLD})
    newest = json.dumps({"sha": NEW, "commit": {"committer": {"date": "2026-01-01T00:00:00Z"}}})
    for name, text in {
        "fly": f"echo {KEY} sk-or-secret >&2; exit 1",
        "curl": f"case \"$*\" in *api.github.com*) echo '{newest}';; *) echo '{health}';; esac",
        "security": "exit 44",
    }.items():
        (tools / name).write_text(f"#!/bin/sh\n{text}\n")
        (tools / name).chmod(0o755)

    def start(script, *options):
        return subprocess.run(
            [sys.executable, str(ROOT / "bureau" / script), *options],
            capture_output=True, text=True, check=False, cwd=tmp_path, timeout=60,
            env={"PATH": f"{tools}:{os.environ['PATH']}", "BUREAU_MEMORY": str(tmp_path / "kept"), "CHECK_SECONDS": "0"},
        )  # fmt: skip

    return start


def test_the_scripts_run_from_any_folder_and_show_no_error_text(run, tmp_path):
    done = run("deploys.py")
    assert done.stdout.startswith("SEND\nThe newest version is not live: main is at aaaaaaa")
    done = run("morning.py")
    assert done.returncode == 0, done.stderr
    assert "COULD NOT BE READ" in done.stdout
    assert "THE SITE DOES NOT WORK" in done.stdout
    assert "main is at aaaaaaa, the site shows bbbbbbb" in done.stdout  # what Marple saw
    assert "sk-or-secret" not in done.stdout + done.stderr
    written(tmp_path, "Nothing needs you today.")
    done = run("post.py")
    assert done.returncode == 1
    assert "The address of the Slack channel is missing" in done.stderr


@pytest.mark.parametrize("script", ["morning.py", "deploys.py", "post.py"])
def test_a_script_takes_no_arguments(run, script):
    assert "takes no arguments" in run(script, "--anything").stderr


# What other agents find


def test_other_agents_find_all_skills_and_the_house_rules():
    ours = sorted(path.parent.name for path in ROOT.glob(".claude/skills/*/SKILL.md"))
    link = ROOT / ".agents/skills"
    assert link.is_symlink()
    assert sorted(path.parent.name for path in link.glob("*/SKILL.md")) == ours
    assert len(ours) >= 10
    assert "AGENTS.md" in (ROOT / "CLAUDE.md").read_text()


def test_the_files_the_readme_and_the_rules_name_exist():
    for name in ("AGENTS.md", "bureau/README.md"):
        for path in re.findall(r"`((?:bureau|game|docs|scripts|tests|changelog\.d)/[\w./-]*)`", (ROOT / name).read_text()):  # fmt: skip
            assert (ROOT / path).exists(), f"{name} names {path}"
