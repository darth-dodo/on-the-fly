"""The pages and their files. Included last, because its last route takes every address that is left."""

import re
from pathlib import Path

from fastapi import APIRouter, Request, Response

from onthefly.catalogue import cases
from onthefly.shared import journal, settings
from onthefly.web import answers, pages

router = APIRouter()


@router.api_route("/health", methods=["GET", "HEAD"])
def health():
    return answers.Json({"status": "ok", "commit": settings.COMMIT})


def page_of_case(url):
    try:
        return pages.shared(url)
    except (OSError, ValueError, LookupError, TypeError) as error:  # only the preview is lost
        journal.log("preview:", repr(error))
        return pages.html_file("index.html")


def instead(name):
    """The nearest picture there is. An older one has no WebP copy, and the oldest have no card of their own."""
    full = name.replace("card-", "city-", 1)
    others = (name.replace(".webp", ".jpg"), full, full.replace(".webp", ".jpg"))
    return next((one for one in others if (settings.HERE / one).is_file()), name)


@router.api_route("/{address:path}", methods=["GET", "HEAD"])
def page_or_file(request: Request):
    url, query = request.url.path, request.url.query
    # Links from before the pages had addresses: /?case=lisbon
    old = re.search(r"(?:^|&)case=([a-z0-9-]+)(?:&|$)", query) if url == "/" else None
    if old and cases.playable(old[1]):
        url = "/" + old[1]
    # /lisbon/, /Lisbon and pages that moved. Only to a page that exists, so never to another website.
    page = "/" + url.strip("/").lower()
    page = pages.MOVED.get(page, page)
    if url != page and (page in pages.PAGES or cases.playable(page[1:])):
        return Response(
            status_code=301,
            headers={"Location": page + (f"?{query}" if query else "")},
            media_type=answers.HTML,
        )
    if cases.playable(url[1:]):
        return Response(page_of_case(url), media_type=answers.HTML)
    if url in pages.OWN_WORDS:
        return Response(pages.own_words(url), media_type=answers.HTML)
    name = pages.PAGES.get(url) or url[1:]
    if name.startswith("assets/") and not (settings.HERE / name).is_file():
        name = instead(name)
    if not pages.PUBLIC.fullmatch(name) or not (settings.HERE / name).is_file():
        raise answers.not_found()
    if name.endswith(".html"):
        return Response(pages.html_file(name), media_type=answers.HTML)
    # A day and not longer: while a deploy copies its files, the old version can hand out a new script.
    kept = name.endswith(".js") and query and query == pages.version()
    return Response(
        (settings.HERE / name).read_bytes(),
        headers={"Cache-Control": answers.A_DAY} if kept else None,
        media_type=pages.TYPES[Path(name).suffix],
    )
