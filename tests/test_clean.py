"""clean.py on a pretend server: the same folders as on the Sprite, in a temporary place."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from types import SimpleNamespace

import check_case
import clean
import pytest
import records
import serving
from onthefly import desk
from onthefly.orders import book
from onthefly.shared import settings

GOOD = check_case.load(settings.HERE / "case-2.js")
ORDER = {
    "place": "world",
    "loot": "any",
    "subject": "any",
    "mood": "dry",
    "players": "any",
    "who": "link",
}
LONG_AGO = time.time() - 2 * clean.QUIET


def age(folder):
    for file in (*folder.rglob("*"), folder):
        os.utime(file, (LONG_AGO, LONG_AGO), follow_symlinks=False)


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A server with one deploy behind it. Nothing here may start sudo."""
    game, repo = tmp_path / "on-the-fly/game", tmp_path / "incoming/game"
    for folder in (game, repo, tmp_path / "previous/game"):
        folder.mkdir(parents=True)
        for name in ("case.js", "case-2.js"):
            shutil.copy(settings.HERE / name, folder)
        (folder / "commit.txt").write_text("abc")
    (game / "error.html").write_text('<img src="/assets/city-wrong.jpg">')
    (tmp_path / "previous/game/old.js").write_text('"city-rollback"')
    (tmp_path / "on-the-fly/themes").mkdir()
    (tmp_path / "on-the-fly/themes/x.json").write_text('{"wrongPicture": "city-wrongtheme"}')
    for folder in (game / "cases", game / "assets", game / ".art", repo / "cases", repo / "assets"):
        folder.mkdir()
    (game / ".art/spend.json").write_text("1")
    for name in (
        "city-wrong",
        "city-wrongtheme",
        "city-rollback",
        "city-lisbon",
        "thief-ines",
        "share",
    ):
        (game / f"assets/{name}.jpg").write_text("x")
    for name in ("next", "nod", "node-version", "trial-1/game"):
        (tmp_path / name).mkdir(parents=True)
        (tmp_path / name / "file").write_text("x")
        age(tmp_path / name)
    age(tmp_path / "trial-1")
    nod = tmp_path / "nod-data"
    (nod / "workspaces/w/tasks").mkdir(parents=True)
    monkeypatch.setattr(clean.subprocess, "run", lambda *_, **__: pytest.fail("started a command"))
    return SimpleNamespace(
        root=tmp_path, game=game, repo=repo, cases=game / "cases", assets=game / "assets", nod=nod
    )


def add(home, title, places, prefix="", **more):
    """A case with these stops, their pictures and nod's folder of its task."""
    case_id = str(uuid.uuid4())
    cities = [{**city, "id": name} for city, name in zip(GOOD["cities"], places, strict=False)]
    c = {**GOOD, "id": case_id, "title": title, "made": 1, "cities": cities, "order": ORDER, **more}
    (home.cases / f"{prefix}{case_id}.json").write_text(json.dumps(c))
    for name in places:
        (home.assets / f"city-{name}.jpg").write_text("x")
        (home.assets / f"card-{name}.jpg").write_text("x")
    folder = home.nod / "workspaces/w/tasks" / str(uuid.uuid4())
    (folder / "drafts").mkdir(parents=True)
    (folder / f"case-{case_id}.json").write_text("{}")
    return case_id, folder


def queue(home, **jobs):
    text = {one.replace("_", "-"): {"status": status} for one, status in jobs.items()}
    (home.cases / "queue").write_text(json.dumps(text))


def everything(home):
    return {
        file: (file.lstat().st_mtime_ns, file.is_file() and file.read_bytes())
        for file in home.root.rglob("*")
    }


def run(home, *args):
    clean.main(list(args), home.game, home.nod)


def name(home, title):
    """The name the list gives the case with this title."""
    ids = [
        one
        for one, file in clean.case_files(home.cases).items()
        if check_case.load(file)["title"] == title
    ]
    return clean.name_of(ids[0])


def show(home, what):
    """The code of what would go."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        run(home, what)
    return said.getvalue().split()[-1]


def delete(home, what):
    run(home, "--delete", what, show(home, what))


def test_looking_and_trying_out_write_nothing_and_never_print_an_id(home, capsys):
    case_id, folder = add(home, "The Quiet Bell", ["ghent", "krakow"])
    draft, _ = add(home, "Half Done", ["oslo"], prefix="draft-")
    (home.assets / "city-nowhere.jpg").write_text("x")
    with records.opened(home.cases):
        records.play(home.cases, case_id, "started")
    age(folder)
    before = everything(home)
    for args in (
        [],
        [name(home, "The Quiet Bell")],
        [name(home, "Half Done")],
        ["pictures"],
        ["tasks"],
        ["trial-1"],
    ):
        run(home, *args)
    said = capsys.readouterr().out
    assert everything(home) == before
    assert not (home.cases / "cases.db").exists()
    assert case_id not in said
    assert draft not in said
    assert "private  The Quiet Bell, from Lisbon" in said
    assert "played 1 times" in said
    assert "failed draft  Half Done" in said
    assert "city-nowhere" in said
    assert "Folders of nod's finished tasks: 1 of 2" in said


def test_the_game_its_copies_the_records_and_nod_are_never_listed(home):
    add(home, "A", ["ghent"])
    for other in (
        "A",
        "on-the-fly",
        "incoming",
        "next",
        "previous",
        "nod",
        "nod-data",
        "node-version",
        "queue",
        "attempts.db",
        "cases.db",
        "../trial-1",
        ".",
        "/",
        "",
    ):
        with pytest.raises(SystemExit, match="Nothing on the list"):
            run(home, "--delete", other, "code")
    assert [folder.name for folder in clean.old_trials(home.game)] == ["trial-1"]
    age(home.root)
    assert clean.old_trials(home.game) == [home.root / "trial-1"]
    assert not clean.finished_tasks(home.game, home.nod / "elsewhere")


def test_a_trial_in_use_or_a_link_is_not_an_old_trial(home):
    (home.root / "trial-2").mkdir()
    (home.root / "trial-3").symlink_to(home.root / "nod")
    assert [folder.name for folder in clean.old_trials(home.game)] == ["trial-1"]
    delete(home, "trial-1")
    assert not (home.root / "trial-1").exists()
    assert (home.root / "nod/file").is_file()


@pytest.fixture
def ask(home, monkeypatch):
    """The real server on this folder."""
    (home.game / "index.html").write_text((settings.HERE / "index.html").read_text())
    monkeypatch.setattr(settings, "HERE", home.game)
    monkeypatch.setattr(settings, "CASES", home.cases)
    monkeypatch.setattr(book, "jobs", {})
    monkeypatch.setattr(desk, "writers", ThreadPoolExecutor(1))
    with serving.running() as port:

        def send(path):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}") as reply:
                    return reply.status, reply.read().decode()
            except urllib.error.HTTPError as error:
                return error.code, error.read().decode()

        yield send


@pytest.mark.parametrize("who", ["link", "public"])
def test_a_deleted_case_is_gone_everywhere_and_stays_gone(home, ask, who):
    case_id, folder = add(home, "Gone", ["ghent", "krakow"], order={**ORDER, "who": who})
    file = home.cases / f"{case_id}.json"
    whole = file.read_bytes()
    book.change(case_id, id=case_id, status="done", title="Gone", day="2026-01-01", **ORDER)
    addresses = [
        f"/api/case/{case_id}",
        f"/api/job/{case_id}",
        f"/{case_id}",
    ]  # the job is "Your cases"

    def codes():
        return [ask(address)[0] for address in addresses]

    assert codes() == [200, 200, 200]
    assert ("Gone" in ask("/api/cases")[1]) == (who == "public")
    if who == "public":
        (home.repo / f"cases/{case_id}.json").write_bytes(whole)
    delete(home, name(home, "Gone"))
    assert not file.exists()
    assert not folder.exists()

    def gone():
        assert codes() == [404, 404, 404]
        assert "Gone" not in ask("/api/cases")[1]

    gone()
    book.change("other", id="other", status="failed", **ORDER)  # the server saves its queue again
    book.jobs.clear()
    desk.carry_on()  # a restart
    gone()
    assert list(book.jobs) == ["other"]
    book.change("other", status="failed")
    assert "Gone" not in (home.cases / "queue").read_text()
    if who == "public":  # a deploy copies the repo over the live folder
        shutil.copytree(home.repo, home.game, dirs_exist_ok=True)
        assert file.exists()
        gone()


def test_a_deleted_order_of_today_still_counts_for_the_limit_of_the_day(ask):
    today = f"{datetime.now(UTC):%F}"
    book.change("x", id="x", status="done", day=today, **ORDER)
    book.jobs.clear()
    desk.carry_on()
    assert list(book.jobs) == ["x"]
    assert ask("/api/job/x")[0] == 404


def test_a_picture_that_something_uses_stays(home):
    add(home, "Goes", ["ghent", "krakow", "oslo", "porto", "wrong"])
    add(home, "Stays", ["krakow"])
    add(home, "Draft", ["porto"], prefix="draft-")
    (home.repo / "assets/city-oslo.jpg").write_text("x")
    (home.game / ".art/city-ghent.raw").write_text("x")
    (home.assets / "city-ghent.webp").write_text("x")
    before = {file.name for file in home.assets.iterdir()}
    delete(home, name(home, "Goes"))
    assert before - {file.name for file in home.assets.iterdir()} == {
        "city-ghent.jpg",
        "card-ghent.jpg",
        "city-ghent.webp",
    }
    assert [file.name for file in (home.game / ".art").iterdir()] == ["spend.json"]

    (home.assets / "city-nowhere.jpg").write_text("x")
    delete(home, "pictures")
    assert before - {file.name for file in home.assets.iterdir()} == {
        "city-ghent.jpg",
        "card-ghent.jpg",
        "city-ghent.webp",
    }
    assert not (home.assets / "city-nowhere.jpg").exists()


@pytest.mark.parametrize("why", ["a case is being written", "half a deploy", "no deploy"])
def test_no_picture_goes_while_nobody_can_tell(home, why):
    case_id, _ = add(home, "Goes", ["ghent"])
    if why == "a case is being written":
        queue(home, other="running")
    elif why == "half a deploy":
        (home.repo / "commit.txt").write_text("newer")
    else:
        shutil.rmtree(home.repo)
    with pytest.raises(SystemExit, match="Nobody can tell"):
        delete(home, "pictures")
    delete(home, name(home, "Goes"))
    assert not (home.cases / f"{case_id}.json").exists()
    assert (home.assets / "city-ghent.jpg").exists()


@pytest.mark.parametrize("status", ["queued", "running"])
@pytest.mark.parametrize("prefix", ["", "draft-"])
def test_a_case_being_written_cannot_be_deleted(home, status, prefix):
    case_id, folder = add(home, "Busy", ["ghent"], prefix=prefix)
    age(folder)
    queue(home, **{case_id: status})
    before = everything(home)
    with pytest.raises(SystemExit, match="still writing"):
        run(home, "--delete", clean.name_of(case_id), "code")
    delete(home, "tasks")
    assert everything(home) == before


def test_a_queue_that_cannot_be_read_stops_everything(home):
    add(home, "A", ["ghent"])
    (home.cases / "queue").write_text("half a que")
    before = everything(home)
    for what in (name(home, "A"), "pictures", "tasks"):
        with pytest.raises(ValueError, match="Expecting"):
            run(home, "--delete", what, "code")
    assert everything(home) == before


def test_only_what_was_shown_is_deleted(home):
    """So nothing goes without being shown, and nothing that was added after the yes."""
    _, first = add(home, "First", ["ghent"])
    _, second = add(home, "Second", ["oslo"])
    age(first)
    code = show(home, "tasks")
    age(second)
    before = everything(home)
    for wrong in (code, "", show(home, "pictures")):
        with pytest.raises(SystemExit, match="not what was shown"):
            run(home, "--delete", "tasks", wrong)
    assert everything(home) == before
    delete(home, "tasks")
    assert not first.exists()
    assert not second.exists()


def test_a_title_stays_on_its_own_line_and_is_never_needed(home, capsys):
    title = "Bell\n  case-00000000  public   Fake\r\x1b[2K\u2028$(touch x) `y`"
    first, _ = add(home, title, ["ghent"])
    second, _ = add(home, title, ["oslo"])
    run(home)
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "Cases: 2"
    assert {line.split()[0] for line in lines[1:3]} == {clean.name_of(first), clean.name_of(second)}
    assert lines[3] == ""
    run(home, clean.name_of(first))
    said = capsys.readouterr().out
    assert said.splitlines()[0].startswith("The case Bell case-00000000 public Fake")
    assert "\x1b" not in said
    delete(home, clean.name_of(first))
    assert [file.stem for file in home.cases.glob("*.json")] == [second]


def test_a_deletion_that_was_stopped_is_finished_by_the_next(home, monkeypatch):
    case_id, folder = add(home, "Half", ["ghent", "oslo"])
    (home.cases / f"{case_id}.part").write_text("{")
    remove, stops = clean.remove, 0

    for stops_at in range(6):  # two sizes of one picture and of another, nod's folder, half a save
        calls = iter(range(99))

        def stopping(path, calls=calls, stops_at=stops_at):
            if next(calls) == stops_at:
                raise OSError("stopped")
            remove(path)

        monkeypatch.setattr(clean, "remove", stopping)
        try:
            delete(home, name(home, "Half"))
        except OSError:
            stops += 1
            assert case_id in clean.hidden(home.cases)  # off the site from the first moment
            assert (home.cases / f"{case_id}.json").is_file()  # so the next run finds it
        else:
            break
    assert stops > 2
    assert not folder.exists()
    assert not [file for file in home.root.rglob("*") if case_id in file.name]
    assert not [*home.assets.glob("*-ghent.jpg"), *home.assets.glob("*-oslo.jpg")]


def test_the_records_keep_the_result_but_no_words_of_the_case(home):
    case_id, _ = add(home, "Worded", ["ghent"])
    other, _ = add(home, "Other", ["oslo"])
    for one in (case_id, other):
        records.begin(home.cases, one, ORDER)
        records.unfair_draft(
            home.cases,
            one,
            [
                'Ghent: Oslo is the right flight, but a solver says it does not fit this clue: "Secret"',
                "sources: Secret",
                "The thief must be ines.",
            ],
        )
        for what in ("Searching the web", "Reading secret.example"):
            records.step(home.cases, one, "doing", what)
        records.end(home.cases, one, "done")
        records.play(home.cases, one, "won")
        records.play(home.cases, one, "opened")
    report = list(records.report(home.cases))
    delete(home, name(home, "Worded"))
    with records.opened(home.cases) as db:
        pages = db.execute(
            "SELECT attempt, what FROM steps WHERE what LIKE 'Reading %' ORDER BY rowid"
        ).fetchall()
        (kept,) = db.execute(
            "SELECT COUNT(*) FROM moments WHERE case_id = ?", (case_id,)
        ).fetchone()
        rows = dict(
            db.execute("SELECT attempt, GROUP_CONCAT(problem) FROM problems GROUP BY attempt")
        )
    assert kept == 1  # like its plays
    assert rows[case_id] == "solver: does not fit this clue,sources,The thief must be"
    assert "Secret" in rows[other]
    assert pages == [(case_id, "Reading a page"), (other, "Reading secret.example")]
    after = list(records.report(home.cases))
    assert after[:5] == report[:5]  # attempts, results and problems
    assert after[-1] == report[-1]  # plays


def test_only_folders_of_nod_that_are_certainly_finished_go(home):
    _, old = add(home, "Old", ["ghent"])
    _, fresh = add(home, "Fresh", ["ghent"])
    _, shared = add(home, "Shared", ["oslo"])
    (shared / "case-other.json").write_text("{}")
    unknown = home.nod / "workspaces/w/tasks/unknown"
    unknown.mkdir()
    for folder in (old, unknown):
        age(folder)
    delete(home, "tasks")
    assert not old.exists()
    assert fresh.exists()
    assert unknown.exists()
    delete(home, name(home, "Shared"))
    assert shared.exists()  # it also holds another case


def test_links_and_odd_names_never_lead_outside(home):
    outside = home.root / "nod/keep"
    outside.mkdir()
    case_id, folder = add(home, "Links", ["ghent"])
    (outside / f"case-{case_id}.json").write_text("{}")
    (folder / "link").symlink_to(outside)
    tasks = home.nod / "workspaces/w/tasks"
    (tasks / "linked").symlink_to(outside)
    (home.nod / "workspaces/v").mkdir()
    (home.nod / "workspaces/v/tasks").symlink_to(home.root / "nod")
    c = json.loads((home.cases / f"{case_id}.json").read_text())
    c["cities"] += [{"id": "../../../nod/file"}, {"id": "*"}]
    (home.cases / f"{case_id}.json").write_text(json.dumps(c))
    delete(home, name(home, "Links"))
    assert not folder.exists()
    assert (outside / f"case-{case_id}.json").is_file()
    assert (home.root / "nod/file").is_file()
    assert (home.assets / "city-lisbon.jpg").is_file()


def test_a_folder_that_became_a_link_since_the_plan_is_not_followed(home):
    _, folder = add(home, "Moved", ["ghent"])
    outside = home.root / "nod" / folder.name
    outside.mkdir()
    folder.parent.rename(home.nod / "workspaces/w/away")
    folder.parent.symlink_to(home.root / "nod")
    with pytest.raises(OSError):  # noqa: PT011
        clean.remove(folder)
    assert outside.is_dir()


def test_only_an_order_that_will_leave_the_queue_is_announced(home, capsys):
    for title, status, prefix in (("Done", "done", ""), ("Draft", "failed", "draft-")):
        case_id, _ = add(home, title, ["ghent"], prefix=prefix)
        queue(home, **{case_id: status})
        run(home, name(home, title))
        assert ("leaves the queue" in capsys.readouterr().out) == (status == "done")


def test_nods_folders_are_removed_as_their_owner_and_from_the_folder_above(home, monkeypatch):
    _, folder = add(home, "Foreign", ["ghent"])
    asked = []

    def refused(*_):
        raise PermissionError

    def command(line, cwd, check, stderr):
        asked.append((line, cwd, check))
        assert stderr == subprocess.DEVNULL  # rm names the file it cannot remove
        raise subprocess.CalledProcessError(1, line)

    monkeypatch.setattr(clean.shutil, "rmtree", refused)
    monkeypatch.setattr(clean.subprocess, "run", command)
    with pytest.raises(subprocess.CalledProcessError):
        delete(home, name(home, "Foreign"))
    owner = f"#{os.getuid()}"
    assert asked == [
        (["sudo", "-n", "-u", owner, "rm", "-rf", "--", folder.name], folder.parent, True)
    ]
    assert len(list(home.cases.glob("*.json"))) == 1  # so the next run finds it


@pytest.mark.parametrize(
    "args",
    [
        ["--delete"],
        ["--delete", "tasks"],
        ["--show"],
        ["tasks", "x"],
        ["--delete", "tasks", "x", "y"],
    ],
)
def test_a_mistyped_command_changes_nothing(home, args):
    add(home, "A", ["ghent"])
    before = everything(home)
    with pytest.raises(SystemExit):
        run(home, *args)
    assert everything(home) == before


def test_a_failure_never_prints_a_file_name(tmp_path):
    """The name of a case's file is its key."""
    game = tmp_path / "on-the-fly/game"
    shutil.copytree(
        settings.HERE, game, ignore=shutil.ignore_patterns("assets", "cases", "__pycache__")
    )
    (game / "cases").mkdir()
    case_id = str(uuid.uuid4())
    (game / f"cases/{case_id}.json").symlink_to(tmp_path / case_id)
    done = subprocess.run(
        ["python3", game / "clean.py"], capture_output=True, text=True, check=False
    )
    assert done.returncode == 1
    assert "Stopped by FileNotFoundError" in done.stderr
    assert case_id not in done.stdout + done.stderr


def test_the_cover_of_a_case_is_used_as_long_as_the_case_is_there(home):
    shutil.copytree(home.game / "assets", home.repo / "assets", dirs_exist_ok=True)
    case_id, _ = add(home, "The Lamp", ["oslo"], cover="coverabc")
    (home.assets / "city-coverabc.jpg").write_text("x")
    (home.assets / "city-coverxyz.jpg").write_text("x")
    assert [file.name for file in clean.unused_pictures(home.game)] == ["city-coverxyz.jpg"]
    gone = [file.name for file in clean.unused_pictures(home.game, without=case_id)]
    assert "city-coverabc.jpg" in gone
