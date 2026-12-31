---
name: factory
description: Use when a new feature for On the Fly is asked for, planned, built or picked up again, or when asked whether something is big enough for a plan. "Use the factory", "plan this", "build issue 286", "is this a bigger one?". Not for fixes and chores.
---

# Factory

Abhishek sees the plan of a bigger feature before anybody writes code for it. Four steps, in this order: plan, build, test, review. Each has a "done when", and the next one starts only after it.

On the Fly has only this skill. `factory:plan`, `factory:build` and the others with a colon belong to Maya and Cantastorie, and their steps do not fit here.

## Which way?

A feature is **bigger** if one of these is true:

1. It needs more than one pull request.
2. It changes how a case is written or judged, or the rules of the chase: what a player can do, what it costs, how it ends.
3. It changes who may do what, or what our server saves or sends to somebody else.
4. It needs a new service or package, or costs money each time it runs.

| It is | Way |
|---|---|
| A fix or a chore | No factory. The rules in `AGENTS.md` are enough |
| A small feature: none of the four | An issue with "Done when", then steps 2 to 4 without a plan |
| A bigger feature | All four steps |

Many lines or many pictures do not make a feature bigger. Say which way you took and which of the four decided it, in one sentence in the issue. Abhishek can always choose the other way.

**A small feature that turns out to be one of the four stops there.** Push what exists, say so in the issue, and go to step 1.

Examples: the Chief's badge is bigger (3), code that builds the puzzle too (1 and 2). The pop-up for a new release and the shelves of "All mysteries" are small.

## 1. Plan

1. Read the code it touches, `docs/adr/` and the open plans in `openspec/changes/`. Another plan may already cover it.
2. Ask Abhishek only what changes the plan, with your own pick for each question.
3. Write `openspec/changes/<name>/`: `proposal.md`, `tasks.md`, `specs/` for what the game will do, and `design.md` if a choice had a real alternative. `openspec/config.yaml` has the rules, and `openspec/changes/give-up-a-chase/` is a short example. The plan lives only there, also when another skill wants its own file.
4. Check it: `OPENSPEC_TELEMETRY=0 npx -y @fission-ai/openspec@2.5.0 validate <name> --strict`.
5. Write one issue for each group of tasks, with Goal, Plan (the folder), Done when, and Out of scope. Give it a size and a priority label.
6. Open a pull request with only the plan, titled `docs: the plan for ...`.

**Done when** Abhishek has said yes to the plan, in words or by merging it. Until then no code, also not "to get ahead". A paid test in the plan needs its own yes.

## 2. Build

One issue, one branch, one pull request. After each, the live site works and can go back.

1. Start from the newest `main`. Read the issue and the plan.
2. Write the test first and see it fail, then the code. With Superpowers installed, `test-driven-development` does this.
3. Tick a task in `tasks.md` when its check has passed, not before.
4. If the plan turns out wrong, change the plan in the same pull request and say it at the top of the text. If that changes what players get, ask first.

**Done when** every "Done when" of the issue is met, and the documents and the changelog file say what the game does now.

Stopping early? Push the branch, and write in the issue what is done, what is red and the one next step.

## 3. Test

1. The skill `check`. It passed only if it says PASSED. Where WebKit does not run, say so and let GitHub run it.
2. Each scenario in the plan's `specs/`, or each "Done when" of a small feature, has a test. Name the ones that have none, and how you checked them.
3. A page changed: look at it at 390 and 1280 px, in light and dark.

**Done when** all of it is green on the code you are about to push.

## 4. Review

Somebody who did not write it reads it: start one fresh agent. Give it the diff against `main`, the issue and the plan, and not your own opinion. It looks for two things:

- **Does it do what the issue and the plan say?** All of it, and nothing else.
- **Is it right?** Bugs, a thief or a private case given away, a broken rule of `AGENTS.md`, a sentence in the documents that the code does not support.

It names each finding with file and line, and says whether it blocks the merge. Fix what blocks, with a test that fails without the fix, then do step 3 again. No agent available? Say in the pull request that nobody else has read it.

**Done when** nothing blocks. Then open the pull request, or mark it ready. Its text has `Closes #<issue>`, what players notice, how it was tested, and what the review found and what became of it. Abhishek merges.

## After the last pull request of a plan

It also moves the plan to the archive: `OPENSPEC_TELEMETRY=0 npx -y @fission-ai/openspec@2.5.0 archive <name> --yes`, then `validate --all --strict`. A task that can only be done after the merge gets its own issue.
