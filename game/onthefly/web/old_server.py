"""The web part on Python's own server."""

import gzip
import json
import math
import os
import re
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import limits
import records
from check_case import load
from hide import hidden
from pydantic import ValidationError

from onthefly import desk
from onthefly.catalogue import cases
from onthefly.orders import book
from onthefly.shared import ai, journal, settings
from onthefly.web import pages
from onthefly.writing import live_view


class Handler(BaseHTTPRequestHandler):
    timeout = 30  # a silent connection must not hold its thread

    def log_message(self, *args):
        pass

    def end_headers(self):
        # Whether or not the case exists, or the header would tell.
        if cases.ANY_ID.search(getattr(self, "path", "").lower()):
            self.send_header("X-Robots-Tag", "noindex")
        super().end_headers()

    def wants_page(self):
        """Someone looking at a browser window, and not a script, a picture or the API."""
        return (
            self.command in ("GET", "HEAD")
            and "text/html" in self.headers.get("Accept", "")
            and not self.path.startswith(("/api/", "/assets/"))
        )

    def reply(self, code, body, kind="application/json", location=None, wait=None):
        if code >= 400 and self.wants_page():
            try:
                body, kind = pages.error_page(code), pages.TYPES[".html"]
            except OSError:
                traceback.print_exc()  # the JSON is still an answer
        body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        if kind not in ("image/jpeg", "audio/mpeg") and body:  # these are compressed already
            self.send_header("Vary", "Accept-Encoding")
            if "gzip" in self.headers.get("Accept-Encoding", ""):
                body = gzip.compress(body, 6)
                self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        if location:
            self.send_header("Location", location)
        if wait:
            self.send_header("Retry-After", str(wait))
        # A phone shows a page it kept when a tab is reopened, even with no-cache, but loads new scripts for it.
        keep = dict.fromkeys(("image/jpeg", "audio/mpeg"), "public, max-age=86400")
        keep[pages.TYPES[".html"]] = "no-store"
        self.send_header("Cache-Control", keep.get(kind, "no-cache"))
        for name, value in pages.HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def answer(self, route):
        try:
            url = self.path.split("?")[0]
            if wait := self.too_many(url):
                error = "That was a lot in one minute. Please wait a minute and try again."
                return self.reply(429, {"error": error}, wait=wait)
            route(url)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass  # the visitor left
        except Exception:
            traceback.print_exc()
            self.reply(500, {"error": "Something went wrong."})

    def too_many(self, url):
        """The seconds to wait when this visitor asks too often. An order counts as a call here, and once more in start_case."""
        if url == "/health":
            return None
        kind = "api" if url.startswith("/api/") else "page"
        if self.command == "POST" and url == "/api/play":
            kind = "play"
        return limits.take(kind, limits.address_in(self.headers))

    def do_GET(self):
        self.answer(self.read)

    do_HEAD = do_GET  # uptime monitors and link previews

    def do_POST(self):
        self.answer(self.start)

    def read(self, url):
        if url == "/health":
            return self.reply(200, {"status": "ok", "commit": settings.COMMIT})
        if url == "/api/cases":
            return self.reply(200, cases.public_cases())
        if url == "/api/most-played":
            return self.reply(200, cases.most_played())
        if url == "/api/job":
            return self.reply(200, book.summary())
        # Apart from the job, because the front page must not wait for OpenRouter.
        if url == "/api/credit":
            return self.reply(200, {"outOfCredit": ai.out_of_credit()})
        if one := pages.ONE_CASE.fullmatch(url):  # knowing the id is what lets you in
            kind, case_id = one.groups()
            if kind == "live":
                return self.live(case_id)
            if case_id in hidden(settings.CASES):
                return self.reply(404, {"error": "Not found"})
            file = settings.CASES / f"{case_id}.json"
            if kind == "job" and case_id in book.jobs:
                job = book.job_of(case_id)
                if job["status"] != "done" or file.is_file():  # it may have been deleted
                    return self.reply(200, job)
            if file.is_file():
                c = load(file)
                # The queue forgets old jobs, but whoever ordered the case still finds it.
                done = {"id": case_id, "status": "done", "title": c["title"], **c.get("order", {})}
                return self.reply(200, c if kind == "case" else done)
            return self.reply(404, {"error": "Not found"})
        # Links from before the pages had addresses: /?case=lisbon
        old = re.search(r"[?&]case=([a-z0-9-]+)(?:&|$)", self.path) if url == "/" else None
        if old and cases.playable(old[1]):
            url = "/" + old[1]
        # /lisbon/, /Lisbon and pages that moved. Only to a page that exists, so never to another website.
        page = "/" + url.strip("/").lower()
        page = pages.MOVED.get(page, page)
        if url != page and (page in pages.PAGES or cases.playable(page[1:])):
            return self.reply(301, b"", pages.TYPES[".html"], page + self.path[len(url) :])
        if cases.playable(url[1:]):
            try:
                page = pages.shared(url)
            except (
                OSError,
                ValueError,
                LookupError,
                TypeError,
            ) as error:  # only the preview is lost
                journal.log("preview:", repr(error))
                page = pages.html_file("index.html").encode()
            return self.reply(200, page, pages.TYPES[".html"])
        if url in pages.OWN_WORDS:
            return self.reply(200, pages.own_words(url), pages.TYPES[".html"])
        name = pages.PAGES.get(url) or url[1:]
        if name.startswith("assets/card-") and not (settings.HERE / name).is_file():
            name = name.replace("card-", "city-", 1)  # made before cards had their own size
        if not pages.PUBLIC.fullmatch(name) or not (settings.HERE / name).is_file():
            return self.reply(404, {"error": "Not found"})
        body = (
            pages.html_file(name).encode()
            if name.endswith(".html")
            else (settings.HERE / name).read_bytes()
        )
        self.reply(200, body, pages.TYPES[Path(name).suffix])

    def live(self, case_id):
        lines = live_view.told.setdefault(case_id, []) if case_id in book.jobs else []
        # 204 tells the browser to stop asking. The board on the page works without this stream.
        if (
            self.command == "HEAD"
            or case_id not in book.with_status("running")
            or not live_view.seats.acquire(blocking=False)
        ):
            return self.reply(204, b"")
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store, no-transform")
            self.send_header("X-Accel-Buffering", "no")
            for name, value in pages.HEADERS.items():
                self.send_header(name, value)
            self.end_headers()
            sent = 0
            while case_id in book.with_status("running"):
                with live_view.news:
                    if len(lines) == sent:
                        live_view.news.wait(15)
                    fresh = lines[sent:]
                sent += len(fresh)
                text = "".join(f"data: {json.dumps(line)}\n\n" for line in fresh)
                self.wfile.write(text.encode() or b": still here\n\n")
        finally:
            live_view.seats.release()

    def start(self, url):
        if url not in ("/api/new", "/api/play"):
            return self.reply(404, {"error": "Not found"})
        # Other websites cannot send this header, so they cannot spend money or count plays here.
        if self.headers.get("X-New-Case") != "1":
            return self.reply(403, {"error": "Start a new case from the game."})
        try:
            size = int(self.headers.get("Content-Length", 0))
            sent = json.loads(self.rfile.read(size)) if 0 < size <= 1000 else None
        except ValueError:
            sent = None
        if url == "/api/new":
            code, body = desk.start_case(sent, limits.address_in(self.headers))
            wait = math.ceil(body["again"] / 1000 - limits.clock()) if "again" in body else None
            return self.reply(code, body, wait=wait)
        try:
            told = cases.Play.model_validate(sent)
        except ValidationError:
            return self.reply(400, {"error": "No such case or word."})
        journal.record(records.play, told.case, told.what)
        self.reply(204, b"")


def serve(host, port):
    web = ThreadingHTTPServer((host, port), Handler)
    if book.only_copy():
        desk.carry_on()
    try:
        web.serve_forever()
    except KeyboardInterrupt:
        os._exit(0)  # without waiting for the writers: the queue is saved
