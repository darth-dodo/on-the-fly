# Design

## What we compare: problems in the first draft

Every order gives one number for each kind of mistake, before any repair. The pass rate gives only yes or no, and repairs blur it.

- **Pass rate:** to tell 55% from 75%, about 90 orders for each brief (80% power, two-sided 5%).
- **Wrong routes that fit no clue:** the last 18 readable first drafts had 5.2 on average, with a standard deviation of 2.4. With 20 orders for each brief, a drop of about 2.1 shows.

So the first draft decides, and the pass rate is a guard. Lost: deciding by pass rate, because one trial would take months.

A draft that nobody could read to the end is left out of the average, as in #214. A brief that causes many of those would look good, so they count against it in the guard: such an order did not pass.

## The rule for the verdict

Written into the log before the trial starts, with the one number it should lower.

- **Keep:** at least 20 readable first drafts for each brief, the number is lower by more than twice the standard error of the difference, and the new brief passed at most 2 fewer orders for every 20.
- **Drop:** the same number of drafts and not kept. "No clear difference" is a drop too, or the brief only ever grows.
- **Ended early:** 6 of the first 8 finished orders failed. A brief as good as today's (55%) meets that by bad luck about 9 times in 100. That price is small: the change can be tried again, with one character changed, because a trial is known by the fingerprints of its two briefs.

Orders that end for lack of money or through an outage count for neither. An order without a file, with a broken one, or not done in 15 minutes counts as failed, because a brief can cause that. A slow provider can too, but it hits both briefs alike.

## Turns, not chance

An order gets the brief with fewer orders so far, and the old one when both have the same number. That keeps the groups equal with few orders. Lost: a coin for each order, because 8 and 20 orders are few, and one side can easily get twice as many.

The choice is saved with the job, like the plan. After a restart an order keeps its brief.

## One file decides whether a trial runs

`game/brief-next.md` exists: a trial runs. It is deleted: no trial. No setting, and going back is reverting one pull request. A deploy copies files and deletes none, so the install script removes this one when the new version does not have it. Records already know each brief by its fingerprint. A trial that ended early is seen from the records at each order, so nobody has to be awake for it.

If the records cannot be read, every order gets `brief.md`: a trial may never stop a case.

Lost: a prompt service with versions (looked at for the tracing). It would take the brief out of the repo and out of review, and the small repair cuts its rules out of that file.

## The screen is out

The plan was that most ideas end at a cheap test: `evals/brief.py` writes 20 legs with each brief for about 30 cents together. It leaves out nod's research and whole cases, so it can only turn a change down, never prove it.

**It failed that proof on 29 December 2026** (task 0.1): it did not find the brief of #211 worse than the one before, although far fewer orders passed with it. So the loop runs without a screen, and a turn takes longer. The numbers are in `docs/experiments.md`.

## What a turn may change

One thing in one place: a rule, an example, the order of the steps, or the advice (a brief without `{{LESSONS}}` gets none). The small repair finds its rules in the brief by exact words, and a test checks that a new brief still has them. Never the 14 rules, the solver, the number of repairs or what is forgiven. Making the checks softer would raise the pass rate at once and the cases would be worse, so the loop must not be able to do it.

## First experiments

| # | Change | Number it should lower | Why |
|---|---|---|---|
| 1 | No advice on common mistakes | Problems per first draft (keep if it is not higher) | It shows no effect so far, and a shorter brief is cheaper |
| 2 | nod fills in a small grid for each leg (route, clue 1, clue 2) and saves it before it writes a word | Wrong routes that fit no clue | About 5 of 8 wrong routes are chosen badly, and later steps cannot repair a bad choice cheaply |
| 3 | nod runs our coded rules on its draft before it hands it in (#154) | Words repeated from a fact | Code finds these for free. First find out whether nod's workspace can run them |

Experiment 1 removes something, so its rule is turned round: the change stays unless it is clearly worse. 

**Number 2 goes first.** All three stories that passed on the morning of 29 December 2026 had a wrong route that fits both clues in real life (#210), and experiment 2 asks nod about exactly that. The run with the advice ended too early to say anything.

## Risks

- **Few orders.** 37 came in the first three days, many of them our own tests. With 10 a day a trial takes 4 days. The page of the records says how many are missing.
- **Places differ.** One city is harder than a continent. Taking turns evens this out only on average, so the verdict lists the places of both groups.
- **The brief gets better at pleasing the solver, not players.** So each kept brief also needs one story read by a person before the next turn (`publish-case` has the questions).
