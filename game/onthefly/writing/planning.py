"""Our plan for a case: suspects, thief, twist and person clues. nod only writes the sentences."""

from cast import PEOPLE
from check_case import Problem, in_words, person, tells
from twists import new_case

from onthefly.orders import book
from onthefly.shared import journal


def new_plan(known, place):
    """The suspects, the thief, the twist and the person clues. Cases being written count as earlier ones too."""
    plans = [
        book.jobs[case_id]["plan"]
        for case_id in book.with_status("running")
        if book.jobs[case_id].get("plan")
    ]
    past = [(c.get("thief"), [s["id"] for s in c.get("suspects", [])]) for c in known]
    return new_case(place, past + [(p["thief"], p["suspects"]) for p in plans])


def follow_plan(c, plan):
    """Writes our plan into the draft, so the rules then compare nod's sentences with it. Returns what nod got wrong itself."""
    c.pop("twist", None)
    for w in (w for city in c["cities"] for w in city["witnesses"]):
        w.pop("lie", None)
    if not plan:  # ordered before there were twists
        return []
    problems = (
        [] if c["thief"] == plan["thief"] else [Problem(f"The thief must be {plan['thief']}.")]
    )
    five = [{**PEOPLE[name]} for name in plan["suspects"]]
    for s in five:
        del s["home"]
    c.update(thief=plan["thief"], twist=plan["twist"], suspects=five)
    truth = PEOPLE[plan["thief"]]
    for city, (trait, value) in zip(c["cities"], plan["clues"], strict=False):
        # The last city may have a second person clue. A true one never spoils the proof.
        told = person(city)
        for w in [w for w in told if tells(trait, value, w["says"])][:1] or told[:1]:
            w["trait"] = trait
            if value != truth[trait]:
                w["lie"] = value
    return problems


def plan_text(plan):
    """The plan for nod. It must know about the lie, or it would put it right."""
    truth = PEOPLE[plan["thief"]]
    return "\n".join(
        f"City {stop}: the person clue is about {trait} and says `{in_words(trait, value)}`."
        + (
            ""
            if value == truth[trait]
            else " This witness is wrong on purpose. Write it all the same."
        )
        for stop, (trait, value) in enumerate(plan["clues"], 1)
    )


def plan_of(case_id, place, known, sent):
    """Saved with the job, because nod gets it only once: a restart must not change it.

    None if nod got its brief from a version without twists."""
    if not book.jobs[case_id].get("plan") and not sent:
        with book.starting:  # two cases that start together must not get the same suspects
            book.change(case_id, plan=new_plan(known, place))
        journal.log("twist", book.jobs[case_id]["plan"]["twist"])
    return book.jobs[case_id].get("plan")


def starts(known):
    """Where the cases so far began, oldest first. The first place is also what a player remembers a case by."""
    return [c["cities"][0]["name"] for c in known]
