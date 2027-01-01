"""Writes one case, from the order to the pictures. A restart takes it up where it was."""

import json
import threading
import time
import traceback
from typing import NamedTuple

import records
from check_case import load
from records import LET_THROUGH

from onthefly.catalogue import cases
from onthefly.orders import book, menu
from onthefly.shared import ai, files, journal, outside, sentry, settings
from onthefly.writing import (
    briefing,
    checks,
    diary,
    engine,
    live_view,
    pictures,
    planning,
    progress,
    quip,
    real_theft,
    repairing,
    talk,
    trial,
)


class Errand(NamedTuple):
    """What both ways of writing a case need. `sent` means that nod got its brief before a restart."""

    case_id: str
    order: dict
    session: dict
    file: str
    known: list
    plan: dict | None
    sent: bool
    theft: dict | None = None  # the real one that inspires the story


def make_case(case_id, order):
    journal.writing.case = case_id
    # Only a case from before a restart has a step already. The thread may still hold that of another case.
    step = journal.writing.stage = book.jobs.get(case_id, {}).get("step")
    book.change(case_id, id=case_id, **order)
    file = f"case-{case_id}.json"
    finished = threading.Event()
    ready = settings.CASES / f"{case_id}.json"
    accepted = settings.CASES / f"draft-{case_id}.json"  # passed every check, but not painted yet
    try:
        outside.keep_awake("--for", "1h")
        theme = menu.PLACES[order["place"]]
        if ready.is_file():  # not written again: it may have been published since
            return progress.finish(load(ready))
        if accepted.is_file():
            return hang_pictures(load(accepted), theme, accepted, ready)
        if not step:
            progress.at("research")
            if ai.out_of_credit():  # it may have run out while this case was waiting
                return progress.fail("credit")
        session = talk.nod_login()
        # Past research nod has the brief for certain. During it, nod itself knows.
        sent = bool(step) and (
            step != "research"
            or file in json.dumps(outside.call(settings.NOD + "/api/state", headers=session)[0])
        )
        known = [
            load(settings.HERE / "case.js"),
            load(settings.HERE / "case-2.js"),
            *cases.saved_cases(),
        ]
        plan = planning.plan_of(case_id, order["place"], known, sent)
        threading.Thread(
            target=live_view.follow_nod,
            args=(session, case_id, finished),
            daemon=True,
        ).start()
        theft = theft_for(case_id, order, known, sent)
        way = by_nod
        if book.jobs[case_id].get("route") or (not sent and engine.runs(order)):
            way = by_table
        c, problems = way(Errand(case_id, order, session, file, known, plan, sent, theft))
        if problems:
            if not checks.forgivable(problems):
                return progress.fail("unfair")
            journal.record(records.step, case_id, "repair", LET_THROUGH)
        c.pop("diary", None)
        c.pop("real", None)  # only ours has proof
        if theft:
            c["real"] = theft
        c.update(id=case_id, made=int(time.time() * 1000), note=briefing.clean_note(c), order=order)
        files.save(accepted, json.dumps(c, indent=2, ensure_ascii=False))
        if book.jobs[case_id].get("route"):
            book.change(case_id, route=None)  # it is in the draft now, and the queue stays small
        # Saved before and after these calls: a restart during them costs only what they bring
        c["quip"], c["diary"], real = engine.in_threads(
            lambda write: write(),
            [
                lambda: quip.quip_for(c, order, known),
                lambda: diary.diary_for(c, order),
                lambda: None if theft else real_theft.like(c, order, thefts_taken(known)),
            ],
        )
        if real:
            c["real"] = real
        files.save(accepted, json.dumps(c, indent=2, ensure_ascii=False))
        hang_pictures(c, theme, accepted, ready)
    except Exception as error:
        stopped(case_id, error)
    finally:
        finished.set()
        with book.starting:  # the Sprite must stay awake for the others
            if not book.with_status("running", "queued"):
                outside.keep_awake("--release")


def thefts_taken(known):
    """The pages about thefts that other stories use, also those that are being written."""
    others = [book.jobs[case_id] for case_id in book.with_status("running")]
    return real_theft.used_in([*known, *others])


def theft_for(case_id, order, known, sent):
    """The real theft that inspires the story, if the order asks for one. Saved with the job, because nod gets it only once.

    Empty if none was found, or if nod got its brief from a version that left the search to nod."""
    if order.get("theft") and not sent and "real" not in book.jobs[case_id]:
        book.change(case_id, real=real_theft.before(order, thefts_taken(known)) or {})
    return book.jobs[case_id].get("real")


def by_nod(errand):
    """nod chooses the route and writes everything, and we repair it. Returns the case and what is still wrong with it."""
    case_id, order, session, file, known, plan, sent, theft = errand
    brief = ""
    if not sent:
        used = trial.choose(case_id).read_bytes()
        # A brief may leave the advice out, to try whether it helps
        warned = (b"{{LESSONS}}" in used and journal.record(records.lessons)) or []
        brief = briefing.write_brief(file, {**order, "real": theft}, known, plan, warned)
        journal.record(records.written_with, case_id, release(), used, warned)
    c = talk.ask_nod(session, brief, file, sent)
    progress.at("check")
    return repairing.repaired(c, file, session, menu.PLACES[order["place"]], plan)


def by_table(errand):
    """Our code builds the route first, and nod writes the story around it. Returns the same as `by_nod`."""
    case_id, order, session, file, known, plan, sent, theft = errand
    route = book.jobs[case_id].get("route")
    if not route:
        used = (settings.HERE / engine.BRIEF).read_bytes()
        journal.record(records.written_with, case_id, release(), used)
        try:
            route = engine.route_for(order, known, plan)
        except engine.NoRoute as error:
            journal.log("no route from the table, so nod builds it:", error)
            sentry.report(error)
            return by_nod(errand)
        book.change(case_id, route=route)
    brief = engine.write_brief(file, {**order, "real": theft}, known, plan, route["case"])
    try:
        draft = talk.ask_nod(session, brief, file, sent)
    except (talk.NotSaved, talk.BrokenFile, talk.TooSlow) as error:
        # The route is fair already, so the story is not lost: a small call writes it.
        journal.log("nod wrote no story:", repr(error))
        draft = None
    progress.at("check")
    return engine.finished(draft, route, order, brief, known)


def release():
    return settings.COMMIT and settings.COMMIT[:7]


def stopped(case_id, error):
    traceback.print_exc()
    sentry.report(error)
    # What is nod's own doing gets a name, because it counts against a brief on trial.
    kinds = {
        talk.NotSaved: records.NO_FILE,
        talk.BrokenFile: records.BROKEN_FILE,
        talk.TooSlow: records.TOO_SLOW,
    }
    kind = kinds.get(type(error), "stopped")
    journal.record(records.unfair_draft, case_id, [f"{kind}: {error!r}"[:300]])
    progress.fail("credit" if ai.out_of_credit(max_age=0) else "error")


def hang_pictures(c, theme, accepted, ready):
    progress.at("paint")
    with pictures.painting:
        pictures.paint(c, theme)
    files.save(accepted, json.dumps(c, indent=2, ensure_ascii=False))  # it knows its cover now
    accepted.replace(ready)
    progress.finish(c)
