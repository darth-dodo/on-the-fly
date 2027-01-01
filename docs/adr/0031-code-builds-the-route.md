# Our code builds the route of an ordered case, and nod writes the story around it

nod used to choose the five stops, the wrong routes and the clues at once, and a clue that missed its stop sank most of the stories that were thrown away: 29 of 53 orders for the world and the continents became a story from 27 to 31 December 2026. Now code takes the route and the fact behind each clue from a table of places, a model words one clue at a time, and nod researches the stops and writes the story. In the tests before the switch, 25 of 25 orders became a story, for about 13 cents each ([the test](../experiments.md#do-whole-stories-survive-when-code-builds-the-route)).

This goes one step further than [ADR 0004](0004-code-plans-the-thief.md), where code already chose the thief and the clues about people.

**What lost:**

- **A better brief for nod** ([ADR 0021](0021-new-briefs-on-real-orders.md)). In its trial, 5 of 15 orders passed with the new brief and 9 of 15 with the old one.
- **More repairs.** They save some stories, but each one costs time and money after the mistake is made.
- **Tables that nod fills in for each order.** The test never ran. A table that is checked once costs nothing per order.

**Consequences:**

- **A mistake in the table reaches players**, because the rules and the solver trust it. A person who read the test stories found that 1,600 people lived in Munich. So an answer is in the table only if its page on Wikipedia confirms it, and a population only if a second source is close to it. What is not sure is left out.
- **The table gets old.** A currency, a population or a cup can change. Nobody updates it by itself.
- Only places in the table can be stops. There are 314 on Earth and 120 in space (since January 2027), and those of the latest stories rest.
- Berlin, Mumbai and the chase between Earth and invented places have no table, so nod still builds those puzzles.
- The trial of the brief gets fewer orders, because only those three places still use it.

**The way back:** `PUZZLE_ENGINE=nod` in the environment of the server, without a new version.
