"""What a route needs before it can answer."""

import json
import re
from typing import Annotated, Any

import anyio
from fastapi import Depends, HTTPException, Request
from starlette.requests import ClientDisconnect

from onthefly.catalogue import cases
from onthefly.web import answers

LONGEST = 1000  # bytes, far more than an order needs
PATIENCE = 30  # seconds


def case_id(case_id: str) -> str:
    if not re.fullmatch(cases.ID, case_id):
        raise answers.not_found()
    return case_id


async def sent_by_the_game(request: Request) -> Any:
    """What the page sent, or None if it is no JSON. FastAPI itself would read a body of any size.

    Other websites cannot send the header, so they cannot spend money or count plays here."""
    if request.headers.get("X-New-Case") != "1":
        raise HTTPException(403, "Start a new case from the game.")
    body = b""
    try:
        if not 0 < int(request.headers.get("Content-Length", 0)) <= LONGEST:
            return None
        with anyio.fail_after(PATIENCE):
            async for part in request.stream():
                body += part
                if len(body) > LONGEST:  # the header above can say less than what comes
                    return None
        return json.loads(body)
    except (ValueError, TimeoutError, ClientDisconnect):
        return None


CaseId = Annotated[str, Depends(case_id)]
Sent = Annotated[Any, Depends(sent_by_the_game)]
