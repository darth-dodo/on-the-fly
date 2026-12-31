# A new brief for nod is tried on real orders, against the old one

A change to nod's brief once went live without a comparison, and 2 of the next 8 orders passed. Now orders take turns between the old brief and the new one. The problems in the first draft decide, by a rule written down before the trial starts. The checks are the same for both, so a bad brief costs orders but never lets an unfair case through. The owner merges each trial and each winner.

**What lost:**

- **A cheap test before the trial.** It did not find that bad brief worse than the one before, so it cannot decide.
- **Deciding by how many orders pass.** To tell 55% from 75% takes about 90 orders for each brief, so months. It is only a guard now: a trial ends itself when 6 of the first 8 orders with the new brief fail.
- **A coin for each order.** With so few orders, one side can easily get twice as many.
- **Briefs in a prompt service.** They would leave the repo and its review ([0017](0017-trace-without-text.md)).

**Consequences:** some visitors get a brief that turns out worse. One change at a time, and a trial needs about 40 orders. While `game/brief-next.md` exists a trial runs, so a deploy must delete that file when it is gone from the repo, the one exception to [0008](0008-deploys-add-and-never-delete.md). Every trial is in [the experiments](../experiments.md), also those that lost.

Live since 29 December 2026. Written afterwards, on 31 December 2026, from [#266](https://github.com/darth-dodo/on-the-fly/issues/266), [#268](https://github.com/darth-dodo/on-the-fly/pull/268) and [the plan](../../openspec/changes/nod-flywheel/design.md), which has the numbers.
