"""Everything that is wrong with a draft: our rules first, then the solver."""

import re
import unicodedata

from cast import CAST
from check_case import FITS_NOTHING, NO_ANSWER, TRAITS, Problem, failures, legs

from onthefly.fairness import continents, flight_hours, invented, solving
from onthefly.shared import journal
from onthefly.writing import planning, progress


def plain_id(name):
    """Kottbusser-Tör becomes kottbussertor."""
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", name).lower()) or name


DAY = re.compile(r"\b((on|every) )*((mon|tues|wednes|thurs|fri|satur|sun)days?|weekends?)\b", re.I)


def tell_apart(witnesses):
    """A Sunday bookseller becomes a bookseller, because the clock may show another day, and a second baker is called that."""
    taken = set()
    for w in witnesses:
        role = " ".join(DAY.sub("", w["role"]).split()) or w["role"]
        role = role[0].upper() + role[1:] if role != w["role"] else role
        bare = re.sub(r"^(an?|the) ", "", role, flags=re.I)
        names = [role, *(f"{nth} {bare[:1].lower()}{bare[1:]}" for nth in ("Second", "Third"))]
        w["role"] = next(name for name in names if name.lower() not in taken)
        taken.add(w["role"].lower())


def lead_elsewhere(city, following):
    """nod sometimes marks all three routes as the way to the next stop, but names them properly. Then the names decide.
    Only the `to` changes, so every rule and the solver still judge the wrong routes."""
    named = [plain_id(f["name"]) == plain_id(following["name"]) for f in city["flights"]]
    if named.count(True) == 1:  # otherwise nobody knows which one is right
        for f, right in zip(city["flights"], named, strict=True):
            if not right and f["to"] == following["id"]:
                f["to"] = plain_id(f["name"])


def tidy(c):
    """Puts right slips that do not change the puzzle, so nod's repairs go on the clues."""
    flights = [f for city in c["cities"] for f in city["flights"]]
    names = {city["id"] for city in c["cities"]} | {f["to"] for f in flights}
    if len({plain_id(name) for name in names}) == len(names):  # two places must never become one
        for city in c["cities"]:
            city["id"] = plain_id(city["id"])
        for f in flights:
            f["to"] = plain_id(f["to"])
    for city, following in legs(c):
        lead_elsewhere(city, following)
    field = {s[t]: t for s in CAST for t in TRAITS}
    for city in c["cities"]:
        tell_apart(city["witnesses"])
        for w in city["witnesses"]:
            if w["kind"] == "place":
                w.pop("trait", None)
            elif w.get("trait") not in TRAITS:  # nod often writes "pickles" where "food" belongs
                w["trait"] = field.get(str(w.get("trait")).lower())


def problems_with(c, theme, plan=None):
    """Everything that makes a draft unfair, as sentences nod can act on."""
    try:
        # Only the theme may set these. Without a theme, whatever nod wrote there is dropped.
        # The grid is nod's own working: it gives the right routes away, so it may never reach a player.
        for key in ("unitMinutes", "setting", "words", "invented", "space", "grid"):
            c.pop(key, None)
        c.update(theme.get("set", {}))
        tidy(c)
        invented.drop_sources(c)
        strayed = planning.follow_plan(c, plan)
        flight_hours.balance_hours(c)
    except flight_hours.Unfair as problem:
        return [Problem(problem)]
    except Exception as error:  # any shape can arrive from nod
        return [
            Problem(
                f"The case does not have the JSON shape in the brief ({type(error).__name__}: {error})."
            )
        ]
    return verdict(c, theme, strayed)


def broken_rules(c, theme, strayed=()):
    """What our own rules say about a draft that is ready to play. Costs nothing."""
    failed = [*strayed, *failures(c)]
    if "countries" in theme:
        failed += continents.off_the_continent(c, theme)
    if "invented" in c:
        failed += invented.misplaced(c)
    if ("countries" in theme or "set" not in theme) and len(
        {str(city.get("country")) for city in c["cities"]}
    ) < continents.COUNTRIES:
        where = f"inside {theme['name']}" if theme else "around the world"
        failed.append(
            Problem(
                f"The player asked for a chase {where}: use at least {continents.COUNTRIES} countries."
            )
        )
    return failed


def verdict(c, theme, strayed=()):
    """What the rules and the solver say about a draft that is ready to play. Changes nothing a player sees:
    the solver only notes which fact each clue rests on."""
    failed = broken_rules(c, theme, strayed)
    progress.at("solve")
    # nod gets few repairs, so it needs the solver's problems together with the failed rules.
    try:
        problems = failed + solving.objections(c)
    except Exception as error:
        if not failed:
            raise  # an unsolved case must never count as fair
        journal.log("solver:", repr(error))
        return failed
    if problems and only(NO_ANSWER, problems):
        raise RuntimeError("The solver gave no usable answer, twice.")  # nod cannot repair that
    return problems


def only(kind, problems):
    return all(p.kind == kind for p in problems)


def forgivable(problems):
    """After the last repair, wrong routes may fit no clue. That is easier to solve, not unfair."""
    return only(FITS_NOTHING, problems)
