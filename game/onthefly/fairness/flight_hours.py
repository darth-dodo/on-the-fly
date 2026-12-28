"""Fair flight hours for a draft."""

import random
import re

from check_case import legs

TRIES = 300_000  # random sets of flight hours to try, about 1.5 seconds


class Unfair(Exception):
    """A problem with a draft, worded for nod."""


def proposed(hours):
    try:
        return min(13, max(5, round(hours) or 9))
    except (TypeError, ValueError, OverflowError):
        return 9


def balance_hours(c):
    """Sets fair flight hours, as close to the proposed ones as the time rules allow."""
    route = legs(c)
    if len(route) != 4 or any(len(city["flights"]) != 3 for city, _ in route):
        raise Unfair("The case needs five cities, with three flights from each of the first four.")
    right = [
        next((k for k, f in enumerate(city["flights"]) if f["to"] == following["id"]), -1)
        for city, following in route
    ]
    if -1 in right:
        raise Unfair("A city has no flight to the next stop.")
    for (city, following), r in zip(route, right, strict=True):
        for f in city["flights"]:
            f["name"] = re.sub(r"^(flight|train|bus|taxi) to ", "", f["name"], flags=re.I)
        city["flights"][r]["name"] = following["name"]
    asking = sum(w["hours"] for city in c["cities"] for w in city["witnesses"])
    wish = [[proposed(f["hours"]) for f in city["flights"]] for city, _ in route]
    # Whether the right flight is the shortest, the middle or the longest. Each leg on its own, so none tells about
    # another, and before the search, so no place is right more often because it fits the time rules or the wish.
    ranks = random.choices(range(3), k=4)
    best, best_cost = None, float("inf")
    for n in range(TRIES):
        # One-way hours. A wrong turn costs double.
        # Half the tries stay near the proposed hours, half roam below a random ceiling.
        if n % 2:
            top = random.randint(7, 13)
            plan = [[random.randint(5, top) for _ in leg] for leg in wish]
        else:
            plan = [[min(13, max(5, h + random.randint(-6, 6))) for h in leg] for leg in wish]
        if any(len(set(leg)) < 3 for leg in plan):  # two equal ones would single out the third
            continue
        for leg, r, rank in zip(plan, right, ranks, strict=True):
            k = leg.index(sorted(leg)[rank])
            leg[r], leg[k] = leg[k], leg[r]
        used = asking + sum(leg[r] for leg, r in zip(plan, right, strict=True))
        wrong = sorted(
            h * 2 for leg, r in zip(plan, right, strict=True) for k, h in enumerate(leg) if k != r
        )
        if used + wrong[6] + wrong[7] > 127 or used + sum(wrong[:4]) < 129:
            continue
        cost = sum(
            abs(h - w)
            for leg, wanted in zip(plan, wish, strict=True)
            for h, w in zip(leg, wanted, strict=True)
        )
        if cost < best_cost:
            best, best_cost = plan, cost
    if best is None:
        raise Unfair("No fair set of flight hours exists for these witness hours.")
    for (city, _), leg, r in zip(route, best, right, strict=True):
        for k, f in enumerate(city["flights"]):
            f["hours"] = leg[k] * (1 if k == r else 2)
    return c
