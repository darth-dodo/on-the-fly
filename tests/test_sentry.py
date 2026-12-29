"""What Sentry hears when something breaks, and that nobody has to wait for it. A small local server stands in for Sentry."""

import http.client
import json
import queue
import socket
import ssl
import threading
import time
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest
from onthefly import desk
from onthefly.orders import book
from onthefly.shared import journal, outside, sentry, settings
from onthefly.web import pages
from onthefly.web.routes import orders
from onthefly.writing import checks, pipeline, progress, repairing, talk
from test_server import asking, fastapi_running

CASE = "0a1b2c3d-1111-4222-8333-444455556666"
SECRET = "The thief is Ines, says the witness"  # noqa: S105, what an error's own words could quote
ORDER = {
    "place": "world",
    "loot": "any",
    "subject": "any",
    "mood": "dry",
    "players": "any",
    "who": "link",
}


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.got.append(SimpleNamespace(path=self.path, headers=self.headers, body=body))
        self.server.may_answer.wait(20)
        self.send_response(self.server.code)
        if self.server.code == 302:
            self.send_header("Location", "/elsewhere")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self.server.got.append(SimpleNamespace(path=self.path, headers=self.headers, body=b""))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *_):
        pass


@pytest.fixture(autouse=True)
def fresh(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "CASES", tmp_path)
    monkeypatch.setattr(book, "jobs", {})
    monkeypatch.setattr(sentry, "TARGET", None)
    monkeypatch.setattr(sentry, "heard", {})
    monkeypatch.setattr(outside, "keep_awake", lambda *_: None)
    monkeypatch.setattr(journal, "writing", threading.local())


@pytest.fixture
def receiver(monkeypatch):
    web = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
    web.got, web.code, web.may_answer = [], 200, threading.Event()
    web.may_answer.set()
    threading.Thread(target=web.serve_forever, args=(0.02,), daemon=True).start()
    monkeypatch.setenv("SENTRY_DSN", f"http://the-key@127.0.0.1:{web.server_port}/42\n")
    monkeypatch.setattr(sentry, "TARGET", sentry.target())
    yield web
    web.may_answer.set()
    sentry.waiting.join()
    web.shutdown()
    web.server_close()


@pytest.fixture
def now(monkeypatch):
    now = SimpleNamespace(time=10000.0)
    monkeypatch.setattr(sentry, "clock", lambda: now.time)
    return now


def events(receiver):
    sentry.waiting.join()
    return [json.loads(one.body.splitlines()[2]) for one in receiver.got]


def caught(raising):
    try:
        raising()
    except Exception as error:
        return error


def broken(words=SECRET):
    raise ValueError(words)


# ---------- What is sent ----------


def test_an_error_arrives_as_sentry_expects_it(receiver, monkeypatch):
    monkeypatch.setattr(settings, "COMMIT", "c" * 40)
    sentry.report(caught(broken))
    [event] = events(receiver)
    [sent] = receiver.got
    assert sent.path == "/api/42/envelope/"
    assert "sentry_key=the-key" in sent.headers["X-Sentry-Auth"]
    assert "sentry_version=7" in sent.headers["X-Sentry-Auth"]
    head, item, _ = map(json.loads, sent.body.splitlines())
    assert head["event_id"] == event["event_id"]
    assert len(event["event_id"]) == 32
    assert item == {"type": "event"}
    assert (event["release"], event["environment"]) == ("c" * 40, "production")
    [error] = event["exception"]["values"]
    assert error["type"] == "ValueError"
    assert error["stacktrace"]["frames"][-1]["function"] == "broken"


def test_a_failed_case_tells_its_cause_and_stage_but_nothing_of_the_case(receiver, monkeypatch):
    def login():
        progress.at("solve")
        try:
            broken(f"{SECRET} in case-{CASE}.json")
        except ValueError as error:
            raise talk.BrokenFile(SECRET, SECRET, 0) from error

    monkeypatch.setattr(talk, "nod_login", login)
    monkeypatch.setattr(pipeline.ai, "out_of_credit", lambda **_: False)
    pipeline.make_case(CASE, ORDER)
    assert book.jobs[CASE]["status"] == "failed"
    [event] = events(receiver)
    assert event["tags"] == {"case": CASE[:8], "stage": "solve"}
    causes = event["exception"]["values"]
    assert [cause["type"] for cause in causes] == ["ValueError", "BrokenFile"]  # oldest first
    places = [(f["filename"], f["function"]) for f in causes[-1]["stacktrace"]["frames"]]
    assert ("onthefly/writing/pipeline.py", "make_case") in places
    everything = receiver.got[0].body.decode() + str(receiver.got[0].headers)
    for private in (CASE, CASE[9:], "Ines", "witness", str(settings.HERE)):
        assert private not in everything


def test_a_case_taken_up_after_a_restart_knows_its_stage(receiver, monkeypatch):
    monkeypatch.setattr(book, "jobs", {CASE: {**ORDER, "status": "running", "step": "repair"}})
    monkeypatch.setattr(talk, "nod_login", broken)
    monkeypatch.setattr(pipeline.ai, "out_of_credit", lambda **_: False)
    pipeline.make_case(CASE, ORDER)
    assert events(receiver)[0]["tags"]["stage"] == "repair"


def test_a_page_that_breaks_is_sent_without_its_visitor(receiver, monkeypatch):
    monkeypatch.setattr(book, "summary", broken)
    visitor = {"X-Visitor-Address": "203.0.113.7", "User-Agent": "Netscape", "Cookie": "a=biscuit"}
    with fastapi_running() as port:
        assert asking(port)(f"/api/job?case={CASE}", headers=visitor)[0] == 500
    [event] = events(receiver)
    assert event["exception"]["values"][-1]["type"] == "ValueError"
    assert event["tags"] == {}
    everything = receiver.got[0].body.decode()
    for private in ("203.0.113.7", "Netscape", "biscuit", CASE[:8], "/api/job", "Ines"):
        assert private not in everything


def test_a_live_view_that_breaks_in_the_middle_is_sent_once(receiver, monkeypatch):
    async def news(_):
        yield "data: 1\n\n"
        broken()

    monkeypatch.setattr(orders, "news", news)
    book.jobs[CASE] = {**ORDER, "status": "running"}
    with fastapi_running() as port, pytest.raises(http.client.IncompleteRead):
        asking(port)(f"/api/live/{CASE}")
    [event] = events(receiver)
    assert event["exception"]["values"][-1]["type"] == "ValueError"
    assert event["extra"]["kept back"] == 0


def test_an_error_page_that_is_missing_is_sent(receiver, monkeypatch):
    def gone(_):
        raise FileNotFoundError(2, "No such file", "/home/someone/error.html")

    monkeypatch.setattr(pages, "error_page", gone)
    with fastapi_running() as port:
        assert asking(port)("/nowhere", headers={"Accept": "text/html"})[0] == 404
    [event] = events(receiver)
    assert event["exception"]["values"][0]["value"] == "ENOENT"
    assert b"someone" not in receiver.got[0].body


def test_a_failed_repair_is_sent_although_the_case_goes_on(receiver, monkeypatch):
    journal.writing.case = CASE
    book.jobs[CASE] = {**ORDER, "status": "running"}
    monkeypatch.setattr(checks, "problems_with", lambda *_: [SimpleNamespace(kind="slip")])
    monkeypatch.setattr(checks, "forgivable", lambda _: True)
    monkeypatch.setattr(repairing, "rewrite", broken)
    case = {"cities": []}
    assert repairing.repaired(case, "case.json", {}, {}, None)[0] is case
    assert events(receiver)[0]["tags"]["stage"] == "repair"


def test_a_queue_that_cannot_be_kept_is_sent(receiver, monkeypatch, tmp_path):
    def full(*_):
        raise OSError(28, "No space left", f"/cases/{CASE}")

    monkeypatch.setattr(book.files, "save", full)
    book.change(CASE, status="queued")
    (tmp_path / "queue").write_text("not json")
    desk.carry_on()
    causes = [event["exception"]["values"][-1] for event in events(receiver)]
    assert [cause["type"] for cause in causes] == ["OSError", "JSONDecodeError"]
    assert causes[0]["value"] == "ENOSPC"


def test_only_a_code_is_taken_from_an_error(receiver):
    def refused():
        raise urllib.error.HTTPError(f"http://nod/{CASE}", 503, SECRET, {}, None)

    sentry.report(caught(refused))
    assert events(receiver)[0]["exception"]["values"][0]["value"] == "HTTP 503"
    assert CASE.encode() not in receiver.got[0].body


@pytest.mark.parametrize(
    "error",
    [
        OSError(SECRET, "x"),
        urllib.error.HTTPError("", SECRET, "", {}, None),
        # These two count in their own way, so the name of a system error would point to the wrong cause.
        ssl.SSLError(1, "certificate verify failed"),
        socket.gaierror(8, "not known"),
    ],
    ids=["words", "http words", "certificate", "name"],
)
def test_a_code_is_a_number_of_the_system_or_of_http(error):
    assert sentry.code_of(error) == ""


def test_an_order_damaged_in_the_queue_is_sent_and_costs_only_itself(receiver, tmp_path):
    (tmp_path / "queue").write_text(json.dumps({CASE: {"status": SECRET}}))
    assert book.saved() == {}
    [event] = events(receiver)
    assert event["exception"]["values"][-1]["type"] == "ValidationError"
    assert b"Ines" not in receiver.got[0].body


# ---------- When Sentry has a bad day ----------


def test_an_error_that_did_not_arrive_may_go_again_soon(receiver, now, capsys):
    receiver.code = 503
    for _ in range(3):
        sentry.report(caught(broken))
    sentry.waiting.join()
    assert len(receiver.got) == 1  # a Sentry in trouble is not asked each time
    receiver.code = 200
    now.time += sentry.AGAIN
    sentry.report(caught(broken))
    assert events(receiver)[-1]["extra"]["kept back"] == 3
    now.time += sentry.AGAIN
    sentry.report(caught(broken))
    assert len(events(receiver)) == 2  # it arrived, so the hour counts
    assert "HTTP 503" in capsys.readouterr().out


def test_a_full_queue_does_not_lose_the_count(receiver, monkeypatch, now):
    with monkeypatch.context() as patch:
        patch.setattr(sentry, "waiting", queue.Queue(1))
        sentry.waiting.put(None)
        patch.setattr(sentry, "sender", threading.current_thread())  # nobody empties the queue
        for _ in range(3):
            sentry.report(caught(broken))
    now.time += sentry.AGAIN
    sentry.report(caught(broken))
    assert [event["extra"]["kept back"] for event in events(receiver)] == [3]


def test_a_thread_that_cannot_start_is_tried_again(receiver, monkeypatch, now, capsys):
    def no_room(_):
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr(sentry, "waiting", queue.Queue(sentry.MOST_WAITING))
    monkeypatch.setattr(sentry, "sender", None)
    with monkeypatch.context() as patch:
        patch.setattr(threading.Thread, "start", no_room)
        sentry.report(caught(broken))
    assert "Sentry was not told: RuntimeError" in capsys.readouterr().out
    now.time += sentry.AGAIN
    sentry.report(caught(broken))
    assert sentry.sender.is_alive()
    assert len(events(receiver)) == 1


def test_a_sender_that_died_is_replaced(receiver, monkeypatch):
    monkeypatch.setattr(sentry, "waiting", queue.Queue(sentry.MOST_WAITING))
    monkeypatch.setattr(sentry, "sender", threading.Thread())  # one that is not running
    sentry.report(caught(broken))
    assert sentry.sender.is_alive()
    assert len(events(receiver)) == 1


def test_the_key_is_not_taken_to_another_address(receiver, capsys):
    receiver.code = 302
    sentry.report(caught(broken))
    sentry.waiting.join()
    assert [one.path for one in receiver.got] == ["/api/42/envelope/"]
    assert "Sentry did not take an error: HTTPError HTTP 302" in capsys.readouterr().out


def test_a_slow_sentry_holds_nobody_up(receiver, monkeypatch):
    receiver.may_answer.clear()
    monkeypatch.setattr(sentry, "QUIET", 0)  # so every one of them wants to go out
    before = time.monotonic()
    for _ in range(sentry.MOST_WAITING + 50):
        sentry.report(caught(broken))
    assert time.monotonic() - before < 2
    assert sentry.waiting.qsize() <= sentry.MOST_WAITING
    receiver.may_answer.set()
    assert 0 < len(events(receiver)) <= sentry.MOST_WAITING + 1


def test_a_sentry_that_is_gone_or_refuses_costs_one_line_in_the_log(receiver, monkeypatch, capsys):
    receiver.code = 429
    sentry.report(caught(broken))
    sentry.waiting.join()
    assert "Sentry did not take an error: HTTPError HTTP 429" in capsys.readouterr().out
    monkeypatch.setattr(sentry, "TARGET", ("http://127.0.0.1:9/api/1/envelope/", "the-key"))
    monkeypatch.setattr(sentry, "heard", {})
    sentry.report(caught(broken))
    sentry.waiting.join()
    said = capsys.readouterr().out
    assert "Sentry did not take an error: URLError" in said
    assert "the-key" not in said
    receiver.code = 200
    monkeypatch.setattr(sentry, "TARGET", sentry.target())
    monkeypatch.setattr(sentry, "heard", {})
    sentry.report(caught(broken))
    assert len(events(receiver)) == 2  # the sender is still at work


def test_an_error_nobody_can_describe_stops_nothing(receiver, monkeypatch, capsys):
    monkeypatch.setattr(sentry, "described", lambda _: 1 / 0)
    sentry.report(caught(broken))
    assert events(receiver) == []
    assert "ZeroDivisionError" in capsys.readouterr().out


# ---------- The same error again ----------


def test_the_same_error_is_sent_once_an_hour_with_the_number_kept_back(receiver, monkeypatch):
    now = SimpleNamespace(time=1000.0)
    monkeypatch.setattr(sentry, "clock", lambda: now.time)
    for n in range(300):
        sentry.report(caught(lambda n=n: broken(f"other words {n}")))
    assert len(events(receiver)) == 1
    now.time += sentry.QUIET
    sentry.report(caught(lambda: broken("once more")))
    assert [event["extra"]["kept back"] for event in events(receiver)] == [0, 299]


def test_errors_from_two_places_are_two_errors(receiver, monkeypatch):
    def refused(*_, **__):
        raise urllib.error.HTTPError("", 503, "", {}, None)

    with monkeypatch.context() as patch:
        patch.setattr(outside.urllib.request, "urlopen", refused)
        nod = caught(lambda: outside.call("http://nod"))
        solver = caught(lambda: repairing.ai.chat("model", "low", "hello"))
    for error in (nod, solver, nod):
        sentry.report(error)
    assert len(events(receiver)) == 2


def test_many_different_errors_have_a_limit_too(receiver, monkeypatch):
    now = SimpleNamespace(time=1000.0)
    monkeypatch.setattr(sentry, "clock", lambda: now.time)
    kinds = [type(f"Kind{n}", (Exception,), {}) for n in range(sentry.MOST_KINDS + 5)]
    for kind in kinds:
        sentry.report(kind())
        sentry.waiting.join()
    assert len(receiver.got) == len(sentry.heard) == sentry.MOST_KINDS
    now.time += sentry.QUIET
    sentry.report(kinds[-1]())
    assert len(events(receiver)) == sentry.MOST_KINDS + 1


# ---------- The setting ----------


def test_without_the_setting_nothing_happens(monkeypatch, tmp_path):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    monkeypatch.setattr(sentry, "FILE", tmp_path / "sentry-dsn")
    assert sentry.target() is None
    sentry.FILE.write_text("\n")
    assert sentry.target() is None
    monkeypatch.setattr(sentry, "described", lambda _: pytest.fail("it looked at the error"))
    sentry.report(caught(broken))
    assert sentry.heard == {}


def test_an_empty_setting_wins_over_the_file(monkeypatch, tmp_path):
    monkeypatch.setattr(sentry, "FILE", tmp_path / "sentry-dsn")
    sentry.FILE.write_text("https://the-key@o1.ingest.de.sentry.io/42")
    monkeypatch.setenv("SENTRY_DSN", "")
    assert sentry.target() is None


def test_the_address_comes_from_a_file_beside_the_game(monkeypatch, tmp_path):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert settings.HERE.parent.parent / "sentry-dsn" == sentry.FILE
    monkeypatch.setattr(sentry, "FILE", tmp_path / "sentry-dsn")
    sentry.FILE.write_text("https://the-key@o1.ingest.de.sentry.io/42\n")
    assert sentry.target() == ("https://o1.ingest.de.sentry.io/api/42/envelope/", "the-key")


@pytest.mark.parametrize(
    "dsn", ["the-key", "https://o1.sentry.io/42", "https://the-key@o1.sentry.io/", "ftp://the-key@x/42", "https://the-key@[x/42", "https://the-key@x:abc/42", "https://the-key@x:99999/42"]
)  # fmt: skip
def test_a_wrong_address_only_switches_it_off(monkeypatch, capsys, dsn):
    monkeypatch.setenv("SENTRY_DSN", dsn)
    assert sentry.target() is None
    said = capsys.readouterr().out
    assert "Sentry is off" in said
    assert "the-key" not in said


def test_a_file_we_may_not_read_does_not_stop_the_game(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    monkeypatch.setattr(sentry, "FILE", tmp_path)  # a folder, because root may read any file
    assert sentry.target() is None
    assert "Sentry is off" in capsys.readouterr().out
