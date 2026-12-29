# A loop that makes nod's cases better

**Status: group 1 is built (#266).** The first trial starts when its `game/brief-next.md` is merged (#271).

## Why

nod does not learn by itself. Its model never changes, and our code only adds advice on the three most common mistakes. The live records, read on 29 December 2026, show no sign that this helps:

- 1 of 36 finished orders had a first draft without problems.
- Wrong routes that fit no clue: about 5 of the 8 in each first draft, before and after nod was warned.
- 11 of the last 20 orders became a story. The goal is 3 in 4 (#17).

Changes to the brief went live without a comparison. #211 was one of them, and 2 of the next 8 orders passed. People noticed, not the code.

**What limits how many stories we get** is failed orders, not speed. Three cases at a time, at a median of 9 minutes, would allow about 20 orders an hour, and the site takes 30 a day. At today's pass rate that is about 16 stories a day. At 3 in 4 it is about 22, for the same money. So the loop raises the pass rate first. More writers would only make more failures at once.

## What Changes

One turn of the loop, one change at a time:

```
 real orders ──> records: problems per first draft (#214)
      ^                          |
      |                  pick the worst mistake
      |                          |
 keep or drop            one change to the brief
      ^                          |
      |                  cheap screen: 20 legs with each brief, about 40 cents
      |                          |  worse or equal: stop here
      └── live trial: every second order gets the new brief
```

- **A live trial of two briefs.** While `game/brief-next.md` exists, orders take turns between it and `brief.md`. Everything after the brief stays the same: rules, solver and repairs.
- **A trial that goes wrong ends itself.** As soon as 6 of the first 8 orders with the new brief have failed, all orders get the old one again. That would have stopped #211 after 8 orders.
- **The records give the verdict:** keep, drop, or not clear yet, by a rule fixed before the trial.
- **A skill, `improve-nod`,** runs one turn: read the records, close the last trial, pick the worst mistake, write one change, screen it, open the pull request.
- **A log, `docs/experiments.md`,** with every change that was tried, also the ones that lost.

## What stays the same

- For players: the pages, the choices, the limits, and that an unfair case is never published. A new brief can make nod write worse drafts. It cannot make our checks accept them.
- nod never changes its own brief, and no text of a case gets into one (decision record 0003).
- The site's owner merges every new brief, for the trial and for good.

## The owner's choices

1. **Who may put a new brief in front of players?** Decided on 29 December 2026: the owner merges each trial and each winner. Claude writes and screens it, the owner merges it into a trial, the trial runs and can end by itself, the owner merges the winner. Two taps for each turn.
2. **Money.** The screen costs about 40 cents a turn (estimate). A trial uses the orders that come in anyway. Filling one with paid test orders costs about $12 for 40 orders, counting only nod's part at 29 cents, and needs a yes each time.
3. **What happens to the advice of today.** The first experiment tests it. If it does not help, it goes.

## Capabilities

### New Capabilities
- `brief-trials`: how two briefs are compared on real orders, and how a trial ends.
- `nod-improvement`: what one turn of the loop does, what it may change, and what it writes down.

### Modified Capabilities
None. No capability is archived in `openspec/specs/` yet.

## Impact

- **Code:** `game/onthefly/writing/` (which brief an order gets, also for the small repair), `game/records.py`, one skill.
- **Needs first:** #214 (problems per first draft), and one proof that the brief eval can be trusted: it must find the brief of #211 worse than the one before (#140).
- **Out of scope:** more writers at a time, another model for nod, a skill inside nod (#154), and turns that start by themselves. The first three can become experiments of the loop.
