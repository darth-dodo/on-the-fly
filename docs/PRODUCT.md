# On the Fly: the product

What the game is, what a player can do, the rules, and what is built. How it works inside is in [ARCHITECTURE.md](ARCHITECTURE.md), and how it looks is in [DESIGN.md](DESIGN.md). There are no spoilers here.

**State:** live at https://onthefly.cc. Checked against the code and the site on 28 December 2026.

- [What it is](#what-it-is)
- [Playing a case](#playing-a-case)
- [Ordering a case](#ordering-a-case)
- [What makes a case fair](#what-makes-a-case-fair)
- [Private and public cases](#private-and-public-cases)
- [What is recorded](#what-is-recorded)
- [Limits](#limits)
- [What is built, partial and planned](#what-is-built-partial-and-planned)

## What it is

A detective game in the browser. You chase a thief through five places, question witnesses, work out where the thief went next, and name the right suspect before time runs out.

The cases are written by an AI agent, [nod](https://github.com/n8n-io/nod) from n8n. Our code and an AI model from another company check each one before it can be played. Anyone can order a new case and watch it being written. Playing uses no AI.

It is for curious adults who like a light puzzle. It needs no special knowledge of geography and no instructions beyond the briefing, and it should leave you knowing a few things you did not know before. A case is meant to take about ten minutes.

It was made for [Fly.io Hack-mas 2026](https://fly.io/hackmas/), so it should also show quickly that an agent does real work here.

### The pages

| Page | What it is for |
|---|---|
| Home | Offers one case at a time, with a big picture of its city. The city changes every four seconds |
| `/how`, "How it works" | How a case is made, and the true story of one that was thrown away |
| `/privacy`, "Privacy" | What is kept, who helps and how to have a case deleted. Linked at the bottom of every page, but not during a chase |
| `/whats-new`, "What's new" | What each release changed, for players, newest first. Linked next to "Privacy" |
| `/mysteries`, "All mysteries" | Every public case, with your best rank for each. Search by title and place, a menu of places and "Not solved yet" narrow the list. Above them, the cases this browser ordered |
| `/story` | Order a new case and follow it |
| `/lisbon`, for example | The briefing of one case. This is the address to share |

The game is free and has no accounts. These pages have a light and a dark mode, and there is optional music that gets busier as time runs out. It is off until you turn it on.

## Playing a case

1. **Read the briefing.** It says what was stolen, when the thief meets a buyer, and when the trail goes cold. A new case also says which twist it has.
2. **Question witnesses.** Each of the first four places has three. Two know something about the next place and one saw the thief. The card says which. Every question costs time.
3. **Choose where to go.** There are three routes, each with a guidebook: three short facts about the place. Older private cases may have two. Both clues about the place fit only one route, and the facts are all you need to see it. You never have to know the city. A wrong turn costs the trip there and back.
4. **Compare the suspects.** Five suspects have four traits each: hair, hobby, food and accessory. The notebook keeps every clue. Once you know something about the thief, it reminds you that you can skip others who saw them, unless a twist makes that bad advice.
5. **Make the arrest.** At the fifth place, put a name on the warrant. You get one chance.
6. **See how it ended.** You win, name the wrong person, run out of time or give up. The ending shows the real facts behind the clues, with sources, for the part of the route you solved.

A chase can cross the world or one continent in five days, or one city in a single day. On a continent, the wrong routes stay there too, so the continent never gives the answer away.

### Time

- **Beat the buyer.** The thief meets a buyer at a fixed time. Be there first and you catch both. Come later and only the buyer gets away: you can still catch the thief until the deadline.
- The buyer can always be beaten: take no wrong turn, ask everyone who saw the thief, and skip some of those who know the way. Someone who questions all of them is always too late, even without the local gossip at the last stop.
- A choice that would miss the buyer or the deadline says so before you make it.
- Near the meeting and near the deadline, the clock turns red and the music gets faster.

### Twists

The briefing and the suspect files name the twist. Cases from before there were twists have none.

| Twist | What it means |
|---|---|
| The classic | Every witness tells the truth, and four places are enough to know who it was |
| The late answer | At least two suspects fit until the last place |
| The liar | Exactly one witness lies about the thief. Nobody lies about places |

In a liar case the game asks "Who lied to you?" at the arrest, if anyone told you something about the thief. Your answer never changes who wins.

### Ranks

| Rank | What it takes |
|---|---|
| Detective | Solve the case |
| Sharp detective | Also get there before the buyer |
| Chief inspector | Also take no wrong turn and, in a liar case, catch the liar |

Your browser remembers the best rank for each case. The ending says what the next rank needs.

### Playing again and sharing

- "Next case" goes to a public case you have not solved yet.
- "Give up the chase", below the notebook at every stop, ends a chase after one question. You keep the posters, the route and the facts you earned, and a best rank from before.
- After a wrong arrest, a missed deadline or giving up, the ending does not say who the thief was, so you can play again. After a wrong arrest in a liar case it does say who lied.
- "Share" sends your result and a link to the case. It never names the thief.
- A link to a case shows its title, its briefing and a picture of its first place in the chat you paste it into. This also goes for a private case.
- "Your posters" offers a poster of each place you reached, to download or to share from a phone. Your browser draws it, so nothing is sent anywhere.
- A chase cannot be saved: leaving the page ends it.
- The whole game can also be built as one file that works offline. It has no Share button and cannot order cases.

## Ordering a case

1. **Order.** "Surprise me" picks the place and the mood at random and orders at once. Or choose yourself:

   | Question | Answers |
   |---|---|
   | Where? | Worldwide, one continent (Africa, Asia, Europe, North America, Oceania or South America), Mumbai, Berlin |
   | What was stolen? | Anything, a jewel, a painting, an instrument, a recipe |
   | Clues about what? | Everything, science, art, history, food, nature |
   | What mood? | Dry, cosy, noir |

   There is no free text, because a stranger could use it to give nod other instructions.
2. **Wait in the queue** if three cases are already being written. The page says how many are ahead of yours.
3. **Follow the work.** The page shows four stages: research, check, solve and paint. It also shows what nod is doing, and a remark that changes every 20 seconds. We wrote the remarks. nod's real thoughts spoil the case, so they stay closed until you open them.
4. **Close the page if you like.** The work goes on. The case is under "Your cases" on "All mysteries", and when it is finished the game says so once, but never during a chase.
5. **Play it, or try again.** Most attempts fail, because a case with an unfair clue is thrown away. "Try again" brings your choices back and does not order by itself.

The story page says that it usually takes four to six minutes. The last ten attempts took four to nine, waiting included.[^record]

When the day's cases are used up or the AI credit runs out, the order buttons are off and the page says why. If the connection drops during an order, the page warns that a second order could make a second case.

## What makes a case fair

Nobody marks their own work. nod writes, and others decide:

- **Our code** picks five of 20 suspects, the thief, the twist and what the witnesses reveal about the thief. It proves that these clues are fair before nod writes a word. Afterwards it checks each draft against 14 rules.
- **A model from another company** gets the clues and the guidebook, as the player sees them, without the answer. For every clue that fits a route it must quote the fact that says so.
- **A draft gets two repairs.** If only the words of clues are wrong, a small AI call rewrites them from the guidebook, or changes who says a clue when the word is in there. Everything else goes back to nod. If the case is still unfair after that, it is thrown away.
- **One exception,** decided by the site's owner on 28 December 2026: after the last repair, a wrong route that fits no clue at all does not cost the case, at any stop. A player can still solve that leg, only more easily. If a repair makes such a draft worse, the earlier draft is used.

What this guarantees to a player:

- Exactly one route fits both clues about the next place, in the view of the second model. Neither of the other two fits both. Each should fit one clue, but routes that fit none may be let through.
- The guidebook alone does not show the right route. Any two routes have a fact in common, and the third fact, which only the two wrong routes share, has no clue. nod is asked for this. Code checks only that there are three facts.
- A wrong route should be wrong in real life too, not only because the guidebook leaves something out. nod is asked for this. No code can check it, so we read for it before a case goes public.
- The routes stand in alphabetical order. The facts of a leg have the same order for all three, and it changes along the way, so no position gives anything away.
- Every clue can be solved from the facts on the screen. No clue and fact share a telling word, so comparing words is not enough.
- No clue names the next place, its country or one of the routes. In a chase inside one city, the city itself may be named.
- The clues about the thief leave one suspect together, but no single one gives the thief away.
- After asking every witness, there is still time for the two longest wrong turns, but not for four.
- Every place with such clues has at least one source for them.
- The right route is the shortest, the middle or the longest one by chance, equally often over many cases. One leg tells nothing about the next. No two routes of a leg take equally long.

The oldest public cases are from before some of these rules. The exact rules are in [ARCHITECTURE.md](ARCHITECTURE.md#the-rules-of-a-fair-case).

### Rules for the content

- Places and facts must be true, also for the period and the season of the case.
- Witnesses are ordinary people with dry humour. No jokes at a culture's expense, no real named people, and no poverty as scenery.
- The suspects and all writing are original. The game uses no names, characters or phrases from other detective games.

These are aims that we give to nod or follow ourselves. Code cannot check all of them.

## Private and public cases

- **Every ordered case is private.** Only the browser that ordered it gets its address and lists it.
- **Private means unlisted, not locked.** Anyone with the link can play the case, and can read nod's thoughts while it is being written.
- If you clear your browser's data, you need the link to find your case again.
- **Public cases** are on "All mysteries". The site's owner can make one of their own cases public, take any case off the site, or delete it for good. Players cannot do any of this yet.
- The older cases were partly edited by hand, and nod did not write the London one.

## What is recorded

The game's server keeps no names, no accounts and nothing that identifies a visitor.

| Where | What |
|---|---|
| Your browser | Best ranks, the cases you ordered, light or dark, and sound on or off |
| The server, for each order | The four choices, start and end, the result, what was unfair in each draft, and how long each stage took. Also which websites nod read, and what its AI calls cost. Never nod's thoughts |
| The server, for each case and day | How often it was started, solved, lost on the wrong name, lost on time and given up. How often each later stop was reached, each rank was earned and the thief was caught before the handover. In a case with a liar, how often players caught the liar, accused an honest witness or could not tell. Each is a separate total, with nothing about the player. If a case is played only once on a day, that day's totals show how that chase went, but not who played |
| The server, for each time a case page is opened or a chase is started | The case, which of the two it was, and the time in UTC, to the minute. Nothing about the player, and nothing that links two of these. At most 500 for each case and day. A private case may have had one player, so the times can show when that person played |

The offline file sends nothing. The site runs through Cloudflare and Fly.io, and this page does not cover what those companies log.

## Limits

- **Three cases** are written at a time, and ten more can wait.
- **30 orders a day** for the whole site, counted from midnight to midnight UTC. There is no limit for each person, so one person can use them all.
- **Money.** An attempt cost about 42 cents of AI on average, over 12 attempts up to 27 December 2026.[^cost] Spending caps stop new cases when the AI money runs out, and finished cases stay playable. The limit at Fly is different: it takes the whole game offline.
- **Most attempts fail.** 5 of the first 12 attempts on record, up to 28 December 2026, gave a playable case, among them the last four.[^record] That is a small sample.
- **Fair is not the same as good.** The checks catch unfair cases. They do not catch flat or clumsy ones.
- **The answer is in the page.** Someone who reads the data in the browser's tools can find it. That is accepted.

## What is built, partial and planned

**Built**

- Winning, losing on time, losing on the wrong name and giving up, with twists, the buyer and ranks
- Ordering a case, following it live, the queue, and news when it is ready
- A picture for each place. If one fails, the case still plays
- New cases avoid the stolen objects of finished ones and the last thief. A place may come back, but never twice in one case
- A normal address for every page and case, a preview for shared links, and error pages in the style of the game
- Light and dark mode, music, and one offline file

**Partial**

- **Phones, keyboards and reduced motion.** Automatic tests in Chromium and WebKit cover phone widths, reduced motion and some use of the keyboard. No real phone, Safari, Firefox or screen reader has been tried.
- **Running on a Fly Sprite.** Cases are written and played there, and tests cover a restart of the game. A restart of the whole Sprite has not been tested.
- **Quality without a person.** None of the first four cases was good enough to publish untouched. The proposed bar is three cases in a row that a person would publish without edits. If the current model cannot reach it, nod gets a stronger one.

**Planned**

- [At least three in four attempts playable](https://github.com/darth-dodo/on-the-fly/issues/17)
- [Watching three new players try the game](https://github.com/darth-dodo/on-the-fly/issues/22)
- [A short demo video](https://github.com/darth-dodo/on-the-fly/issues/21)

More ideas are in the [open issues](https://github.com/darth-dodo/on-the-fly/issues). None of them is a promise.

**Not planned**

Accounts, leaderboards, multiplayer, saved chases, translations, a case editor, or nod chatting with the player during a chase.

[^record]: `game/records.py` on the live server, read on 28 December 2026. The record starts on 27 December 2026.
[^cost]: Noted in the former `SPEC.md` on 27 December 2026 (#16), from an earlier 12 attempts. 2 of those passed.
