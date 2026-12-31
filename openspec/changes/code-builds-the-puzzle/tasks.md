# Tasks

## 1. Checks from what people found

- [x] 1.1 A route named after an airport is refused (#285). Check: a test, and no public story has one
- [ ] 1.2 The list of mistakes that people found, with where each is caught now
- [x] 1.3 After a yes for the cost: `clashes` on about 10 wrong routes that people judged, half of them fine. Check: how many it finds, and how often it is wrong. The result goes into `docs/experiments.md`
- [x] 1.4 After a yes for the cost: the sceptic with a second look at what it names, on new stories. Check: it finds most, and false alarms are rare. Only then does it go into the game. Result on 31 December 2026: it finds 1 of 4 in the stories and 6 of 15 planted ones, with false alarms in 3 of 14 stories, so it stays out (`docs/experiments.md`)

## 2. The choice, without AI

- [x] 2.1 A table made by hand, about 15 places. Done with 16 cities of Europe from the public stories, because free lists gave no puzzle there (`evals/places.json`)
- [x] 2.2 `choose` picks four legs and the fact behind each clue, or says which answer is missing. Check: tests for each row of the rule in `design.md`

## 3. The clues

- [x] 3.0 About 20 questions instead of 11, so that not every story asks about the same things. Done with 19 (`docs/experiments.md`)
- [x] 3.1 A writer for one clue, with three tries, `one_clue.py`. The solver sees both clues of a leg at once, because one call is cheaper than two, but only the one that fails is written again. After three tries the leg is given up: taking the next best fact comes with step 5. Check: tests with an invented AI
- [ ] 3.2 After a yes for the cost: both clues for 20 chosen legs, with a limit of $3 (`uv run evals/clues.py --limit 3`). Check: at least 12 of 20 legs pass, against 5 of 20 today, and a person reads them for sameness. Fewer: stop here. Result on 31 December 2026: 19 of 20, and 18 of 20 with fewer repeated jokes, 63 cents together (`docs/experiments.md`). A person still has to read them

## 4. The tables

- [ ] 4.1 Does nod on our server have `delegate`, and what does a helper get to see? Its documentation says a helper gets a title and an instruction, six tool steps and 45 seconds. Which version runs on our server is not checked yet
- [x] 4.2 Code opens the page of an answer and looks for its quote, `writing/tables.py`. Only pages of the English Wikipedia, because nod chooses the address. A full list proves that a place has no trams. Check: tests with invented pages. No real page has been opened yet
- [ ] 4.3 After a yes for the cost: 4 tables by nod, half with helpers, with a limit of $1.50 (`uv run evals/tables.py --limit 1.50`). Then up to 10 if they look good. Check: how many give four legs, quotes that hold, cost, minutes

## 5. On real orders

- [x] 5.0 The engine as a whole behind the switch `PUZZLE_ENGINE`, off by default: `writing/engine.py` with a table of 314 places from Wikipedia (`game/atlas.json`) instead of nod's tables. Check: `tests/test_engine.py`
- [x] 5.0.1 With the yes of 31 December 2026: 20 whole stories, with a limit of $9 (`uv run evals/orders.py --limit 9`). Check: the rule in `docs/experiments.md`. Result: 20 of 20, for $2.67
- [ ] 5.1 A trial on every second order, after trial 1 has ended, with the rule for its verdict in the log before it starts. Not done: the test of 5.0.1 was used instead, because the engine for whole stories does not share a brief with trial 1
- [x] 5.2 A decision record, and the documents, if it is kept
