# Tasks

Each group is one issue and one pull request. After each the site works and can go back by reverting it.

## 0. Before the loop

- [x] 0.1 Run `evals/brief.py` on the briefs of `d237547`, `be6f3b4` (#211) and today, about 60 cents. Check: #211 has more wrong routes that fit no clue than the one before. If not, write that into `design.md` and leave the screen out. Result: it has not, so the screen is out
- [ ] 0.2 Run it with and without `--advice`, about 40 cents. Check: both results are in `evals/results/`, and the first row is in `docs/experiments.md`

## 1. The trial

- [x] 1.1 An order gets one of two briefs and keeps it, also in the small repair and after a restart. Check: tests for each scenario of "Orders take turns" and "never stops or softens a case"
- [x] 1.2 A bad trial ends itself. Check: tests with 2 and 3 of 8, and with an outage between them
- [x] 1.3 The verdict and the throughput in `records.py`. Check: a test for each scenario, with numbers worked out by hand
- [x] 1.4 A deploy with and without `brief-next.md`, also going back. Check: the deploy tests
- [x] 1.5 `docs/ARCHITECTURE.md` says how a trial runs, and `docs/PRODUCT.md` that some orders test a new brief. Check: the review reads each sentence against the code

## 2. The turn

- [ ] 2.1 The skill `improve-nod` with the steps of the proposal, and `docs/experiments.md`. Check: a dry run on a copy of the live records names the most common mistake, and changes nothing while a trial runs
- [ ] 2.2 The first turn, after a yes for its cost. Check: the log has its row, and the owner sees the pull request

## 3. After the first three turns

- [ ] 3.1 Compare stories for every 10 orders with today's 5.5. Check: the number is in #17. If it did not rise, the next step is a stronger model for nod, not a fourth change to the brief
- [ ] 3.2 `openspec archive nod-flywheel`. Check: `openspec validate --all --strict`
