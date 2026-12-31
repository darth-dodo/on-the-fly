"""A table of places that nod fills in. Code opens the page of every answer and keeps only what the page says.

No story uses it yet: it is step 4 of openspec/changes/code-builds-the-puzzle. `evals/tables.py` tries it out."""

import re

from onthefly.fairness import choosing

MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
WIKI = "https://en.wikipedia.org/wiki/"
NUMBER = r"(\d[\d,]*(?:\.\d+)?)"


def yes_no(yes, no):
    return {"values": ["yes", "no"], "fact": lambda v: yes if v == "yes" else no, "silent": ["no"]}


def round_number(v):
    """Two digits that count: 319,045 becomes 320,000."""
    return f"{round(v, 2 - len(str(int(v)))):,}"


# `one` and `same`/`apart`: see fairness/choosing.py. `proof` is what the quote must say, with the number as its group.
# `about` tells whose page it must be. `list` is a full list: a place that it leaves out has none.
QUESTIONS: dict[str, dict] = {
    "money": {
        "asks": "Which money do people pay with?",
        "how": 'Write the plural, without the country if possible, such as "euros".',
        "one": True,
        "about": "country",
        "fact": lambda v: f"Pays in {v}",
    },
    "language": {
        "asks": "Which language do people speak every day?",
        "how": "Leave it out if there are two.",
        "one": True,
        "about": "country",
        "fact": lambda v: f"People speak {v}",
    },
    "side": {
        "asks": "On which side of the road does traffic drive?",
        "values": ["left", "right"],
        "one": True,
        "about": "country",
        "fact": lambda v: f"Traffic drives on the {v}",
    },
    "party": {
        "asks": "In which month is the national day?",
        "how": "Leave it out if there are two.",
        "values": MONTHS,
        "one": True,
        "about": "country",
        "fact": lambda v: f"National day is in {v}",
    },
    "coast": {
        "asks": "Does the country have a coast?",
        "one": True,
        "about": "country",
        "proof": {"yes": r"coast|\bsea\b|ocean", "no": r"landlocked"},
        **yes_no("Its country has a coast", "Its country has no coast"),
        "silent": ["yes"],
    },
    "crown": {
        "asks": "Does the country have a king or queen?",
        "one": True,
        "about": "country",
        "proof": {"yes": r"monarch|\bking\b|\bqueen\b|kingdom|emperor|sultan", "no": r"republic"},
        **yes_no("In a country with a king or queen", "In a republic"),
    },
    "clock": {
        "asks": "How many hours is standard time ahead of UTC?",
        "how": "Write a number, below zero if it is behind.",
        "same": 0,
        "apart": 1,
        "about": "country",
        "proof": r"UTC\s*([+-]\s*\d+(?::\d\d)?)",
        "fact": lambda v: (
            "Has the same standard time as London"
            if v == 0
            else f"Standard time is {abs(v):g} hour{'' if abs(v) == 1 else 's'} {'ahead of' if v > 0 else 'behind'} London"
        ),
    },
    "capital": {
        "asks": "Is it the capital?",
        "how": "Answer only if it is, because no page proves the opposite.",
        "one": True,
        "about": "name",
        "proof": {"yes": r"\bcapital\b"},
        **yes_no("The capital of its country", "Not the capital of its country"),
    },
    "height": {
        "asks": "How high does it lie, in metres?",
        "how": "Write a number.",
        "same": 150,
        "apart": 300,
        "about": "name",
        "proof": NUMBER + r"\s*(?:m\b|met)",
        "fact": lambda v: f"Lies {v:,.0f} metres above the sea",
    },
    "north": {
        "asks": "How far north is it, in degrees?",
        "how": "Write a number, below zero if it lies south of the equator.",
        "same": 2.5,
        "apart": 6,
        "about": "name",
        "proof": r"(\d+(?:\.\d+)?)\s*\u00b0[^NS]{0,12}([NS])",
        "fact": lambda v: f"Lies {abs(v):.0f} degrees {'north' if v >= 0 else 'south'}",
    },
    "size": {
        "asks": "How many people live there?",
        "how": "Write a number, for the city itself.",
        "ratio": True,
        "same": 1.5,
        "apart": 3,
        "about": "name",
        "proof": NUMBER + r"(\s*million)?",
        "fact": lambda v: f"About {round_number(v)} people live there",
    },
    "metro": {
        "asks": "Do underground trains run?",
        "one": True,
        "about": "name",
        "proof": {"yes": r"metro|underground|subway|u-bahn|rapid transit"},
        "list": WIKI + "List_of_metro_systems",
        **yes_no("Underground trains run below its streets", "Has no underground trains"),
    },
    "trams": {
        "asks": "Do trams run?",
        "one": True,
        "about": "name",
        "proof": {"yes": r"\btrams?\b|tramway|streetcar|light rail"},
        "list": WIKI + "List_of_tram_and_light_rail_transit_systems",
        **yes_no("Trams run through its streets", "Has no trams today"),
    },
}


def brief(file, where, helpers=False):
    """What nod is asked to do."""
    questions = "\n".join(
        f"- `{name}`: {q['asks']}"
        + (f" One of: {', '.join(q['values'])}." if "values" in q else "")
        + (f" {q['how']}" if "how" in q else "")
        + (f" The page is about the {'country' if q['about'] == 'country' else 'place'}.")
        for name, q in QUESTIONS.items()
    )
    return (
        f"Please research a table of real places for my browser game, and save it as `{file}` in your workspace. A detective "
        "will follow a thief through some of them. Work through it to the end without checking back with me. Don't sign in to "
        "anything, post anything or contact anyone; only read public web pages.\n\n"
        f"Choose 15 cities or towns that a curious person would enjoy. {where} Take at least 8 countries, and choose places "
        "that differ: high and low, large and small, north and south. But each answer below should be true of at least "
        "two or three of them.\n\n"
        "Answer these questions for every place:\n" + questions + "\n\n"
        "Rules for every answer:\n"
        "- It has a quote of 3 to 25 words, copied exactly from a page of the English Wikipedia, and the address of that page. "
        "The quote itself must show the answer. A program opens the page and looks for the quote.\n"
        "- For `metro` and `trams`, the answer no needs neither quote nor address. The program looks it up in a full list.\n"
        "- Leave an answer out if you cannot find a quote. Never guess: an answer that is left out does no harm, a wrong one does.\n"
        "- The name of a place is the title of its page.\n\n"
        + (
            "Use `delegate` for this: one helper for each place, several at the same time. Give each one the questions and "
            "these rules, because it may see nothing else. Then put their answers together yourself.\n\n"
            if helpers
            else ""
        )
        + "The file is JSON:\n"
        '{"places": [{"name": "...", "country": "...", "answers": {"height": {"is": 1200, "quote": "...", '
        '"url": "https://en.wikipedia.org/wiki/..."}, "trams": {"is": "no"}}}]}\n'
    )


def ask_again(file, missing):
    """`missing` are pairs of a place and a question."""
    return (
        f"Thank you. Some answers in `{file}` are missing, or their quote was not on the page. These would help most:\n"
        + "\n".join(f"- {name}: {QUESTIONS[question]['asks']}" for name, question in missing)
        + f"\nPlease look them up by the same rules, add them to `{file}`, keep everything else and save it again. "
        "If an answer cannot be found, leave it out."
    )


def gaps(table, most=30):
    """What to ask nod for, as (place, question): first what would complete a leg, then anything else that is not known."""
    unknown = [
        (place["name"], question)
        for place in table["places"]
        for question in QUESTIONS
        # Without an answer it is hardly ever the capital, and nothing can prove that.
        if question not in place["answers"] and question != "capital"
    ]
    return list(dict.fromkeys([*choosing.missing(table, most), *unknown]))[:most]


def places_in(said):
    """The places in what nod saved. Any shape can arrive."""
    listed = said.get("places") if isinstance(said, dict) else None
    found: dict[str, dict] = {}
    for place in listed if isinstance(listed, list) else []:
        if (
            isinstance(place, dict)
            and all(isinstance(place.get(k), str) and place[k].strip() for k in ("name", "country"))
            and isinstance(place.get("answers"), dict)
        ):
            found.setdefault(place["name"], {k: place[k] for k in ("name", "country", "answers")})
    return list(found.values())


def plain(text):
    """A copied quote may still change its dashes, quotation marks and spaces."""
    text = re.sub("[\u2010-\u2015\u2212]", "-", text.casefold())
    text = re.sub("[\u2018\u2019\u2032]", "'", text)
    return " ".join(re.sub('[\u201c\u201d\u2033"]', "'", text).split())


def usable(rule, value):
    if "same" in rule:
        return isinstance(value, int | float) and not isinstance(value, bool) and abs(value) < 1e8
    if "values" in rule:
        return value in rule["values"]
    return isinstance(value, str) and 2 < len(value) <= 30


def says(question, value, quote):
    """Whether the quote itself shows the answer."""
    rule = QUESTIONS[question]
    proof = rule.get("proof")
    quote = plain(quote)
    if isinstance(proof, dict):
        return bool(re.search(proof[value], quote))
    if proof is None:  # "euros" is proved by "euro"
        return bool(re.search(rf"\b{re.escape(plain(value).split()[-1].removesuffix('s'))}", quote))
    for found in re.finditer(proof, quote, re.I):
        number, *more = found.groups()
        if question == "clock":
            hours, _, minutes = number.replace(" ", "").partition(":")
            size = abs(int(hours)) + int(minutes or 0) / 60
            if value == (-size if hours.startswith("-") else size):
                return True
            continue
        amount = float(number.replace(",", ""))
        if question == "north":
            if (value < 0) == (more[0] == "s") and abs(abs(value) - amount) < 1:
                return True
        elif abs(value - amount * (1e6 if more and more[0] else 1)) <= 0.02 * abs(value):
            return True
    return False


def why_not(place, question, said, page):
    """The reason why this answer does not count, or None. `page` opens an address."""
    if question not in QUESTIONS:
        return "there is no such question"
    rule = QUESTIONS[question]
    if not isinstance(said, dict) or not usable(rule, said.get("is")):
        return "it is not a usable answer"
    value, quote = said["is"], said.get("quote")
    if isinstance(rule.get("proof"), dict) and value not in rule["proof"]:
        if "list" not in rule:
            return "no list can show that"
        if (text := page(rule["list"])) is None:
            return "the page could not be opened"
        return "it is on the list" if plain(place["name"]) in plain(text) else None
    if not isinstance(quote, str) or len(quote.strip()) < 3:
        return "it has no quote"
    if (text := page(said.get("url"))) is None:
        return "the page could not be opened"
    text = plain(text)
    if plain(place[rule["about"]]) not in text:
        return "the page does not mention the place"
    if plain(quote) not in text:
        return "the quote is not on the page"
    return None if says(question, value, quote) else "the quote does not say so"


def checked(places, page):
    """A table for `choosing` with only the answers that a page proves, and what was refused, as (place, question, why)."""
    refused, kept = [], []
    for place in places:
        answers = {}
        for question, said in place["answers"].items():
            if why := why_not(place, question, said, page):
                refused.append((place["name"], str(question), why))
                continue
            rule, value = QUESTIONS[question], said["is"]
            by_list = isinstance(rule.get("proof"), dict) and value not in rule["proof"]
            answers[question] = {
                "is": [value],
                "fact": rule["fact"](value),
                "url": rule["list"] if by_list else said["url"],
            }
        kept.append({"name": place["name"], "country": place["country"], "answers": answers})
    return {"questions": QUESTIONS, "places": kept}, refused
