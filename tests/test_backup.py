"""backup.py on a pretend server, with a pretend bucket that answers over HTTP like Cloudflare's R2."""

import json
import os
import re
import sqlite3
import subprocess
import threading
import urllib.parse
from contextlib import closing
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import backup
import hide
import pytest
import records

ROOT = Path(__file__).parent.parent
TODAY = f"{datetime.now(UTC):%Y-%m-%d}"
SECRET = "the-secret"  # noqa: S105
STORY = "0b0e7c1e-0000-4000-8000-00000000000"  # and one more digit


def day(ago):
    return f"{datetime.now(UTC) - timedelta(days=ago):%Y-%m-%d}"


@pytest.fixture
def bucket(monkeypatch):
    """`files` is what it holds. `broken` has answers to give instead, one for each request."""
    files, broken, asked = {}, [], []

    class R2(BaseHTTPRequestHandler):
        def answer(self):
            url = urllib.parse.urlsplit(self.path)
            name = urllib.parse.unquote(url.path).removeprefix("/stories").removeprefix("/")
            body = self.rfile.read(int(self.headers.get("content-length") or 0))
            asked.append(f"{self.command} {name}")
            code, sent = 200, b""
            if broken:
                code = broken.pop(0)
            elif "Credential=the-key/" not in self.headers.get("authorization", ""):
                code = 403
            elif self.command == "PUT":
                files[name] = body
            elif self.command == "DELETE":
                code, _ = 204, files.pop(name, None)
            elif name:
                code, sent = (200, files[name]) if name in files else (404, b"")
            else:  # a page of the list, two files on each
                query = dict(urllib.parse.parse_qsl(url.query))
                start = int(query.get("continuation-token", "0&").rstrip("&"))
                rows = sorted(files)[start : start + 2]
                text = "".join(
                    f"<Contents><Key>{row}</Key><Size>{len(files[row])}</Size></Contents>"
                    for row in rows
                )
                if start + 2 < len(files):
                    text += f"<NextContinuationToken>{start + 2}&amp;</NextContinuationToken>"
                sent = f"<ListBucketResult>{text}</ListBucketResult>".encode()
            self.send_response(code)
            if code != 204:
                self.send_header("content-length", str(len(sent)))
            self.end_headers()
            self.wfile.write(sent)

        do_GET = do_PUT = do_DELETE = answer

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), R2)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(backup, "PAUSE", 0)
    address = f"http://127.0.0.1:{server.server_port}/stories"
    yield SimpleNamespace(files=files, broken=broken, asked=asked, address=address)
    server.shutdown()
    server.server_close()


@pytest.fixture
def game(tmp_path):
    """Two ordered stories with a picture each, and one story and one picture that are also in the repo."""
    game, repo = tmp_path / "on-the-fly/game", tmp_path / "incoming/game"
    for folder in (game, repo):
        (folder / "cases").mkdir(parents=True)
        (folder / "assets").mkdir()
        (folder / "cases/public.json").write_text('{"title": "Public"}')
        (folder / "assets/city-london.jpg").write_bytes(b"from the repo")
    for number, place in (("1", "oslo"), ("2", "quito")):
        (game / f"cases/{STORY}{number}.json").write_text(json.dumps({"title": f"Secret {place}"}))
        (game / f"assets/city-{place}.jpg").write_bytes(place.encode())
    (game / "assets/thief-ines.jpg").write_bytes(b"a suspect")
    (game / "cases/queue").write_text("{}")
    hide.mark(game / "cases", "hidden-one", hide=True)
    records.play(game / "cases", "public", "started")
    return game


@pytest.fixture
def run(bucket, game):
    return lambda *args: backup.main(
        args, [bucket.address, "the-key", SECRET], game, re.compile("http://127.0.0.1:.*")
    )


def test_a_copy_has_the_stories_the_queue_both_databases_and_only_pictures_the_repo_lacks(
    run, bucket, tmp_path
):
    run()
    assert sorted(bucket.files) == [
        f"days/{TODAY}.json",
        f"days/{TODAY}.tar.gz",
        "pictures/city-oslo.jpg",
        "pictures/city-quito.jpg",
    ]
    run("--restore", TODAY, str(tmp_path / "back"))
    cases = tmp_path / "back/cases"
    assert sorted(file.name for file in cases.iterdir()) == [
        f"{STORY}1.json",
        f"{STORY}2.json",
        "attempts.db",
        "cases.db",
        "public.json",
        "queue",
    ]
    assert hide.hidden(cases) == {"hidden-one"}
    assert (tmp_path / "back/assets/city-oslo.jpg").read_bytes() == b"oslo"


def test_the_second_day_sends_only_new_pictures(run, bucket, game):
    run()
    (game / "assets/card-oslo.webp").write_bytes(b"new")
    (game / "assets/city-quito.jpg").write_bytes(b"painted again")
    bucket.asked.clear()
    run()
    assert [one for one in bucket.asked if one.startswith("PUT pictures/")] == [
        "PUT pictures/card-oslo.webp",
        "PUT pictures/city-quito.jpg",
    ]


def older(bucket, ago, *pictures):
    note = {"stories": 3, "ordered": 2, "pictures": dict.fromkeys(pictures, 3)}
    bucket.files[f"days/{day(ago)}.json"] = json.dumps(note).encode()
    bucket.files[f"days/{day(ago)}.tar.gz"] = b"old"
    bucket.files |= {f"pictures/{name}": b"old" for name in pictures}


def test_copies_and_their_pictures_go_after_30_days(run, bucket):
    older(bucket, 29, "city-kept.jpg")
    older(bucket, 30, "city-gone.jpg", "city-kept.jpg")
    run()
    assert backup.days_in(bucket.files) == [day(29), TODAY]
    assert "pictures/city-kept.jpg" in bucket.files
    assert "pictures/city-gone.jpg" not in bucket.files


def test_starting_afresh_leaves_nothing_of_a_deleted_story(run, bucket, game):
    run()
    bucket.files[f"days/{day(1)}.tar.gz"] = bucket.files[f"days/{TODAY}.tar.gz"]
    bucket.files[f"days/{day(1)}.json"] = bucket.files[f"days/{TODAY}.json"]
    (game / f"cases/{STORY}2.json").unlink()
    (game / "assets/city-quito.jpg").unlink()
    run("--afresh")
    assert sorted(bucket.files) == [
        f"days/{TODAY}.json",
        f"days/{TODAY}.tar.gz",
        "pictures/city-oslo.jpg",
    ]


def test_deleted_texts_do_not_hide_in_the_copy_of_a_database(game):
    file = game / "cases/attempts.db"
    with closing(sqlite3.connect(file)) as db, db:
        db.execute("PRAGMA secure_delete = OFF")
        db.execute("CREATE TABLE secrets (words)")
        db.execute("INSERT INTO secrets VALUES ('a private sentence')")
        db.commit()
        db.execute("DELETE FROM secrets")
    assert b"a private sentence" in file.read_bytes()
    packet, _ = backup.packed(game / "cases")
    with backup.tarfile.open(fileobj=backup.io.BytesIO(packet)) as tar:
        copy = tar.extractfile("attempts.db")
        assert copy
        assert b"a private sentence" not in copy.read()


def test_a_server_that_lost_its_stories_does_not_push_out_the_good_copies(run, bucket, game):
    older(bucket, 40)
    for file in (game / "cases").glob(f"{STORY}*"):
        file.unlink()
    before = dict(bucket.files)
    with pytest.raises(backup.Problem, match="More than half"):
        run()
    assert bucket.files == before
    run("--afresh")
    assert backup.days_in(bucket.files) == [TODAY]


def test_a_copy_that_was_cut_off_does_not_count(run, bucket, tmp_path):
    bucket.files[f"days/{day(1)}.json"] = b'{"stories": 9, "ordered": 9, "pictures": {}}'
    with pytest.raises(backup.Problem, match="no complete copy"):
        run("--restore", day(1), str(tmp_path / "back"))
    with pytest.raises(backup.Problem, match="no copy yet"):
        run("--try")
    run()


def test_a_missing_database_is_never_created(run, game):
    (game / "cases/cases.db").unlink()
    run()
    assert not (game / "cases/cases.db").exists()


def test_trying_a_restore_finds_a_damaged_picture_and_a_damaged_story(run, bucket, game, capsys):
    run()
    run("--try")
    assert "Brought back 3 stories and 2 pictures" in capsys.readouterr().out
    bucket.files["pictures/city-oslo.jpg"] = b"half"[:2]
    with pytest.raises(backup.Problem, match="1 damaged"):
        run("--try")
    (game / f"cases/{STORY}1.json").write_text('{"title": ')
    run()
    with pytest.raises(backup.Problem, match="1 damaged"):
        run("--try")


def test_a_restore_never_writes_over_anything(run, game):
    run()
    with pytest.raises(backup.Problem, match="not empty"):
        run("--restore", TODAY, str(game))


def test_a_short_failure_is_tried_again_and_a_refused_key_is_not(run, bucket):
    bucket.broken[:] = [503, 500]
    run()
    bucket.broken[:] = [403]
    bucket.asked.clear()
    with pytest.raises(backup.Problem, match="answers 403 to GET"):
        run()
    assert len(bucket.asked) == 1
    bucket.broken[:] = [503] * 3
    with pytest.raises(backup.Problem, match="503"):
        run()


def test_a_bucket_that_cannot_be_reached_is_a_plain_sentence(game, monkeypatch):
    monkeypatch.setattr(backup, "PAUSE", 0)
    with pytest.raises(backup.Problem, match="cannot be reached"):
        backup.main([], ["http://127.0.0.1:9/b", "k", "s"], game, re.compile(".*"))


@pytest.mark.parametrize(
    ("lines", "words"),
    [
        ([], "one on each line"),
        (["https://a.r2.cloudflarestorage.com/b", "", "s"], "one on each line"),
        (["https://example.org/b", "k", "s"], "must look like"),
        (["https://a.r2.cloudflarestorage.com", "k", "s"], "must look like"),
    ],
)
def test_wrong_keys_are_explained_without_showing_them(lines, words):
    with pytest.raises(backup.Problem, match=words):
        backup.main([], lines)


def test_the_log_tells_nothing_about_a_private_story(run, capsys, tmp_path):
    run()
    run("--try")
    run("--restore", TODAY, str(tmp_path / "back"))
    said = capsys.readouterr().out
    assert not any(word in said for word in ("Secret", "oslo", "quito", STORY, SECRET, "the-key"))


def test_the_signature_is_the_one_amazons_own_code_makes(monkeypatch):
    """Made once with botocore 1.45, for the same request at the same second."""

    class Then(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2027, 1, 2, 3, 41, 0, tzinfo=tz)

    monkeypatch.setattr(backup, "datetime", Then)
    bucket = backup.Bucket("https://a.r2.cloudflarestorage.com/b", "the-key", SECRET)
    for request, signature in (
        (
            bucket.signed("PUT", "days/2027-01-02.json", b"{}", {}),
            "6a5c8c5bcb93e68fe57ce93fa6e483c633b1de855ff9d527c4143f9472ef9564",
        ),
        (
            bucket.signed("GET", "", b"", {"list-type": "2", "continuation-token": "a+/="}),
            "2ef4ca64facbe13f83058207053e7dbf63777c1e75256093505ff9dbd2e9f422",
        ),
    ):
        assert request.get_header("Authorization").endswith(f"Signature={signature}")


@pytest.fixture
def script(tmp_path):
    """scripts/backup.sh with a flyctl that writes down what it got, and fails as often as `fails` has lines."""
    tools = tmp_path / "tools"
    tools.mkdir()
    for name, text in {
        "flyctl": 'echo "$*" >> "$LOG"; cat >> "$LOG.in"; [ ! -s "$LOG.fails" ] || { sed -i 1d "$LOG.fails"; exit 1; }',
        "sleep": ":",
    }.items():
        (tools / name).write_text(f"#!/bin/sh\n{text}\n")
        (tools / name).chmod(0o755)
    log = tmp_path / "log"

    def run(*args, fails=0, **keys):
        Path(f"{log}.fails").write_text("x\n" * fails)
        env = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "LOG": str(log), **keys}
        done = subprocess.run(
            ["sh", ROOT / "scripts/backup.sh", *args],
            env=env, capture_output=True, text=True, check=False,
        )  # fmt: skip
        return done, log.read_text() if log.exists() else ""

    return run


def test_without_a_bucket_nothing_happens(script):
    done, calls = script()
    assert (done.returncode, calls) == (0, "")
    assert "no bucket for the backup yet" in done.stdout


KEYS = {"BACKUP_URL": "address", "BACKUP_KEY_ID": "id", "BACKUP_SECRET": SECRET}


def test_the_keys_go_in_by_stdin_and_a_failure_is_tried_once_more(script, tmp_path):
    done, calls = script("--try", fails=1, **KEYS)
    assert done.returncode == 0
    assert calls.count("game/backup.py --try") == 2
    assert SECRET not in calls + done.stdout + done.stderr
    assert (tmp_path / "log.in").read_text() == f"address\nid\n{SECRET}\n" * 2
    assert script(fails=2, **KEYS)[0].returncode == 1


def test_the_privacy_page_says_how_long_a_copy_stays():
    code = (ROOT / "game/game.js").read_text(encoding="utf-8")
    assert f"up to {backup.KEEP} days" in code
