# Give up a chase

Issue: #197

## Why

The posters are on the ending, and the only ways there are an arrest or running out of time. A player who is stuck, or has to leave, closes the tab and gets nothing. The totals cannot tell that player from an open tab.

## What Changes

- Every stop has a quiet "Give up the chase" button. It asks once before anything happens.
- A new ending, "The trail went cold", with the posters of the places reached, the route and the facts earned so far.
- It keeps the thief, the liar and the rest of the route secret, so "Play again" is still worth it.
- One more total for each case and day: how often a chase was given up.

What stays the same for players: the clues, the time limit, the ranks, the other three endings and the posters themselves. A best rank from before is kept.

Decided here, and the owner can change it before the merge:

- **The posters are not shown during the chase.** They would take the eye off the clues.
- **The liar stays secret.** After a wrong arrest the game does say who lied, because the player has made a choice then. Giving up is not one.

Left out: pausing a chase and going on later, and a poster for a place not reached.

## Capabilities

### New Capabilities

- `chase-ending`: how a chase ends, what each ending shows and what it keeps secret.

### Modified Capabilities

None. No capability is archived in `openspec/specs/` yet.

## Impact

- `game/game.js`: a fourth way for a chase to end, the button and the ending.
- `game/records.py`: one more word in the list of plays. No new table.
- `.claude/skills/story-stats/`: the new ending in the text and the page.
- Privacy page: "how they end" already covers it. Check that it is still true.
- `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/DESIGN.md`.
- No new dependency, no AI cost, no change to the case files.
