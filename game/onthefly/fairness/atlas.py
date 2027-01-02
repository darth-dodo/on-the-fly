"""Our own tables of places with checked answers, from which code builds a route: `atlas.json` for the Earth, `atlas-space.json`
for space, and `atlas-berlin.json` and `atlas-mumbai.json` for the places inside those cities."""

import json
import random
from functools import cache

from onthefly.orders import menu
from onthefly.shared import settings

SAMPLE = (
    26  # places for one puzzle: enough for a fair one nearly always, few enough to try every leg
)
# Inside a city many questions have no answer for most places, so a puzzle needs more of them. With 26 one try in six worked
# for Berlin. The more places, the more other legs there are when nobody can word a clue. Fewer than all, so that the next story
# finds other places.
IN_A_CITY = 85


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
    """Not the chase between Earth and invented places: nobody has made a table of those."""
    return place == "world" or not {"table", "countries"}.isdisjoint(menu.PLACES[place])


def some(place, tired=(), keep=(), seed=None):
    """A table with some places of the region. `tired` names were in the latest stories, so they come only when others run out.
    `keep` are names that must be in it."""
    rng = random.Random(seed)
    every = region(place)
    kept = [p for p in every if p["name"] in keep]
    others = [p for p in every if p["name"] not in keep]
    rng.shuffle(others)
    others.sort(key=lambda p: p["name"] in tired)
    table = whole(place)
    for kind in table.get("once", ()):  # craters are all alike, so a case shows one at most
        alike = [p for p in (*kept, *others) if kind in p["answers"].get("kind", {"is": ()})["is"]]
        others = [p for p in others if p not in alike[1:]]
    size = table.get("sample", IN_A_CITY if table.get("countries") == 1 else SAMPLE)
    return {**table, "places": [*kept, *others[: max(0, size - len(kept))]]}


def liked(subject, place="world"):
    """The questions that suit the subject of an order."""
    return [
        name for name, q in whole(place)["questions"].items() if subject in q.get("subjects", ())
    ]
