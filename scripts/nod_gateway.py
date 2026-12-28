"""Lets nod's server container use the Sprite's OpenRouter connector, which only the Sprite itself can reach.
It also asks Claude to cache what nod sends again and again, labels each call with its case, and notes what it cost,
in numbers only, for game/records.py.

Run on the Sprite: CONNECTOR_URL=<gateway_base_url> python3 nod_gateway.py
"""

import http.client
import json
import os
import re
import sys
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

CONNECTOR = urlsplit(os.environ.get("CONNECTOR_URL", ""))
BIND = os.environ.get("BIND", "172.21.0.1")
PORT = int(os.environ.get("PORT", "4311"))
# shortcut: assumes nod's outbound network is a /24 or its containers sit in the first 254 addresses, change if it grows.
NETWORK = BIND.rsplit(".", 1)[0] + "."
MAX_BODY = 50_000_000
# These belong to one connection, or would replace the connector's own key.
DROP = {
    "host",
    "authorization",
    "connection",
    "keep-alive",
    "transfer-encoding",
    "content-length",
    "expect",
    "upgrade",
    "accept-encoding",  # a compressed answer would hide its cost from note()
    "te",
    "trailer",
}


GAME = Path(__file__).resolve().parents[1] / "game"
CASE = re.compile(r"case-([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\.json")


def mark(message):
    """Ends a cached part at the last text of a message. Says whether there was one."""
    content = message.get("content")
    if content and isinstance(content, str):
        content = message["content"] = [{"type": "text", "text": content}]
    for block in reversed(content or []):
        if block.get("text"):  # Claude refuses a mark on an empty text
            block["cache_control"] = {"type": "ephemeral"}
            return True
    return False


def cached(body):
    """Claude reads text it has just seen for a tenth of the price, but only up to a mark. nod's library sets the
    same three marks when it talks to OpenRouter itself. It does not know that this bridge leads there."""
    try:
        if b'"cache_control"' in body:
            return body
        sent = json.loads(body)
        if not sent["model"].startswith("anthropic/"):
            return body
        rules = [one for one in sent["messages"] if one["role"] == "system"]
        talk = [one for one in sent["messages"] if one["role"] != "system"]
        any(map(mark, rules))  # stops at the first one with a text
        any(map(mark, reversed(talk)))
        if tools := sent.get("tools"):
            tools[-1]["cache_control"] = {"type": "ephemeral"}
        return json.dumps(sent).encode()
    except Exception:  # a call without marks only costs more
        return body


def usage_in(end):
    """The last token count in the end of an answer, streamed or not."""
    for found in reversed(list(re.finditer(rb'"usage":\s*(?=\{)', end))):
        try:
            return json.JSONDecoder().raw_decode(end[found.end() :].decode(errors="replace"))[0]
        except ValueError:
            pass
    return {}


def game_records():
    if str(GAME) not in sys.path:
        sys.path.append(str(GAME))
    import records  # noqa: PLC0415 - here, so a broken game file cannot stop the bridge

    return records


def mentioned(body):
    """The case ids in a call, the most frequent first."""
    return [name for name, _ in Counter(CASE.findall(body.decode(errors="replace"))).most_common()]


def labelled(body):
    """Adds which case, release and brief a call belongs to, for the tracing at OpenRouter. Never a case id."""
    try:
        sent = json.loads(body)
        if not isinstance(sent["messages"], list) or "trace" in sent:
            return body
        sent["trace"] = game_records().trace(GAME / "cases", mentioned(body), "nod")
        return json.dumps(sent).encode()
    except Exception:  # a call without a label is only harder to find
        return body


def note(body, status, seconds, end):
    """nod must never fail or wait long because of this, not even if the game's files are broken."""
    try:
        records = game_records()
        model = json.loads(body).get("model")
        records.call(GAME / "cases", mentioned(body), (model, status, seconds), usage_in(end))
    except Exception as error:
        print("cost not noted:", repr(error), flush=True)


def plain_path(path):
    """Only plain API paths: the same host also serves the Sprite's management API."""
    return bool(re.fullmatch(r"/v1/[\w./:-]+(\?[^#]*)?", path, re.A)) and not re.search(
        r"\.\.|/\.|//", path
    )


class Gateway(BaseHTTPRequestHandler):
    timeout = 60

    def log_message(self, *args):
        pass

    def refuse(self, code):
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def body(self):
        if "chunked" not in self.headers.get("Transfer-Encoding", "").lower():
            size = int(self.headers.get("Content-Length", 0))
            if not 0 <= size <= MAX_BODY:
                raise ValueError("body too large")
            return self.rfile.read(size)
        data = b""
        while size := int(self.rfile.readline(100).split(b";")[0], 16):
            if size < 0 or len(data) + size > MAX_BODY:
                raise ValueError("body too large")
            data += self.rfile.read(size)
            self.rfile.readline(10)
        return data

    def forward(self):
        # nod's browser container opens untrusted pages and can reach this port, so only nod's own network may spend.
        if not self.client_address[0].startswith(NETWORK):
            return self.refuse(403)
        if not plain_path(self.path):
            return self.refuse(404)
        try:
            body = self.body()
        except ValueError:
            return self.refuse(400)
        asked = labelled(cached(body))
        headers = {k: v for k, v in self.headers.items() if k.lower() not in DROP}
        # Models can think for minutes before the first byte.
        upstream = http.client.HTTPConnection(CONNECTOR.hostname, CONNECTOR.port or 80, timeout=600)
        started = False
        since, status, end = time.monotonic(), 502, b""
        try:
            upstream.request(self.command, CONNECTOR.path + self.path, asked or None, headers)
            reply = upstream.getresponse()
            started, status = True, reply.status
            self.send_response(reply.status)
            for key, value in reply.getheaders():
                if key.lower() not in DROP | {"date", "server"}:
                    self.send_header(key, value)
            self.end_headers()  # HTTP/1.0: closing the connection marks the end
            while chunk := reply.read1(65536):  # passes a stream on as it arrives
                self.wfile.write(chunk)
                end = (end + chunk)[-65536:]
        except (OSError, http.client.HTTPException) as error:
            print("gateway:", repr(error), flush=True)
            if not started:
                self.refuse(502)
        finally:
            upstream.close()
            if self.command == "POST":
                note(body, status, time.monotonic() - since, end)

    do_GET = do_POST = forward


if __name__ == "__main__":
    if CONNECTOR.scheme != "http" or not CONNECTOR.hostname:
        raise SystemExit("Set CONNECTOR_URL to the connector's http address.")
    print(f"nod gateway on {BIND}:{PORT}", flush=True)
    ThreadingHTTPServer((BIND, PORT), Gateway).serve_forever()
