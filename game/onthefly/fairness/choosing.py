"""Chooses the stops, the wrong routes and the fact behind each clue from a table of checked answers.

Stories use it while the switch in shared/settings.py is on. Needs no AI.

A table has `questions` and `places`. An answer lists what is true of the place (`is`) and what is known to be untrue
(`not`). Everything else is not known, and what is not known never rules a place out. `countries` is how many the five stops
need at least, when it is not the usual number. `silent` lists the values of a question that make no good clue, and "all" means
that the question never carries one: such an answer only rules a route out or is the third fact."""

import random
from collections import Counter
from itertools import combinations
from typing import NamedTuple

LEGS = 4
COUNTRIES = 3  # at least, among the five stops. A table of one city says 1
TRIES = 1000  # fresh starts, about a second at most
FRESH_STARTS = 20  # puzzles to look at for one that begins where no story did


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
    """What the table says is true of the place. Without `silent`, only what a clue can be about: "no elephants" is no clue."""
    answer = place["answers"].get(question, {"is": []})
    unfit = () if silent else table["questions"][question].get("silent", ())
    return [
        Clue(question, value) for value in answer["is"] if unfit != "all" and value not in unfit
    ]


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
    """Every fair leg, for each set of three places the clues and third questions it could use.

    `shared` and `odd` say what a leg needs. They are slow for every set of three, so each pair of places is compared
    only once, and most sets are ruled out before they are asked."""
    places = table["places"]
    clues = [
        [
            clue
            for question in table["questions"]
            for clue in known(table, p, question, silent=False)
        ]
        for p in places
    ]
    # For places a and b, a number with a bit for each clue of a: set where it fits b, and where b is known to miss it
    fit, miss = {}, {}
    for a, own in enumerate(clues):
        for b, place in enumerate(places):
            answers = [fits(table, place, clue) for clue in own]
            fit[a, b] = sum(1 << n for n, answer in enumerate(answers) if answer is True)
            miss[a, b] = sum(1 << n for n, answer in enumerate(answers) if answer is False)
    for s, stop in enumerate(places):
        for a, b in combinations([n for n in range(len(places)) if n != s], 2):
            if fit[s, a] & miss[s, b] and fit[s, b] & miss[s, a]:
                one, other = places[a], places[b]
                if third := odd(table, stop, one, other):
                    first = shared(table, stop, one, other)
                    yield stop, one, other, first, shared(table, stop, other, one), third


def every_leg(table):
    return [
        Leg(stop["name"], (one["name"], other["name"]), (a, b), last)
        for stop, one, other, first, second, third in fair_legs(table)
        for a in first
        for b in second
        for last in third
        if len({a.question, b.question, last}) == len((a, b, last))
    ]


def travels(table, start, legs):
    """Whether the stops are in enough countries."""
    country = {p["name"]: p["country"] for p in table["places"]}
    seen = {country[name] for name in (start, *(leg.stop for leg in legs))}
    return len(seen) >= table.get("countries", COUNTRIES)


def choose(table, seed=None, liked=(), starts=(), start=None):
    """A fair puzzle: no place and no kind of clue comes twice, and each leg has another third question.
    Only a `lively` question may come again, with another answer.

    Picks legs at random and starts again when it is stuck. None if that never works.
    `liked` are questions that suit the order: half of the legs ask one of them, where that is possible.
    A question that is `lively` in the table, with a fact worth telling a friend, is asked more often.
    `starts` are the names of the places where earlier cases began, oldest first. The new one begins where none did, or
    where the last time is longest ago. `start` is the name of the place where it must begin, whatever came before."""
    rng = random.Random(seed)  # a puzzle, not a password
    every = [leg for leg in every_leg(table) if start not in (leg.stop, *leg.routes)]
    names = {p["name"] for p in table["places"]}
    last = {name: n for n, name in enumerate(starts)}
    found: list[tuple[int, Puzzle]] = []
    for _ in range(TRIES):
        legs: list[Leg] = []
        left = every
        while left and len(legs) < LEGS:
            # First a question, then a leg that asks it. Otherwise the questions with the most legs are in every puzzle.
            asked = sorted({clue.question for leg in left for clue in leg.clues})
            suits = [question for question in asked if question in liked]
            lively = [q for q in asked if table["questions"][q].get("lively")]
            if lively and rng.random() < 0.5:
                question = rng.choice(lively)
            else:
                question = rng.choice(suits if suits and rng.random() < 0.5 else asked)
            legs.append(rng.choice([leg for leg in left if question in dict(leg.clues)]))
            left = [leg for leg in left if together(table, legs[-1], leg)]
        unused = sorted(names - {name for leg in legs for name in (leg.stop, *leg.routes)})
        if len(legs) < LEGS:
            continue
        wanted = [start] if start else unused
        if fit := [name for name in wanted if travels(table, name, legs)]:
            longest = min(last.get(name, -1) for name in fit)
            first = rng.choice([name for name in fit if last.get(name, -1) == longest])
            found.append((longest, Puzzle(first, tuple(legs))))
            # In a small region, the legs may take every place where no story began yet. Then other legs leave one free.
            if start or longest < 0 or names <= {*last} or len(found) == FRESH_STARTS:
                break
    return min(found, key=lambda one: one[0])[1] if found else None


def instead(table, puzzle, n, tried, same_stop=False):
    """The puzzle with another leg `n`, for when nobody could write the clues of that one. `tried` are the legs that failed.

    Keeps the stop if it can, and always with `same_stop`. None if there is no other leg."""
    others = [leg for k, leg in enumerate(puzzle.legs) if k != n]
    # What failed was the wording of a clue, so none of the failed clues is asked again about the same stop.
    failed = {(leg.stop, clue) for leg in tried for clue in leg.clues}
    fresh = []
    for leg in every_leg(table):
        if puzzle.start in (leg.stop, *leg.routes) or leg in tried:
            continue
        legs = (*others[:n], leg, *others[n:])
        if all(together(table, leg, other) for other in others) and travels(
            table, puzzle.start, legs
        ):
            fresh.append(leg)
    same = [leg for leg in fresh if leg.stop == puzzle.legs[n].stop]
    for some in (same,) if same_stop else (same, fresh):
        if best := [leg for leg in some if not {(leg.stop, c) for c in leg.clues} & failed] or some:
            leg = random.choice(best)
            return puzzle._replace(legs=(*others[:n], leg, *others[n:]))
    return None


def together(table, leg, other):
    """Whether two legs may be in one puzzle. Both may ask a `lively` question, if the answers differ."""
    same = {clue.question for clue in leg.clues} & {clue.question for clue in other.clues}
    return (
        not {leg.stop, *leg.routes} & {other.stop, *other.routes}
        and all(table["questions"][question].get("lively") for question in same)
        and not {*leg.clues} & {*other.clues}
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
