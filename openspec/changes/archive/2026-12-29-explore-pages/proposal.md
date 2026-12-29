# Suspects and posters to explore

Issues: #272 (suspects) and #273 (posters). Since #298 the posters are called postcards, and `/posters` leads to `/postcards`.

## Why

The game has 20 drawn suspects, but a player only meets the five of the case they play, in a small file. Two of the 20 are in no public mystery at all. The posters of a chase are gone as soon as the ending is closed, unless each one was downloaded.

Both are already made and paid for. Pages for them give a player something to look at between two cases, something to share, and a way to the next case.

## What Changes

- **The suspects** (`/suspects`): all 20, by name. Each has a page of its own, such as `/ines`, with the portrait, three expressions, four traits, a home, one line about them and the mysteries where they are a suspect.
- **The posters** (`/posters`): one row for each mystery. The poster of its first place is there for everyone. The others appear once this browser has reached those places in a finished chase, and nod's line comes with them.
- "All mysteries" gets one quiet line with a link to each. The ending links to the gallery. A chase has no link to either.

What stays the same for players: the cases, the clues, the ranks, the posters on the ending, and the home page.

Decided here, and the owner can change it before the merge:

- **Nobody is ever shown as a thief**, also not to a player who solved the case. Somebody may be looking over their shoulder, and one rule without exceptions can be tested.
- **Posters are earned.** Showing them all would give away the route of every mystery. The gallery says "2 of 5 posters", not which places are missing.
- **"Suspects", not "characters"**, because the game uses that word everywhere.
- **Suspects first, posters second.** They are two pull requests, and the second can be dropped without touching the first.

Left out: new drawings, life stories, a page for nod, ordering a case with a chosen suspect, and a gallery that follows a player to another device.

## Capabilities

### New Capabilities

- `suspect-pages`: who the suspects are, where they can be met, and what the pages never say.
- `postcard-gallery`: which postcards a player sees, how they are earned and kept, and what stays secret.

### Modified Capabilities

None. No capability is archived in `openspec/specs/` yet.

## Impact

- `game/game.js`, `game/index.html`: three screens and their style.
- `game/onthefly/web/`: the new addresses, titles and link previews, and the suspects as data in the page.
- `game/assets/`: the three faces of each suspect, cut out of the sheets in `characters/`.
- `scripts/bundle.py`, `game/sitemap.txt`, `game/llms.txt`.
- The privacy text, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN.md`.
- No new dependency, no AI cost, and no change to the case files, nod's brief or the checks.
