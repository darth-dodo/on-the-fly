# The mysteries stand on shelves that we fill by hand

"All mysteries" was one long grid with four orders to choose from, and none of them knew which stories are good. Most of the best ones stood at the bottom. So we played and ranked all of them, and put them on six named shelves, the best first. A new public case waits on a last shelf until somebody places it.

**What lost:**

- **Shelves by place, filled by code.** No upkeep, but it is the same grid, only sorted: each continent has two stories.
- **One ranked list.** It tells players that the lower half is weak.
- **Keeping "Sort" beside the shelves.** Two orders on one page, and the shelves already do that job. Search and the menu of places stay.

**Consequences:** the order is an opinion, and somebody has to keep it. The ids are in `game.js`, so a new place for a story is a pull request. The page never shows the rank. Since January 2027 the 35 best (30 at first, 35 since the shelf "Inspired by real thefts") stand first and the others below them on "Explore more mysteries" ([how they were scored](../reports/2027-01-thirty-stories.md)). A special edition that drops below the 35 keeps its shelf and does not count among them, or "Nowhere on Earth" would be empty. Hiding them would have broken nothing, but people still play them. The skill `rate-and-merge` rates each new story before it goes public and puts it at its rank, and [all ratings](../../.claude/skills/rate-and-merge/ratings.json) are in the repo. The ranking and how it was made are in [a report](../reports/2026-12-stories-ranked.md).
