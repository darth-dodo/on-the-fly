# Code builds the puzzle, nod finds the facts and the words

**Status: built in another way.** Since January 2027 our code builds the route from tables that we made ourselves, and nod fills in none: [ADR 0031](../../../docs/adr/0031-code-builds-the-route.md). What follows is the plan as it was written before. Issue #286. Abhishek chose this direction on 31 December 2026. This version waits for a yes. It no longer waits for trial 1 (#277), and the next section says why.

## Why

nod does three jobs in one go: it looks up places, builds a logic puzzle and writes funny witnesses. It is good at the first and the last. Most failures come from the puzzle in the middle:

| What goes wrong | How often | Who notices today |
|---|---|---|
| A wrong route fits no clue | About 5 of 8 in each first draft (records, 27 to 29 December 2026) | The solver |
| A wrong route fits both clues in real life (#210) | All 3 stories that passed on the morning of 29 December (#276) | Only a person |
| The names of the routes give the answer away (#285) | 1 story | Only a person |
| The text of a wrong turn names a clue that is gone (#163) | Seen in a test story | Only a person |

We have solved this once before. Since #49 our code picks the thief and proves the clues about the thief before nod writes a word (decision record 0004). The route is the part that is still left to nod.

## What the live records added (31 December 2026)

72 orders had ended, 32 of them unfair. This is what was wrong with the last draft of those 32. One draft can have several problems:

| Problem | Drafts | Sinks a story alone? |
|---|---|---|
| A clue misses the next stop | 25 | Yes |
| A wrong route fits no clue | 20 | No, it is let through |
| A clue repeats a word of a fact | 11 | Yes |
| A wrong route fits both clues | 3 | Yes |

So a fair choice of places is only half of the fix. **Code must also decide which fact each clue is about,** and a model must write that one clue until it fits. Trial 1 counts wrong routes that fit no clue, so its verdict does not answer this question.

## What changes

```
1. nod researches    a table: each place answers the same questions, with a source
2. code chooses      stops, wrong routes and clue facts, so that the grid holds
3. a model writes    one clue at a time, for the fact that code gives it
4. code and solver   check the words, as today
5. we learn          each mistake a person finds becomes a check with a test
```

- **The table.** nod fills in about 15 places with the same 8 to 10 questions: which water, how high, which money, which side of the road, who ruled it, how people get around. An answer is a value, or "not known". "Not known" never rules a route out.
- **The choice.** Code takes only combinations where each wrong route shares one answer with the right one and has a **different known answer** to the other. So a wrong route that fits no clue cannot happen, and one that fits both needs a wrong fact.
- **One clue at a time.** The writer gets one fact of the next stop, the wrong route that shares it and the one that does not. The solver judges that clue at once. Only a clue that fails is written again, up to three times. After that code takes another fact or place from the table. Today one bad clue can cost the whole story.
- **No table, no loss.** If the table does not hold four fair legs, nod is asked once for the missing answers. If that is not enough, the story is written the way it is today.
- **The names and the texts of wrong turns** come from the table, so they cannot give anything away or go out of date.
- **The places stay.** Checked rows are kept and used again, so later stories need less research.

## What we tried first (29 December 2026, no AI, no cost)

**Do our clues fit such a table?** In the 8 public stories with several cities that players or we ordered, 49 of 64 place clues ask one of about 15 repeated questions (counted by hand; three of the stories were corrected by hand before). The other 15 are the odd ones, such as port wine, a prison or a carnival.

**Could code use free lists of countries alone, without nod's research?** No. With 9 coarse questions (sea, money, language, capital, side of the road, half of the globe, tropics, landlocked, size) and 100 random routes each, all four legs worked in:

| World | Africa | South America | Asia | North America | Europe | Oceania |
|---|---|---|---|---|---|---|
| 49 | 41 | 22 | 14 | 5 | 0 | 0 |

So nod's research stays: Europe needs facts about the city, not the country. The routes in that test were also dull, because nobody chose them. So nod proposes the places and code picks among them.

## Could nod run helpers of its own?

Yes, for the research, not for the puzzle. [nod's documentation](https://nod.n8n.io/docs/how-it-works/threads-and-turns/) describes `delegate`: several helpers at once, each with nod's tools, at most 6 tool steps and 45 seconds, and no helpers of their own.

- **It fits** one job: "fill in the row of this one place". Fifteen rows can be done side by side.
- **It does not fit** building the puzzle. That needs all places at once, and a helper sees one. More AI opinions do not make a grid correct. Counting does.
- **Cost and time are unknown.** Each helper pays for its own calls. nod's own calls carry 80,000 to 100,000 tokens each, so a helper with a short task may be cheaper. We measure it in step 2 and keep it only if it is.
- **To check first:** that the version of nod on our server has `delegate`.

## A sceptic

Somebody who argues why each wrong route could fit in real life would catch the mistake that no check of ours sees (#210). It should not be a helper of nod, because nobody marks their own work (decision record 0002): a small call of our own to another company's model, like the solver.

We have it already: `clashes` in `evals/common.py` asks exactly this, and only the evals use it. On 29 December it found only 1 of 6 such routes. A sceptic that must name a real fact for each clue found 4, with 5 false alarms in 7 stories ([the test](../../../docs/experiments.md)). People found at least five such routes on 29 December, among them Lyon, Kodaikanal and Panama City. So next, a second look checks only what the sceptic names, on new stories. It goes into the game only if it finds most of them and rarely cries wolf.

**Result, 31 December 2026:** it does not. The second look cleared more real finds than false alarms, so the sceptic stays out of the game ([the test](../../../docs/experiments.md)).

## Order of work

Each step is worth having if we stop after it.

1. **Checks from what people found.** Airport names (#285) are done. The sceptic failed its second test ([#344](https://github.com/darth-dodo/on-the-fly/pull/344)), so no check of ours finds wrong routes that also fit in real life. Only checked answers in a table prevent them.
2. **The choice,** without AI and without cost: code picks four legs and the fact behind each clue from a table made by hand.
3. **The clues,** on legs that code has chosen from that table: do they pass the rules and the solver more often than today's 5 of 20? This comes before nod's tables, because clues are what sinks most stories. If they do not get clearly better, we stop here.
4. **nod's tables,** 10 of them outside the live game, with and without helpers.
5. **A trial** on real orders, every second one, as in `nod-flywheel`.

## Money

The test of the sceptic costs a few cents. Step 2 costs nothing. Steps 3 and 4 need paid tests: about $3 each at most (estimates). Step 3: 40 clues, up to 1.5 tries each, at about 5 cents for a small call and the solver, going by the live average of 4.4 cents. Step 4: 10 tables at 29 cents, which is nod's part of an order. Each test has a limit and needs its own yes.

## What stays the same

- The rules, the solver and the repairs. Players see the same pages.
- nod's text is never trusted: a table is data, checked like a draft.
- Trial 1 and this never run on the same orders. Step 5 starts only when trial 1 has ended.

## What could make this wrong

- **The clues may stay hard to write.** AI still writes them. Step 3 tests that first, before anything big is built.
- **The last chance (#342) may be enough.** It rewords bad clues before a story is thrown away. If three in four orders pass with it, only the kept places are worth building.
- **Stories could feel alike.** Three clues in four already use the same questions. So a leg may use one free fact that nod found, and no question comes twice in a story.
- **A wrong fact is still a wrong fact.** The table needs a quote from the source, and code checks that the page says it.
