"""The finished cases, and how often they are played."""

import records
from cast import CAST
from fastapi import APIRouter, HTTPException, Response
from hide import hidden
from pydantic import ValidationError

from onthefly.catalogue import cases
from onthefly.shared import journal, settings
from onthefly.web import answers
from onthefly.web.dependencies import CaseId, Sent

router = APIRouter(prefix="/api")


@router.api_route("/cases", methods=["GET", "HEAD"])
def public():
    return answers.Json(cases.public_cases())


@router.api_route("/most-played", methods=["GET", "HEAD"])
def most_played():
    return answers.Json(cases.most_played())


@router.api_route("/suspects", methods=["GET", "HEAD"])
def suspects():
    """Who they are. Never in which case anybody was the thief."""
    return answers.Json(CAST)


@router.api_route("/case/{case_id}", methods=["GET", "HEAD"])
def case(case_id: CaseId):  # knowing the id is what lets you in
    c = None if case_id in hidden(settings.CASES) else cases.finished(case_id)
    if not c:
        raise answers.not_found()
    return answers.Json(c)


@router.post("/play")
def play(sent: Sent):
    try:
        told = cases.Play.model_validate(sent)
    except ValidationError:
        raise HTTPException(400, "No such case or word.") from None
    journal.record(records.play, told.case, told.what)
    return Response(status_code=204)
