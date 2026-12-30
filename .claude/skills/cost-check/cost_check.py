"""Shows what On the Fly really costs. Reads only, never writes a case and asks no AI.

python3 cost_check.py             prints the numbers and opens them as a page
python3 cost_check.py --no-page   only prints them, for a run with nobody there

Totals only. An error is told by its kind: its text could hold a key, an address or the id of a private story.
"""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "story-stats"))
import stats  # noqa: E402 - the page, and the way to the Sprite

SPRITE = "on-the-fly"
# https://docs.fly.io/sprites/sprites-2/overview, checked 27 December 2026
CPU_HOUR, GB_HOUR, HOT_GIB_HOUR, WRITES_1000 = 0.0385, 0.021875, 0.000683, 0.005
PICTURES_CAP = 5  # CAP in game/make_art.py
KINDS = {
    "nod": "nod, writing ordered stories",
    "other": "nod, while no story was written",
    "check": "The second AI, testing stories",
    "repair": "Small repairs",
    "picture": "Pictures",
    "unknown": "On the bill, but not in our records",
}


def fly(*args):
    return subprocess.run(
        ["fly", "sprites", *args], capture_output=True, text=True, timeout=60, check=True
    ).stdout


def on_sprite(command):
    return fly("exec", "-s", SPRITE, "--", "sh", "-c", command)


def openrouter():
    env = json.loads(on_sprite("sprite-env services get http"))["service"]["process"]["env"]
    key = json.loads(on_sprite(f"curl -s -m 10 {env['OPENROUTER_BASE_URL']}/key"))["data"]
    credit = json.loads(on_sprite(f"curl -s -m 10 {env['OPENROUTER_BASE_URL']}/credits"))["data"]
    return {
        "today": key["usage_daily"],
        "month": key["usage_monthly"],
        "limit": key["limit"],
        "bought": credit["total_credits"],
        "used": credit["total_usage"],
    }


def server(now):
    month = now.strftime("%Y-%m-01T00:00:00Z")
    used = json.loads(fly("usage", "-s", SPRITE, "--start", month, "--json"))["usage"][0]
    limit = json.loads(fly("spend-limit", "-s", SPRITE, "--json"))["spend_limit"]
    return {
        "spent": used["cpu_time_sec"] / 3600 * CPU_HOUR
        + used["reserved_memory_byte_sec"] / 1e9 / 3600 * GB_HOUR
        + used["hot_storage_byte_sec"] / 2**30 / 3600 * HOT_GIB_HOUR
        + used["storage_write_requests"] / 1000 * WRITES_1000,
        "limit": (limit["amount_cents"] or 0) / 100,
    }


def unit(windows, count):
    """Dollars for each story ("passed") or attempt. Each part is divided by those of the time it was counted in."""
    if not (windows[0] and windows[0][count]):  # nod is most of the cost
        return None
    return sum(part["cost"] / part[count] for part in windows if part and part[count])


def with_gaps(days, bill, today):
    """The days of this month, and what OpenRouter's bill holds on top. It tells only today and the month."""
    days = [one for one in days if one[0][:7] == today[:7]]
    if not bill:
        return days
    gap = max(0, bill["month"] - sum(cost for *_, cost in days))
    known = sum(cost for day, _, cost in days if day == today)
    now = min(gap, max(0, bill["today"] - known))  # one of the two can lag behind
    gaps = (("", gap - now), (today, now))
    return sorted(days + [[day, "unknown", gap] for day, gap in gaps if gap > 0.005])


def figures(sprite, bill, fly_bill, missing, now):
    """Everything the text and the page need."""
    sprite = sprite or dict.fromkeys(("attempts", "nod", "log", "pictures")) | {"days": []}
    log = sprite["log"]
    if log and not log["passed"]:  # nothing to divide its costs by
        log = None
    windows = (sprite["nod"], log)
    story, attempt = unit(windows, "passed"), unit(windows, "attempts")
    month = f"since 1 {now:%B}"
    in_log = [cost for day, kind, cost in sprite["days"] if kind == "picture"]
    drawn = sum(in_log) / log["passed"] if log else None
    days = with_gaps(sprite["days"], bill, f"{now:%Y-%m-%d}")
    caps = []

    def cap(name, money, how, each, then):
        spent, limit = money
        covers = max(0, limit - spent) / each if limit and each else None
        caps.append(
            {
                "name": name,
                "spent": spent,
                "limit": limit,
                "how": how,
                "covers": covers,
                "then": then,
            }
        )

    if bill:
        cap(
            "OpenRouter credit",
            (bill["used"], bill["bought"]),
            "measured, since the account began, shared with other projects",
            story,
            "new stories fail",
        )
        cap(
            "OpenRouter key",
            (bill["month"], bill["limit"]),
            f"measured, {month}",
            story,
            "new stories fail",
        )
    if fly_bill:
        cap(
            "Fly server",
            (fly_bill["spent"], fly_bill["limit"]),
            f"estimated from list prices, {month}",
            None,
            "the whole game is offline",
        )
    if sprite["pictures"] is not None:
        cap(
            "Pictures",
            (sprite["pictures"], PICTURES_CAP),
            "measured, since the first picture",
            drawn,
            "new stories have plain panels",
        )
    return {
        "today": f"{now:%Y-%m-%d}",
        "month": f"{now:%B %Y}",
        "story": story,
        "attempt": attempt,
        "nod": sprite["nod"],
        "log": log,
        "attempts": sprite["attempts"],
        "bill": bill and {"today": bill["today"], "month": bill["month"]},
        "left": bill and bill["bought"] - bill["used"],
        "caps": caps,
        "first": min(
            (c for c in caps if bill and story and c["covers"] is not None),
            key=lambda c: c["covers"],
            default=None,
        ),
        # It costs by the hour, so it cannot be compared in stories. Nearly full, it has to be said all the same.
        "server": next(
            (
                c
                for c in caps
                if c["name"] == "Fly server" and c["limit"] and c["spent"] >= 0.75 * c["limit"]
            ),
            None,
        ),
        "days": days,
        "over": max(0, sum(one[2] for one in days) - bill["month"]) if bill else 0,
        "kinds": KINDS,
        "missing": missing,
    }


def dollars(amount):
    return "not known" if amount is None else f"${amount:.2f}"


def text(data):
    yield f"On the Fly, {data['month']} so far (UTC)"
    if data["missing"]:
        yield f"Could not be read: {', '.join(data['missing'])}"
    yield f"\nAI cost per playable story  {dollars(data['story'])}, rejected ones included"
    yield f"AI cost per attempt         {dollars(data['attempt'])}"
    if nod := data["nod"]:
        yield f"  measured since {nod['since']}: {nod['attempts']} attempts, {nod['passed']} passed"
        if nod["attempts"] < 20:
            yield "  a small sample, under 20 attempts"
    if log := data["log"]:
        yield f"  the second AI and pictures since {log['since']}: {log['attempts']} attempts, {log['passed']} passed"
    else:
        yield "  without the second AI and pictures"
    if (all_ := data["attempts"]) and all_["attempts"]:
        yield f"Pass rate                   {100 * all_['passed'] / all_['attempts']:.0f}%, {all_['passed']} of {all_['attempts']} since {all_['since']}"

    yield "\nCaps"
    for cap in data["caps"]:
        share = (
            f"{100 * cap['spent'] / cap['limit']:3.0f}% of ${cap['limit']:.2f}"
            if cap["limit"]
            else "no limit"
        )
        covers = (
            "" if cap["covers"] is None else f", covers about {int(cap['covers'])} more stories"
        )
        yield f"  {cap['name']:<18}${cap['spent']:6.2f}  {share}{covers} ({cap['how']})"
    yield f"  Credit left       {dollars(data['left'])}"
    near = data["server"]
    if first := data["first"]:
        if not near:
            yield f"  Of the caps counted in stories, {first['name']} runs out first. Then: {first['then']}"
        yield f"  {first['name']} pays for about {int(first['covers'])} more stories"
    if near:
        yield f"  The server is at {100 * near['spent'] / near['limit']:.0f}% of its cap. When it is reached: {near['then']}"

    for title, place in (("day", 0), ("what it was for", 1)):
        yield f"\nAI spending this month by {title}"
        totals: dict[str, float] = {}
        for one in data["days"]:
            totals[one[place]] = totals.get(one[place], 0) + one[2]
        for name, cost in sorted(totals.items()):
            yield f"  {KINDS.get(name, name) or 'Earlier, day not known':<37}${cost:.2f}"
    if data["bill"]:
        yield f"  {'OpenRouter bill, measured':<37}${data['bill']['month']:.2f}, today ${data['bill']['today']:.2f}"
    if data["over"] > 0.05:
        yield f"  Our records hold ${data['over']:.2f} more than the bill, which can lag behind"


if __name__ == "__main__":
    now, missing = datetime.now(UTC), []

    def source(name, read):
        try:
            return read()
        except (Exception, SystemExit) as error:
            missing.append(f"{name} ({type(error).__name__})")

    sprite = source("the records", lambda: stats.ask_the_sprite(HERE / "on_sprite.py"))
    missing += sprite["missing"] if sprite else []
    numbers = figures(
        sprite, source("OpenRouter", openrouter), source("Fly", lambda: server(now)), missing, now
    )
    print("\n".join(text(numbers)))
    if "--no-page" not in sys.argv[1:]:
        stats.show("cost-check", stats.page(numbers, HERE / "page.html"))
