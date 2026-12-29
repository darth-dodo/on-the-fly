"""Our own calls to AI models at OpenRouter, and whether there is credit for more."""

import os
import threading
import time

import records

from onthefly.shared import journal, outside, settings


def chat(model, effort, *turns, task="other", timeout=300):
    """Asks a model at OpenRouter. `turns` are our question, and maybe its answer and our next one. Returns text and dollars."""
    key = os.environ.get("OPENROUTER_API_KEY")
    case_id = getattr(journal.writing, "case", None)
    reply, _ = outside.call(
        settings.OPENROUTER + "/chat/completions",
        {
            "model": model,
            "reasoning": {"effort": effort},
            "max_tokens": 20000,  # the thinking included
            "messages": [
                {"role": ("user", "assistant")[n % 2], "content": turn}
                for n, turn in enumerate(turns)
            ],
            "trace": journal.record(records.trace, [case_id], task) or {},
        },
        {"Authorization": "Bearer " + key} if key else {},
        timeout,
    )
    return reply["choices"][0]["message"]["content"] or "", (reply.get("usage") or {}).get("cost")


CASE_COST = 0.5  # dollars. An attempt costs about 0.42 on average
credit = {"checked": 0.0, "out": False}
checking = (
    threading.Lock()
)  # guards credit. Everyone waits for one answer, so no order slips past it


def out_of_credit(max_age=60):
    """True when OpenRouter's credit or the key's own limit cannot pay for a case. False when nobody can tell."""
    with checking:
        if time.time() - credit["checked"] >= max_age:
            key = os.environ.get("OPENROUTER_API_KEY")
            headers = {"Authorization": "Bearer " + key} if key else {}
            try:
                account = outside.call(
                    settings.OPENROUTER + "/credits", headers=headers, timeout=3
                )[0]["data"]
                limit = outside.call(settings.OPENROUTER + "/key", headers=headers, timeout=3)[0][
                    "data"
                ]
                left = [account["total_credits"] - account["total_usage"]]
                if limit["limit_remaining"] is not None:
                    left.append(limit["limit_remaining"])
                credit["out"] = min(left) < CASE_COST
            except Exception as error:
                journal.log("credit check:", repr(error))
                credit["out"] = False
            credit["checked"] = time.time()
        return credit["out"]
