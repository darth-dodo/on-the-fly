"""Chooses who says what about the thief, before nod writes a word. check_case.py proves that it is fair."""

import random
from collections.abc import Iterable
from itertools import product

from check_case import TRAITS, TWISTS, unproved

STOPS = 5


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
    return [p for p in plans if not unproved(suspects, guilty["id"], twist, p[:-1], p[-1:])]


def plan_case(suspects, thief, twist):
    """The clues for this thief. If the twist is impossible with these suspects, another one takes its place."""
    guilty = next(s for s in suspects if s["id"] == thief)
    for possible in (twist, *(other for other in TWISTS if other != twist)):
        if plans := fair_plans(suspects, guilty, possible):
            # Hearing about one trait again and again is dull. But if only the most varied plans won,
            # the lie would nearly always be about the same trait.
            variety = min(3, max(len(dict(p)) for p in plans))
            clues = random.choice([p for p in plans if len(dict(p)) >= variety])
            return {"twist": possible, "thief": thief, "clues": [list(clue) for clue in clues]}
    raise ValueError(f"no fair clues for {thief} among these suspects")
