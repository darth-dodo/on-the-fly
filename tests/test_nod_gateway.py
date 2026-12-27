import http.client
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import nod_gateway
import pytest


def serve(handler):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, args=(0.01,), daemon=True).start()
    return httpd


@pytest.fixture
def bridge(monkeypatch):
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
