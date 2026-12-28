# How On the Fly works

This is the map of the system: the parts, how they talk, and why they are built this way. It takes 10 to 15 minutes to read. What the game should do, its rules, API, settings and costs are in [SPEC.md](SPEC.md). Where the two disagree, trust the code. There are no spoilers here.

## In one minute

On the Fly is a detective game in the browser. You follow a thief through five places by reading clues. Each story is a **case**: one JSON file with the places, witnesses, routes and the answer.

There are two halves, and they only meet at that file:

- **Playing** is plain JavaScript in the browser. It uses no AI, so it is free, fast and works offline.
- **Writing** a new case is a pipeline on one small cloud machine. An AI agent researches and writes it, code checks it, a second AI tries to solve it, and a third AI paints it.

The main idea is that **nobody marks their own work**. The agent that writes a case never decides whether it is fair. Code and a model from another company do. A case that fails is thrown away, so most attempts never reach a player.

Words used below:

| Word | Meaning |
|---|---|
| nod | [n8n's open source personal agent](https://github.com/n8n-io/nod). It can search the web, open pages and save files. It writes the cases |
| Brief | The instructions sent to nod, built from `game/brief.txt` and the player's choices |
| Draft | A case nod has saved that has not passed the checks yet |
| Leg, decoy | A leg is the step from one place to the next. Each leg offers three routes: the right one and two decoys |
| Solver | The AI model that tests a draft without being told the answer |
| Sprite | A small Linux computer from Fly.io that keeps its disk and sleeps when idle |
| Worker | A few lines of code at Cloudflare that pass requests from `onthefly.cc` on to the Sprite (`cloudflare/worker.mjs`) |
| Connector | A Sprite feature that adds the OpenRouter key to requests, so the key is never on the machine |
| OpenRouter | One paid API in front of many AI models |

## 1. Who talks to whom

Look at the arrows out of the game server. The player only ever talks to that server. Everything that costs money goes to OpenRouter, and only nod reads the open web.

```mermaid
flowchart TB
    player["Player<br/>(browser)"]
    github["GitHub<br/>code, checks, deploys"]
    subgraph sprite["Sprite"]
        game["On the Fly<br/>game server and case pipeline"]
        nod["nod<br/>AI agent that writes cases"]
    end
    router["OpenRouter<br/>AI models, paid per use"]
    web["Public web<br/>pages nod reads for facts"]

    player -->|"plays, orders a case"| game
    github -->|"installs new versions,<br/>checks the site daily"| game
    game -->|"brief, repair requests"| nod
    nod -->|"finished JSON file"| game
    game -->|"solve and paint"| router
    nod -->|"think and write"| router
    nod -->|"search and read"| web
```

## 2. What runs where

Everything runs on one Sprite, because nod needs a real computer: it is six Docker containers, one of them a web browser. Putting the game next to it means they can share a folder instead of needing storage or a message service.

Look for the orange box, the one part that the internet can reach. nod's own page on port 4310 answers only inside the Sprite. The green boxes are nod's Docker containers. `server.py` and `nod_gateway.py` are Sprite services, named `http` and `nod-gateway`: the Sprite keeps them running.

```mermaid
flowchart TB
    subgraph sprite["Fly Sprite: on-the-fly"]
        server["server.py<br/>port 8080<br/>PUBLIC"]
        cases[("cases<br/>and queue")]
        hiddendb[("cases.db<br/>hidden cases")]
        attempts[("attempts.db")]
        hide["hide.py<br/>run by hand"]
        art["make_art.py<br/>paints a case"]
        shared[("shared folder")]
        bridge["nod_gateway.py<br/>port 4311<br/>the bridge"]
        nodserver["nod: server<br/>port 4310<br/>not public"]
        others["nod: 5 helpers,<br/>such as browser<br/>and workspace"]
    end
    connector["Connector<br/>adds the key"]
    router["OpenRouter"]

    server <--> cases
    hide -->|"writes"| hiddendb
    hiddendb -->|"read only"| server
    server --> attempts
    server --> art
    server -->|"messages, status"| nodserver
    nodserver --- others
    others -->|"nod saves its file"| shared
    shared -->|"server reads it"| server
    nodserver -->|"model calls"| bridge
    bridge --> connector
    server -->|"solver, credit"| connector
    art -->|"pictures"| connector
    connector --> router
    classDef public fill:#ffe0b3,stroke:#a85b00,color:#102a43
    class server public
    classDef docker fill:#d9f2ee,stroke:#1f7a6d,color:#102a43
    class nodserver,others docker
```

Two parts need explaining:

- **The bridge** (`scripts/nod_gateway.py`) exists because only the Sprite itself can reach the connector, and nod lives in containers. It passes on calls from nod's server container. It refuses nod's browser container, which opens untrusted pages and must not be able to spend money.
- **The shared folder** comes from `scripts/nod-sprite.compose.yaml`. It puts nod's workspace at a path on the Sprite, `nod-data/workspaces`, that `server.py` can read.

The server uses only Python's standard library. The cases and the queue are plain files. With one machine and at most 13 open orders, that is enough.

**Hidden cases** are in `game/cases/cases.db`, a small SQLite file that remembers which cases are off the site. SQLite comes with Python, so there is nothing to install. It has one table:

```sql
CREATE TABLE hidden (id TEXT PRIMARY KEY, since TEXT DEFAULT CURRENT_TIMESTAMP)
```

- **Only `hide.py` and `clean.py` write to it**, run by hand on the Sprite. `hide.py <id>` adds a row and `hide.py --show <id>` removes it. The case's own file is never touched, so hiding can always be undone. `clean.py --delete` adds a row and then removes the case. The row stays, so a deploy cannot bring back a case that is also in the repo.
- **`server.py` only reads it**, on each request for the case list, one case, its page or one job. That is why hiding works at once, without a restart or a deploy. A hidden case is missing from the list, and its own address answers "Not found".
- **It exists only on the Sprite.** It is not in the repo, and the offline game has every public case in the repo.
- **No file means nothing is hidden.** The server must never create it. A deploy tries the new version in `incoming/` and then copies that folder over the live one, so an empty database made during the trial would replace the real one.
- **nod still sees the stolen objects of hidden cases**, so it does not repeat them.

**Attempts** are in a second file, `game/cases/attempts.db`, so nothing that goes wrong there can bring a hidden case back. `server.py` writes to it through `records.py`: a row in `attempts` for each order, with the choices, start, end and result, and a row in `problems` for everything that was unfair in a draft, and a row in `steps` each time the case enters a stage or nod turns to something else, such as a search or a page on a named website. nod's thoughts are not saved, and only the last 200 attempts keep their steps. The bridge adds a row in `calls` for each of nod's AI calls: model, time, tokens and cost, never the text. It finds the case by the file name in the brief. That is a best guess when several cases are written at once, and a call by one of nod's helpers may not name a case at all: the report counts those apart. The bridge loads `records.py` when it starts, so a change to that file alone reaches it only after `sprite-env services restart nod-gateway`. Nothing about the visitor is stored. If a row cannot be saved, that is logged and the case goes on. `python3 game/records.py` prints a summary. It names a case by its starting place and the first 8 characters of its id, never by the whole id. Each new brief also starts from this record: `lessons()` counts what went wrong in at least two of the last 20 finished attempts and adds our fixed advice for the three most common problems. Nothing from a draft is ever copied into another brief.

**Plays** are in the same file, in the table `plays`: a number per case, day and word (`started`, `won`, `wrongWarrant`, `timeout`). There is no row per play, so nothing says who played or when. Anyone with a script can add to the numbers, so they are a hint and not proof.

**The daily limit** uses neither file. `full_until` counts the orders in the saved queue: 30 a day for the whole site (`PER_DAY`), from midnight to midnight UTC.

## 3. Ordering a case

This is what happens after a click on `/story`. Look for two things. The order is answered at once, long before the case exists. And the page then learns about progress in two separate ways.

```mermaid
sequenceDiagram
    participant B as Browser<br/>story.js
    participant S as server.py<br/>web thread
    participant W as server.py<br/>writer thread
    participant N as nod
    participant O as OpenRouter

    B->>S: POST /api/new with four choices
    S->>O: enough credit left?
    S-->>B: 202, queued, with the case id
    S->>W: make_case, when free
    par Progress, until the case ends
        loop every 3 seconds
            B->>S: GET /api/job/id
            S-->>B: status, step, nod's remark
        end
    and Live lines, while it is written
        B->>S: GET /api/live/id (stays open)
        N-->>S: /api/events, read by follow_nod
        S-->>B: "Reading example.org"
    and The work
        Note over W: pick suspects, thief,<br/>twist and person clues
        W->>N: POST /api/messages with the brief
        N->>O: research and write
        W->>N: GET /api/state every 4 s: done?
        Note over W: read the file,<br/>fix slips, set times,<br/>check 12 rules
        W->>O: solver: which routes fit the clues?
        opt problems found, at most twice
            W->>N: here is the list, fix it
            Note over W: check it all again
        end
        W->>O: make_art.py paints each stop
        Note over W: save the case,<br/>job is done
    end
    B->>S: GET /api/case/id or /api/cases
```

Why it works this way:

- **Fixed choices.** The player picks a place, a theft, a subject and a mood, or presses "Surprise me" and the browser picks. `start_case` accepts only values from its own lists, so a stranger cannot slip instructions to nod.
- **nod tells us little, so we poll.** `ask_nod` sends a message, then asks every four seconds whether a task that mentions this file is still working. If nod stops without saving, it is told to carry on, at most twice.
- **Code does what code is good at.** AI is poor at arithmetic, so `balance_hours` sets the travel times. `tidy` fixes harmless slips. nod's few repairs are then spent on clues, which only it can fix.
- **Code plans the person clues.** `twists.py` picks the suspects and a set of clues that is proved fair before nod starts, and nod only writes the sentences. `follow_plan` writes the plan into each draft, so the rules compare nod's sentences with our plan and not with its own idea of it. nod is told which clue is wrong on purpose, or it would put it right.
- **Rules and solver report together.** `problems_with` collects both lists, because nod gets only two repairs.
- **The live lines are decoration.** They pass through a narrow filter, `overheard`. If they fail, the case and the stages on the page carry on.

## 4. The life of a case

An order becomes a **job**: a small record of how far its case is. The job has a `status` (queued, running, done or failed), and while it is running, a `step`. Look for the loop between `check` and `repair`, and note that any step can fail.

```mermaid
stateDiagram-v2
    [*] --> queued: ordered
    queued --> research: a writer is free
    state running {
        research --> check: nod saved a draft
        check --> solve: shape and times are usable
        check --> repair: unusable
        solve --> repair: unfair, repairs left
        repair --> check: nod saved it again
        solve --> paint: fair, draft kept
    }
    paint --> done: pictures tried, case saved
    running --> failed
    done --> [*]
    failed --> [*]
```

A failed job gives one of three reasons: `unfair` (the third draft still had problems), `credit` (the OpenRouter money ran out) or `error` (anything else, such as nod taking over 15 minutes).

`change` saves every step to `game/cases/queue`, so a restart loses no orders. nod is a separate program and keeps writing while the game restarts. When the server starts, `carry_on` hands the running cases to the writers first, then the queued ones. `make_case` decides where to pick up:

| Found after the restart | What happens |
|---|---|
| `queued` | Keeps its place in the queue |
| `research` | Asks nod whether it already has this brief. Sends it only if not. The plan for the person clues is saved with the job, so it stays the same. A brief from a version without twists is finished without one |
| `check`, `solve` or `repair` | Waits for nod, reads its latest file and checks it again. The repair count starts again |
| `cases/draft-<id>.json` exists | It passed every check, so it goes straight to painting |
| `cases/<id>.json` exists | It is finished, so the job is marked done |

## 5. The data

A case is the contract between the two halves. nod writes most of it, and the server adds or overwrites the rest. A `?` marks a field that can be missing. Look at `City`: nearly everything a player sees hangs from it.

```mermaid
classDiagram
    direction TB
    class Case {
        id? : uuid, older ones a number
        title, stolen, briefing : text
        startHour, startDay : 9, Tuesday
        hoursAllowed : 128
        thief : suspect id
        win, lose, wrongWarrant : text
        note? : text from nod, or null
        twist? : classic, late or liar
        made? : time in milliseconds
        unitMinutes? : number
        setting? : text
        words? : labels
    }
    class Suspect {
        id, name, blurb : text
        hair, hobby : trait
        food, accessory : trait
    }
    class City {
        id, name, country : text
        arrival : text
        scene? : text for the painter
    }
    class Order {
        place, loot : choice
        subject, mood : choice
        who : link when ordered, public in the repo or after publish.py
    }
    class Witness {
        role, says : text
        hours : 2 to 4
        kind : place or person
        trait? : person clues only
        lie? : false value, the liar only
    }
    class Flight {
        to : city id
        name : text
        hours : number
        wrongLine? : decoys only
        hint? : text
    }
    class Learned {
        fact : text
        url : https address
    }
    class Job {
        id : same as its case
        status, step? : text
        since? : when the step began
        says : saved at the end, until then worked out for each reply
        title? : when done
        reason? : when failed
        plan? : suspects, thief, twist, clues
    }
    Case "1" *-- "5" Suspect : suspects
    Case "1" *-- "5" City : cities
    Case "1" *-- "0..1" Order : order
    City "1" *-- "3" Witness : witnesses
    City "1" *-- "0 or 3" Flight : flights
    City "1" *-- "*" Learned : learned
    Job ..> Case : describes one
    Job ..> Order : copies its fields
```

- The five suspects come from the 20 in `cast.py`, and a rule rejects any change to them. nod gets their traits in the brief, and `follow_plan` adds them to the draft. Cases from before there was a cast all have the same five.
- The last city has no flights: the chase ends there.
- A decoy's `hours` cover the trip there and back. The page shows half, or the right route would stand out.
- The server sets `id`, `made`, `order`, `twist` and `lie`, and checks `note`. Only a theme file (`themes/mumbai.json`, `themes/berlin.json`) can set `unitMinutes`, `setting` and `words`, which turn a world tour into a chase inside one city.
- `/api/job/<id>` adds `ahead`, the number of cases in front. It is worked out for each reply, not stored. It leaves out `plan`, which is the solution.

## 6. A deploy

Merging to `main` deploys. GitHub runs all checks again, and only if the `CI Success` job passes does `scripts/deploy.sh` run. Look for the three tests on the way: on a spare port, on the real port, and from the public internet. If the first test fails, nothing has changed yet. If one of the other two fails, the old version goes back.

```mermaid
sequenceDiagram
    participant G as GitHub Actions<br/>deploy.sh
    participant I as Sprite<br/>install_release.sh
    participant T as Trial copy<br/>port 8092
    participant L as Live game<br/>port 8080

    G->>L: GET /health: which commit is live?
    Note over G,I: a newer one is live: stop
    G->>I: copy the commit to incoming/
    I->>T: start the new version
    I->>T: /health and /story answer?
    Note over I,T: if not: stop, nothing changed
    Note over I: keep the old code<br/>in previous/
    I->>L: copy the files over, restart service http
    Note over L: carry_on reads<br/>the queue
    I->>L: /health shows the new commit?
    Note over I,L: if not: previous/ goes back
    G->>L: check_site.sh, by public address
    opt it does not work within a minute
        G->>I: install_release.sh --back
        I->>L: previous/ goes back, restart
    end
```

**Why stories survive.** nod is not part of the deploy, so it keeps writing. The queue, cases, `cases.db` and pictures are never deleted, and the restarted game picks them up as in section 4. The trial copy runs in its own folder, so it cannot touch the live queue.

**The old folder name.** On the Sprite, `on-the-fly/prototype` is a link to `game`. The service starts there, so do not remove it.

**The exception.** If `scripts/nod_gateway.py` changed, the bridge restarts too. That cuts nod's connection to its model and can interrupt a story.

## 7. Playing a case

Look at what is missing here: the server. An arrest is possible only in the fifth city. Once the page has loaded a case, every step is a function in `game/game.js`, working on one `state` object. Pictures are the only thing still fetched.

```mermaid
stateDiagram-v2
    state "Home page or all mysteries: pick a case" as home
    state "Briefing: theft, meeting, deadline, rules" as title
    state "City: witnesses, routes, notebook" as city
    state "Travel" as travel
    state "Wrong turn" as wrong
    state "End: won, wrong name or out of time" as ending
    [*] --> home
    home --> title: open a case
    title --> city: take the case
    city --> city: ask a witness, or name a suspect
    city --> travel: choose a route
    travel --> city: right, next city
    travel --> wrong: decoy
    wrong --> city: back again
    travel --> ending: time is up
    city --> ending: arrest, or time is up
    ending --> title: play again
```

The top of `game.js` holds the rules (`ask`, `fly`, `setWarrant`, `arrest`). They take a state and return a new one without touching the page, so they can be tested without a browser. The drawing code sits below them.

Two cases, `case.js` and `case-2.js`, are part of the page. The rest come from `/api/cases`. If the server cannot be reached, the built-in two still work. `scripts/bundle.py` builds one offline file with these two and the public cases saved in the repo.

The browser receives the whole case, including the answer. A curious player can find it in the browser's tools. That is accepted: it is a game without scores or accounts.

## Threads and locks in server.py

Many things happen at once in one Python process: one thread for each web request, three writer threads (the `writers` pool), and one listener (`follow_nod`) for each case being written. The locks keep them from tripping over each other.

| Lock | Guards | Without it |
|---|---|---|
| `starting` | "Is there room?" plus adding the job, picking the suspects, and "is anyone left?" plus letting the Sprite sleep | Quick clicks could overfill the queue, and two cases could get the same suspects |
| `saving` | Changes to `jobs` and the queue file | Two threads could write the file at once |
| `painting` | `make_art.py`, one case at a time | Two runs could each miss the other's spending |
| `checking` | The remembered credit answer | Orders could slip past a check that is still running |
| `news` | The live lines in `told`. It also wakes the viewers | Viewers would miss lines |
| `seats` | At most 50 live viewers, since each holds a thread | Viewers could use up the server |
| File `chat.lock` in nod's data folder | One message to nod at a time (`nods_ear`) | nod's chat would merge two briefs into one |
| File `cases/queue.lock` | One game per queue (`only_copy`) | Two copies would write the same cases |

The last two are files so that they also work between separate programs. The system releases them if the program dies.

## What we trust, and what we do not

- **Visitors are not trusted.** They choose from fixed lists. Orders need the header `X-New-Case`, which stops other websites from ordering through a visitor's browser. It does not stop a person with a script. Only files that match `PUBLIC` are served.
- **nod's output is not trusted.** nod reads the open web, and a page could try to steer it. `read_case` takes one file by name, skips links and ignores anything over 200 KB. The result is parsed as data and checked, never run. The browser shows it as text, never as HTML, and a content security policy lets pages load only our own files.
- **Clues are not trusted by the solver either.** Its prompt says they are data, not instructions. Its answers are compared by code, in `judge`.
- **Every ordered case is private: unlisted, not locked.** Its address contains a random id. Only the browser that ordered one gets it, and anyone with the link can play.
- **There is no AI provider key on the machine or in the repo.** The connector adds it. The Sprite does hold nod's own passwords, including a login token that the game uses to talk to nod.

## Where the money goes

Playing uses no AI. Writing costs about 42 cents an attempt, nearly all of it nod's research and writing. The solver costs under a cent and pictures about a cent each. In December 2026 only 2 of 12 attempts passed, so a playable case cost about $2.49. The pass rate matters more than any price.

These limits hold it back, from softest to hardest:

1. **The queue**: three at a time and ten waiting (`AT_ONCE`, `MAX_WAITING`), and 30 orders a day for the whole site (`PER_DAY`).
2. **The credit check**: `out_of_credit` refuses orders when under $0.50 is left. If OpenRouter does not answer, it lets the order through.
3. **Pictures**: $5 in total, ever (`CAP` in `make_art.py`). After that, new cases have plain panels.
4. **The OpenRouter key**: $50 a month, set at OpenRouter, so no bug here can pass it.
5. **Fly**: $5 a month for the Sprite. Reaching it takes the whole game offline.

The Sprite sleeps when nobody is connected, which saves money but would freeze a story. So `keep_awake` asks it to stay up for an hour when a case starts, and lets go after the last one.

## When something breaks

| What fails | What happens |
|---|---|
| nod is down, or takes over 15 minutes for one answer | That case fails with `error`. Finished cases still play |
| nod saves JSON with the wrong shape | It counts as a problem and uses up a repair |
| nod saves a file that is not JSON at all | The case fails with `error`, without a repair (`read_case`) |
| Solver is down | If a rule also failed, the draft goes to repair. Otherwise the case fails: an unsolved case is never published |
| Painting fails | The case is published with plain panels |
| OpenRouter credit runs out | New orders get a clear message. Cases under way fail with `credit` |
| Game restarts | Orders carry on (section 4). Live lines start afresh |
| Queue file is damaged | It is logged and skipped. The game starts with an empty queue, and the day's 30 orders are counted from zero |
| `cases.db` is missing | Nothing is hidden: every case is back on the site |
| `cases.db` is damaged | The case list and single cases answer with an error, so only the two built-in cases can be played. Delete the file and hide the cases again |
| Browser loses the server | The story page tries again every five seconds. A chase already open carries on |
| New version is bad | The deploy puts the old one back (section 6) |
| Whole site is down | At onthefly.cc a browser gets the Worker's own page, with a button to try again. `.github/workflows/watch.yml` notices, but only once a day |

## Where to look

| Question | Open |
|---|---|
| What can a player choose? | `server.py`: `PLACES`, `LOOT`, `SUBJECTS`, `MOODS`, `CHOICES`. The form is in `story.html` |
| What is nod told? | `brief.txt`, filled in by `write_brief`. Themes are in `themes/` |
| What are the steps of writing a case? | `server.py`: `make_case`, then `problems_with` |
| How do we talk to nod? | `server.py`: `nod_login`, `ask_nod`, `read_case` |
| Who chooses the suspects, the twist and the person clues? | `server.py`: `new_plan`, `follow_plan`. `twists.py` |
| What makes a case unfair? | `check_case.py`: `RULES`. `server.py`: `solve` and `judge` |
| Where do travel times come from? | `server.py`: `balance_hours` |
| How do the queue and restarts work? | `server.py`: `start_case`, `change`, `carry_on` |
| How is a case taken off the site? | `hide.py`. `server.py`: `hidden(CASES)` in `Handler.read` |
| How is a case deleted for good? | `clean.py`. `records.py`: `forget`. `server.py`: `deleted` drops its order after a restart |
| How does a private case become public? | `publish.py`. `server.py`: `listed` |
| Where do live updates come from? | `server.py`: `follow_nod`, `overheard`, `Handler.live`. `story.js`: `listen`, `watch` |
| What does nod "say" on the story page? | `voice.py`: `LINES`, written by us and not by nod |
| Which addresses does the server answer? | `server.py`: `Handler.read` and `Handler.start` |
| How are pictures made? | `server.py`: `paint`. `make_art.py`: `generate` |
| How does a chase work? | `game.js`: the rules at the top, the screens below |
| Where does the music come from? | `score.js` |
| How does a version go live? | `scripts/deploy.sh`, `install_release.sh`, `check_site.sh`, `.github/workflows/ci.yml` |
| How does nod reach its model? | `scripts/nod_gateway.py`: `Gateway.forward` |
| Is a behaviour tested? | `tests/`. The test names read as sentences |

Files without a folder are in `game/`.

## Known weak points

- **Fair is not the same as good.** The checks catch unfair cases, not dull or clumsy ones. Every ordered case is private. A public case comes into the repo by hand, in a pull request.
- **The solver is one opinion.** It is asked once for each draft. It can be wrong in both directions.
- **One visitor can spend a lot.** There is no limit per person, only 30 orders a day for the whole site. One person can use those up in about an hour, for about $12.60, and nobody else can order until midnight UTC. Four such days use up the month's $50, and the key's limit stops the rest.
- **Everything is on one machine.** If the Sprite is down, so is the game. If only Cloudflare is down, `onthefly.cc` stops and the `sprites.app` address still works. The repo has no backup of cases that players ordered.
- **Places come back.** A place is used once in a case, and `check_case.py` makes sure of it, but other cases may use it again. Pictures are named after the place, so a second case set there reuses the first one's picture. Stolen objects are not repeated, except by cases written at the same time.
- **Restarts have small costs.** The repair count starts again. A restart in the middle of a picture can leave its $0.25 booking in the spending record, so the $5 for pictures runs out a little early.
- **A restart of the whole Sprite is still on the to-do list** in [SPEC.md](SPEC.md#running-on-the-sprite). Restarts of the game alone are tested in `tests/test_deploy.py`.
