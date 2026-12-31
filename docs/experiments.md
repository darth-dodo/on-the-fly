# Experiments with nod's brief

One row for each change that was tried, also the ones that lost. The rules for a trial are in [the plan](../openspec/changes/nod-flywheel/design.md), and `python3 game/records.py` on the Sprite prints the verdict.

## Trials on real orders

| # | Date | Change | Number it should lower | Before | After | Verdict | Pull request |
|---|---|---|---|---|---|---|---|
| 1 | Since 29 December 2026, 09:37 UTC | nod fills in a grid for each leg before it writes: which clue each route fits, and why the other one is wrong there in real life | Wrong routes that fit no clue, per first draft | About 5 of 8 | | Open | [#277](https://github.com/darth-dodo/on-the-fly/pull/277) |

**The rule for trial 1, written before it starts:** keep the change if, with 20 readable first drafts for each brief, the number is lower by more than 2 standard errors and at most 2 fewer orders passed. Otherwise drop it. It ends itself when 6 of its first 8 orders fail.

A person also reads the stories of trial 1 that pass, for wrong routes that fit both clues in real life ([#210](https://github.com/darth-dodo/on-the-fly/issues/210)). The three that passed on the morning of 29 December 2026 all had one ([#276](https://github.com/darth-dodo/on-the-fly/pull/276)), and no check of ours notices it.

## Runs of the cheap test

`evals/brief.py` writes 20 single legs without research. 29 December 2026, one run each, 71 cents together:

| Brief | Wrong routes that fit no clue | Fair or easy legs | Fits both in real life |
|---|---|---|---|
| Before #211 (`d237547`) | 17 of 36 | 6 of 20 | 2 of 18 |
| #211 (`be6f3b4`) | 14 of 38 | 5 of 20 | 1 of 19 |
| `7db39a0` | 7 of 40 | 5 of 20 | 2 of 20 |
| `7db39a0` with advice | 10 of 30 | 4 of 15 | 1 of 14 |

- **It cannot decide alone.** After #211 went live, 2 of 8 orders passed, and 7 of 8 before it ([#242](https://github.com/darth-dodo/on-the-fly/issues/242)). This test does not find #211 worse. So it is no filter: real orders decide.
- **Whether the advice helps is open.** Its run ended after 15 legs, because the computer slept. On those 15, wrong routes that fit no clue were 10 of 30 with the advice and 5 of 30 without it.

## Can AI find wrong routes that fit in real life?

29 December 2026, one run, 4 cents. We gave `openai/gpt-6-luna` 56 wrong routes from 7 stories that a person had judged first. Two ways to ask: the question that the cheap test uses today (`clashes`), and a sceptic that must name a real fact for each clue before it judges.

| | Today's question | The sceptic |
|---|---|---|
| Found, of 6 that fit both clues | 1 | 4 |
| Named, of 5 where the person was unsure | 0 | 2 |
| Named, of 45 that the person called wrong | 2 | 5 |

- **The last column of the table above is too low.** Today's question misses most of these routes.
- **The sceptic cannot refuse stories yet.** 5 false alarms in 7 stories would stop good ones. In 3 of the 5, its own fact speaks against the clue. The other 2 can be argued, so the person may have been too strict there.
- **The sample is small:** one run, 6 real cases, and one judge who could also be wrong.
- **Next:** a second look at only the routes that the sceptic names, tried on new stories, because these ones shaped the idea.

## Does one more rewording save stories?

The live records of 31 December 2026, no AI, no cost. Since 28 December, 12:00 UTC, 29 of 55 finished orders became a story and 23 were unfair.

| Repair, when only the words of clues were bad | Fixed the draft |
|---|---|
| The small call | 15 of 35, and it gave up 14 more times |
| nod | 11 of 29 |

- **What sinks a story is a clue that misses the next stop.** It was in the last draft of 25 of 32 unfair orders. A wrong route that fits no clue, which trial 1 counts, never sinks one alone.
- **18 of the 23 had only bad clues left** when their two repairs were used up. They now get [a last chance](ARCHITECTURE.md#the-last-chance).
- **The rule, written before it starts:** after 10 stories with a last chance, keep it if at least 4 were saved. Otherwise replace the options of the bad stop instead. It applies to both briefs, so trial 1 stays a fair comparison.
- **One gap:** a draft without recorded problems counts as fixed.
