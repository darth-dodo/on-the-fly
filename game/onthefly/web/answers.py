"""How every answer looks: our own JSON and error pages, and headers that no route can forget."""

import json
import traceback
from typing import Any

import limits
from fastapi import Request, Response
from fastapi.exceptions import HTTPException
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from onthefly.catalogue import cases
from onthefly.shared import sentry
from onthefly.web import pages

HTML = pages.TYPES[".html"]
# A phone shows a page it kept when a tab is reopened, even with no-cache, but loads new scripts for it.
KEEP = {
    "image/jpeg": "public, max-age=86400",
    "image/webp": "public, max-age=86400",
    "audio/mpeg": "public, max-age=86400",
    "audio/flac": "public, max-age=86400",
    "font/woff2": "public, max-age=86400",
    HTML: "no-store",
}


class Json(Response):
    """With the spaces that json.dumps writes, because the scripts of a deploy read /health with sed."""

    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False).encode()


def not_found():
    return HTTPException(404, "Not found")


def wants_page(request):
    """Someone looking at a browser window, and not a script, a picture or the API."""
    return (
        request.method in ("GET", "HEAD")
        and "text/html" in request.headers.get("Accept", "")
        and not request.url.path.startswith(("/api/", "/assets/"))
    )


def error(request, code, words, headers=None):
    if wants_page(request):
        try:
            return Response(pages.error_page(code), code, headers, HTML)
        except OSError as problem:
            traceback.print_exc()  # the JSON is still an answer
            sentry.report(problem)
    return Json({"error": words}, code, headers)


def refused(request, problem):
    """A route's own refusal, or an address nobody answers. A wrong method there says no more than a wrong address."""
    if problem.status_code == 405:
        problem = not_found()
    return error(request, problem.status_code, problem.detail)


def broken(request, problem):
    """For our log and Sentry. The visitor learns nothing about it."""
    traceback.print_exception(problem)
    sentry.report(problem)
    request.scope["noted"] = True
    return error(request, 500, "Something went wrong.")


def too_many(request):
    """The seconds to wait when this visitor asks too often. An order counts as a call here, and once more at the desk."""
    path = request.url.path
    if path == "/health":
        return None
    kind = "api" if path.startswith("/api/") else "page"
    if request.method == "POST" and path == "/api/play":
        kind = "play"
    return limits.take(kind, limits.address_in(request.headers))


class Envelope:
    """Around the finished app, so also around the answer to a crash, which FastAPI gives outside its own middleware."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        # As it was sent. Decoded, /%6cisbon would be a second address of /lisbon.
        path = scope["path"] = scope["raw_path"].decode("latin-1")
        address = f"{path}?{scope['query_string'].decode('latin-1')}"

        async def with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.update(pages.HEADERS)
                headers.setdefault(
                    "Cache-Control", KEEP.get(headers.get("Content-Type", ""), "no-cache")
                )
                # Whether or not the case exists, or the header would tell.
                if cases.ANY_ID.search(address.lower()):
                    headers["X-Robots-Tag"] = "noindex"
            await send(message)

        request = Request(scope)
        if wait := too_many(request):
            words = "That was a lot in one minute. Please wait a minute and try again."
            answer = error(request, 429, words, {"Retry-After": str(wait)})
            return await answer(scope, receive, with_headers)
        try:
            await self.app(scope, receive, with_headers)
        except Exception as problem:  # FastAPI raises it once more after the answer
            if not scope.get("noted"):  # it broke in the middle of an answer
                traceback.print_exc()
                sentry.report(problem)
