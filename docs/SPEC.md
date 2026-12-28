# On the Fly: product and engineering spec

Status: draft, 27 December 2026. Target: Fly.io Hack-mas 2026, which closes Saturday 2 January 2027 at 09:00 Berlin time.

Each requirement is marked **Built** (works and was tested on a Mac), **Partial** or **Planned**. The game is live at https://onthefly.cc, on a Fly Sprite, and one new case has been written there from start to finish. This file contains no spoilers.

# Part 1: Product

## What it is

A browser detective game. You chase a thief from place to place by questioning witnesses, working out where the thief went next, and naming the right suspect before time runs out. Press **Have nod write a new one** and nod, n8n's open source personal agent, researches and writes a fresh one while you wait. **Surprise me** orders one in a single click.

It exists for fun. It should take about ten minutes to play, need no instructions beyond the briefing, and leave you knowing a few things you did not know before.

## Who it is for

- **Players**: curious adults who like a light puzzle. They need no special geography knowledge.
- **Hack-mas judges**: they need to see quickly that an agent does real work and that a Sprite makes it possible.

## How a case plays

The home page is short. It says what the game is and offers one case at a time: a big picture of its city, which changes every four seconds, and not while the tab is hidden. "How it works" is a page of its own (`/how`), so its pictures load only for those who want them. It shows how a case is made and tells one real rejected case in four steps: an unfair clue, the objection of the second AI, nod's repair, and why the case was thrown away anyway. "All mysteries" lists the public cases, with the best rank of each solved one and how many are solved. Above them, "Your cases" lists what this browser ordered, with its state. These pages and the story page share a light and a dark mode, and their footer links to nod, n8n, Hack-mas and the code.

When a case this browser saw waiting or being written is finished, a bar under the header says so once: "Play" when it is ready, "Try again" when it failed. It stays until the player opens the case, tries again or closes it, also if the case finished while they were away. It never shows during a chase: it waits for the ending or the next page. "All mysteries" has no bar, because "Your cases" already shows the state there. The game asks the server every five seconds, and only while a case is waiting or being written. "Try again" opens the form with the same four choices and orders nothing by itself.

The story page (`/story`) orders a case in two ways. "Surprise me" orders at once: the browser picks the place and the mood at random, and leaves the theft and the subject of the clues open. Under it, "Or choose" asks for place, theft, subject and mood, each with an answer already selected. When the day's cases are used up, nod is out of credit or it cannot be reached, both buttons are off and the page says why. The second half of a double click never orders. If the answer to an order is lost, the page says that nod may already be writing the case: a second order would cost a second time.

After an order the same page follows the case: its place in the queue, then the four stages, a remark from nod that changes every 20 seconds, and what nod is doing. The remarks are ours and never about the case itself. Screen readers announce the stages, not the remarks. Its thoughts spoil the case, so they stay closed until the player opens them. A ready case has "Take the case" and a button that copies its link. A failed one says why and has "Try again", or a link to the finished cases when the credit is gone.

1. The briefing gives the theft, the time of a meeting, the deadline and three rules. **Beat the buyer:** the thief meets a buyer at a fixed time. In time, the player catches both. Late, only the buyer gets away: the chase goes on until the deadline, and the case can still be won.
2. Each of the first four stops has three witnesses. Two know something about the next stop, one saw something about the thief, and the card says which. At the last stop there is no way left to know, so the others there have "Local gossip". Each question costs time. The clock counts down to the buyer, and a choice that would miss the buyer says so. Once the buyer is gone it shows the time to the deadline. In the last 24 hours before the deadline and the last 12 before the meeting, (two hours and one hour in a chase inside one city), the clock turns red and the music gets faster.
3. Three routes lead out. Both place clues fit exactly one of them. A wrong turn costs the trip there and back. The trip fills the page with a picture for 2.6 seconds, the same for a right and a wrong turn: above the clouds, or in a taxi inside one city, by day or by night. "Skip" ends it, and with less motion it is left out.
4. The notebook keeps every clue. After the first clue about the thief it says that a player who is sure can skip the others who saw the thief. Not in a liar or late answer case, where that is bad advice, and not once the buyer is gone. The suspect files list five suspects with four traits each. New cases take five from a cast of 20.
5. New cases have a twist about the thief, and the briefing and the suspect files say which. Cases from before have none.
   - **The late answer**: at least two suspects fit until the last stop.
   - **The liar**: exactly one witness lies about the thief. Nobody lies about places.
   - **The classic**: everyone tells the truth, and four stops are enough.
6. At the fifth stop, the player names a suspect on the warrant and makes the arrest.
7. The ending is a win, a wrong warrant or a missed deadline. It shows the facts behind the clues, with sources, for the legs already solved. In a liar case the game first asks "Who lied to you?", with everyone who told the player something about the thief, and "I can't tell". The answer never changes who wins, and it is not asked when nobody was questioned about the thief or time ran out. After an arrest, right or wrong, the ending says if the player caught the liar and shows the lie crossed out. After a win it also says who lied and what the thief's file says. After a wrong warrant it names the liar but not the thief, so the case can be played again. After a missed deadline it does neither. A solved case earns a rank: detective, sharp detective when the player was there before the buyer, and chief inspector when there was also no wrong turn and the liar, if there is one, was caught. The ending says what the next rank needs. The browser keeps the best rank of each case in `localStorage`, never the server. "Next case" goes on to a listed case not yet solved in this browser, and is the main button after a win. After a loss that is "Play again". "Share" sends the result and a link to the case, and never names the thief. The offline file has no address, so it has no Share button. "Your posters" offers one poster for each stop the player reached, after every ending and in the offline file too. The browser draws it from the picture of the stop, so nothing is sent anywhere. A phone opens its share menu with the file, where the browser can do that. Every other browser downloads it. A stop without a picture has no poster, and a stop the player did not reach is not mentioned.

A chase can cross the world in hours, or one city in minutes. The 1973 Bombay case uses the second form.

## Requirements

| # | Requirement | State |
|---|---|---|
| P1 | A case can be won, lost on time, or lost on the wrong warrant | Built |
| P2 | Every case is solvable from its clues, and code enforces the rules in Part 2 | Built |
| P3 | A player can start a new case and see what stage it has reached | Built |
| P4 | New cases avoid the stolen objects of earlier ones and the last thief. A place may come back, but never twice in one case | Built |
| P5 | A case can follow a theme, such as India or 1973 Bombay | Done: the player picks a place, a theft, a subject for the clues and a mood on `/story`, or presses "Surprise me" |
| P6 | Each place has its own picture, shared by the cases set there. If one fails, the case still plays | Built |
| P7 | Works on a phone at 375 px, by keyboard, and with reduced motion | Partial: 375 px layout checked in Chrome only |
| P8 | The game can be shared as one file that works offline | Built |
| P9 | Generated cases are good enough to publish without a person editing them | **Not met**, see below |
| P10 | The game and nod run on a Fly Sprite | Partial: a case has been written and painted there, and tests cover a restart of the game, but not of the whole Sprite |
| P11 | A shared link shows a title, a text and a picture | Built |

### Content rules

- Places and facts must be true for the setting, including the period and the season.
- Witnesses are ordinary people with dry humour. No jokes at a culture's expense, no real named people, no poverty as scenery.
- The gang and all writing are original. The game does not use names, characters or phrases from other detective games.

### P9: the open quality problem

| Case | Writer model | What happened |
|---|---|---|
| Silent Nightingale | Sonnet | Clues kept. Travel times rebalanced, a step the server now does itself |
| Glass Astrolabe | Haiku | Accepted after one repair by nod. Briefing and endings then rewritten by hand |
| Blue Peacock Lantern | Haiku | Rejected twice. One clue replaced and about half the witness lines rewritten |
| Starlight Lamp (1973 Bombay) | Haiku | Accepted, but routes did not name places, fruit was out of season and one picture was wrong. Mostly rewritten |

The checks catch unfair cases. They do not catch flat, clumsy or anachronistic ones. Two later attempts on the Sprite, also with Haiku, are not in the table: one was rejected on both drafts, and one was accepted after a repair but has not been read for quality. Four cases is a small sample, but none was publishable untouched. The brief was tightened after each one, and those changes have not been tested.

**Proposed bar:** three cases in a row that a person would publish with no edits. If Haiku cannot reach it, move nod to Sonnet and keep the cheap pictures.

## Not doing

Accounts, leaderboards, multiplayer, saved progress, translations, a case editor, or nod chatting with the player during a chase.

## Done means

1. A judge opens a link and wins or loses a case without help.
2. A new case is written on the Sprite, passes the checks and can be played.
3. The entry has a code link, a demo, a short description and a post tagging @flydotio.
4. nod and n8n are credited in the game and the repo.

# Part 2: Engineering

## Shape

[ARCHITECTURE.md](ARCHITECTURE.md) explains how the parts work together, with diagrams.

```
Browser                Fly Sprite "on-the-fly"                         Outside
index.html  --HTTP-->  server.py ---------message------> nod ---------> public web pages
game.js                  |   ^                            |
                         |   +---case-<id>.json-----------+
                         |                                +--+
                         +--> check_case.py (rules)          |
                         +--> solver AI --------------------+|
                         +--> make_art.py ------------------++--> OpenRouter connector
                         +--> cases/<id>.json
```

On the Sprite, nod reaches the connector through a small bridge, `scripts/nod_gateway.py`.

nod is the writer. It never runs game code, and the server never runs anything nod wrote: a case is parsed as JSON and checked. The page plays cases with no AI involved.

## Files

| Path | Job |
|---|---|
| `game/index.html`, `game.js` | The game. Rules are pure functions on `globalThis.Game`, screens sit below them |
| `game/score.js` | The optional background score: a bass, vibraphone and brushes trio, synthesised in the browser with a small room echo. The tune is 16 bars long and gets busier as time runs out. Off until the player turns it on |
| `game/story.html`, `story.js` | The page for ordering a case and watching it being written |
| `game/server.py` | Static files, the API and the case pipeline. For the address of a case it also fills the preview that other sites show for a link: the title, the briefing and the picture of the first stop, never anything later. Pages name their scripts with the version, so a browser that kept an old script never runs it with a new page. No packages, only Python |
| `game/error.html`, `error.js` | What a browser gets for a wrong address (404) or a failure (500). `server.py` fills in the words. Scripts, pictures and the API get their errors as JSON. A hidden, a deleted and an unknown case look the same. `/lisbon/` and `/Lisbon` lead to `/lisbon` |
| `game/voice.py` | What nod says at each stage, in each mood. Fixed lines written by us, not by nod |
| `game/brief.txt` | Instructions sent to nod |
| `themes/*.json` | `brief` is text for nod. `set` holds fields the server forces onto the case. `wrongScene` describes the wrong-turn picture. Players can pick `mumbai` and `berlin`. `india` and `bombay-1973` are kept from earlier cases and are not offered |
| `game/check_case.py` | 12 rule checks for any case, with the proof of its twist |
| `game/cast.py` | The 20 suspects: name, home city, four traits and a line about each. Their portraits are `assets/thief-<id>.jpg` |
| `game/twists.py` | Picks five suspects, the thief and the twist, and plans which trait each person witness talks about |
| `game/make_art.py` | Pictures, with a $5 lifetime cap. Each place also gets a `card-` copy, 640 pixels wide, for the list of mysteries. Without one, the server sends the full picture |
| `game/cases/` | Generated cases |
| `game/publish.py` | Makes a finished private case public or private again, at once and without a deploy, by changing `who` in its file. It refuses drafts, hidden cases and the first cases, which have no order. A case that is also in the repo becomes public again with the next deploy |
| `game/hide.py` | Takes a case off the site or brings it back, at once and without a deploy. Hidden ids are kept in `game/cases/cases.db`, a SQLite file on the Sprite only, so deploys never touch it. nod still sees the stolen objects of hidden cases, so it does not repeat them. The offline game has every case in the repo |
| `game/clean.py` | Shows what is stale on the server: cases, failed drafts, unused pictures, folders of nod's finished tasks and old trials. With `--delete` and one name it deletes that for good. It refuses a case nod is still writing, and never prints an id. A picture that another case, the code or the repo uses stays. Cost, result and plays of a deleted case stay in the records, without its texts. The skill `clean-up` runs it and asks for a yes first |
| `game/records.py` | How often each case was started, solved, lost on the wrong name and lost on time: one number per case, day and word, nothing about the player. The report puts private cases together in one line. Also every attempt at a new case, with what was unfair, in `game/cases/attempts.db`. Run it to see how many passed and why the others failed, and for the last ten how long each stage took and how often nod turned to a search or a page. A case is shown as its starting place and the first 8 characters of its id, as in the server's log. It also picks the advice each new brief starts with: up to three problems that came back most in the last 20 attempts, always in our own words, because a draft belongs to a private case and holds text from web pages. It stores nothing about the visitor |
| `scripts/bundle.py` | Builds the single-file game |
| `run-nod.sh`, `run-game.sh` | Start both on a Mac |
| `scripts/deploy.sh`, `install_release.sh`, `check_site.sh` | Put a commit on the Sprite, check the public site, and go back if either is unhealthy. Stories do not hold it up |
| `.github/workflows/watch.yml` | Runs `check_site.sh` once a day from GitHub. A failed run is the alarm |
| `scripts/nod_gateway.py` | Lets nod's server container use the connector, which only the Sprite itself can reach. Notes the model, time, tokens and cost of each call for `game/records.py`, never its text |
| `scripts/nod-sprite.compose.yaml` | Added to nod's self-host compose file. Puts nod's workspace in a folder the game can read |

## Case format

`check_case.py` and `brief.txt` are the authority. In short: `title`, `stolen`, `briefing`, `startHour`, `startDay`, `hoursAllowed` (128), `thief`, five `suspects`, five `cities` and three endings.

- A city has `arrival`, `scene`, three `witnesses`, three `flights` (none at the last stop) and `learned` facts with https sources.
- A decoy flight's `hours` cover both ways. The page shows half, so the right route does not stand out.
- Optional, for a chase inside one city: `unitMinutes` (one time unit in minutes, 5 inside a city), `words` (labels such as "Taxis and trains"), `setting` (told to the solver) and `hint` on each flight. Only a theme can set the first three. Anything nod writes there is dropped.
- `note`: one or two sentences from nod, shown on the end screen. It is about the research only. It is dropped if it is too long, talks about the puzzle (clues, witnesses, suspects, the thief, decoys) or names the thief, a trait, a stop or a route option.
- `twist`: `classic`, `late` or `liar`, and `lie` on the one witness who lies: the false value. Only the server sets them. Anything nod writes there is dropped.
- `suspects`: in new cases the server adds them from `game/cast.py`. nod is told their traits and leaves them out of its file.
- `order`: the place, theft, subject and mood the player picked, and `who` can play: `public` or `link`.

## Pipeline

Three cases at a time, and up to ten more wait in a queue. A worldwide case must use at least three countries, and nod is asked for four. nod gives each case a task of its own, and its tasks run side by side. Its chat merges messages that arrive together, so briefs are handed over one at a time under a file lock. Every change to the queue is saved in `game/cases/queue`. After a restart, such as a deploy, the game picks up the cases nod is still writing without sending their briefs again, and the rest keep their place. A case that has passed every check is saved before it is painted, so it is never judged twice. Two cases written together may use the same places. The slowest recorded run took about six minutes.

1. **Plan**: pick five of the 20 suspects, a twist and a thief. At most three of the five were in the case before. Mumbai and Berlin get at least three locals. Each of the five could be the thief in all three twists, and for at least four a late answer works with two different traits in the first four clues, so that twist hardly narrows it down. The thief is never the last one, and whoever has been guilty least often is more likely. "Before" means the saved cases and those being written. Then pick a fair set of five person clues, one for each stop, at random among those with at least three different traits, or the most there can be. If the twist is impossible with these suspects, another one takes its place. The plan is saved with the job, so it stays the same after a repair or a restart. `/api/job` leaves it out.
2. **Write**: send nod the brief with the plan, the theme, the player's choices and the objects already stolen. Places may come back in another case, but never twice in one. If nod stops without saving the file, it is told to carry on, at most twice. Limit: 15 minutes.
3. **Read** the saved file. Links are skipped and files over 200 KB ignored.
4. **Tidy and balance**: put harmless slips right in code (a hyphen in an id, "pickles" where the field name "food" belongs), then set travel times as near to nod's as the time rules allow.
5. **Check** the 12 rules in code, and that each person clue says what the plan says.
6. **Solve**: a model from another company judges every route against every clue without seeing the answer. This runs even if step 5 found problems, so nod hears about both together.
7. **Repair**: if step 4, 5 or 6 finds problems, nod gets the full list, at most twice. Each repaired draft goes through steps 4 to 6 again, and a third unfair draft throws the case away.
8. **Paint** the stops, then **save**. A picture failure does not lose the case.

The solver is skipped when no fair travel times exist or the JSON has the wrong shape. If the solver cannot be reached, a draft that also broke a rule still goes to repair. Otherwise the run fails, so an unsolved case is never saved.

Sending nod the rule and solver problems together is new. It has a unit test but has not been tried in a live run.

### Fairness rules

- Both place clues fit the right route, and never both fit a decoy.
- No clue names the next stop, its country or any route option.
- The person clues of the first four stops leave one suspect together, but no single one does. This is the classic, and the rule for cases without a twist.
- Late answer: at least two suspects fit the clues of the first four stops, and exactly one fits all of them.
- Liar: no suspect fits every person clue, and only the thief fits all but one. So there is one possible thief and one possible liar. The false value belongs to another suspect.
- With a late answer or a liar, a person clue mentions one trait only, and the other witnesses mention none. The texts around the case never repeat the false value.
- In a classic, no witness mentions a trait the thief does not have.
- In every case with a twist, a hair clue speaks of hair, and nod's texts never say who lies or tells the truth. The brief lists the words the rule rejects (`LIE_WORDS`).
- After asking every witness, the player can still win after the two longest wrong turns, and loses after the four shortest.
- The meeting with the buyer is never written by nod. The page works it out: the right route, every witness who saw the thief, and 80% of the time for the others, rounded down. So it can always be reached, and never after asking everyone.
- The right route is never the shortest one.

## API

| Call | Result |
|---|---|
| `GET /api/cases` | All generated cases in the repo that are not hidden, including answers. Reading ahead in the browser tools is accepted |
| `GET /api/job` | `running` or `idle`, how many cases are being `writing` and `waiting`, and `again`: when orders are possible again once the day's 30 are used up, in milliseconds, otherwise null. Orders then get `429` with the same `again` |
| `GET /api/job/<id>` | One case: `queued` with how many are `ahead`, `running` with a step, `done` with a title, or `failed` with a reason (`unfair`, `credit` or `error`). With what nod says. `404` for an unknown or hidden id |
| `GET /api/credit` | `{"outOfCredit"}`: true when less than $0.50 of OpenRouter credit, or of the key's monthly limit, is left. Read at most once a minute. Orders then get `503`. False when the balance cannot be read |
| `GET /api/live/<id>` | Server-sent events while that case is being written: `{"doing"}` and `{"thinking"}`, from the first line on. `204` when it is not running or 50 people are watching |
| `GET /health` | `200` and the live commit when the server is up |
| `GET /api/case/<id>` | One case by its UUID, private ones included. `404` for an unknown or hidden id |
| `POST /api/play` | Needs `X-New-Case: 1` and `{"case", "what"}`, where `what` is `started`, `won`, `wrongWarrant` or `timeout`. Adds one to a counter. `204`, `400` for an unknown case or word, `403` no header. The game does not wait for it, and the offline file never sends it |
| `POST /api/new` | Needs `X-New-Case: 1` and `{"place", "loot", "subject", "mood"}` from the fixed lists. The case is always private. `202` in the queue, `400` not on the lists, `409` queue full, `403` no header |

## Settings

`NOD_URL`, `NOD_DATA_ROOT`, `OPENROUTER_BASE_URL`, `OPENROUTER_API_KEY` (optional), `SOLVER_MODEL`, `IMAGE_MODEL`, `PORT` (8080), `HOST` (127.0.0.1).

On the Sprite, `OPENROUTER_BASE_URL` is the connector's gateway address plus `/v1`, `OPENROUTER_API_KEY` is set but empty and `NOD_DATA_ROOT` is `/home/sprite/nod-data`. The key must be set, even if empty, or `make_art.py` looks for one in a file.

`scripts/nod_gateway.py` has its own settings: `CONNECTOR_URL` (required, without `/v1`), `BIND` (172.21.0.1) and `PORT` (4311).

nod ignores a changed `LLM_MODEL` after its first start. Change its model in the app or with `PUT /api/models/selection`.

## Models and cost

| Job | Model | Cost |
|---|---|---|
| Writing | `anthropic/claude-haiku-5.5` | About 40 cents an attempt |
| Solving | `openai/gpt-6-luna` | Under 1 cent |
| Pictures | `meta/muse-image-2` | 1 cent each, 5 or 6 a case |

An attempt has cost about 42 cents of AI on average (12 attempts in December 2026). Only 2 of them passed, so a playable case cost about $2.49. The one written on Sonnet cost 58 cents before pictures. Limits: $50 a month on the OpenRouter key behind the connector, $5 in total for pictures, and $5 a month of Fly usage on the Sprite. nod has no limit of its own there: it does not know the price of this model and counts its spending as $0.

## Security

- No AI provider key is stored in the repo or on the Sprite. nod's own generated passwords are in a private file on the Sprite, and its login token is copied to another, `/home/sprite/nod-data/access-key`, so the game can sign in to nod. On a Mac, keys are read from a neighbouring project at launch. On the Sprite, the connector adds them. It works only for Sprites whose names start with `on-the-fly`.
- The bridge accepts only nod's outbound network and plain `/v1/` paths. In a test on the Sprite, nod's server container could use it, the browser container got a 403 and the workspace container was refused.
- nod reads the open web, so its output is treated as untrusted. It is parsed, checked, size limited and shown as text, never as HTML.
- Every ordered case is private, which means unlisted, not locked: anyone with the link can play it, and can read nod's thoughts while it is written. Its address goes only to the browser that ordered it, and `/api/job` never mentions it. To make a good one of your own public, run `game/publish.py <id>` on the Sprite. To have it in the offline game too, add its file to `game/cases/` in the repo with `"who": "public"`.
- Players choose from fixed lists, never free text, so a stranger cannot write instructions for nod.
- Pages carry a content security policy: they load only their own files.
- Every address with a case id gets `X-Robots-Tag: noindex`, whether or not the case exists, so a private case that is linked somewhere does not end up in a search engine.
- `robots.txt` asks bots that collect pages to train AI to stay away, and every bot to leave `/api/` alone. Search engines, link previews and assistants that open a page for a person are welcome, and `llms.txt` tells those assistants what the game is. This is a request, not a lock: real blocking is a switch in the Cloudflare dashboard.
- nod has no accounts connected, and the brief tells it not to sign in, post or contact anyone.
- `X-New-Case` stops other websites from starting a case. It does not stop a visitor. The site is public, so public use is held back by the queue (three cases at a time, ten waiting), 30 orders a day for the whole site, and the spending limits.
- nod's own page must never be public. Only the game's port is.

## Running on the Sprite

The Sprite is `on-the-fly`, with 8 CPUs and 8 GB of memory. State on 27 December 2026:

- **Game**: Sprite service `http`, running `python3 server.py` on port 8080. Public at https://on-the-fly-canvf.sprites.app.
- **Address**: https://onthefly.cc is a Cloudflare Worker (`cloudflare/`) that passes each request on to the address above, because Sprites have no custom domains. The free plan allows 100,000 requests a day. The old address still works and is not redirected: a browser keeps ranks and private cases for each address apart. Deploys and their checks use the old address, so they do not depend on Cloudflare. When the Sprite does not answer, or something in front of it answers 502, 503, 504 or 520 to 530, the Worker shows a browser its own page (`cloudflare/page.mjs`), with that status and a button to try again.
- **Bridge**: Sprite service `nod-gateway`, running `scripts/nod_gateway.py`. nod uses it as an OpenAI compatible endpoint with `anthropic/claude-haiku-5.5`.
- **nod**: its self-host compose file plus `scripts/nod-sprite.compose.yaml`. All six containers run, using about 470 MB together when idle.
- **Pictures**: ffmpeg is installed for `make_art.py`.

Two cases have been attempted there. The first ran for about four minutes and cost about 8 cents. nod, the bridge, the shared folder, the rule checks and the solver all worked, and the Sprite stayed awake. The case was rejected: the first draft broke a coded rule, and the second had a decoy that fit both place clues. The pipeline change above is the response to that run. The second, started by a visitor before that change went live, passed after one repair and got all five pictures.

Settled: the game reads nod's files through a shared folder, and `server.py` asks the Sprite to stay awake for up to an hour while a case is written.

Left to do:

1. Restart the Sprite and confirm that nod, the bridge, the game and the saved cases come back.

Still unknown:

- **Memory.** About 7.0 of 8 GB was in use after each run. Whether that is enough room for repeated runs is not known.

## Tests

Run `make check`: linting (Ruff and Bandit for mistakes and security in Python, mypy for types, ESLint for JavaScript, html-validate for the pages, ShellCheck, and actionlint and zizmor for the workflows), Python tests for the rule checks, server, bridge, and deploy, and JavaScript tests for the game and its score. Run `make browser` to play a built-in case from start to finish in Chromium and WebKit, on the server and in the offline file, and to order pretend cases on the story page. Those tests fail on any console error, failed request or request to another site. Run `make secrets` to search the branch and its history for keys. GitHub runs all of these on every pull request. Check one case with `python3 game/check_case.py <file>`.

Known gaps: WebKit stands in for Safari, which has not been tried itself. No Firefox, real phone or screen reader check, and the Glass Astrolabe fails one newer rule because it uses the same decoy twice.

## Plan

| When | What |
|---|---|
| 27 to 28 December | nod and the game on the Sprite (done), first case completed there (done), restart test (open) |
| 29 December | Quality: test the tightened brief, choose Haiku or Sonnet |
| 30 December | Phone, keyboard and other browser checks |
| 31 December | Demo, description, credits and code link |
| 1 January | Submit, with a day to spare |

## Decisions made

- The site is public.
- The server is Python with no packages. The game in the browser stays JavaScript.
- Players pick a place, a theft, a subject and a mood from fixed lists. Free text would let strangers write instructions for nod.
- Visitors can generate a case. Three cases are written at a time, ten more can wait, and the whole site takes 30 orders a day (midnight to midnight UTC). At about 42 cents each that is $12.60, so four busy days can still use up the month's $50. Then the spending caps stop the rest. Finished cases are always playable.

## Decisions needed

1. **Haiku or Sonnet for writing?** Recommendation: test the tightened brief on Haiku first, then decide against the P9 bar.
