"""Chooses the suspects, the thief and who says what about them, before nod writes a word. check_case.py proves that it is fair."""

import random
from collections import Counter
from collections.abc import Iterable
from itertools import product

from cast import CAST
from check_case import TRAITS, TWISTS, unproved

STOPS = 5
LOCALS = 3  # at least, for a chase inside one city


def hiders(five):
    """Who can stay hidden until the last stop although the first four clues are about two traits.

    Empty if one of the five could never be proved to be the thief.
    """
    found = []
    for s in five:
        alike = [{t for t in TRAITS if s[t] == o[t]} for o in five if o is not s]
        if any(set().union(*alike) <= traits for traits in alike):
            return []  # somebody has all the traits of this one that a clue may use
        if any(len(traits) >= 2 for traits in alike):
            found.append(s)
    return found


def suits(five, place, last=()):
    """Whether these five make a good line-up after the last one, which is a list of ids."""
    return (
        (place not in {s["home"] for s in CAST} or sum(s["home"] == place for s in five) >= LOCALS)
        and sum(s["id"] in last for s in five) <= 3
        # A late answer for only a few of them would give the thief away.
        and len(hiders(five)) >= 4
        and all(next(fair_plans(five, s, "liar"), None) for s in five)
    )


def new_case(place, past):
    """Everything our code decides about a case. past has the thief and the suspects' ids of earlier ones, oldest first."""
    last_thief, last = past[-1] if past else ("", [])
    # About one in 200 suits even for Berlin, so this takes a few hundredths of a second.
    five = next(
        five for five in (random.sample(CAST, 5) for _ in range(50_000)) if suits(five, place, last)
    )
    twist = random.choice(TWISTS)
    able = [s for s in (hiders(five) if twist == "late" else five) if s["id"] != last_thief]
    guilty = Counter(thief for thief, _ in past)
    (thief,) = random.choices(able, [1 / (1 + guilty[s["id"]]) for s in able])
    return {**plan_case(five, thief["id"], twist), "suspects": [s["id"] for s in five]}


def fair_plans(suspects, guilty, twist):
    """Every fair set of clues for this twist. A clue is (trait, value), one for each stop, in order."""
    shared = {
        (t, s[t]) for s in suspects for t in TRAITS if sum(o[t] == s[t] for o in suspects) > 1
    }  # a value that only one suspect has would settle the case alone
    true = sorted((t, value) for t, value in shared if guilty[t] == value)
    plans: Iterable = product(true, repeat=STOPS)
    if twist == "liar":
        plans = (
            (*rest[:stop], lie, *rest[stop:])
            for rest in product(true, repeat=STOPS - 1)
            for lie in sorted(shared.difference(true))
            for stop in range(STOPS)
        )
    return (p for p in plans if not unproved(suspects, guilty["id"], twist, p[:-1], p[-1:]))


def plan_case(suspects, thief, twist):
    """The clues for this thief. If the twist is impossible with these suspects, another one takes its place."""
    guilty = next(s for s in suspects if s["id"] == thief)
    for possible in (twist, *(other for other in TWISTS if other != twist)):
        if plans := list(fair_plans(suspects, guilty, possible)):
            # Hearing about one trait again and again is dull. But if only the most varied plans won,
            # the lie would nearly always be about the same trait.
            variety = min(3, max(len(dict(p)) for p in plans))
            clues = random.choice([p for p in plans if len(dict(p)) >= variety])
            return {"twist": possible, "thief": thief, "clues": [list(clue) for clue in clues]}
    raise ValueError(f"no fair clues for {thief} among these suspects")
