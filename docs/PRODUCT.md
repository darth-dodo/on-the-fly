# On the Fly: the product

What the game is, what a player can do, the rules, the limits, and what is not done yet. How it works inside is in [ARCHITECTURE.md](ARCHITECTURE.md), and how it looks is in [DESIGN.md](DESIGN.md). There are no spoilers here.

**State:** live at https://onthefly.cc. Checked against the code and the site on 2 January 2027.

- [What it is](#what-it-is)
- [Playing a case](#playing-a-case)
- [Ordering a case](#ordering-a-case)
- [What makes a case fair](#what-makes-a-case-fair)
- [Private and public cases](#private-and-public-cases)
- [What is recorded](#what-is-recorded)
- [Limits](#limits)
- [What is partial, planned and not planned](#what-is-partial-planned-and-not-planned)

## What it is

A detective game in the browser. You chase a thief through five places, question witnesses, work out where the thief went next, and name the right suspect before time runs out.

The cases are written by an AI agent, [nod](https://github.com/n8n-io/nod) from n8n. Our code and an AI model from another company check each one before it can be played. Anyone can order a new case and watch it being written. Playing uses no AI.

It is for curious adults who like a light puzzle. It needs no special knowledge of geography and no instructions beyond the briefing and five short notes in a first chase, and you should know a few new things afterwards. A case is meant to take about ten minutes.

It was made for [Fly.io Hack-mas 2026](https://fly.io/hackmas/), so it should also show quickly that an agent does real work here.

### The pages

| Page | What it is for |
|---|---|
| Home | Offers one case at a time, with a big picture of its city. It starts in Berlin, and 14 cities take turns. The city changes every four seconds, unless your device asks for less motion. Below the play button stands "Have nod write yours", and under it a link to the tour and one to today's mystery |
| `/how`, "How it works" | How a case is made, the true story of one that was thrown away, and what inspired the game. Linked at the bottom, like the next two |
| `/privacy`, "Privacy" | What is kept, who helps and how to have a case deleted. Linked at the bottom of every page, but not during a chase |
| `/whats-new`, "What's new" | What each release changed, for players, newest first, as a log of closed cases. Only the newest is open, and a tap on a name opens another. A suspect stands beside each and does not like to be tapped. Beside a release about Flynn it is Flynn, who does not mind. A returning player is told once about each new release, on the bar that also says when an ordered case is ready. Linked next to "Privacy" |
| `/mysteries`, "All mysteries" | Every public case on nine shelves that we fill by hand, the best first, with your best rank for each: "Start here", "Inspired by real thefts" with stories that each began with a real theft, "One day in Mumbai", "Odd things to steal", "One day in Berlin", "The missing orchestra", "Jewels and paintings", "Nowhere on Earth", led by a special edition, and "Explore more mysteries" with the ones below the 35 best. A special edition keeps its shelf even below them. Each story has a [rating](../.claude/skills/rate-and-merge/SKILL.md), which the page does not show. A new public case waits on a last shelf, "Fresh from nod". "Somebody lies" marks the cases with a liar. Search by title and place, a menu of places and "Not solved yet" show one list of what fits instead. Above the shelves, the cases this browser ordered |
| `/daily`, "The daily mystery" | One public case for each day, the same for everyone, and your result of the day. Linked from the home page and "All mysteries". See [below](#the-daily-mystery) |
| `/one-day-in-mumbai`, for example | One shelf of "All mysteries" with only its stories, for a link to it. Each shelf we fill by hand has such a page, and "Share" on it and beside its line in the list. "Share" sends a dare, the link and what the site is. The heading in the list leads there. "Fresh from nod" has none, because what stands on it changes |
| `/suspects`, "The suspects" | All 22 suspects by name. Linked at the top of "All mysteries", never during a chase |
| `/flynn`, "Flynn" | Who the detective of the game is, in six poses, and that nod writes the cases. Linked from "The suspects" and "How it works" |
| `/vesper`, "Vesper" | Who Flynn's rival is, in seven poses, and how Vesper mode works. Linked from "The suspects", Flynn's page and the briefing of a case with Vesper mode |
| `/why-nod`, "Why nod" | What nod does in a new case and for an order, why it is an agent and not only a model, and who does the rest. It thanks the people who build nod, and says that n8n does not run or endorse the game. Linked from "How it works" and Flynn's page |
| `/ines`, for example | One suspect: a portrait that answers when tapped, traits, home, three expressions, and the public mysteries where they are one of the five. It never says who the thief was, also not after you solved a case |
| `/postcards`, "The postcards" | A row for each mystery you finished a chase in, with the postcards of the places you reached and Flynn's line. It says how many are missing, never which places. All other mysteries, also the private ones you ordered, share one shelf below, each with the postcard of its first place, which is there for everyone. Each row and the shelf can be folded, and a search, a place menu and "Some missing" narrow the page. Linked from "All mysteries" and the ending |
| `/take-home`, "The soundtrack" | The eleven soundtracks, the title track first and then by mood, and with their covers, to play and to download as MP3 files or as one zip, free for everyone. Linked under the soundtracks in "Settings", but not during a chase |
| `/tour`, "The tour" | A short video in which Flynn shows the game. Linked under the buttons of the home page, at the bottom of every page and at the top of "How it works", and it links back there and to "Why nod". This is the address for posts about the game |
| `/story` | Order a new case and follow it |
| `/lisbon`, for example | The briefing of one case. This is the address to share |

The game is free and has no accounts. All pages have a light and a dark mode, also during a chase. A button makes all text easier to read, with a plain font and more space, also during a chase. There is optional music that gets tenser as time runs out. It is off until you turn it on. With the sound on, Flynn and Vesper also speak, in voices made by a computer, and the words stay on the page. "Settings" in the header has a switch for the voices and one for the music, eleven soundtracks to choose from, and dark mode. The sound button turns on what was heard last: both, or only one. Until you choose one, a case plays "Jazz trio", and a space case "See you, space detective".

A wrong address or a failure leads to a page with a way back.

## Playing a case

1. **Read the briefing.** It says what was stolen, when the thief meets a buyer, and when the trail goes cold. A new case also says which twist it has. If this browser holds an unfinished chase of the case, it says where that stopped and offers "Continue your chase" and "Start over" instead of "Take the case". This helps when a phone loads the page again. The clock stands still meanwhile. Only the last chase is kept, until it ends, another one starts or the story changes.
2. **Question witnesses.** Each place has three. At the first four, two know something about the next place and one saw the thief. The card says which. Every question costs time.
3. **Choose where to go.** There are three routes, each with a guidebook: three short facts about the place. Both clues about the place fit only one route, and the facts are all you need to see it. You never have to know the city. A wrong turn costs the trip there and back. Older cases may have only two facts for each route, or none. On a phone, the clues about the place stand again right above the routes, and after the first one a button at the bottom leads there.
   **Stuck?** Above the routes stands "Phone the bureau", once the player has a clue it can help with. Flynn then says which clue to start with, and marks the one fact of each route to compare. At least one route does not fit it. A call costs two hours, or ten minutes inside one city, and there is one in each chase. It never names the right route, and does not lower the rank. At a few stops there is no call, because the routes do not answer the clue in the same line.
4. **Compare the suspects.** Five suspects have four traits each: hair, hobby, food and accessory. The notebook keeps every clue. Once you know something about the thief, it reminds you that you can skip others who saw them, when that is good advice.
5. **Make the arrest.** At the fifth place, put a name on the warrant. You get one chance.
6. **See how it ended.** You win, name the wrong person, run out of time or give up. The first screen says how it went, your rank and what to do next. After a loss, "Where the trail went cold" comes next: which of the clues you heard do not fit the person you named, or where your time went. It never names the thief or a later stop. Then come two postcards, one from the last place you reached and one with a line from Flynn. After a win "The true story" follows: a real old theft or mystery, in the stories that have one, and the real facts behind the clues, with sources. The rest is closed until you open it: after a win the thief's diary, which tells the same chase from the other side in five short entries (only in cases written since January 2027), who lied, after a loss how the clues of the legs you solved worked, and "How the case was built" with your route and nod's note, and after a loss the real facts behind the clues, with sources, for the part of the route you solved.

A chase can cross the world or one continent in five days, or one city in a single day. On a continent, the wrong routes stay there too, so the continent never gives the answer away.

### A first chase

At the first stop, one line under "Witnesses" says what to do next. In a first chase, Flynn also explains five things, each when it is first needed: the witnesses, the routes after the first clue about the place, the suspects after the first clue about the thief, the warrant inside the suspect files, and the clock on the way back from them. Whoever does not open the files hears about the clock at the second stop. The clock is the time in the story: it moves only with a question, a trip or a call to the bureau, so a player can think as long as they like. A note dims the rest of the page, but everything can still be pressed. "Skip the tour" ends it. Each note comes once in a browser, and not at all for somebody who has finished a chase before. "Help" at the top of every stop shows all of them again, one after the other, to everybody and at no cost. Flynn only explains the game and knows nothing about the case.

### Time

- **Beat the buyer.** The thief meets a buyer at a fixed time. Be there first and you catch both. Come later and only the buyer gets away: you can still catch the thief until the deadline.
- The buyer can always be beaten: take no wrong turn, ask everyone who saw the thief, and skip some of those who know the way. Someone who questions all of them is always too late, even without the local gossip at the last stop.
- A choice that would miss the buyer or the deadline says so before you make it.
- The trail under the clock says "Stop 2 of 5" and shows a dot for each stop that is left, so a player can plan the time.
- Near the meeting and near the deadline, the clock turns red and the music gets faster.

### Vesper mode (beta)

A harder way to play a case again. Once you have solved a case as chief inspector, "Play against Vesper" stands under its briefing. The buyer is Vesper, and at the second, third and fourth stop Vesper makes one move against you. A note says what it is before you choose anything. It answers how you played the stop before:

| How you played it | What Vesper does here |
|---|---|
| You skipped a witness | The meeting is two hours earlier |
| You asked everyone, or a rush would make you too late | One witness who knows the way takes two hours longer |
| You took a wrong turn | You cannot phone the bureau at this stop. If you have used your call, one of the other two |

- Leave a stop by the right route at the first try, and you win back one hour. In a chase inside one city the hours are steps of a few minutes.
- Vesper never lies, never touches a clue, a fact or a route, and never moves the deadline. Once you are too late for the meeting, Vesper is gone and makes no more moves.
- Vesper can always be caught without a wrong turn, but you must skip more questions than in an ordinary chase. The ranks are the same.
- Our code plays Vesper, by these fixed rules. Playing still uses no AI.
- In an ordinary chase the buyer has no name, and nothing has changed.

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

### The daily mystery

- Each day has one public case, the same for everyone. The next one comes at midnight where the player is. We put the cases in order by hand, two days in a row are never from the same shelf, and after the last the list starts again.
- The first chase that ends counts, also when it is given up. It can start from any page. The day it started on counts, also when it ends after midnight. Playing again changes nothing.
- The result has a square for each stop: green for no wrong turn, yellow for one or more, black for a stop never solved. The last square is the arrest: green for thief and buyer, yellow when the buyer got away, red for the wrong name, black for no arrest.
- "Share" sends the date, the title, the squares, what they mean in words, the rank and how many days in a row were solved, with a link to `/daily`. It names no place and no suspect. A friend who opens the link on a later day gets the case of that day.
- When our server does not answer there is no daily mystery, and the page offers to try again. The offline file has none.

### Playing again and sharing

- After a win, "Next case" goes to a public case you have not solved yet in which the suspect you arrested is one of the five again, and the ending says so: "Ines is a suspect in the next case too." It never says whether they did it there. The rest of the same shelf comes first, then the next shelves.
- After anything else, or when no unsolved case has that suspect, it goes to the next unsolved case on the shelf, then to the next shelf, and the ending names nobody. When every case is solved, the button leads to "All mysteries".
- "Give up the chase", below the notebook at every stop, ends a chase. The game asks first whether you are sure. You keep the postcards, the route and the facts you earned, and a best rank from before.
- After a wrong arrest, a missed deadline or giving up, the ending does not say who the thief was, so you can play again. After a wrong arrest in a liar case it does say who lied.
- "Share" sends your result, two sentences on what the game is and a link to the case. It never names the thief.
- A link to a case shows its title, its briefing and its cover in the chat you paste it into, also for a private case.
- "Your postcards" offers a postcard from each place you reached, to download or to share from a phone. It shows the last place, and "Show the others" the rest. Beside the last place stands a postcard with a funny line from Flynn, however far you got. Each new case has a line of its own. Your browser draws it, so nothing is sent anywhere. When you share one, the link to the case goes with it, but not from an iPhone or iPad, where the picture would get lost.
- A chase cannot be saved: leaving the page ends it.
- The whole game can also be built as one file that works offline. It has no Share button and cannot order cases.

## Ordering a case

1. **Order.** Say who is playing and whether a real theft inspires the story, and press "Send nod to work". Everything else is optional, under "Choose more". If you never open it, chance picks the place and the mood. Once you have seen it, your order is exactly what it shows.

   | Question | Answers |
   |---|---|
   | Who is playing? | Anyone, just me, family, friends |
   | Inspired by a real theft? | No, all invented, or yes, an old one |
   | Where does it start? | Anywhere, anywhere in one continent (Africa, Asia, Europe, North America, Oceania or South America) or around the Mediterranean, one of 314 cities, or only through Berlin or Mumbai |
   | And where does it go? | Only asked after you chose a city: around the world, only in its continent, only around the Mediterranean if it lies there, or for Berlin only through that city |
   | What was stolen? | Anything, a jewel, a painting, an instrument, a recipe |
   | Clues about what? | Everything, science, art, history, food, nature |
   | What mood? | Dry, cosy, noir |

   A chosen city is the first stop, and the chase never comes back to it. "Change" opens a panel. You type a city or a country, take one of twelve well-known cities, or go through a continent, country by country. If you take "Anywhere in Africa", the whole chase stays there. If you then change to another city, the chase stays in the continent only if that city is a part of it. Mumbai among the twelve is the exception: it is not in our table of places, so its chase stays inside Mumbai. A chase inside Berlin or Mumbai and one in space have no first city to choose.

   With a real theft, an AI first looks for a famous one that is more than 100 years old and in which nobody was hurt, and another AI confirms it with Wikipedia. Then nod gets it. It only inspires the story: the object, the thief and the chase stay invented. After a win you can read what really happened, with a link to Wikipedia. If none was confirmed before the story, an old theft that resembles it is searched afterwards, and the ending calls it "A real case like this one". If that fails too, the case plays as usual and the ending says that no theft could be confirmed.

   Who is playing only changes the tone, the briefing and the ending. For a family, nod is asked to keep everything suitable for children. No code checks that.

   There is one more mood, and the page does not say so. Three presses on "Noir" in a row bring out "Space": a bounty hunt told by a slick detective from the stars. It is a wink at space westerns, with nothing taken from any of them. Four places come out with it. "The inner planets" (already chosen), "The outer planets" and "Deep space" stay among real places, such as a hill on Mars that looked like a face, a moon shaped like an egg or a planet where it rains glass, with facts that a page confirms. A case there shows one crater at most, and its clues are about what happens in a place before they are about how big or how heavy something is. Only the everyday life there is made up. "Earth and space" starts in two real cities, goes through two invented places in deep space and ends in a real city. The ending says which part is made up. With any other place the mood changes only the tone. When it is over, however it went, the game says "See you, space detective." The page forgets the find when it is loaded again, and chance never picks this mood or these places.

   There is no free text, because a stranger could use it to give nod other instructions.
2. **Wait in the queue** if three cases are already being written. The page says how many are ahead of yours.
3. **Follow the work.** The page shows four stages: research, check, solve and paint. Each new case gets a cover of its own, with the stolen object in its first place. If a picture fails, the case still plays without it. The page also shows what nod is doing, and a remark that changes every 20 seconds. We wrote the remarks. nod's real thoughts spoil the case, so they stay closed until you open them.
4. **Close the page if you like.** The work goes on. The case is under "Your cases" on "All mysteries", and when it is finished the game says so once, but never during a chase.
5. **Play it, or try again.** An attempt can fail, because a case that stays unfair is thrown away. "Try again" orders at once with the same choices, and counts as one of the day's orders. The new order takes the place of the failed one in your list. If it is refused, the reason stands next to the button and the failed case stays.

The story page says that it usually takes two to five minutes. On 1 January 2027 the seven orders for the world, a continent or the Mediterranean took 2.6 to 4.9 minutes, waiting and pictures included. Chases inside Berlin and Mumbai are written the same way since the evening of that day. In 20 test orders, without pictures, half were done within 4.7 minutes, and the slowest took 12.3 ([the test](experiments.md#and-inside-berlin-and-mumbai)). Live orders have not been measured since. Before the change, ten orders for Mumbai took 4.8 to 13.8.[^waits] Only "Earth and space" is still written the older way.

When the day's cases are used up or the AI credit runs out, the order button is off and the page says why. If the connection drops during an order, the page warns that a second order could make a second case.

A new case never has the thief of the case before it, and nod is told not to steal the same object twice. A place may come back in another case, but never twice in one.

## What makes a case fair

Nobody marks their own work. nod writes, and others decide:

- **Our code** picks five of 22 suspects, the thief, the twist and what the witnesses reveal about the thief. It proves that these clues are fair before nod writes a word. It also picks the route, from our own tables of places, and an AI model words the clues about it. nod researches the stops and writes the story. Afterwards our code checks the whole case against 15 rules. Only in "Earth and space", or when a table gives no route, nod builds the route and writes those clues too.
- **A model from another company** gets the clues about the next place and the guidebook, without the answer. For every clue that fits a route it must quote the fact that says so.
- **What fails is written again,** and only that: a clue, a leg of the route or a part of the story. After six looks at the whole case it is thrown away if it is still unfair.
- **When nod built the route, its draft gets two repairs.** If only the words of clues are wrong, a small AI call rewrites them from the guidebook, or changes the witness's job, if the problem is a word in the job. Everything else goes back to nod. If only clues are still wrong after that, they are reworded up to three more times, and the case must then pass the second AI twice. If it is still unfair, it is thrown away.
- **One exception:** a wrong route that fits no clue at all does not cost the case, at any stop. A player can still solve that leg, only more easily. When nod built the route, this counts only after the last repair, and if a repair makes such a draft worse, the earlier draft is used.

What this means for a player of a new case:

- Exactly one route fits both clues about the next place, by the facts and in the view of the second model. Each of the other two should fit one clue, but routes that fit none may be let through.
- The guidebook alone should not show the right route. Any two routes have a fact in common, and the third fact, which only the two wrong routes share, has no clue. nod is asked for this, but no code proves it.
- A wrong route should be wrong in real life too, not only because the guidebook leaves something out. nod is asked for this. No code can check it, so we read for it before a case goes public.
- The routes stand in alphabetical order. The facts of a leg have the same order for all three, and it changes along the way, so no position gives anything away.
- Every clue can be solved from the facts on the screen. A clue shares no telling word with a fact, unless all three routes have that word, so comparing words is not enough.
- No clue names the next place, its country or one of the routes. In a chase inside one city, the city itself may be named.
- The clues about the thief leave one suspect together, a lie taken into account, but none of the first four gives the thief away alone.
- After asking every witness, there is still time for the two longest wrong turns, but not for four.
- Each of the first four places names at least one source.
- The right route is the shortest, the middle or the longest one by chance, equally often over many cases. No two routes of a leg take equally long.

Older cases are from before some of these rules: some have no twist, the same five suspects or no guidebook. A finished case is not checked again. The exact rules are in [ARCHITECTURE.md](ARCHITECTURE.md#the-rules-of-a-fair-case).

### Rules for the content

- Places and facts must be true, also for the period and the season of the case.
- Witnesses are ordinary people with dry humour. No jokes at a culture's expense, no real named people, and no poverty as scenery.
- The suspects and all writing are original. The game uses no names, characters or phrases from other detective games.

These are aims that we give to nod or follow ourselves. Code cannot check all of them.

## Private and public cases

- **Every ordered case is private.** Only the browser that ordered it gets its address and lists it.
- **Private means unlisted, not locked.** Anyone with the link can play the case, and can read nod's thoughts while it is being written.
- If you clear your browser's data, you need the link to find your case again.
- **Public cases** are on "All mysteries". The site's owner can make one of their own cases public, take a case off the site, or delete it for good. Only the first London and Lisbon cases always stay, because they are part of the page. Players cannot do any of this yet.
- The older cases were partly edited by hand, and nod did not write the London one.

## What is recorded

The game's server saves nothing that identifies a visitor, except the devices that the owner added. To limit how often one connection can ask, it counts in memory, under a code made from the address with a key that changes every day. The count of the orders outlives a new version of the game, but never goes to a disk.

| Where | What |
|---|---|
| Your browser | Best ranks, how many places you reached in each case, the last unfinished chase, the result of the last daily mystery with the number of days in a row, the cases you ordered, light or dark, easier reading on or off, sound on or off, whether that means the music, the voices or both, the chosen soundtrack, which of Flynn's notes for new players you have seen, and the secret of a device that the owner added, with a note whether it still counts |
| The server, for each device of the owner | A name, the day it was added, and a hash of its secret. Not which orders it made |
| The server, for each order | The choices, also who is playing and where it starts, start and end, the result, what was unfair in each draft, and how long each stage took. Also which websites nod read, and what its AI calls cost. Never nod's thoughts. The case itself is kept, and nod, a program of its own, keeps its drafts and notes |
| The server, for each case and day | How often it was started, solved, lost on the wrong name, lost on time and given up. How often each later stop was reached, each rank was earned and the thief was caught before the handover. In a case with a liar, how often players caught the liar, accused an honest witness or could not tell. How often Vesper mode was started, and Vesper caught. Each is a separate total. If a case is played only once on a day, that day's totals show how that chase went, but not who played. Plays on a device of the owner are left out, here and in the next row |
| The server, for each time a case page is opened or a chase is started | The case, which of the two it was, and the time in UTC, to the minute. Nothing links two of these. At most 500 for each case and day, both together. A private case may have had one player, so the times can show when that person played |
| Sentry, once it is switched on, for an error on the server | The type of the error and where in the code it was, the time, the version of the game, the stage of the case and the first 8 characters of its id. Never the error's own words, the whole id or anything about a visitor |

The offline file sends nothing. Cases, totals and the times of opening and starting have no end date. The stages, the websites and the costs of nod's calls stay only for the latest 200 orders. Once the daily backup is on, a deleted case stays in it for up to 30 days. What Cloudflare, Fly.io and the AI companies get, and how to have a case deleted, is on the [privacy page](https://onthefly.cc/privacy).

## Limits

- **Three cases** are written at a time, and ten more can wait.
- **100 orders a day** for the whole site, counted from midnight to midnight UTC. One connection can order five of them, so people who share a connection share those five. A device that the owner added has the Chief's badge, which the order page shows, and only the limit of 100. Cloudflare checks that a person sends the order. An order that is refused does not count. One that fails later does.
- **Too many requests.** A connection that asks for far more in a minute than a player needs has to wait until the next minute.
- **Money.** An attempt cost about 42 cents of AI on average, over 12 attempts up to 27 December 2026.[^cost] Since our code builds the route, a test order costs 13 to 18 cents for the world and about 32 inside Berlin or Mumbai, without pictures ([the tests](experiments.md#do-whole-stories-survive-when-code-builds-the-route)). Spending caps stop new cases when the AI money runs out, and finished cases stay playable. The limit at Fly is different: it takes the whole game offline.
- **Some attempts fail.** Before our code built the route, 26 of 48 live orders gave a playable case, up to 29 December 2026.[^record] Since then, 34 of 35 test orders for the world and the continents did, and for Berlin and Mumbai 7 of 11 in a first test and 20 of 20 after it was mended. Of live orders only the first two are on record here, and both became a case. That is too few to say how often it works for players.
- **Some orders try new instructions for nod.** While a trial runs, every second order in which nod builds the route gets a new version of its instructions, to see whether the drafts get better. Today that is only "Earth and space". The checks are the same, but such an order may fail more often.
- **Fair is not the same as good.** The checks catch unfair cases. They do not catch flat or clumsy ones, an untrue fact, or a wrong route that would fit in real life and not only on the board.
- **The answer is in the page.** Someone who reads the data in the browser's tools can find it. That is accepted.

## What is partial, planned and not planned

Everything above is built and live.

**Partial**

- **Phones, keyboards and reduced motion.** Automatic tests in Chromium and WebKit cover phone widths, reduced motion and some use of the keyboard. No real phone, Safari, Firefox or screen reader has been tried.
- **Running on a Fly Sprite.** Cases are written and played there, and tests cover a restart of the game. A restart of the whole Sprite has not been tested.
- **Quality without a person.** A person still has to read a case before it becomes public. The proposed bar is three cases in a row that a person would publish without edits. If the current model cannot reach it, nod gets a stronger one.

**Planned**

- [At least three in four attempts playable](https://github.com/darth-dodo/on-the-fly/issues/17)
- [Watching three new players try the game](https://github.com/darth-dodo/on-the-fly/issues/22)

More ideas are in the [open issues](https://github.com/darth-dodo/on-the-fly/issues). None of them is a promise.

**Not planned**

Accounts, leaderboards, multiplayer, saved chases, translations, a case editor, or nod chatting with the player during a chase.

[^record]: `game/records.py` on the live server, read on 29 December 2026. The record starts on 27 December 2026.
[^waits]: The same record, read on 1 January 2027 at 16:54 in Berlin, for the orders since 30 December 2026.
[^cost]: Noted in the former `SPEC.md` on 27 December 2026 (#16), from an earlier 12 attempts. 2 of those passed.
