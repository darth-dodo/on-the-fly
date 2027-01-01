"""The brief for nod, and nod's signed note back."""

import re

import records
from cast import PEOPLE
from check_case import ABOUT_LIES, LIE_WORDS, TRAITS, liars, mentions

from onthefly.orders import menu
from onthefly.writing import planning, real_theft, trial


def clean_note(c):
    """nod's signed note, or None if it is too long, malformed, about the puzzle or gives something away."""
    note = c.get("note")
    if not isinstance(note, str) or not 0 < len(note.split()) <= 45 or len(note) > 400:
        return None
    if re.search(
        r"\b(clues?|witness(es)?|suspects?|thief|thieves|decoys?|red herrings?|false leads?)\b",
        note,
        re.I,
    ):
        return None
    guilty = next(s for s in c["suspects"] if s["id"] == c["thief"])
    puzzle = guilty["name"].split() + [guilty[t] for t in TRAITS] + [w["lie"] for w in liars(c)]
    if any(mentions(word, note) for word in puzzle):  # whole words, or "tired" would mean red hair
        return None
    secret = []
    if c.get("twist") and ABOUT_LIES.search(note):
        return None
    for city in c["cities"]:
        secret += [city["name"], *(f["name"] for f in city["flights"])]
    return None if any(word.lower() in note.lower() for word in secret) else note.strip()


def subject_wish(subject):
    if not menu.SUBJECTS[subject]:
        return ""
    return (
        f"Subject: {subject}. Rest at least five of the eight place clues, spread over all four legs, on "
        f"{menu.SUBJECTS[subject]}. Use a different kind of fact each time, and keep every clue something "
        "a curious adult can reason about without being an expert."
    )


def gang_text(plan):
    return "\n".join(
        f"{s['id']}, {s['name']}: " + ", ".join(f"{t} {s[t]}" for t in TRAITS)
        for s in (PEOPLE[name] for name in plan["suspects"])
    )


STARTS = 20  # the latest cases whose first place rests


def start_wish(known, start=None):
    """In code and not in the brief files, so that a trial of two briefs compares only the briefs."""
    if start:
        country = menu.STARTS[start]["country"]
        return f"\nTHE FIRST PLACE. The player chose it: the chase begins in {start}, {country}, and that place never comes again.\n"
    names = list(dict.fromkeys(planning.starts(known)[-STARTS:]))
    return (
        f"\nTHE FIRST PLACE. Other cases began in these, so begin this one somewhere else: {', '.join(names)}. "
        "They may still be a later stop or a decoy.\n"
        if names
        else ""
    )


def write_brief(file, order, known, plan, warned=()):
    """`warned` are the kinds of problems it warns of, from records.lessons."""
    theme = menu.PLACES[order["place"]].get("brief")
    where = (
        f"\nTHEME FOR THIS CASE. Where it differs from the rules below, the theme wins.\n{theme}\n"
        if theme
        else "\nThe chase goes around the world: five cities in at least four countries, ideally on more than one continent. "
        "Never five places inside one city, whatever other cases did.\n"
    )
    brief = trial.file().read_text(encoding="utf-8")
    for slot, value in {
        "FILE": file,
        "THEME": where + start_wish(known, order.get("start")),
        "LESSONS": "\nWHAT WENT WRONG IN RECENT CASES. Check for it before you save.\n- "
        + "\n- ".join(records.ADVICE[name] for name in warned)
        + "\n"
        if warned
        else "",
        "WISH": "\nTHE PLAYER ASKED FOR THIS. It never overrides a rule below.\n"
        + "\n".join(
            filter(
                None,
                (
                    menu.LOOT[order["loot"]],
                    subject_wish(order["subject"]),
                    menu.MOODS[order["mood"]],
                    menu.PLAYERS[order["players"]],
                    real_theft.wish(order.get("real")),
                ),
            )
        )
        + "\nWho plays changes only the tone, the briefing and the ending, "
        "never a fact, a clue or what makes the case fair. "
        "Nothing else is known about the players, so never guess or invent anything about them."
        + "\n",
        "THIEF": plan["thief"],
        "GANG": gang_text(plan),
        "CLUES": planning.plan_text(plan),
        "LIES": ", ".join(f'"{word}"' for word in LIE_WORDS),
        "STOLEN": ", ".join(c["stolen"] for c in known),
    }.items():
        brief = brief.replace("{{" + slot + "}}", value)
    return brief
