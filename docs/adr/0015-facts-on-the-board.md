# Clues rest on facts the player can see

**Status:** accepted, not live yet. In review as [#137](https://github.com/darth-dodo/on-the-fly/pull/137), and the rule about wrong routes as [#143](https://github.com/darth-dodo/on-the-fly/pull/143).

Clues could need local knowledge, such as which line stops where. With this change every route shows two or three short facts, and each clue leads to one of them by reasoning. The solver may use only what is on the screen and must quote the fact.

A wrong route should fit one of the two clues. If one that fits none is the only problem after the last repair, the case is accepted, because the right route is still clear and the stop is only a bit easier ([#135](https://github.com/darth-dodo/on-the-fly/issues/135), [#159](https://github.com/darth-dodo/on-the-fly/issues/159)).

**Added on 28 December 2026:** with two facts, only the right route had something in common with both others, so the facts alone gave it away. Every route of a new case therefore has a third fact. The two wrong routes share theirs, the right one has its own, and no clue is about it. The game mixes the order. The alternative, wrong routes that share nothing with the right one, lost: then one clue would be enough ([#170](https://github.com/darth-dodo/on-the-fly/issues/170)).

**Consequences:** the rules for new cases are stricter, so more drafts may fail. Smaller repairs ([#135](https://github.com/darth-dodo/on-the-fly/issues/135)) make a failure cheaper, not rarer. The solver cannot notice an untrue fact.

Written on 28 December 2026 from [#114](https://github.com/darth-dodo/on-the-fly/issues/114), [#135](https://github.com/darth-dodo/on-the-fly/issues/135), [#137](https://github.com/darth-dodo/on-the-fly/issues/137).
