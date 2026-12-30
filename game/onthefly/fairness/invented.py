"""The case that leaves Earth: which stops may be made up, and which may not."""

from check_case import Problem, legs

from onthefly.fairness import continents

OUT_THERE = (False, False, True, True, False)  # the stops of a chase, in order


def made_up(c, city):
    return "invented" in c and city.get("country") == c["invented"]


def drop_sources(c):
    """No page can confirm an invented place, so an address there would only look like a source."""
    for city, following in legs(c):
        if made_up(c, following):
            city["learned"] = []


def misplaced(c):
    """Stops and routes that are in space instead of on Earth, or the other way round. All options of a leg
    must be of one kind, or the odd one out would give itself away."""
    problems = []
    wanted = [(c["cities"][0], OUT_THERE[0])]
    for n, (city, following) in enumerate(legs(c), 1):
        wanted.append((following, OUT_THERE[n]))
        wanted += [(f, OUT_THERE[n]) for f in city["flights"] if f["to"] != following["id"]]
    for there, words in (
        (True, f'must be invented places with the `country` "{c["invented"]}"'),
        (False, "must be real cities on Earth, each with its real `country`"),
    ):
        if wrong := [
            str(one.get("name")) for one, out in wanted if out == there and made_up(c, one) != there
        ]:
            problems.append(Problem(f"The stops or routes {', '.join(wrong)} {words}."))
    earth = {
        str(city.get("country"))
        for city, out in zip(c["cities"], OUT_THERE, strict=False)
        if not out
    }
    if len(earth) < continents.COUNTRIES:
        problems.append(
            Problem(f"The stops on Earth must be in {continents.COUNTRIES} different countries.")
        )
    return problems
