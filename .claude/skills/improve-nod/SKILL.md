---
name: improve-nod
description: Use when Abhishek asks how nod's trial is doing, whether nod gets better, for the next experiment with nod's brief, or to run a turn of the loop that improves nod.
---

# Improve nod

One turn of the loop: read the records, close the last trial, prepare the next change. It ends with at most one pull request. Abhishek merges it: nothing goes live by itself, and nod never changes its own brief.

The log is `docs/experiments.md`. The rules for a verdict, and why they are so, are in `openspec/changes/nod-flywheel/design.md`.

## 1. Read the records

With a `fly` login. It takes a few seconds, changes nothing and calls no AI:

```sh
fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/game/records.py
```

Find the last block that starts with "Trial of the brief", and in it the line of the number that the log names for this trial. Only that line decides. The other lines are for ideas.

## 2. Is a trial running?

`game/brief-next.md` on `main` means yes. Then the line says one of these:

| The line says | Do |
|---|---|
| "... first drafts missing" | Report how many, and how many orders passed with each brief. **Stop here and change nothing** |
| "Ended early" | All orders already get the old brief. Close it as a drop |
| "drop" or "no clear difference" | Close it as a drop. A change that only took something out stays unless it is clearly worse |
| "keep" | Read one or two public stories written with the new brief first, for wrong routes that fit both clues in real life (#210). Then close it as a keep |

**Close a trial** in one pull request, and choose nothing new in it:

- **Drop:** delete `game/brief-next.md`.
- **Keep:** its text becomes `game/brief.md`, and `game/brief-next.md` is deleted. Show both groups with their places in the pull request.
- Always fill in "After" and "Verdict" in the log.

## 3. Choose the next change

Only when no trial runs. Take the most common mistake in the first drafts of the brief that stays: each kind has its own line in the block of the last trial. Then look in the log: an idea that was dropped needs a new reason.

- Change one thing: a rule, an example, the order of the steps, or the advice. Write `game/brief-next.md` as a copy of `brief.md` with only that change.
- **Never touch the checks:** the rules, the solver, the number of repairs, or what is let through. Softer checks raise the pass rate at once and make the stories worse.
- Put no text of a case into the brief, and nothing about a private story into the log, an issue or a pull request. They are public. Totals are fine.
- Add a row to the log before the trial starts: the change, the one number it should lower, today's value, and the rule for the verdict.
- `uv run pytest -q tests/test_server.py -k "brief or trial"` checks that the code still finds everything it looks for in the brief.

`evals/brief.py` can look at an idea on 20 single legs. It costs about 20 cents a run, so ask first. It is a hint, not a filter: it did not find the brief of #211 worse, and real orders did.

## 4. Report

In a few lines: the verdict or how many drafts are missing, orders passed with each brief, and what the pull request does. Under 20 drafts for each brief, call it a small sample and draw no conclusion. Never order stories to fill a trial without a yes: 40 orders cost about $12 for nod's part alone.
