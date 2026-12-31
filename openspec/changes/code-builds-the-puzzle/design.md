# Design

## The rule a leg must meet

Three questions, three places: R (right), A and B. `known(x)` means that the table has an answer with a source.

| | R and A | R and B | A and B |
|---|---|---|---|
| Question 1 (clue 1) | same | different, both known | |
| Question 2 (clue 2) | different, both known | same | |
| Question 3 (no clue) | different | different | same |

This is the grid of #170. Today the brief asks for it and nobody can check it, because facts are sentences. In a table the answers are values, so code can compare them.

**"Different" needs a gap.** 2,200 m and 2,400 m are the same, 100 m and 2,200 m are different, 900 m is neither. Each question has its own rule for this. Values in between count as not known.

## One clue

Code hands the writer one row: the question, the answer of the next stop, the wrong route with the same answer and the one with another.

| Judged by | A clue is good when |
|---|---|
| Rules | It names no place and repeats no telling word of a fact |
| Solver | It fits the next stop and the wrong route that shares the answer, and not the other one |

- **Judged alone, then together.** Each clue is judged by itself first, which is cheap to repeat. The finished story still goes through all rules and the solver, as today.
- **Three tries.** Then code takes the next best fact, or another wrong route, and says so in the records.
- **The fact on the board and the clue come from the same answer,** so a clue can no longer be about something that is not on the board.

## Who does what

| Step | By | Why |
|---|---|---|
| Propose about 15 places for the order | nod | It knows what suits a wish such as "history", code does not |
| Fill in the rows | nod, or its helpers | It can read the web |
| Check each quote against its page | Code | Nobody marks their own work (decision record 0002) |
| Pick stops, wrong routes, questions and the fact behind each clue | Code | It is counting |
| Write each clue | A model, one small call for each | A bad one is written again without touching the others |
| Write briefing, person clues and endings | A model, in small calls | The small repair works like that today |
| Judge the words | Rules and solver, as today | |

## Lost

- **Code plans everything from free data.** Tried on 29 December 2026: no route worked in Europe or Oceania.
- **Helpers that build or judge the puzzle.** Several opinions on a grid that can be counted, and a paid call for each.
- **More rules in the brief.** #211 did that, and 2 of the next 8 orders passed.
- **A bigger model for nod.** Still possible, as its own experiment. It would make mistakes rarer, not impossible.

## Every mistake a person finds becomes a check

1. An issue says what a player would notice.
2. A test shows it, with an invented story.
3. Code refuses it. If code cannot see it, a question for the solver, or a point in `publish-case`.
4. If nod keeps making it, a trial of a new brief.

The list of such mistakes, with the step where each is caught, belongs to `docs/experiments.md`.

## Open questions

- Does the version of nod on our server have `delegate`, and does a helper get the whole conversation or only its task? The second decides what it costs.
- Is 45 seconds enough for one row?
- Where do kept rows live: a file in the repo, which a person can review, or the database on the server?
