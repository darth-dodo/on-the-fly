"""The failed-orders skill tells why an order failed, and never shows the whole id: it is the key."""

import importlib.util
from pathlib import Path

import pytest
import records

SKILL = Path(__file__).resolve().parents[1] / ".claude/skills/failed-orders/order.py"
spec = importlib.util.spec_from_file_location("failed_orders", SKILL)
assert spec
assert spec.loader
order = importlib.util.module_from_spec(spec)
spec.loader.exec_module(order)

KEY = "11111111-2222-3333-4444-555555555555"
ORDER = dict.fromkeys(("place", "loot", "subject", "mood", "players", "who"), "any")


def test_a_failed_order_is_explained_without_its_key(tmp_path):
    records.begin(tmp_path, KEY, ORDER)
    records.step(tmp_path, KEY, "stage", "research")
    records.unfair_draft(
        tmp_path,
        KEY,
        [f"stopped without a file: NotSaved('case-{KEY}.json') draft_{KEY} {KEY[:-3]}"],
    )
    records.call(tmp_path, [KEY], ("a-model", 200, 1.0), {})  # no token count: the answer broke off
    records.end(tmp_path, KEY, "error")
    text = order.told(tmp_path, KEY[:8])
    assert text.startswith("error, started ")
    assert "stopped without a file: NotSaved('case-11111111.json')" in text
    assert "stage: research" in text
    assert "1 AI calls with status 200, without a full answer" in text
    assert KEY[:13] not in text  # not even a part of it, wherever it stands


@pytest.mark.parametrize("start", ["", "%", "1111", "22222222"])
def test_an_unknown_order_is_refused(tmp_path, start):
    records.begin(tmp_path, KEY, ORDER)
    with pytest.raises(SystemExit):
        order.told(tmp_path, start)
