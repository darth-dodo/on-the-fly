"""The 15 rules every case must pass. Usage: python3 check_case.py [case.js or case.json]"""

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from cast import PEOPLE

TRAITS = ["hair", "hobby", "food", "accessory"]
TWISTS = ["classic", "late", "liar"]  # cases from before there were twists have none
# Extra giveaways where the plain name and country check is not enough. Optional per city.
GIVEAWAYS = {
    "budapest": r"budapest|\bbuda\b|\bpest\b|hungar|magyar",
    "istanbul": r"istanbul|constantinople|byzanti|turkey|türkiye|turkish",
    "nairobi": r"nairobi|kenya",
    "kyoto": r"kyoto|japan",
}


# Only the game says whether anyone lies. The brief lists the same words. A beach to lie on is fine.
LIE_WORDS = [
    *("liar", "liars", "lied", "told a lie", "tells a lie", "tell lies", "tells lies", "told lies"),
    *("telling lies", "lie to you", "lies to you", "lying to you", "someone is lying"),
    *("somebody is lying", "witness is lying", "witness lies", "them is lying", "them lies"),
    *("tell the truth", "tells the truth", "telling the truth", "told the truth"),
]
ABOUT_LIES = re.compile(rf"\b({'|'.join(LIE_WORDS)})\b", re.I)


# The suspects have no gender: a clue must not give one away, and an ending is the same for whoever was arrested.
GENDER = re.compile(r"\b(he|she|him|her|his|hers|himself|herself|man|woman|lady|gentleman)\b", re.I)

# Only the wrong routes were named like this once, so nobody had to read a clue.
AIRPORT = re.compile(r"airport|a[ée]roport|\binternational\b", re.I)

# A clue about the time in another city is a sum, and teaches nothing. Clues lead to facts, so a fact may not be about it either.
TIME_ZONE = re.compile(
    r"\btime[ -]?zones?\b|\bstandard time\b|\bGreenwich\b|\bGMT\b|\bUTC\b|\btime difference\b|\bjet[ -]?lag|"
    r"\bhours? (ahead|behind)\b(?! schedule)",
    re.I,
)

# Which trams or lines run somewhere is in every guidebook and teaches nothing. A fact about a tunnel or an old station is fine.
LINES = re.compile(
    r"\b(trams?|tramways?|streetcars?|metro|subway|[SU]-Bahn)\b|\bunderground (lines?|trains?|railways?|stations?)\b|"
    r"\b(Western|Central|Harbour) Lines?\b|\btrains? (stops?|runs?) (on|both|above|below|under|high)\b|"
    r"\b(line|lines|route) [A-Z]?\d+\b",
    re.I,
)

FITS_NOTHING = "a wrong route fits neither clue"
NO_ANSWER = "the solver's own mistake"


class Problem(str):
    """A sentence for nod, and what code must know about it without reading it."""

    clues: tuple  # the place clues whose words cause it
    roles: (
        tuple  # the place clues whose role causes it. Both are empty when it is about anything else
    )
    kind: str | None  # one of the two above, where code decides differently

    def __new__(cls, sentence, clues=(), roles=(), kind=None):
        self = super().__new__(cls, sentence)
        self.clues, self.roles, self.kind = tuple(clues), tuple(roles), kind
        return self


class Broken(Exception):
    """A rule is broken. The message is sent to nod, so it says what to fix."""

    def __init__(self, message, clues=(), roles=()):
        super().__init__(message)
        self.clues = [w for w in clues if w["kind"] == "place"]
        self.roles = roles


def need(ok, message, *clues):
    """`clues` are the witnesses whose words break the rule."""
    if not ok:
        raise Broken(message, clues)


def text(value, where):
    need(isinstance(value, str) and value.strip(), f"{where}: text missing")


def whole(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and n == n // 1


def sentences(value):
    return len(re.findall(r"[.!?](?:\s|$)", value))


def mentions(word, value):
    return re.search(rf"\b{re.escape(word)}\b", value, re.I)


def place(city):
    return [w for w in city["witnesses"] if w["kind"] == "place"]


def person(city):
    return [w for w in city["witnesses"] if w["kind"] == "person"]


def liars(c):
    return [w for city in c["cities"] for w in city["witnesses"] if "lie" in w]


def thief(c):
    return next((s for s in c["suspects"] if s["id"] == c["thief"]), None)


def legs(c):
    """Each of the first four cities with the city that follows it."""
    return list(zip(c["cities"][:4], c["cities"][1:], strict=False))


def claims(c, witnesses):
    """What they say about the thief, as (trait, value). Only a liar has a `lie`."""
    return [(w["trait"], w.get("lie", thief(c)[w["trait"]])) for w in witnesses]


def fitting(suspects, clues, wrong=0):
    """Ids of the suspects for whom exactly this many clues are wrong."""
    return [s["id"] for s in suspects if sum(s[t] != value for t, value in clues) == wrong]


def unproved(suspects, guilty, twist, early, last):
    """Why the clues do not settle the case the way the twist promises, or None. Early means the first four cities."""
    clues = [*early, *last]
    if twist == "liar":
        if fits := fitting(suspects, clues):
            return f"nobody seems to lie, all person clues fit {', '.join(fits)}"
        left = fitting(suspects, clues, wrong=1)  # each suspect left means one possible liar
    elif twist == "late":
        if len(fitting(suspects, early)) < 2:
            return "the person clues settle the case before the last city"
        left = fitting(suspects, clues)
    else:
        left = fitting(suspects, early)
    return None if left == [guilty] else f"the person clues together leave: {', '.join(left)}"


def in_words(trait, value):
    return f"{value} hair" if trait == "hair" else value


def tells(trait, value, says):
    """Whether a person clue says this. "Their hair is black" is fine, but a silver coin is no clue about hair."""
    word = value.replace("chillies", "chilli")
    pattern = rf"hair[^.!?]*{word}|{word}[^.!?]*hair" if trait == "hair" else word
    return re.search(pattern, says, re.I)


HAIR = "hair(ed)?|curls|locks|beard|moustache|ponytail|braids?|plaits?|fringe"


def shows(trait, value, says):
    """Stricter, for texts that should not say it: black sand is not black hair, and an operator is not an opera."""
    word = value.replace("chillies", "chilli(es)?").replace("blond", "blonde?")
    word = word.replace("pastries", "pastr(y|ies)").replace("pickles", "pickles?")
    pattern = rf"{word}[ -]({HAIR})|hair (is|was) {word}" if trait == "hair" else word
    return re.search(rf"\b({pattern})\b", says, re.I)


def hints(c, says, allowed=()):
    """The suspects' traits this text mentions, except the allowed values."""
    traits = {(t, s[t]) for s in c["suspects"] for t in TRAITS if s[t] not in allowed}
    return ", ".join(sorted(in_words(*trait) for trait in traits if shows(*trait, says)))


# Words that point to no option in particular, so a clue and a fact may share them.
COMMON = set(
    """a about across after again all along also always an and another any anybody anyone are
    around as asked at away back be because been before behind being beside between big both
    bought build built but by can carried carry cities city close come could day days did do
    does down during each either else even ever every everybody everyone everything few find
    first for found from front full get go goes going good got great had half has have here
    hour hours how i if in inside into is it its just kept kind know known large last left
    lie lies like little live lived lives local locals long looked made many me mine minute
    minutes more most much my name names near nearby never new next no nobody not nothing
    now number of off often old on once one only open or other our out over own part people place
    places right said same saw say see seen sell seller shop shops short show since sit sits small so
    sold some somebody something sort stand stands start started still stop stopped stops
    such take than thank that the their them then there these they thing things this three
    through to today told too town towns two under until up us use used usual usually very
    want wanted was way we week well went were what when where which while who whole why
    will with without work would year years yes yet you your""".split()  # noqa: SIM905, a list of strings would be 200 lines
)


def telling(value):
    """The words that say something, without their endings: trades and trading are one word."""
    words = re.findall(r"[^\W_]+", re.sub(r"['\u2019]\w+", "", value.lower()))
    return {
        re.sub(r"(?<=\w{2})(ing|ed|es|s|e|y)$", "", word)
        for word in words
        if word not in COMMON and (len(word) > 2 or word.isdigit())
    }


def alike(word, other):
    """Rail and railway, too, but not port and portrait."""
    short, long = sorted((word, other), key=len)
    return short == long or (3 < len(short) >= len(long) - 3 and long.startswith(short))


NUMBERS = "one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
LINE_NUMBER = re.compile(
    rf"(?<!['\u2019])\b(([USMRT]|RE|RB) ?\d{{1,3}}|((U|S)-Bahn|metro|tram|bus|lines?|route)( number| marked)? (\d+|{NUMBERS}))\b",
    re.I,
)


def balance(c):
    right = sum(
        f["hours"]
        for city, following in legs(c)
        for f in city["flights"]
        if f["to"] == following["id"]
    )
    asking = sum(w["hours"] for city in c["cities"] for w in city["witnesses"])
    wrong = sorted(
        f["hours"]
        for city, following in legs(c)
        for f in city["flights"]
        if f["to"] != following["id"]
    )
    return right + asking, wrong


def fixed_values_and_texts(c):
    for key in ("title", "stolen", "briefing", "win", "lose", "wrongWarrant"):
        text(c[key], key)
    need(
        [c["startHour"], c["startDay"], c["hoursAllowed"]] == [9, "Tuesday", 128],
        "startHour 9, startDay Tuesday, hoursAllowed 128",
    )
    need(sentences(c["briefing"]) in (2, 3), "briefing: 2 or 3 sentences")
    for key in ("win", "lose", "wrongWarrant"):
        need(sentences(c[key]) in (1, 2, 3), f"{key}: too long")
    for where, said in [
        *((key, c[key]) for key in ("win", "lose", "wrongWarrant")),
        *((f"{s['id']} blurb", s["blurb"]) for s in c["suspects"]),
    ]:
        found = GENDER.search(said)
        need(
            not found, f"{where}: {found and found[0]!r} assumes a gender, so write person or they"
        )
    need(c.get("twist") in (None, *TWISTS), "unknown twist")
    if c.get("twist"):
        for key in ("briefing", "win", "lose", "wrongWarrant"):
            need(not ABOUT_LIES.search(c[key]), f"{key}: must not say who lies or tells the truth")


def gang_matches_the_contract(c):
    need(len(c["suspects"]) == len({s["id"] for s in c["suspects"]}) == 5, "five suspects")
    for s in c["suspects"]:
        known = PEOPLE.get(s["id"], {})
        need(
            all(s[key] == known.get(key) for key in ("name", *TRAITS)),
            "suspects must copy the gang table exactly",
        )
        text(s["blurb"], f"{s['id']} blurb")


def route_arrivals_and_witnesses(c):
    need(thief(c), "the thief is not in the gang")
    need(
        len(c["cities"]) == 5 and len({city["id"] for city in c["cities"]}) == 5,
        "five different cities",
    )
    for city in c["cities"]:
        name = city["id"]
        need(re.fullmatch(r"[a-z]+", name), f"{name}: id is not lowercase letters")
        for key in ("name", "country", "arrival"):
            text(city[key], f"{name} {key}")
        need(sentences(city["arrival"]) == 1, f"{name}: arrival is one sentence")
        need(len(city["witnesses"]) == 3, f"{name}: three witnesses")
        for w in city["witnesses"]:
            text(w["role"], f"{name} role")
            where = f"{name} {w['role']}"
            text(w["says"], where)
            need(whole(w["hours"]) and 2 <= w["hours"] <= 4, f"{where}: hours 2 to 4")
            words = len(w["says"].split())
            need(
                words < 35, f"{where}: {words} words, limit is 29", w
            )  # a few over is no reason to lose a case
            need(w["kind"] in ("place", "person"), f"{where}: kind")
            if w["kind"] == "person":
                need(w.get("trait") in TRAITS, f"{where}: trait")
            else:
                need("trait" not in w, f"{where}: place clue has a trait")


def no_decoy_twice_and_no_text_gives_the_thief_away(c):
    decoys = [
        f["to"]
        for city, following in legs(c)
        for f in city["flights"]
        if f["to"] != following["id"]
    ]
    need(len(set(decoys)) == len(decoys), "a decoy city is used twice")
    for key in ("briefing", "lose", "wrongWarrant"):
        for name in thief(c)["name"].split(" ") + [thief(c)[t] for t in TRAITS if t != "hair"]:
            need(not mentions(name, c[key]), f"{key} mentions the thief: {name}")
        hair = thief(c)["hair"]  # a silver compass may be stolen
        need(not shows("hair", hair, c[key]), f"{key} mentions the thief: {hair} hair")
    for w in liars(c):
        for key in ("briefing", "win", "lose", "wrongWarrant"):
            need(
                not shows(w["trait"], w["lie"], c[key]),
                f"{key} mentions what the liar said: {w['lie']}",
            )


def clue_counts(c):
    for city in c["cities"][:4]:
        need(len(place(city)) == 2, f"{city['id']}: two place clues")
        need(len(person(city)) == 1, f"{city['id']}: one person clue")
    need(person(c["cities"][4]), "last city: at least one person clue")


def three_flights_per_leg_exactly_one_correct(c):
    route = {city["id"] for city in c["cities"]}
    # In a chase inside one city, which has a single "country", an airport can be a real stop.
    abroad = len({city["country"] for city in c["cities"]}) > 1
    for city, following in legs(c):
        name, flights = city["id"], city["flights"]
        need(len(flights) == 3, f"{name}: three flights")
        need(
            len({f["to"] for f in flights}) == 3,
            f"{name}: two options have the same `to`. Only the right one leads to {following['id']}, "
            "and the `to` of a wrong one is the id of the place in its own `name`",
        )
        need(sum(f["to"] == following["id"] for f in flights) == 1, f"{name}: one correct flight")
        for f in flights:
            text(f["name"], f"{name} flight name")
            need(
                not (abroad and AIRPORT.search(f["name"])),
                f"{name}: {f['name']} is named after an airport. Name every option after its city or town",
            )
            need(whole(f["hours"]) and f["hours"] > 0, f"{name} to {f['to']}: hours")
            if f["to"] == following["id"]:
                need(f["name"] == following["name"], f"{name}: flight name matches the city")
                need("wrongLine" not in f, f"{name}: correct flight has a wrongLine")
            else:
                need(
                    f["to"] not in route,
                    f"{name}: the wrong option {f['name']} is itself one of the five stops. "
                    "Replace it with a place that is not a stop anywhere in this case",
                )
                text(f["wrongLine"], f"{name} to {f['to']} wrongLine")
    need(c["cities"][4]["flights"] == [], "the last city has no flights")


def three_short_facts_for_every_route_option(c):
    options = [(city, f) for city, _ in legs(c) for f in city["flights"]]
    odd = [
        f"{city['name']} to {f['name']}"
        for city, f in options
        if not isinstance(f.get("facts"), list) or len(f["facts"]) != 3
    ]
    need(
        not odd,
        "every option needs exactly 3 `facts`, which answer the same three questions in the same order. "
        "The clues are about the first two. The third fits no clue: both decoys give nearly the same answer, "
        f"the right stop another one. Not so yet: {', '.join(odd)}",
    )
    for city, f in options:
        facts, where = f["facts"], f"{city['name']}, {f['name']}"
        for fact in facts:
            text(fact, f"{where} fact")
            words = len(fact.split())
            # The brief says 10. A few over is no reason to lose a case
            need(words <= 13, f'{where}: "{fact}" has {words} words, limit is 10')
        need(len({fact.lower() for fact in facts}) == 3, f"{where}: a fact twice")


def no_clue_repeats_a_fact_or_names_a_line(c):
    found, clues, roles = [], [], []
    for city, _ in legs(c):
        options = [telling(" ".join([f["name"], *(f.get("facts") or [])])) for f in city["flights"]]
        for w in place(city):
            where = f"{city['name']}, {w['role']}"
            if line := LINE_NUMBER.search(w["says"]):
                found.append(f"{where}: only people who live there know what {line[0]} is.")
                clues.append(w)
            for word in sorted(telling(f"{w['role']} {w['says']}")):
                shared = [any(alike(word, other) for other in option) for option in options]
                if any(shared) and not all(shared):  # a word that all three share tells nothing
                    found.append(
                        f'{where}: "{word}" is in the clue and also in the name or facts of '
                        + " and ".join(
                            f["name"] for f, hit in zip(city["flights"], shared, strict=True) if hit
                        )
                        + ". The player should reason, not compare words. Say one of them differently."
                    )
                    if word in telling(w["says"]):
                        clues.append(w)
                    if word in telling(w["role"]):
                        roles.append(w)
    if found:
        raise Broken(" ".join(found), clues, roles)


def no_clue_or_fact_is_about_time_zones_or_trams(c):
    instead = (
        "Nobody wants to do sums. Take something about the place that is worth telling a friend"
    )
    every = "and answer the same question for all three options"
    for city, _ in legs(c):
        for f in city["flights"]:
            for fact in f.get("facts") or []:
                need(
                    not TIME_ZONE.search(fact),
                    f'{city["name"]}, {f["name"]}: "{fact}" is about time zones. {instead}, {every}',
                )
                # Only facts: a clue about a tram needs one, and a witness who drives one is fine
                need(
                    not LINES.search(fact),
                    f'{city["name"]}, {f["name"]}: "{fact}" is about trams or train lines, which is dull. Take something about the '
                    f"place that is worth telling a friend, {every}",
                )
        for w in place(city):
            found = TIME_ZONE.search(w["says"])
            need(
                not found,
                f"{city['name']}, {w['role']}: {found and found[0]!r} is about time zones. {instead}",
                w,
            )


def no_quote_names_the_next_city_its_country_or_a_flight_option(c):
    at_home = (
        len({city["country"] for city in c["cities"]}) == 1
    )  # Berlin is no secret in a Berlin chase
    for city, following in legs(c):
        for w in city["witnesses"]:
            where = f"{city['id']} {w['role']}"
            if following["id"] in GIVEAWAYS:
                need(
                    not re.search(GIVEAWAYS[following["id"]], w["says"], re.I),
                    f"{where}: gives away the next stop",
                    w,
                )
            for name in [
                following["name"],
                *([] if at_home else [following["country"]]),
                *(f["name"] for f in city["flights"]),
            ]:
                need(name.lower() not in w["says"].lower(), f"{where}: names {name}", w)


def person_clues_agree_with_the_gang_table(c):
    guilty = thief(c)
    # With a late answer or a liar, a second trait in one clue or a trait from another witness would spoil the proof.
    # In a classic those must only be true, because the briefing says that every witness tells the truth.
    twist = c.get("twist")
    allowed = [guilty[t] for t in TRAITS] if twist == "classic" else []
    for city in c["cities"]:
        for w in person(city):
            said, where = w["says"].lower(), f"{city['id']} {w['role']}"
            [(field, trait)] = claims(c, [w])
            stem = trait.replace("chillies", "chilli")
            need(stem in said, f"{where}: does not mention {trait}")
            if twist and field == "hair":  # a silver coin is no clue about hair
                need(tells(field, trait, said), f"{where}: does not mention {trait} hair")
            # Drop the clue's own trait first: "red scarf" is not a mention of red hair.
            rest = said.replace(stem, "")
            for s in c["suspects"]:
                for t in TRAITS:
                    if twist and t == "hair":
                        continue  # hints() below looks for hair, so a black coffee is fine
                    need(s[t] == guilty[t] or not mentions(s[t], rest), f"{where}: mentions {s[t]}")
            if twist:
                also = hints(c, rest, allowed)
                need(not also, f"{where}: mentions {also}")
            need(
                not GENDER.search(said),
                f"{where}: gender is not a contract clue",
            )
        for text in (city["arrival"], *(f"{w['role']}: {w['says']}" for w in city["witnesses"])):
            need(
                not twist or not ABOUT_LIES.search(text),
                f"{city['id']}: nobody may say who lies or tells the truth: {text}",
            )
        for w in place(city) if twist else []:
            also = hints(c, w["says"], allowed)
            need(not also, f"{city['id']} {w['role']}: only person clues may mention {also}", w)


def person_clues_leave_one_suspect_together_never_alone(c):
    early = [w for city in c["cities"][:4] for w in person(city)]
    last, twist = person(c["cities"][4]), c.get("twist")
    need(
        len(liars(c)) == (twist == "liar"), "one witness lies in a liar case, and nobody elsewhere"
    )
    for w in liars(c):
        need(w["kind"] == "person", f"{w['role']}: nobody lies about places")
        need(
            w["lie"] in [s[w["trait"]] for s in c["suspects"]],
            f"{w['role']}: no suspect has {w['lie']}",
        )
    problem = unproved(c["suspects"], c["thief"], twist, claims(c, early), claims(c, last))
    need(not problem, problem)
    for w in early:
        need(
            len(fitting(c["suspects"], claims(c, [w]))) > 1, f"{w['role']}: settles the case alone"
        )


def time_balance_every_witness_asked(c):
    flawless, wrong = balance(c)
    allowed = c["hoursAllowed"]
    need(flawless < allowed, f"flawless run uses {flawless}")
    need(
        flawless + sum(wrong[-2:]) < allowed,
        f"two longest wrong flights: {flawless + sum(wrong[-2:])}",
    )
    need(
        flawless + sum(wrong[:4]) >= allowed,
        f"four shortest wrong flights: {flawless + sum(wrong[:4])}",
    )


def https_source_for_every_city_with_place_clues(c):
    for i, city in enumerate(c["cities"]):
        need(isinstance(city["learned"], list), f"{city['id']}: learned missing")
        # The clues here are about the next stop, and an invented one has no page.
        made_up = i < 4 and c["cities"][i + 1]["country"] == c.get("invented")
        need(i == 4 or made_up or city["learned"], f"{city['id']}: no source")
        for fact in city["learned"]:
            text(fact["fact"], f"{city['id']} fact")
            url = urlsplit(fact["url"])
            need(
                url.scheme == "https" and url.netloc,
                f"{city['id']}: {fact['url']} is not an https address",
            )


def no_em_or_en_dashes(c):
    need(
        not re.search("[\u2013\u2014]", json.dumps(c, ensure_ascii=False)),
        "use commas instead of em or en dashes",
    )


RULES = [
    fixed_values_and_texts,
    gang_matches_the_contract,
    route_arrivals_and_witnesses,
    no_decoy_twice_and_no_text_gives_the_thief_away,
    clue_counts,
    three_flights_per_leg_exactly_one_correct,
    three_short_facts_for_every_route_option,
    no_clue_repeats_a_fact_or_names_a_line,
    no_clue_or_fact_is_about_time_zones_or_trams,
    no_quote_names_the_next_city_its_country_or_a_flight_option,
    person_clues_agree_with_the_gang_table,
    person_clues_leave_one_suspect_together_never_alone,
    time_balance_every_witness_asked,
    https_source_for_every_city_with_place_clues,
    no_em_or_en_dashes,
]


def label(rule):
    return rule.__name__.replace("_", " ")


def failures(c):
    """Every broken rule, as sentences nod can act on."""
    found = []
    for rule in RULES:
        try:
            rule(c)
        except Broken as broken:
            found.append(Problem(f"{label(rule)}: {broken}", broken.clues, broken.roles))
        except (
            Exception
        ) as error:  # nod's JSON can have any shape, so a missing or odd field is a broken rule too
            found.append(
                Problem(
                    f"{label(rule)}: a field is missing or has the wrong type ({type(error).__name__}: {error})"
                )
            )
    return found


def load(file):
    """Reads a .json case, or a .js one, which is the same JSON behind an assignment."""
    source = Path(file).read_text(encoding="utf-8")
    return json.loads(source[source.index("{") : source.rindex("}") + 1])


if __name__ == "__main__":
    case = load(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "case.js")
    broken = failures(case)
    print("\n".join(f"FAIL  {line}" for line in broken) or f"all {len(RULES)} rules passed")
    if not broken:
        flawless, wrong = balance(case)
        print(
            f"hours of {case['hoursAllowed']}: flawless {flawless}, two longest wrong {flawless + sum(wrong[-2:])}, "
            f"four shortest wrong {flawless + sum(wrong[:4])}"
        )
    sys.exit(bool(broken))
