"""What a player can choose. An order holds nothing else."""

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from onthefly.shared import settings


def theme_file(name):
    return json.loads((settings.HERE.parent / f"themes/{name}.json").read_text(encoding="utf-8"))


REAL_COUNTRY = "If the country of a place is not in the list, choose another place. Never write a different country for it."


def continent(name, countries):
    brief = (
        f"The whole chase stays in {name}: five cities in at least four countries, and every decoy is in {name} too. "
        f"Each city must itself lie in {name}, not only another part of its country. Never five places inside one city.\n"
        f"- `country` is always exactly one of these names: {', '.join(countries)}.\n"
        "- Give every entry of `flights` a `country` from this list as well.\n"
        f"- {REAL_COUNTRY}\n"
        "- The game makes every trip 5 to 13 hours long. So choose cities far apart, not neighbours, "
        "and write no line or fact that says how long a trip takes."
    )
    return {"name": name, "countries": countries, "brief": brief}


def far_out(name, where, stop, country, countries):
    """A region of real places in space. Our own table has them, and the brief is for when it gives no route."""
    brief = (
        f"The whole chase stays in {where}. Wherever the rules say city, read place: each stop and each decoy is {stop}, "
        f"real and with its own page on Wikipedia. Never a city on Earth, and never an invented place.\n"
        f"- `country` is always {country}, exactly one of these names: {', '.join(countries)}. The five stops have at least "
        "three different ones. Give every entry of `flights` a `country` from this list as well.\n"
        f"- {LIFE}\n"
        "- Every trip takes 5 to 13 hours, and nobody finds that strange. Write no line or fact that says how long a trip takes."
    )
    return {
        "name": name,
        "countries": countries,
        "table": "atlas-space.json",
        "brief": brief,
        "set": {
            "space": True,
            "words": {
                "departures": "Departures",
                "oneWay": "Times are one way. A wrong turn costs the trip back too.",
                "pick": "Pick the right place to go next. A wrong turn costs you the trip there and back.",
            },
        },
    }


# For nod and for the writer of the clues, in a chase among real places in space
LIFE = (
    "These places are real, and every fact about them is true. Only one thing is made up: in this story people live, work and "
    "travel there as they do in a city, in domes, docks and stations, so witnesses have ordinary jobs. Never say that nobody "
    "lives there, and take no name, character, ship or line from a film, a series or a game."
)

# Everything a visitor can choose. Fixed lists, because free text would let strangers write instructions for nod.
# A theme file holds a brief for nod and fixed fields the game sets itself. The continents share one file and one brief.
PLACES = {
    "world": {},
    **{place_id: continent(**one) for place_id, one in theme_file("continents").items()},
    **{name: theme_file(name) for name in ("mumbai", "berlin", "space")},
    **{place_id: far_out(**one) for place_id, one in theme_file("far-out").items()},
}
# Hidden on the order page: story.js adds them, and the mood "space", after three presses on "Noir"
HIDDEN = ("space", *theme_file("far-out"))
LOOT = {
    "any": "",
    "jewel": "The stolen object is an invented jewel or piece of jewellery.",
    "painting": "The stolen object is an invented painting.",
    "instrument": "The stolen object is an invented musical instrument.",
    "recipe": "The stolen object is an invented, closely guarded recipe.",
}
SUBJECTS = {
    "any": "",
    "science": "scientific discoveries, instruments, geology, astronomy, medicine, engineering and inventions",
    "art": "painting, sculpture, architecture, design, crafts, music, theatre and film",
    "history": "past rulers, trade routes, revolutions, archaeology, old industries and how the place came to be",
    "food": "dishes, drinks, ingredients, markets, farming and eating customs",
    "nature": "landscape, rivers and seas, climate, animals, plants and parks",
}
MOODS = {
    "dry": "Mood: dry. Understated, deadpan witnesses.",
    "cosy": "Mood: cosy. Warm, gently funny witnesses, small comforts, nobody in real danger.",
    "noir": "Mood: noir. Short, weary, atmospheric sentences and black humour. No violence.",
    # Hidden too. The game says goodbye itself.
    "space": (
        "Mood: space bounty hunt. The detective is a slick bounty hunter from the stars: cool, sharp, well dressed and very "
        "good at the job, never clumsy and never short of money or fuel. The thief is the bounty. Witnesses are cool and funny, "
        "like people in a late bar with a jazz band, and a little impressed. The ending has style and is a little lonely. No violence. "
        "Only the briefing, the endings and small remarks of the witnesses have this colour. "
        "Unless the theme of this case goes to space itself, every place, route, fact and picture is real, on Earth and of today. "
        "A clue about a place on Earth never speaks of space, planets or spaceships, so that nobody takes the mood for a clue. "
        "Invent everything: no name, character, ship or line from a film, a series or a game. Write no farewell, the game adds its own."
    ),
}
# It only colours the tone. write_brief says so, and that nothing else is known about the players.
PLAYERS = {
    "any": "",
    "solo": "Who plays: one person alone. The briefing and the ending greet a lone detective.",
    "family": "Who plays: a family. Whatever the mood, everything is suitable for children: nothing cruel, crude or frightening.",
    "friends": "Who plays: friends. The witnesses tease a little, and the ending cheers the whole group.",
}


CHOICES = {
    "place": PLACES,
    "loot": LOOT,
    "subject": SUBJECTS,
    "mood": MOODS,
    "players": PLAYERS,
}


# The cities a case can begin in, with their country and the answers to "where" that they suit: the places of our own table.
STARTS = {
    p["name"]: {"country": p["country"], "in": p["in"]}
    for p in json.loads((settings.HERE / "atlas.json").read_text(encoding="utf-8"))["places"]
}


class Order(BaseModel):
    """One answer from each list, and nothing else: what a visitor adds is left out."""

    model_config = ConfigDict(strict=True)

    place: str
    loot: str
    subject: str
    mood: str
    players: str = "any"  # missing in a saved order, or on an open page, from before that question

    start: str | None = None  # a city from STARTS. Without one, our code or nod picks it
    theft: Literal["real"] | None = None  # the story is inspired by an old theft that happened

    @field_validator("start", "theft", mode="before")
    @classmethod
    def no_wish(cls, value):
        """A form sends an empty answer for "anywhere" and for "all invented"."""
        return value or None

    @model_validator(mode="after")
    def begins_where_the_chase_is(self):
        if self.start and not (
            self.start in STARTS and self.place in ("world", *STARTS[self.start]["in"])
        ):
            raise ValueError("not a start for this place")
        return self

    @field_validator(*CHOICES)
    @classmethod
    def is_on_the_list(cls, value, field):
        if value not in CHOICES[field.field_name]:
            raise ValueError("not on the list")
        return value

    def private(self):
        """Whatever was asked for, only people with the link can play an ordered case."""
        wishes = {"start": self.start, "theft": self.theft}
        return {
            **self.model_dump(include=set(CHOICES)),
            **{name: wish for name, wish in wishes.items() if wish},
            "who": "link",
        }
