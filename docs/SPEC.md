# On the Fly: product and engineering spec

Status: draft, 27 December 2026. Target: Fly.io Hack-mas 2026, which closes Saturday 2 January 2027 at 09:00 Berlin time.

Each requirement is marked **Built** (works and was tested on a Mac), **Partial** or **Planned**. Nothing here has run end to end on a Sprite yet. This file contains no spoilers.

# Part 1: Product

## What it is

A browser detective game. You chase a thief from place to place by questioning witnesses, working out where the thief went next, and naming the right suspect before time runs out. Press **New case** and nod, n8n's open source personal agent, researches and writes a fresh one while you wait.

It exists for fun. It should take about ten minutes to play, need no instructions beyond the title screen, and leave you knowing a few things you did not know before.

## Who it is for

- **Players**: curious adults who like a light puzzle. They need no special geography knowledge.
- **Hack-mas judges**: they need to see quickly that an agent does real work and that a Sprite makes it possible.

## How a case plays

1. The title screen gives the theft, the deadline and three rules.
2. Each of the first four stops has three witnesses. Two know something about the next stop, one saw something about the thief. Each question costs time.
3. Three routes lead out. Both place clues fit exactly one of them. A wrong turn costs the trip there and back.
4. The notebook keeps every clue. The suspect files list five gang members with four traits each.
5. At the fifth stop, the player names a suspect on the warrant and makes the arrest.
6. The ending is a win, a wrong warrant or a missed deadline. It shows the facts behind the clues, with sources, for the legs already solved.

A chase can cross the world in hours, or one city in minutes. The 1973 Bombay case uses the second form.

## Requirements

| # | Requirement | State |
|---|---|---|
| P1 | A case can be won, lost on time, or lost on the wrong warrant | Built |
| P2 | Every case is solvable from its clues, and code enforces the rules in Part 2 | Built |
| P3 | A player can start a new case and see what stage it has reached | Built |
| P4 | New cases avoid the places and stolen objects of earlier ones, and the last thief | Built |
| P5 | A case can follow a theme, such as India or 1973 Bombay | Partial: set by the person running the server, not by the player |
| P6 | Each case has its own pictures. If one fails, the case still plays | Built |
| P7 | Works on a phone at 375 px, by keyboard, and with reduced motion | Partial: 375 px layout checked in Chrome only |
| P8 | The game can be shared as one file that works offline | Built |
| P9 | Generated cases are good enough to publish without a person editing them | **Not met**, see below |
| P10 | The game and nod run on a Fly Sprite | Planned |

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

The checks catch unfair cases. They do not catch flat, clumsy or anachronistic ones. Four cases is a small sample, but none was publishable untouched. The brief was tightened after each one, and those changes have not been tested.

**Proposed bar:** three cases in a row that a person would publish with no edits. If Haiku cannot reach it, move nod to Sonnet and keep the cheap pictures.

## Not doing

Accounts, leaderboards, multiplayer, sound, saved progress, translations, a case editor, or nod chatting with the player during a chase.

## Done means

1. A judge opens a link and wins or loses a case without help.
2. A new case is written on the Sprite, passes the checks and can be played.
3. The entry has a code link, a demo, a short description and a post tagging @flydotio.
4. nod and n8n are credited in the game and the repo.

# Part 2: Engineering

## Shape

```
Browser                Fly Sprite "on-the-fly"                         Outside
index.html  --HTTP-->  server.mjs --------message------> nod ---------> public web pages
game.js                  |   ^                            |
                         |   +---case-<id>.json-----------+
                         |                                +--+
                         +--> check_case.mjs (rules)         |
                         +--> solver AI --------------------+|
                         +--> make_art.py ------------------++--> OpenRouter connector
                         +--> cases/<id>.json
```

nod is the writer. It never runs game code, and the server never runs anything nod wrote: a case is parsed as JSON and checked. The page plays cases with no AI involved.

## Files

| Path | Job |
|---|---|
| `prototype/index.html`, `game.js` | The game. Rules are pure functions on `globalThis.Game`, screens sit below them |
| `prototype/server.mjs` | Static files, the API and the case pipeline. No packages, only Node |
| `prototype/brief.txt` | Instructions sent to nod |
| `themes/*.json` | `brief` is text for nod. `set` holds fields the server forces onto the case. `wrongScene` describes the wrong-turn picture |
| `prototype/check_case.mjs` | 12 rule checks for any case |
| `prototype/make_art.py` | Pictures, with a $5 lifetime cap |
| `prototype/cases/` | Generated cases |
| `scripts/bundle.py` | Builds the single-file game |
| `run-nod.sh`, `run-game.sh` | Start both on a Mac |

## Case format

`check_case.mjs` and `brief.txt` are the authority. In short: `title`, `stolen`, `briefing`, `startHour`, `startDay`, `hoursAllowed` (128), `thief`, five `suspects`, five `cities` and three endings.

- A city has `arrival`, `scene`, three `witnesses`, three `flights` (none at the last stop) and `learned` facts with https sources.
- A decoy flight's `hours` cover both ways. The page shows half, so the right route does not stand out.
- Optional, for a chase inside one city: `unitMinutes` (one time unit in minutes, 5 for Bombay), `words` (labels such as "Taxis and trains"), `setting` (told to the solver) and `hint` on each flight.

## Pipeline

One case at a time. The slowest recorded run took about six minutes.

1. **Pick** a random thief, never the last one.
2. **Write**: send nod the brief with the theme and everything already used. Limit: 15 minutes.
3. **Read** the saved file. Links are skipped and files over 200 KB ignored.
4. **Balance**: set travel times as near to nod's as the time rules allow.
5. **Check** the 12 rules in code.
6. **Solve**: a model from another company judges every route against every clue without seeing the answer.
7. **Repair**: if step 4, 5 or 6 fails, nod gets the list of problems once. A second failure throws the case away.
8. **Paint** the stops, then **save**. A picture failure does not lose the case.

### Fairness rules

- Both place clues fit the right route, and never both fit a decoy.
- No clue names the next stop, its country or any route option.
- The person clues leave one suspect together, but no single one does.
- After asking every witness, the player can still win after the two longest wrong turns, and loses after the four shortest.
- The right route is never the shortest one.

## API

| Call | Result |
|---|---|
| `GET /api/cases` | All generated cases, including answers. Reading ahead in the browser tools is accepted |
| `GET /api/job` | `idle`, `running` with a stage, `done` with an id, or `failed` with a message |
| `POST /api/new` | Needs `X-New-Case: 1`. `202` started, `409` already running, `429` daily limit, `403` no header |

## Settings

`NOD_URL`, `NOD_DATA_ROOT`, `OPENROUTER_BASE_URL`, `OPENROUTER_API_KEY` (optional), `SOLVER_MODEL`, `IMAGE_MODEL`, `CASE_THEME`, `CASES_PER_DAY` (3), `PORT` (8080), `HOST` (127.0.0.1).

nod ignores a changed `LLM_MODEL` after its first start. Change its model in the app or with `PUT /api/models/selection`.

## Models and cost

| Job | Model | Cost |
|---|---|---|
| Writing | `anthropic/claude-haiku-5.5` | About 5 to 15 cents a case |
| Solving | `openai/gpt-6-luna` | Under 1 cent |
| Pictures | `meta/muse-image-2` | 1 cent each, 5 or 6 a case |

A case costs roughly 10 to 20 cents. The one written on Sonnet cost 58 cents before pictures. Limits: $5 a month in nod, $5 in total for pictures, three cases a day, and $5 a month of Fly usage on the Sprite.

## Security

- No AI provider key is stored in the repo or on the Sprite. nod's own generated passwords are in a private file on the Sprite. On a Mac, keys are read from a neighbouring project at launch. On the Sprite, the connector adds them.
- nod reads the open web, so its output is treated as untrusted. It is parsed, checked, size limited and shown as text, never as HTML.
- nod has no accounts connected, and the brief tells it not to sign in, post or contact anyone.
- `X-New-Case` stops other websites from starting a case. It does not stop a visitor, so the daily limit is the only cap on public use.
- nod's own page must never be public. Only the game's port is.

## Running on the Sprite

Done: private Sprite created with 8 CPUs and 8 GB of memory, $5 limit set, Docker installed, commands confirmed to work inside a non-root container, and nod built and started with its self-host setup. All six containers run, using about 470 MB together when idle.

Left to do:

1. The owner adds the OpenRouter connector in the Fly dashboard, for this Sprite only.
2. Point nod, the solver and the pictures at the connector's address.
3. Start the game as a Sprite service and write one case there.
4. Restart the Sprite and confirm that nod, the game and the saved cases come back.
5. Decide on public access, then switch it on.

Unknowns to settle on the way:

- **Reading nod's files.** Self-hosted nod keeps its workspace in a Docker volume, which the server cannot read as an ordinary user. It needs a shared folder or nod's own API.
- **Pictures through the connector.** The script has only run with a real key.
- **Memory.** nod's default limits add up to more than 7 GB of the Sprite's 8 GB. They are ceilings, and idle use is far lower, but a working nod has not been measured there.
- **Idle pausing.** A Sprite pauses when idle. A four minute job with no open page may be paused partway.

If nod cannot run there, Claude Code, which is already on the Sprite, can write cases from the same brief. The checks stay the same.

## Tests

Run `node --test` in `prototype/`: 15 tests for the rules, clock, balancing, judging and API. Check a case with `node check_case.mjs cases/<id>.json`.

Known gaps: no automated browser test, no Safari, Firefox, real phone or screen reader check, and the Glass Astrolabe fails one newer rule because it uses the same decoy twice.

## Plan

| When | What |
|---|---|
| 27 to 28 December | nod and the game on the Sprite, first case written there |
| 29 December | Quality: test the tightened brief, choose Haiku or Sonnet |
| 30 December | Phone, keyboard and other browser checks. Limits for public use |
| 31 December | Demo, description, credits and code link |
| 1 January | Submit, with a day to spare |

## Decisions needed

1. **Can visitors press New case?** Recommendation: yes, with three cases a day shared by everyone and the finished cases always playable.
2. **Haiku or Sonnet for writing?** Recommendation: test the tightened brief on Haiku first, then decide against the P9 bar.
3. **Can players choose a theme?** Recommendation: a short fixed list after the Sprite works. Free text would let strangers write instructions for nod.
