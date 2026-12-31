# Our code plays Vesper, not an AI

Status: beta, from 0.20.0.

The first idea was an AI that tries to stop the player. Vesper is that rival now, but with three fixed moves in `game.js`, each an answer to how the player played the stop before. So the same play always meets the same moves, and a player can learn to beat them. Playing still costs nothing, needs no AI, and works in the offline file.

**What lost:**

- **An AI that chooses the moves.** Every chase would cost money and wait for an answer. Nobody could prove for each case that Vesper can be caught.
- **Moves by chance.** This is luck, and the player learns nothing from it.
- **A Vesper who lies, or changes a clue, a route or the deadline.** A case has exactly one answer, proven before anybody plays it ([ADR 0004](0004-code-plans-the-thief.md)). Vesper only takes time, and only from the race to the buyer ([ADR 0012](0012-race-the-buyer.md)).
- **Winning back all the lost time with the right route.** This was our first draft, but a clean chase was then no harder than an ordinary one. Now it is one hour.

**Consequences:** a test plays every case in `game/cases` without a wrong turn. With one clue about the way at each stop Vesper is always caught, and after asking everyone who saw the thief never. A new move must keep that true. The rules are in [ARCHITECTURE.md](../ARCHITECTURE.md), under "Vesper mode", and what a player sees is in [PRODUCT.md](../PRODUCT.md#vesper-mode-beta).

Written on 31 December 2026 from [#416](https://github.com/darth-dodo/on-the-fly/issues/416), [#417](https://github.com/darth-dodo/on-the-fly/pull/417) and the talk with the owner.
