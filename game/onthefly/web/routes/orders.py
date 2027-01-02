"""Ordering a case and following it."""

import json
import math
import time

import anyio
import devices
import limits
from anyio import to_thread
from fastapi import APIRouter, Request, Response
from fastapi.responses import StreamingResponse
from hide import hidden

from onthefly import desk
from onthefly.catalogue import cases
from onthefly.orders import book, menu, person
from onthefly.shared import ai, settings
from onthefly.web import answers
from onthefly.web.dependencies import CaseId, Sent
from onthefly.writing import live_view

router = APIRouter(prefix="/api")

# The check of the credit can take 6 seconds, and everyone waits for the same one. With a few places of its own,
# it cannot take the threads that send the pages.
asking = anyio.CapacityLimiter(5)
LOOK = 0.5  # seconds between two looks at the new lines
SIGN_OF_LIFE = 15  # seconds
# Well known cities on the order page that no public case visits. Their pictures are in the repo, so they give nothing away.
DRAWN = {
    ("Buenos Aires", "Argentina"): {"picture": "buenosaires"},
    ("New York City", "United States"): {"picture": "newyorkcity"},
}


@router.api_route("/job", methods=["GET", "HEAD"])
def summary():
    key = person.site_key()  # the page needs it before it can send an order
    return answers.Json({**book.summary(), **({"check": key} if key else {})})


@router.api_route("/starts", methods=["GET", "HEAD"])
def starts():
    """The cities a case can begin in. The order page asks for them when somebody opens the further choices."""
    # Else only pictures from public cases: the others would tell where private ones went
    built_in = (settings.HERE / "case.js", settings.HERE / "case-2.js")
    pictures = DRAWN | {
        (city["name"], city["country"].replace("Türkiye", "Turkey")): {"picture": city["id"]}
        for case in [*map(cases.load, built_in), *cases.public_cases()]
        for city in case["cities"]
        if (settings.HERE / f"assets/city-{city['id']}.jpg").is_file()
    }
    return answers.Json(
        [
            {"name": name, **city, **pictures.get((name, city["country"]), {})}
            for name, city in menu.STARTS.items()
        ]
    )


# Apart from the job, because the front page must not wait for OpenRouter.
@router.api_route("/credit", methods=["GET", "HEAD"])
async def credit():
    return answers.Json({"outOfCredit": await to_thread.run_sync(ai.out_of_credit, limiter=asking)})


@router.post("/new")
async def new(request: Request, sent: Sent):
    visitor = limits.who_orders(request.headers)
    ours = devices.known(request.headers.get(limits.DEVICE_HEADER, ""))

    def sent_by_person():
        return ours or person.sent_it(request.headers.get(person.HEADER))

    code, body = await to_thread.run_sync(
        desk.start_case, sent, visitor, sent_by_person, ours, limiter=asking
    )
    wait = math.ceil(body["again"] / 1000 - limits.clock()) if "again" in body else None
    return answers.Json(body, code, {"Retry-After": str(wait)} if wait else None)


@router.api_route("/badge", methods=["GET", "HEAD"])
def badge(request: Request):
    """Whether this browser is one of the owner's. The page shows it, and then does not count its plays."""
    return answers.Json({"badge": devices.known(request.headers.get(limits.DEVICE_HEADER, ""))})


@router.post("/device")
def device(sent: Sent):
    """Opens a link from devices.py: from now on this browser is one of the owner's."""
    sent = sent if isinstance(sent, dict) else {}
    if not devices.add(sent.get("code"), sent.get("secret")):
        return answers.Json({"error": "This link was used already, or is too old."}, 403)
    return answers.Json({"added": True})


@router.api_route("/job/{case_id}", methods=["GET", "HEAD"])
def job(case_id: CaseId):
    if case_id in hidden(settings.CASES):
        raise answers.not_found()
    c = cases.finished(case_id)
    if case_id in book.jobs:
        job = book.job_of(case_id)
        if job["status"] != "done" or c:  # it may have been deleted
            return answers.Json(job)
    if not c:
        raise answers.not_found()
    # The queue forgets old jobs, but whoever ordered the case still finds it.
    return answers.Json(
        {"id": case_id, "status": "done", "title": c["title"], **c.get("order", {})}
    )


class LiveView(StreamingResponse):
    """Gives the seat back however the view ends, also when the viewer is gone before the first line."""

    async def __call__(self, *connection):
        try:
            await super().__call__(*connection)
        finally:
            live_view.seats.release()


async def news(case_id):
    """Sleeps between two looks, so a viewer holds no thread."""
    lines = live_view.told.setdefault(case_id, [])
    sent, quiet_since, running = 0, time.monotonic(), True
    while running:
        running = case_id in book.with_status("running")  # before the last look, so no line is lost
        if fresh := lines[sent:]:
            sent += len(fresh)
            yield "".join(f"data: {json.dumps(line)}\n\n" for line in fresh)
        elif time.monotonic() - quiet_since >= SIGN_OF_LIFE:
            yield ": still here\n\n"
        else:
            await anyio.sleep(LOOK if running else 0)
            continue
        quiet_since = time.monotonic()


@router.api_route("/live/{case_id}", methods=["GET", "HEAD"])
async def live(request: Request, case_id: CaseId):
    # 204 tells the browser to stop asking. The board on the page works without this stream.
    if (
        request.method == "HEAD"
        or case_id not in book.with_status("running")
        or not live_view.seats.acquire(blocking=False)
    ):
        return Response(status_code=204)
    # Nothing between us and the browser may keep or pack the lines.
    headers = {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-store, no-transform",
        "X-Accel-Buffering": "no",
    }
    return LiveView(news(case_id), headers=headers)
