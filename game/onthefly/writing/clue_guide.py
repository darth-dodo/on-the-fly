"""Teaches the writer of place clues what makes one good, with the best and the worst of the public stories.

Two AI raters read the 288 route clues of the showcased stories on 2 January 2027 (`docs/experiments.md`). `one_clue.py`
puts the guide into its prompt, and refuses a clue that is an example in disguise."""

import re
from typing import NamedTuple

from check_case import alike, telling


class Example(NamedTuple):
    fact: str
    says: str
    why: str


GOOD = (
    Example(
        "A mound piled up from wartime rubble",
        "They asked for a hill that is younger than my mother. Dig there, they said, and you find somebody's kitchen tiles.",
        "The fact is a surprise, and two small things, a mother and a tile, make a whole war easy to picture.",
    ),
    Example(
        "Grew up around a prison for convicts",
        "They said that in the early days nobody went there by choice. You needed a judge.",
        "It is short. It tells the fact from its odd side, and the last word is the joke and the clue.",
    ),
    Example(
        "Thick forest, where leopards live",
        "They asked me the polite thing to say to a very large cat in the dark. I said: after you.",
        "It shows the moment when a visitor meets the fact, and the witness has the last word.",
    ),
    Example(
        "On a small island, with one low path to it",
        "They asked me for a tide table. Turn up at the wrong hour, they said, and the sea has closed the place.",
        "One object that the thief really needs there, and one reason that any adult understands.",
    ),
)
BAD = (
    Example(
        "More than 100,000 people live there",
        "They wanted a number lock with a different code for every resident of their next city. Five dials weren't enough; six "
        "left plenty spare.",
        "It is a sum in disguise. Nobody tells a friend how many digits a city has.",
    ),
    Example(
        "The capital of its country",
        "They circled their next stop on my wall map, very pleased. It already had the special star, they said, that each nation "
        "gives to just one city.",
        "It is a dictionary entry with a map around it. Nothing happens, and it suits two hundred cities.",
    ),
    Example(
        "Out in the suburbs",
        "They bought my loudest alarm clock. Their new neighbours, they said, rise early for the long ride into the city centre.",
        "The joke is stuck on from outside. Take it away, and nothing about the place is left.",
    ),
    Example(
        "Fruit and vegetables in an old hall",
        "They were planning a still life. First the shopping, then the painting, they said, and then lunch.",
        "It is pretty but vague. The player has to guess what the line is about before they can think about it.",
    ),
)
IN_A_ROW = 6  # words; many clues share `they asked me for a`
SAME = 0.5  # of the telling words of an example


def near(words, others):
    return [word for word in words if any(alike(word, other) for other in others)]


def text(facts=()):
    """The guide for one clue. Leaves out an example about one of these facts, because its idea would be the easy way out."""
    shown = telling(" ".join(facts))

    def listed(examples):
        return "".join(
            f'- Fact: {e.fact}. Clue: "{e.says}" {e.why}\n'
            for e in examples
            if not near(telling(e.fact), shown)
        )

    return (
        "How to find a good clue:\n"
        "- Look for what is odd, funny or a little sad in the fact, and for the moment when a visitor would notice it.\n"
        "- Ask what the thief would pack, fear, practise or ask because of it. Show that one thing, and not the fact.\n"
        "- The joke and the clue are the same thing. Without the joke, no clue should be left, and the other way round.\n"
        "- If the fact is plain, tell what it does to a person who is there. Never count, measure or define it.\n"
        "- Two short sentences beat one long one. Stop at the best word.\n\n"
        "Good ones from other stories:\n"
        + listed(GOOD)
        + "\nWeak ones, and why:\n"
        + listed(BAD)
        + "\nThe examples show how to think. Never use their jokes, objects or sentences again.\n"
    )


def in_order(says):
    return re.findall(r"[^\W_]+", says.lower().replace("\u2019", "'").replace("'", ""))


def copied(says):
    """The example that this clue repeats, or None: the same words in a row, or half of the words that say something."""
    words, telling_words = in_order(says), telling(says)
    rows = {tuple(words[n : n + IN_A_ROW]) for n in range(len(words) - IN_A_ROW + 1)}
    for example in (*GOOD, *BAD):
        theirs, own = in_order(example.says), telling(example.says)
        if rows & {tuple(theirs[n : n + IN_A_ROW]) for n in range(len(theirs) - IN_A_ROW + 1)}:
            return example.says
        if len(near(own, telling_words)) >= SAME * len(own):
            return example.says
    return None
