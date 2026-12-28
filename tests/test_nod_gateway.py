import http.client
import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import nod_gateway
import pytest
import records


def serve(handler):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, args=(0.01,), daemon=True).start()
    return httpd


@pytest.fixture
def bridge(monkeypatch, tmp_path):
    monkeypatch.setattr(nod_gateway, "GAME", tmp_path)
    (tmp_path / "cases").mkdir()
    seen = []
    second = threading.Event()

    class Connector(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            seen.append((self.path, dict(self.headers), body))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write(b"data: one\n\n")
            second.wait(5)
            self.wfile.write(b"data: two\n\n")

    upstream, front = serve(Connector), serve(nod_gateway.Gateway)
    monkeypatch.setattr(
        nod_gateway, "CONNECTOR", urlsplit(f"http://127.0.0.1:{upstream.server_port}/gw")
    )
    monkeypatch.setattr(nod_gateway, "NETWORK", "127.0.0.")
    yield http.client.HTTPConnection("127.0.0.1", front.server_port, timeout=5), seen, second
    for httpd in (front, upstream):
        httpd.shutdown()
        httpd.server_close()


@pytest.mark.parametrize("chunked", [False, True])
def test_streams_the_reply_and_drops_nods_own_key(bridge, chunked):
    connection, seen, second = bridge
    body = iter([b'{"a"', b":1}"]) if chunked else b'{"a":1}'
    connection.request(
        "POST",
        "/v1/chat/completions?x=1",
        body,
        {"Authorization": "Bearer fake", "X-Title": "nod"},
        encode_chunked=chunked,
    )
    reply = connection.getresponse()
    assert reply.read1() == b"data: one\n\n"  # arrives before the connector has finished
    second.set()
    assert reply.read() == b"data: two\n\n"
    path, headers, sent = seen[0]
    assert (path, sent) == ("/gw/v1/chat/completions?x=1", b'{"a":1}')
    assert headers["X-Title"] == "nod"
    assert "Authorization" not in headers


def test_other_networks_are_refused(bridge, monkeypatch):
    connection, seen, _ = bridge
    monkeypatch.setattr(nod_gateway, "NETWORK", "10.0.0.")
    connection.request("POST", "/v1/chat/completions", b"{}")
    assert connection.getresponse().status == 403
    assert seen == []


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/v1",
        "/v2/x",
        "/v1/../services",
        "/v1/./x",
        "/v1//x",
        "/v1/%2e%2e/x",
        "/v1/x\n",
        "http://x/v1/y",
    ],
)
def test_only_plain_api_paths(path):
    assert not nod_gateway.plain_path(path)


def test_plain_paths_pass():
    assert nod_gateway.plain_path("/v1/models/anthropic/claude-haiku-5.5?x=a/b")


ORDER = dict.fromkeys(("place", "loot", "subject", "mood", "who"), "any")


def noted(tmp_path):
    with records.opened(tmp_path / "cases") as db:
        return db.execute(
            "SELECT attempt, model, status, sent, cached, written, cost FROM calls"
        ).fetchall()


def test_a_call_is_noted_with_its_case_and_cost(tmp_path, monkeypatch):
    monkeypatch.setattr(nod_gateway, "GAME", tmp_path)
    cases = tmp_path / "cases"
    cases.mkdir()
    old, running, other = (str(uuid.uuid4()) for _ in range(3))
    for case_id in (old, running, other):
        records.begin(cases, case_id, ORDER)
    records.end(cases, old, "done")
    says = f"case-{old}.json " * 3 + f"case-{running}.json " * 2 + f"case-{other}.json"
    body = json.dumps({"model": "a/b", "messages": [{"content": says}]}).encode()
    usage = {"prompt_tokens": 900, "completion_tokens": 100, "cost": 0.0125}
    usage["prompt_tokens_details"] = {"cached_tokens": 800}
    end = b'data: {"choices":[],"usage":' + json.dumps(usage).encode() + b"}\n\ndata: [DONE]\n\n"
    nod_gateway.note(body, 200, 1.23, end)
    nod_gateway.note(b'{"model": "a/b"}', 200, 1, b"data: cut off")
    assert noted(tmp_path) == [
        (running, "a/b", 200, 900, 800, 100, 0.0125),
        (None, "a/b", 200, None, None, None, None),
    ]
    records.step(cases, running, "stage", "research")
    said = "\n".join(records.report(cases))
    assert "1 AI calls, 0 failed, 1,000 tokens, $0.01" in said
    assert "Calls that belong to no case: 1 AI calls, 1 failed" in said


def test_an_answer_passes_even_if_it_cannot_be_noted(bridge, tmp_path):
    (tmp_path / "cases").rmdir()
    connection, _, second = bridge
    second.set()
    connection.request("POST", "/v1/chat/completions", b"{}", {"Accept-Encoding": "gzip"})
    assert connection.getresponse().read() == b"data: one\n\ndata: two\n\n"
    assert "gzip" not in bridge[1][0][1].get("Accept-Encoding", "")


def test_the_bridge_notes_every_call_to_the_ai(bridge, tmp_path):
    connection, _, second = bridge
    second.set()
    connection.request("POST", "/v1/chat/completions", b'{"model": "a/b"}')
    connection.getresponse().read()  # the bridge hangs up after it has noted the call
    assert [row[:3] for row in noted(tmp_path)] == [(None, "a/b", 200)]
