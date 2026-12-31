"""Chooses the stops, the wrong routes and the fact behind each clue from a table of checked answers.

No story uses this yet: it is the first step of openspec/changes/code-builds-the-puzzle. Needs no AI.

A table has `questions` and `places`. An answer lists what is true of the place (`is`) and what is known to be untrue
(`not`). Everything else is not known, and what is not known never rules a place out."""

import random
from collections import Counter
from itertools import combinations
from typing import NamedTuple

LEGS = 4
COUNTRIES = 3  # at least, among the five stops
TRIES = 1000  # fresh starts, about a second at most


class Clue(NamedTuple):
    question: str
    value: object  # what the clue is about, such as "river" or 574


class Leg(NamedTuple):
    stop: str
    routes: tuple[
        str, str
    ]  # the first wrong route fits only the first clue, the second only the second
    clues: tuple[Clue, Clue]
    third: str  # the question without a clue


class Puzzle(NamedTuple):
    start: str
    legs: tuple[Leg, ...]


def fits(table, place, clue):
    """Whether the clue is true of the place: True, False, or None if the table does not say."""
    rule = table["questions"][clue.question]
    answer = place["answers"].get(clue.question)
    if not answer:
        return None
    if "same" in rule:
        a, b = sorted((answer["is"][0], clue.value))
        gap = (
            b / a if rule.get("ratio") else b - a
        )  # 90,000 people and 2 million: how many times as many
        return True if gap <= rule["same"] else False if gap >= rule["apart"] else None
    if clue.value in answer["is"]:
        return True
    return False if rule.get("one") or clue.value in answer.get("not", ()) else None


def known(table, place, question, silent=True):
    """What the table says is true of the place. Without `silent`, only what a clue can be about: "no trams" is no clue."""
    answer = place["answers"].get(question, {"is": []})
    unfit = () if silent else table["questions"][question].get("silent", ())
    return [Clue(question, value) for value in answer["is"] if value not in unfit]


def shared(table, stop, like, unlike):
    """The clues to `stop` that also fit `like`, and that `unlike` is known to miss."""
    return [
        clue
        for question in table["questions"]
        for clue in known(table, stop, question, silent=False)
        if fits(table, like, clue) is True and fits(table, unlike, clue) is False
    ]


def odd(table, stop, one, other):
    """The questions where both wrong routes agree with each other and not with the stop, so facts alone show nothing."""
    return [
        question
        for question in table["questions"]
        if (own := known(table, stop, question))
        and all(fits(table, place, clue) is False for clue in own for place in (one, other))
        and any(
            fits(table, other, clue) is True and fits(table, stop, clue) is False
            for clue in known(table, one, question)
        )
    ]


def fair_legs(table):
    """Every fair leg, for each set of three places the clues and third questions it could use."""
    for stop in table["places"]:
        for one, other in combinations([p for p in table["places"] if p is not stop], 2):
            first, second = shared(table, stop, one, other), shared(table, stop, other, one)
            if first and second and (third := odd(table, stop, one, other)):
                yield stop, one, other, first, second, third


def choose(table, seed=None):
    """A fair puzzle: no place and no kind of clue comes twice, and each leg has another third question.

    Picks legs at random and starts again when it is stuck. None if that never works."""
    rng = random.Random(seed)  # a puzzle, not a password
    every = [
        Leg(stop["name"], (one["name"], other["name"]), (a, b), last)
        for stop, one, other, first, second, third in fair_legs(table)
        for a in first
        for b in second
        for last in third
        if len({a.question, b.question, last}) == len((a, b, last))
    ]
    country = {p["name"]: p["country"] for p in table["places"]}
    for _ in range(TRIES):
        legs: list[Leg] = []
        left = every
        while left and len(legs) < LEGS:
            # First a question, then a leg that asks it. Otherwise the questions with the most legs are in every puzzle.
            question = rng.choice(sorted({clue.question for leg in left for clue in leg.clues}))
            legs.append(rng.choice([leg for leg in left if question in dict(leg.clues)]))
            left = [leg for leg in left if together(legs[-1], leg)]
        unused = sorted(country.keys() - {name for leg in legs for name in (leg.stop, *leg.routes)})
        if len(legs) < LEGS or not unused:
            continue
        start = rng.choice(unused)
        if len({country[name] for name in (start, *(leg.stop for leg in legs))}) >= COUNTRIES:
            return Puzzle(start, tuple(legs))
    return None


def together(leg, other):
    """Whether two legs may be in one puzzle."""
    return (
        not {leg.stop, *leg.routes} & {other.stop, *other.routes}
        and not {clue.question for clue in leg.clues} & {clue.question for clue in other.clues}
        and leg.third != other.third
    )


def board(table, leg):
    """The three routes as the player sees them: the answers to the two clues first, then the third question.

    The line after a wrong turn is made of the same facts, so it can never speak of a clue that is gone (#163)."""
    places = {p["name"]: p for p in table["places"]}
    asked = [*(clue.question for clue in leg.clues), leg.third]
    routes = []
    for n, name in enumerate((leg.stop, *leg.routes)):
        facts = [places[name]["answers"][question]["fact"] for question in asked]
        route = {"name": name, "country": places[name]["country"], "facts": facts}
        if n:
            right, wrong = facts[n - 1], facts[2 - n]
            route["wrongLine"] = f"One clue fits: {right}. The other one does not: {wrong}."
        routes.append(route)
    return routes


def missing(table, most=5):
    """The answers that would complete the most legs, as (place, question), the most useful one first."""
    wanted: Counter = Counter()
    for stop in table["places"]:
        for one, other in combinations([p for p in table["places"] if p is not stop], 2):
            for like, unlike in ((one, other), (other, one)):
                if shared(table, stop, like, unlike):
                    continue
                gaps = set()
                for question in table["questions"]:
                    for clue in known(table, stop, question, silent=False):
                        is_like, is_unlike = fits(table, like, clue), fits(table, unlike, clue)
                        if is_like is True and is_unlike is None:
                            gaps.add((unlike["name"], question))
                        if is_like is None and is_unlike is False:
                            gaps.add((like["name"], question))
                wanted.update(gaps)
    return [gap for gap, _ in sorted(wanted.items(), key=lambda one: (-one[1], one[0]))[:most]]
