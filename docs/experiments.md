# Experiments with nod's brief

One row for each change that was tried, also the ones that lost. The rules for a trial are in [the plan](../openspec/changes/nod-flywheel/design.md), and `python3 game/records.py` on the Sprite prints the verdict.

## Trials on real orders

| # | Date | Change | Number it should lower | Before | After | Verdict | Pull request |
|---|---|---|---|---|---|---|---|
| 1 | Since 29 December 2026, 09:37 UTC | nod fills in a grid for each leg before it writes: which clue each route fits, and why the other one is wrong there in real life | Wrong routes that fit no clue, per first draft | About 5 of 8 | | Open | [#277](https://github.com/darth-dodo/on-the-fly/pull/277) |

**The rule for trial 1, written before it starts:** keep the change if, with 20 readable first drafts for each brief, the number is lower by more than 2 standard errors and at most 2 fewer orders passed. Otherwise drop it. It ends itself when 6 of its first 8 orders fail.

**Where it stands on 2 January 2027:** of the finished orders on record, 5 of 15 passed with the new brief and 9 of 15 with the old one ([ADR 0031](adr/0031-code-builds-the-route.md)). Since our code builds the route, only "Earth and space" still uses these briefs, so the trial gets few orders and has no verdict.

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

### With a second look, on new stories

31 December 2026, one run, about 10 cents plus one call that timed out. `evals/sceptic.py` asks `openai/gpt-6-luna` twice: the first look is the sceptic from above, which now also knows where the witnesses speak. The second look sees only the routes that the first one named, and tries to clear them. The stories were 14 public ones that it had not seen.

| | First look | After the second look |
|---|---|---|
| Found, of 4 in the stories that fit both clues | 1 | 1 |
| Found, of 15 that fit both clues and were planted for this test | 13 | 6 |
| Named, of 4 that can be argued | 0 | 0 |
| Named, of 104 in the stories that were judged as fine | 4 | 3 |
| Stories with a false alarm, of 14 | 4 | 3 |

**The rule, written before the run:** it goes into the game if it finds two thirds of the routes that fit, in the stories and among the planted ones, with a false alarm in at most 1 story in 10. **Verdict: not good enough.**

- **The second look makes it worse.** It cleared 7 routes that do fit, and only 1 false alarm. It takes the jokes literally: a fast train "does not establish lunchbox warmth", so Seoul was cleared.
- **The first look finds the obvious ones.** The planted routes fit by a plain fact, such as Singapore for "an island that drives on the left". Of the 4 that nod's stories really had, it missed Punta Arenas, Mahé and Lausanne.
- **One of the 3 false alarms rests on an invented fact:** San José as a City of Music. [It is a City of Design](https://observador.cr/unesco-declara-a-san-jose-como-ciudad-creativa-del-diseno/). The other two, Zaveri Bazaar and Hanoi, can be argued. Without those two, the verdict is the same.
- **The answer key is weak.** Claude judged the routes before the run, mostly from general knowledge, and no person has checked them. The 4 real cases are few.
- **Next:** no sceptic in the game. A mistake like this is easier to prevent than to find, so the table in [the plan](../openspec/changes/code-builds-the-puzzle/proposal.md) comes first. Another wording of the second look needs new examples, because these ones have now been seen.

One of the 14 stories was deleted afterwards, so its 4 legs are no longer in `evals/sceptic.json`. [The result](../evals/results/2026-12-31T071910-sceptic.json) holds the rows where a route was named or a call failed.

## Can code choose a fair puzzle from a table?

31 December 2026, no AI in the game, no cost. A table of 16 cities of Europe with 11 questions, filled in by hand from Wikipedia ([`evals/places.json`](../evals/places.json)). What a page did not say stayed "not known". `choose` looks for four legs in which each wrong route fits exactly one clue.

| Places, drawn at random from the 16 | Puzzles found |
|---|---|
| 13, the fewest that are possible | 18 of 20 |
| 14 | 20 of 20 |
| 15 | 20 of 20 |
| All 16 | 20 of 20 |

- **It works where free lists of countries failed.** In Europe those gave no puzzle at all. Answers about the city make the difference.
- **With 11 questions the puzzles were too alike.** In 50 puzzles, no two had the same four legs, but all 50 asked about underground trains, trams, money and the European Union.
- **So the same day the table got 9 livelier questions,** and lost the one about the European Union. New are the people who live there, the Romans, the Eurovision Song Contest, European Capital of Culture, the football cup of Europe, World Heritage, the month of the national day, the clock and the flag. `choose` also draws a question first and then a leg that asks it.

| In 50 puzzles | 11 questions | 19 questions |
|---|---|---|
| The question asked most often | in all 50 | trams, in 40 |
| Clue questions that two puzzles share, of 8 | 7.2 | 4.0 |
| Puzzles found with 13 places, the fewest that are possible | 18 of 20 | 20 of 20 |

- **Festivals, food and crafts are left out.** A clue must be untrue of one wrong route, and no page says that a city has *no* lantern festival. That is how wrong routes came to fit in real life (#210). Closed lists work: every host of the song contest is on one page.
- **A place with two answers gets none.** Greece, Poland and the Netherlands have two national days on that list, so nothing is said about theirs.
- **This says nothing about nod.** Its tables may have more gaps, or mistakes. Nobody has written or played one of these puzzles yet.

### Can AI write one clue at a time?

31 December 2026, one run, 30 cents. `uv run evals/clues.py --limit 3` took five puzzles from this table, 20 legs. A model wrote one clue in each call. Only a clue that failed was written again, up to three times. Then the leg was judged once more from the start.

**The rule, set before the run:** at least 12 of the 20 legs are fair, and a person finds the clues different enough. Otherwise we stop here.

| | Fair or easy legs |
|---|---|
| nod's model writes routes, facts and clues in one go, with today's brief (above) | 5 of 20 |
| Code chooses routes and facts, `claude-sonnet-5.6` writes one clue at a time | 19 of 20, all of them fair |

- **The first half of the rule is met.** 34 of the 40 clues passed at the first try. [The result](../evals/results/2026-12-31T080327-clues.json) holds every try.
- **It does not show which change helped most.** The routes, the facts, the way of writing and the model all differ from `brief.py`. It says nothing about whole orders either, because this table was checked by hand.
- **The one failure was about money,** as was one of the clues that needed a second try. The clue said "the same money as here", but the solver is not told where the witness stands.
- **The same question often gets the same joke.** All 4 clues about a flag come from somebody who paints faces, all 3 about trams are about bicycle wheels in rails, and all 4 about culture speak of a whole year as the star or showcase of the continent. No leg shows this, but a player of several stories would see it. A person still has to judge it.
- **Clashes with real life: 3 of 19,** by a model's opinion. In all three the table says otherwise, for example that clocks in Salzburg show the same time as in Paris.

**A second run the same day, 33 cents,** on the same 20 legs. The writer may no longer say "the same as here". It is shown the clues that the puzzles before have for the same question, with the order to find another job, object and joke.

| | First run | Second run |
|---|---|---|
| Fair legs | 19 of 20 | 18 of 20 |
| Clues that passed at the first try | 34 of 40 | 37 of 40 |
| Witnesses of the 4 clues about a flag | 4 who paint faces | One who paints faces, a pharmacist, a maths tutor, a kite maker |
| Clashes with real life | 3 of 19 | 0 of 20 |

- **The jokes differ much more, and the rule is still met.** One leg more or less in 20 is chance. [The result](../evals/results/2026-12-31T082159-clues.json) holds every clue.
- **The clues about money stay alike:** all 4 say that euros from elsewhere are fine at the next stop.
- **Both unfair legs had passed the first look of the solver** and failed the last one. Their clues need a second step: the colours of a flag, or whether Berlin and Paris have the same time.
- **Still open:** a person has to judge the fun, and nod's own tables come next.

### Next: can nod fill in the table?

Not run yet, because it costs money. `uv run evals/tables.py --limit 1.50` asks a nod on our own computer for four tables, two of Europe and two of Asia, each once with helpers. nod answers 13 questions for 15 places, each with a quote. Code opens the page and keeps an answer only if the quote is there. If no four fair legs are found, nod is asked once more.

- **The questions are enough.** With the answers of the table made by hand to 12 of these 13 questions, `choose` finds a puzzle in 20 of 20 tries. So a table that fails will fail because of its answers.
- **The rule, set before the run:** code finds four legs in at least 3 of the 4 tables, and a table costs at most 45 cents. nod's whole draft costs 29 cents today, and a story whose draft fails is lost. Otherwise we look at what was missing before we pay for more.

## Do whole stories survive when code builds the route?

`uv run evals/orders.py --limit 9` takes 20 orders all the way with `PUZZLE_ENGINE=table`: code chooses the route from `game/atlas.json`, a model words one clue at a time, and nod writes the story around it. No pictures, and nothing touches the live game. nod's tables from the step above are not needed for this: the places come from Wikipedia, read by a script and compared by code.

**Before any money, 31 December 2026:** the table has 314 places and 25 questions. An answer that its page did not confirm is left out, for example 38 of the 313 flags. The one exception is the question about football cups, which Claude compared with the lists of winners by hand. Code then chose 1,264 random routes, between 111 and 321 for the world and each continent. Each one gave a full puzzle that broke none of the free rules. This says nothing yet about the words of the clues.

**To compare with:** 9 of 20 live orders became a story in the 24 hours before 31 December 2026, 18:00 in Berlin. 9 were unfair and 2 stopped with an error.

**That comparison was not fair, as the live records showed on 1 January 2027:** all 20 were for space or Mumbai, which this engine does not write. The fair one is the world and the continents: **29 of 53** live orders became a story from 27 to 31 December 2026, 22 were unfair and 2 stopped with an error. The rule below was set with the wrong number in mind, and the result passes it either way. An old story cost about 53 cents, lost orders included, without the AI that checks the clues. The middle one took 8.1 minutes, with pictures.

**The rule, written before the run:** at 16 of 20 or more it may replace today's way for the world and the continents. The goal is 18. At 15 or fewer it stays off, and we look at what failed. Claude also reads the stories for dull or odd clues, and says so here.

**Result, 31 December 2026: 20 of 20 orders became a story**, for $2.67. The first two ran on `2e3d6c8` and the other 18 on `421e2d1`, which corrected a few words. A story took 1.8 to 3.1 minutes and cost about 13 cents. Six of them needed something written again on the way. By the rule it may replace today's way.

**What the checks did not see, and Claude did when reading all 20:**

| Mistake | Stories | What changed after the run |
|---|---|---|
| A wrong population in the table, such as 1,600 people in Munich: a density, a year or a code was read as the number | At least 1, and more places in the table | A population stays only if it is within 1.5 times the one of GeoNames. 63 of 281 were taken out, and 5 heights |
| "He" or "she" for the thief in a place clue | 3 | Such a clue is written again |
| The title of another story | 1 | nod's story is put right in a small call |
| The same job for two witnesses at one stop, "Second a patient dance teacher" | The first 2 | The brief says which jobs are taken, and a small call puts the rest right |
| The same jokes, above all paying with exact change | 10 of 18 | The brief shows the lines of the last four stories and forbids exact change |
| A clue that needs knowledge from outside, such as the height of the Eiffel Tower | 3 or 4 | Since 1 January 2027 such a clue is written again, see below |

Afterwards code chose 1,152 more routes with the smaller table. None broke a rule. **Five more orders on the corrected version** (`d717322`) all became a story, for $0.62, in 1.6 to 2.9 minutes each. None had a wrong population, a "he" or "she" for the thief, a doubled job, a borrowed title or exact change. One clue again needed knowledge from outside (the birthstone of July), and two stories that were written at the same moment shared a joke. Five are too few to say that these mistakes are gone, so the first live orders are read too.

**All 25 stories compared, 1 January 2027.** Claude read them again side by side, and three changes came out of it:

- **Special knowledge.** 13 clues in 9 stories needed it. Code now finds five of them, those with a birthstone, the latitude of a city or a tropic, or the height of a monument, and turns down none of the 187 clues that are fine. The writer and the solver are told about the rest.
- **Titles.** Two stories had a title about another object than the stolen one. Only one of them was borrowed from another story, so the check for that missed the second. The new check finds both, and none of the other 23 titles nor those of the public stories.
- **Dull lines about the thief.** The best ones show one odd act, and most show somebody who buys something politely. The brief now asks for one odd act in every such line.

**The first 10 of the same 20 orders again with these changes, 1 January 2027** (`0f0b5a5`): 9 became a story, for $1.70, in 2.5 minutes in the middle and 4.3 at most. Claude read the 9 and compared them with the 9 of the first run for the same orders. Claude made the changes too, so this is no blind judgement, and 9 are few.

- **Titles:** all 9 name the stolen object, as in 9 of 9 before. The two wrong ones were among the other orders.
- **Special knowledge:** 2 clues, against 5 before. None is about a birthstone, a latitude, a monument or a brand.
- **Odd acts:** 30 of 45 lines about the thief show one, against 9 of 45. But in 7 of the 9 stories the thief thanks a thing, such as a gate or a clock, and one line copied the example in the brief. The brief now forbids the first and has another example.
- **The lost order:** the solver took "look left first" for driving on the left in every look, which is wrong, and the new words kept the same idea. It now hears how left and right go together, and a leg that fails again gets other routes. The fixed solver read four of the refused clues and one opposite clue rightly, each asked once. The order was then written again (`73cdef7`) and became a story, for $0.18, but on a route without such a clue. So no real order has needed the other routes yet.

With that tenth story, 32 of 50 lines about the thief show an odd act, against 9 of 50.

**On the live site, until 1 January 2027, 10:45 in Berlin:** 2 orders, and both became a story, in 3.0 and 4.3 minutes with pictures, for 11 and 14 cents without them. That is too few to prove anything. The next look comes after 20.

**No more sums with time zones, 1 January 2027.** Abhishek wanted clues from which people learn something. The question about the clock is gone from the table, so 24 questions are left, and a rule refuses such a clue or fact from nod too. It is also gone from `evals/places.json`, so `evals/clues.py` now chooses other legs than in the two runs above. No order has been written with this yet.

**No more trams, metro and train lines, 2 January 2027.** Abhishek found such clues boring. Three things changed, and no order has been written with them yet:

- **Gone from the tables:** the questions about a metro and trams, where trains stop in Berlin, and which line runs in Mumbai. They are also gone from `evals/places.json`. A rule refuses such a fact from nod.
- **New in the tables:** wild big cats, elephants, penguins, great rivers, great mountains and the football World Cup for the world, and the era of history for Berlin and Mumbai, worked out from the year a place was built. Each has a page of Wikipedia.
- **Only as the fact without a clue (`"silent": "all"`):** the height of a city, its number of people, how far north it lies, its plugs, the side of the road and whether it is the capital. In Mumbai also how big or high a place is, and in Berlin how high.

Code then chose 20 routes for each part of the world and 80 for each of the two cities, and every try gave a whole puzzle. About a quarter of the clues for the world are about the new questions.

**Clues worth telling a friend, 2 January 2027.** Abhishek still found the clues boring, and was right: two AI raters gave the facts under the 288 route clues of the showcased stories 2.0 of 5 on average, lowest for capitals (1.0) and the sea (1.4). So the table of the world has 18 more questions: countries without an army, lost capitals, old names of cities, falconry, the spring New Year, couscous, kava, rockets, the Equator, pyramids, sloths, moose, reindeer, kangaroos, gorillas, orangutans, saltwater crocodiles and flying foxes. Each answer names a page of Wikipedia, and where a page doesn't settle it, the table has no answer. Money, language, flag, national day, King Charles, the coast, ports and islands now only rule routes out (`"silent": "all"`), and so does the size of a place in Berlin.

That leaves fewer clues for each place, so code now picks among 42 places for a puzzle instead of 26, and among 93 inside a city instead of 85. It then chose 40 routes for each part of the world and 60 for Berlin, and every try gave a whole puzzle. The model that words a clue is also told to begin no line with "At their next stop".

**Two test orders, 2 January 2027 (`e79ea9d`, before the changes above).** `uv run evals/orders.py --limit 1` wrote a story for the world ($0.27) and one for Berlin ($0.21). The key was charged $0.56. Mumbai was left out, because it might have passed the limit of $1. By Claude's own reading, 10 of the 16 clues are lively, 4 are so-so and 2 are dull. The jokes are good, but most of the facts under them are dry, such as an island or the month of a national day. So this is the mark to beat, and no order has been written with the new tables yet. Three facts could mislead and are corrected: how old Kottbusser Tor is, which water the Wannsee is, and that only men's teams count for the cups.

**Inside Berlin and Mumbai** the new question "What surprising story is told about it?" has answers for 16 places each, such as Cold War spies, an avenue that lost the name of Stalin or a goddess found in the sea. It is marked `"lively": true`, so code asks such a question first half of the time. Code picks among 98 places in a city now. Of 60 routes for each city, every try gave a whole puzzle. Most clues there still ask what kind of place it is, on which side of the Wall it was, or from which time it is.

**A guide for the writer of clues, 2 January 2027.** Abhishek asked whether nod can learn a skill to write better clues. Our own prompt writes the clues about places and not nod, so the lesson is in [`clue_guide.py`](../game/onthefly/writing/clue_guide.py): five steps to find a good clue, four of the best-rated clues and four of the worst, each with the reason. An example about the same kind of fact as the leg is left out. Code refuses a clue that has six words in a row, or half of the telling words, of an example, and AI then writes another one. None of the other clues in the public stories is refused by mistake. Whether the clues get better is not tested yet: the next paid test stories will show it, together with the new facts.

**Two test orders with the guide, 2 January 2027 (`5b1fcd8`).** Mumbai cost $0.47 and Berlin $0.30, and both became a story without a problem. The world was left out, because it might have passed the limit of $1. By Claude's own reading, 10 of the 16 clues are lively, 6 are so-so and none is dull. Before it was 10, 4 and 2, but one of those two stories was about the world, so the numbers can hardly be compared. No clue copies an example. Only about 5 of the 16 teach something surprising, and those are the best ones. The others joke about a dry fact, such as a park. [Mumbai](../evals/results/2027-01-02T132350-orders.json), [Berlin](../evals/results/2027-01-02T132856-orders.json).

**More surprising stories for each mystery, 2 January 2027.** The test showed two brakes, and both are gone:

- **Too few places had such a story:** 16 in each city. Now 34 in Berlin and 33 in Mumbai have one, each from a page of Wikipedia, such as bears in a pit or crocodiles in a lake.
- **Code asked each kind of question only once in a mystery,** so at most 1 of 8 clues could tell one. A question marked `"lively": true` may now come again, with another answer.

Of 20 routes for each city, every try gave a whole puzzle. The share of clues about a surprising story rose from 6 to 32 percent in Berlin and from 11 to 23 percent in Mumbai. Some facts were also too strong or could mislead, and are corrected. No order has been written with this yet.

### And inside Berlin and Mumbai?

`uv run evals/orders.py --limit 3.30 --cities` takes 20 orders all the way, ten for each city, with the tables `game/atlas-berlin.json` and `game/atlas-mumbai.json`. Abhishek agreed to about $2.60, from a guess of 13 cents a story. No pictures, and nothing touches the live game.

**Before any money, 1 January 2027:** code chose 14 routes in a row for each city, each after the stories before it, and none broke a free rule.

**The rule, written before the run:** at 18 of 20 or more, both cities may go live this way. Below that, we look at what failed before anything is merged. A city that loses three or more keeps the old way until that is mended (take `table` out of its file in `themes/`). If the money ends sooner, at least nine of ten orders must have become a story. Claude also reads all the stories for dull or odd clues, for words that fit a world tour but no city, and for facts that are wrong, and says so here.

**Result, 1 January 2027 (`000c8e7`): 7 of the 11 orders that started became a story, so it is not good enough.** Berlin had 4 of 6 and Mumbai 3 of 5. The other 9 never started. A story took 3.6 minutes in the middle and 8.6 at most. It cost $3.41: no story started after $2.60, but the two that were running went on. That is 31 cents for each order, lost ones included, not 13.

| What went wrong | How often | What changed after the run |
|---|---|---|
| A leg could not be worded and had no other route, so nod built the whole puzzle and failed | 3 of the 4 lost orders | Code tries up to three whole routes first, and picks among 85 places instead of 70, so more legs can be exchanged |
| The clues for Watson's Hotel never became fair, mostly those about its cast iron | The other lost order | That fact is gone |
| A clue about a place needs knowledge from outside | 14 of 56: 7 a date, 4 how West Berlin differed from the East, 3 something else | A year never carries a clue inside a city. The facts now say that the Wall ringed the West and that the East was a capital |
| Liberty Cinema lies in the sea | 1 story | Wikipedia's coordinates are wrong, so the table has none for it |
| nod names trams or a moat that are long gone, or a material nobody checked | About 4 places | An arrival may name such a thing only if an opened page says it is there now. Nothing checks it |

No story spoke of flying, passports or foreign money, none said "he" or "she" for the thief, and every title named the stolen object.

**The rule for a second run, written before it:** `uv run evals/orders.py --limit 4 --cities --orders 10` takes the first ten orders again, for at most $4. With 9 or 10 stories, ten more orders follow after another yes, and 18 of those 20 clear both cities. With 8 or fewer, nothing goes live and we look at what failed.

**Result of the second run, 1 January 2027 (`48c1db8`): 10 of 10 orders became a story,** five for each city, for $3.01. A story took 4.8 minutes in the middle and 7.8 at most.

- **The fresh route works.** Three orders needed one, and nod never had to build a puzzle. In the first run it had to three times, and failed each time.
- **No clue needed a date any more,** but 14 of 80 clues about a place still need other knowledge, by Claude's count. It was 14 of 56 before.
- **Four openings gave something away:** one named the last stop, and three had a stolen object that fits a later stop. A later stop in the title, the object or the briefing now fails a rule. Inside a city, words that say what kind of place comes later are changed once in a small call.
- **Three wrong facts,** all from nod and none from our tables: a tram that no longer runs and two dates.
- **The last stop stays dull:** 16 of 20 lines there only say that the thief is near. That is the same everywhere, because the brief asks for it.
- **Four legs came twice** in ten stories with the same three places.

By the rule, ten more orders follow after another yes. The result files are [the first run](../evals/results/2027-01-01T173759-orders.json) and [the second](../evals/results/2027-01-01T181320-orders.json).

**The last ten orders, 1 January 2027 (`a6ff2a5`): again 10 of 10,** for $3.48, so **20 of 20 since the fixes of the first run, and both cities may go live.** Ten ran before the rule about the opening and ten after it. A story took 4.7 minutes in the middle. One in Mumbai took 12.3, because code had to exchange its legs ten times and start afresh once. [The result](../evals/results/2027-01-01T184501-orders.json).

- **No opening gives a later stop away.** Four drafts did, and the small call changed all four. Claude read them: one sentence became a little odd.
- **What stays:** about 17 of 80 clues about a place need knowledge from outside. Two facts of nod were wrong and two are doubtful, among them a tram that no longer runs, for the third time. Six sets of the same three places came in two stories each.
- **What a story costs:** about 32 cents in these 20, against 13 to 18 for the world.
