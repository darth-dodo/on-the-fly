"""Our own tables of places with checked answers, from which code builds a route: `atlas.json`, and `atlas-space.json` for space."""

import json
import random
from functools import cache

from onthefly.orders import menu
from onthefly.shared import settings

SAMPLE = (
    26  # places for one puzzle: enough for a fair one nearly always, few enough to try every leg
)


@cache
def read(file):
    return json.loads((settings.HERE / file).read_text(encoding="utf-8"))


def whole(place="world"):
    """The table that has the places for this answer to "where"."""
    return read(menu.PLACES[place].get("table", "atlas.json"))


def region(place):
    """All places that suit this answer to "where": a continent, a part of space, or the whole world."""
    return [p for p in whole(place)["places"] if place == "world" or place in p["in"]]


def covers(place):
    """Not the chases inside one city, or between Earth and invented places: nobody has made a table of those."""
    return place == "world" or "countries" in menu.PLACES[place]


def some(place, tired=(), keep=(), seed=None):
    """A table with some places of the region. `tired` names were in the latest stories, so they come only when others run out.
    `keep` are names that must be in it."""
    rng = random.Random(seed)
    every = region(place)
    kept = [p for p in every if p["name"] in keep]
    others = [p for p in every if p["name"] not in keep]
    rng.shuffle(others)
    others.sort(key=lambda p: p["name"] in tired)
    return {
        "questions": whole(place)["questions"],
        "places": [*kept, *others[: max(0, SAMPLE - len(kept))]],
    }


def liked(subject, place="world"):
    """The questions that suit the subject of an order."""
    return [
        name for name, q in whole(place)["questions"].items() if subject in q.get("subjects", ())
    ]
