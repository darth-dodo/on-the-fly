"""Writes one case, from the order to the pictures. A restart takes it up where it was."""

import json
import threading
import time
import traceback

import records
from check_case import load
from records import LET_THROUGH

from onthefly.catalogue import cases
from onthefly.orders import book, menu
from onthefly.shared import ai, files, journal, outside, sentry, settings
from onthefly.writing import (
    briefing,
    checks,
    live_view,
    pictures,
    planning,
    progress,
    quip,
    repairing,
    talk,
    trial,
)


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
        brief = ""
        if not sent:
            used = trial.choose(case_id).read_bytes()
            # A brief may leave the advice out, to try whether it helps
            warned = (b"{{LESSONS}}" in used and journal.record(records.lessons)) or []
            brief = briefing.write_brief(file, order, known, plan, warned)
            release = settings.COMMIT and settings.COMMIT[:7]
            journal.record(records.written_with, case_id, release, used, warned)
        c = talk.ask_nod(session, brief, file, sent)
        progress.at("check")
        c, problems = repairing.repaired(c, file, session, theme, plan)
        if problems:
            if not checks.forgivable(problems):
                return progress.fail("unfair")
            journal.record(records.step, case_id, "repair", LET_THROUGH)
        c.update(id=case_id, made=int(time.time() * 1000), note=briefing.clean_note(c), order=order)
        files.save(accepted, json.dumps(c, indent=2, ensure_ascii=False))
        # Saved before and after this call: a restart during it costs only the line
        c["quip"] = quip.quip_for(c, order, known)
        files.save(accepted, json.dumps(c, indent=2, ensure_ascii=False))
        hang_pictures(c, theme, accepted, ready)
    except Exception as error:
        stopped(case_id, error)
    finally:
        finished.set()
        with book.starting:  # the Sprite must stay awake for the others
            if not book.with_status("running", "queued"):
                outside.keep_awake("--release")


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
    accepted.replace(ready)
    progress.finish(c)
