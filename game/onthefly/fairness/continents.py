"""Whether a chase stays where the player asked for."""

from check_case import Problem

from onthefly.orders import menu

COUNTRIES = 3  # at least, unless the chase stays in one city. The brief asks for four


# Other names of the countries in themes/continents.json. Only for this comparison: the story keeps the name
# nod wrote, because no clue may say it
SPELLED = {
    "USA": "United States",
    "United States of America": "United States",
    "UK": "United Kingdom",
    "England": "United Kingdom",
    "Scotland": "United Kingdom",
    "Wales": "United Kingdom",
    "Northern Ireland": "United Kingdom",
    "Czech Republic": "Czechia",
    "Türkiye": "Turkey",
    "Côte d'Ivoire": "Ivory Coast",
    "Cabo Verde": "Cape Verde",
    "Federated States of Micronesia": "Micronesia",
    "The Bahamas": "Bahamas",
    "The Netherlands": "Netherlands",
}


def off_the_continent(c, theme):
    """The stops and wrong routes outside it. A wrong route counts too, or the continent would give it away."""
    route = {city["id"] for city in c["cities"]}
    wrong = [f for city in c["cities"] for f in city["flights"] if f["to"] not in route]
    outside = [
        f"{one.get('name')} ({one.get('country') or 'no `country`'})"
        for one in [*c["cities"], *wrong]
        if SPELLED.get(str(one.get("country")).replace("\u2019", "'"), one.get("country"))
        not in theme["countries"]
    ]
    if not outside:
        return []
    return [
        Problem(
            f"The player asked for a chase inside {theme['name']}: these places are outside it, or their `country` is "
            f"missing or spelled differently: {', '.join(outside)}. Replace each place that is not in {theme['name']} "
            "with one that is. For the others, write the `country`, also in `flights`, exactly as in this list: "
            f"{', '.join(theme['countries'])}. {menu.REAL_COUNTRY}"
        )
    ]
