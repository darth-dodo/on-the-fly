# How On the Fly works

This is the map of the system: the parts, how they talk, and how to run and change them. What the game is and what a player can do is in [PRODUCT.md](PRODUCT.md). Why it was decided this way, and what lost, is in the [decision records](adr/README.md). Where a document and the code disagree, trust the code. There are no spoilers here.

- **Understand it:** [in one minute](#in-one-minute), [what runs where](#1-what-runs-where), [ordering a case](#2-ordering-a-case), [the life of a case](#3-the-life-of-a-case), [the data](#4-the-data), [the records](#5-the-records), [playing](#6-playing-a-case), [a deploy](#7-a-deploy)
- **Judge it:** [trust](#what-we-trust-and-what-we-do-not), [money](#where-the-money-goes), [failures](#when-something-breaks), [weak points](#known-weak-points)
- **Look it up:** [fairness rules](#the-rules-of-a-fair-case), [API](#api), [settings](#settings), [running it](#running-it), [tests](#tests), [evals](#evals), [where to look](#where-to-look)

## In one minute

A story is a **case**: one JSON file with five places, the witnesses, the routes and the answer. The two halves of the system only meet at that file:

- **Playing** is plain JavaScript in the browser. It uses no AI and works offline.
- **Writing** is a pipeline on one small cloud machine. Code picks the thief and the route, an AI agent researches the places and writes the story, code checks it, a second AI judges its clues, and a third AI paints it.

The main idea is that **nobody marks their own work**. The agent that writes a case never decides whether it is fair. Code and a model from another company do, and a case that stays unfair is thrown away.

| Word | Meaning |
|---|---|
| nod | [n8n's open source personal agent](https://github.com/n8n-io/nod). It can search the web, open pages and save files. It writes the stories |
| Brief | The instructions sent to nod, built from `game/brief-table.md` (or `game/brief.md` when nod builds the route), the player's choices and our plan |
| Draft | A case nod has saved that has not passed the checks yet |
| Leg, decoy | A leg is the step from one place to the next. Each leg offers three routes: the right one and two decoys |
| Facts, or the guidebook | Three short facts the player sees about each route |
| Solver | The AI model that tests a draft without being told the answer |
| Sprite | A small Linux computer from Fly.io that keeps its disk and sleeps when idle |
| Worker | A few lines of code at Cloudflare that pass requests from `onthefly.cc` on to the Sprite |
| Connector | A Sprite feature that adds the OpenRouter key to requests, so the key is never on the machine |
| OpenRouter | One paid API in front of many AI models |

## 1. What runs where

Everything except the Worker runs on one Sprite, because nod needs a real computer: it is six Docker containers, one of them a web browser. With the game next to it, they can share a folder instead of needing storage or a message service.

The orange box is the only part of the Sprite that the internet can reach. The green boxes are nod's containers. Everything that costs AI money goes through the connector, and only nod reads the open web.

```mermaid
flowchart TB
    player["Player's browser"]
    worker["Cloudflare Worker<br/>onthefly.cc"]
    subgraph sprite["Fly Sprite"]
        server["server.py<br/>port 8080, PUBLIC"]
        cases[("cases, queue<br/>and pictures")]
        records[("attempts.db<br/>records")]
        shared[("shared folder")]
        bridge["nod_gateway.py<br/>the bridge, port 4311"]
        nodserver["nod: server<br/>port 4310, not public"]
        others["nod: 5 helpers, such as<br/>browser and workspace"]
    end
    web["Public web"]
    connector["Connector<br/>adds the key"]
    router["OpenRouter"]

    player --> worker
    worker --> server
    server <--> cases
    server <--> records
    server -->|"brief, repairs"| nodserver
    nodserver --- others
    others -->|"nod saves its file"| shared
    shared -->|"server reads it"| server
    nodserver -->|"model calls"| bridge
    bridge -->|"numbers of each call"| records
    bridge -->|"passed on"| connector
    server -->|"solver, small repairs,<br/>pictures"| connector
    connector --> router
    nodserver -->|"search, read"| web
    classDef public fill:#ffe0b3,stroke:#a85b00,color:#102a43
    class server public
    classDef docker fill:#d9f2ee,stroke:#1f7a6d,color:#102a43
    class nodserver,others docker
```

- **The server** (`game/server.py`, with its code in [`game/onthefly/`](#the-domains-of-the-server)) serves the pages and the API and runs the pipeline. It runs on FastAPI and Uvicorn, whose packages each deploy [installs](#7-a-deploy). [ADR 0018](adr/0018-fastapi-with-threads.md) says why. The cases and the queue are plain files.
- **The Worker** (`cloudflare/worker.mjs`) exists because a Sprite has no domains of its own.
  - It passes path, query, method, headers and body on unchanged, always to the one address written in it, so no request can steer it to another server.
  - It drops an `Authorization` header of a visitor, and sends its own when it has a `SPRITE_TOKEN` ([why](#a-private-address-for-the-sprite)).
  - It adds two headers for the [limits](#limits-for-each-visitor): the visitor's address and a secret. What a visitor sends under these names is dropped.
  - A visit over `http` is sent to `https`.
  - It fetches with `no-store`. Otherwise Cloudflare tells browsers to keep scripts for hours, and a new page would run with old ones.
  - When the Sprite cannot be reached, or something in front of it answers 502, 503, 504 or 520 to 530, a browser gets the Worker's own page (`cloudflare/page.mjs`).
  - **The pictures, the music and the fonts of the repo** do not reach it. Cloudflare sends them itself, from the copy that the last deploy of the Worker uploaded ([ADR 0027](adr/0027-pictures-from-cloudflare.md)). `cloudflare/_headers` has their headers. A picture that is not in that copy, such as one of a private case, comes from the Sprite like everything else.
  - **The home page, its scripts and `/api/cases`** come from a copy that it keeps for 10 minutes, and that it sends for up to 12 hours while it fetches a new one ([ADR 0028](adr/0028-home-page-from-cloudflare.md)). So nobody waits for a sleeping Sprite there, after the first visitor in each place. `X-Kept-Seconds` in an answer says how old the copy is. Nothing else is stored. The [free plan](https://developers.cloudflare.com/workers/platform/limits/) allows 100,000 requests a day.
- **The Sprite's own address**, `on-the-fly-canvf.sprites.app`, still works and is not redirected, because a browser keeps ranks and private cases for each address apart. Deploys use it too, so they do not depend on Cloudflare. It can be [made private](#a-private-address-for-the-sprite).
- **The bridge** (`scripts/nod_gateway.py`) exists because only the Sprite itself can reach the connector, and nod lives in containers.
  - It answers only nod's outbound network and plain `/v1/` paths. nod's browser container opens untrusted pages and is refused, because it must not be able to spend money.
  - It marks what Claude should cache: the tools, the instructions and the latest message. Text read from the cache costs about a tenth. nod's library sets these marks only when it knows that it talks to OpenRouter, and behind the bridge it does not.
  - It adds a [label for tracing](#tracing) to each call, and notes what it cost (see [the records](#5-the-records)).
- **The shared folder** comes from `scripts/nod-sprite.compose.yaml`. It puts nod's workspace at a path on the Sprite that `server.py` can read.

nod never runs game code, and the server never runs anything nod wrote.

### The domains of the server

`game/onthefly/` has one package for each part of the game. Each may use itself and the ones above it in this table, never one below. `tests/test_layers.py` fails otherwise.

| Package | Is about |
|---|---|
| `shared` | Settings, the log, files, calls to other services. Nothing about the game |
| `orders` | What a player can choose (`menu`), and every order with its place in the line (`book`) |
| `catalogue` | The finished cases: public, private, hidden, playable |
| `fairness` | Whether a case can be solved by thinking: flight hours, the solver, places outside a continent. `choosing.py` picks a fair route from a table of places (`atlas.py`) |
| `writing` | How an order becomes a case: the plan, the brief, the talk with nod, checks, repairs, pictures (`pipeline` runs them in order). `engine.py` builds the route first and `one_clue.py` writes its clues ([how](#when-our-code-builds-the-route)). No story uses `tables.py`, which checks a table of places that nod fills in |
| `desk` | Takes an order and hands it to a writer, also after a restart |
| `web` | Pages, addresses, headers and the API |

**What a request passes** in `onthefly/web/`:

1. `answers.py`, `Envelope`: counts the visitor for the [limits](#limits-for-each-visitor), and puts the security headers around every answer, errors too.
2. `dependencies.py`: checks a case id, the header of our own page, and that a body is short JSON.
3. `routes/`: `orders`, `catalogue` and `site`. `site` comes last, because it takes every address that is left. The routes only translate: what they answer comes from the other packages.

`app.py` puts this together and starts Uvicorn. FastAPI's own pages about the API (`/docs`) are off. Pydantic models check only what comes in from outside: `Order` (`orders/menu.py`), `Play` (`catalogue/cases.py`), and `Job` (`orders/book.py`) for the saved queue. Inside, the game uses plain dictionaries.

The files directly in `game/` stay as they were. The owner's scripts and the bridge on the Sprite use some of them with the system's Python, so those never need a package.

## 2. Ordering a case

This is what happens after a click on `/story`. The order is answered at once, long before the case exists. The page then learns about progress in two separate ways: it asks, and it listens.

The diagram shows the way in which nod builds the route, which today only "Earth and space" takes, and any order for which a table gives no route. In all others our code builds the route before nod gets its brief, and what fails is written again without nod: [when our code builds the route](#when-our-code-builds-the-route).

```mermaid
sequenceDiagram
    participant B as Browser<br/>story.js
    participant S as server.py<br/>web thread
    participant W as server.py<br/>writer thread
    participant N as nod
    participant O as OpenRouter

    B->>S: POST /api/new with the choices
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
        S-->>B: Reading example.org
    and The work
        Note over W: pick suspects, thief,<br/>twist and person clues
        W->>N: POST /api/messages with the brief
        N->>O: research and write
        W->>N: GET /api/state every 4 s: done?
        Note over W: read the file,<br/>fix slips, set times,<br/>check 15 rules
        W->>O: solver: which facts fit the clues?
        opt problems found, at most twice
            alt only the words of place clues
                W->>O: small call: rewrite these clues
            else anything else, or that did not work
                W->>N: here is the list, fix it
            end
            Note over W: check it all again
        end
        W->>O: make_art.py paints each stop
        Note over W: save the case,<br/>job is done
    end
    B->>S: GET /api/case/id, to play it
```

**Before nod starts**

- **Fixed choices.** The model `Order` accepts only values from our own lists, so a stranger cannot slip instructions to nod. An order without `players`, from an older page or a saved queue, counts as "any". `start` and `theft` are optional and only saved when they were chosen. `start` is one of the names in `atlas.json` (`STARTS` in `menu.py`), and must suit the place. The page gets the list from `/api/starts` when somebody opens "Choose more", and without it only the larger places can be chosen. A city has a `picture` there if a public case has one for it, or if it is a well-known city whose picture we drew for the panel (`DRAWN` in `orders.py`). Cities that only private cases visited have none, because it would tell where they went. The page asks one question and turns the answer into `place` and `start`. When nobody opened "Choose more", `story.js` picks the place and the mood at random and sends them like any other choice. The hidden mood `space` and the hidden place `space` are in `MOODS` and `PLACES` like the others, but `story.js` only adds them after three presses on "Noir", so chance cannot pick them. It is no secret from the server: anyone who sends it gets it. The page ignores the second half of a double click, because each order costs money.
- **"Try again"** (`tryAgain` in `game.js`, `orderAgain` in `story.js`) sends the choices of the failed case as a new order, with a new id. The server does not link the two. The browser swaps the ids in `ordered` only after the server has accepted. Before it sends, it checks that the failed id is still in `ordered`, so a case tried again in one tab is not ordered twice in another.
- **Code plans the clues about the thief.** `twists.py` picks five of the 22 suspects, a twist, the thief and a set of clues that is proved fair. nod only writes the sentences. `follow_plan` writes the plan into each draft, so the rules compare nod's sentences with our plan and not with nod's own idea of it. nod is told which clue is wrong on purpose, or it would put it right.
- **The plan gives little away.** At most three suspects return from the case before, and its thief is never guilty twice in a row. Whoever has been guilty least often is more likely. Mumbai and Berlin get at least three locals. A late answer must be possible for at least four of the five, or that twist would point at the thief. If a twist is impossible, another one takes its place.
- **nod learns from earlier attempts.** `lessons` counts what went wrong in at least two of the last 20 finished attempts, and adds our advice on the three most common problems to the next brief. Each order saves which problems it was warned about, and `records.py` shows whether they stopped. The words are always ours. A draft belongs to a private case and holds text from web pages, so nothing from it is copied into another brief.

- **A new brief can be tried on real orders.** While `game/brief-next.md` exists, orders take turns between it and `brief.md` (`trial.py`). An order keeps its brief, also in the small repair and after a restart. Rules, solver and repairs are the same for both, so a worse brief costs orders and never lets an unfair case through. `records.py` compares first drafts, because repairs hide what a brief did, and says keep or drop after 20 for each. If 6 of the first 8 orders with the new brief fail, all later ones get the current brief again. The owner merges each trial and each winner.

**While nod writes**

- **nod tells us little, so we poll.** `ask_nod` sends a message, then asks every four seconds whether a task that mentions this file is still working. If nod stops without saving, it is told to carry on, and if its file is not valid JSON, it is told where and saves it again: at most two more messages in all. Its chat merges messages that arrive together, so briefs go in one at a time.
- **The live lines are decoration.** They pass through a narrow filter, `overheard`, which removes the names of case files, because an id is the key to a private case. If they fail, the case carries on. The remarks "nod says" are fixed lines from `voice.py`.

**The checks**

- **Code does what code is good at.** AI is poor at arithmetic, so `balance_hours` sets the travel times, as near to nod's as the [time rules](#the-rules-of-a-fair-case) allow. A trip is always 5 to 13 units one way, which are hours on a world tour. nod is asked for cities far apart, because short hops take longer in the game than in life. `tidy` fixes harmless slips, such as a hyphen in an id. When nod marks a wrong route as the way to the next stop but names it properly, the name decides (`lead_elsewhere`), and the rules and the solver judge that route as usual. It also gives two witnesses in one place different roles ("Second baker") and takes days out of a role, because the clock may show another one. The few repairs are then spent on clues.
- **Rules and solver report together.** `problems_with` collects both lists, because there are few repairs. The solver is skipped when the draft has no usable shape or times. Each problem is a sentence for nod that also carries data for our code (`Problem`): the place clues whose words cause it, and its kind where code decides differently.
- **The solver's slips are not nod's.** An inexact quote, a cut answer or a timeout gets a second question (`objections`). If that fails too, real problems still go to repair. Without any, the case stops with `error`: nod cannot repair the solver, and an unsolved case must never count as fair.

**The repairs**

- **Two in all** (`REPAIRS`), whoever makes them. `repaired` decides who does. A case that would be thrown away after them may get [a last chance](#the-last-chance).
- **A bad clue does not need an agent.** If every problem is about the words of place clues, `rewrite` asks a model once, with the legs, their facts and the objections, but without web access.
  - Code takes over only the new words of those clues, and a new role (the witness's job, such as "Hotel clerk") only where a word of the role is the problem. The facts on the board and the sources in `learned` stay as they were.
  - Each new text is checked on its own (`slips`). What is missing or breaks a coded rule gets one second try, with the objections, and the rest is kept. Refused texts are in the server's log.
  - If that fails too, or the model answers that no words can save a leg, nod repairs the draft in the same round, from its own file.
  - Code cannot check that a new clue claims nothing beyond the facts. The prompt demands it, and the solver only counts a clue that leads to a fact on the board.
- **Then nod.** If the solver still objects after a small repair, nod makes the next one. It is told the new words, because its own file still has the old ones.
- **One kind of objection does not cost a case.** After the last repair, decoys that fit no clue are let through, on any leg (`forgivable`). Until then it is a problem like the others. When nothing else is wrong, both repairs can be small calls, and nod is asked only if one is refused. The last draft that would be let through is kept, and used if a later repair fails or makes things worse. The records count how often this happens.

#### The last chance

`last_chance` runs when the two repairs are used up and the case would be thrown away. 18 of 23 such cases between 28 and 31 December 2026 had only bad clues left.

- **Only for clues.** Every problem must be about the words of place clues. Then the small call rewords them, up to three times (`LAST_TRIES`). It ends as soon as that call gives up.
- **The solver looks twice.** It can be wrong, and more tries are more chances for an unfair case to be lucky. So a case is saved only if it passes two looks in a row.
- **What it costs.** A small call cost 4.4 cents on average in the live records, and 9 at most, so about 30 cents at most for a case that would be lost. The others are not touched.
- **Whether it helps** is counted: "last chance: saved" and "last chance: lost" in `records.py`. The rule for keeping it is in [the experiments](experiments.md).

#### When our code builds the route

Orders for the world, a continent, Berlin, Mumbai or a part of space go another way (`engine.py`, [ADR 0031](adr/0031-code-builds-the-route.md)). Only the hidden chase between Earth and invented places stays with the way above, because nobody has made a table of places for it. There nod only hears where the latest 20 cases began (`start_wish` in `briefing.py`), or which city the player chose if the table gave no route, and nothing checks it. `PUZZLE_ENGINE=nod` sends every order the old way again.

1. **Code chooses the route** from [`game/atlas.json`](../game/atlas.json), a table of places with answers that a page of Wikipedia confirms. Space has its own, [`game/atlas-space.json`](../game/atlas-space.json), with other questions, such as how long a day lasts. So have Berlin and Mumbai, in [`atlas-berlin.json`](../game/atlas-berlin.json) and [`atlas-mumbai.json`](../game/atlas-mumbai.json): what a place was before, after whom it is named, or from which era of history it is. A dull question, such as how high a city lies, has `"silent": "all"` in the table: it can rule a route out or be the fact without a clue, but no clue is ever about it. One with a surprising story has `"lively": true`, and code asks it more often: it may come again in one mystery, with another answer. `choosing.py` takes only legs where each wrong route shares one answer with the next stop and is known to miss the other. Places of the latest stories rest, and the story begins where none did so far, or where the last time is longest ago. If the player chose a city, it begins there, and no leg uses that city.
2. **A model words one clue at a time** (`one_clue.py`), and the solver judges each leg alone. Its prompt holds a short guide with good and weak clues (`clue_guide.py`), and code refuses a clue that copies one of them. A clue may not need special knowledge: birthstones, how far north another city lies, how high a monument is, or a brand. Code finds the plain cases (`looked_up`), and for the rest the solver is stricter here than with a finished case. After three tries for a clue the leg gets another route from the table. If there is none, code starts a fresh route, up to three in all (`ROUTES`), before nod builds the puzzle.
3. **nod researches the five stops** and writes the story around them: the stolen object, arrivals, a fact with its source, the witnesses who saw the thief, and the endings (`brief-table.md`). It never sees the clues or the wrong routes, so it cannot break them. The brief asks for one odd act of the thief in every line about them, which nothing checks.
4. **The whole case is judged** by the same rules and the same solver as any other. Only what failed is written again, up to six looks (`ROUNDS`): a clue of ours, or nod's story in one small call. A leg that is still wrong after new words gets other routes to the same stop. That call also writes the story when nod saved nothing. Two more rules are about the title: no other story has it (`borrowed`), and it names the stolen object (`mistitled`).

The route is saved with the job, so a restart keeps it, and `/api/job` never shows it. If the table gives no route, nod builds it as before. Every such case passes the same checks, so this engine cannot let an unfair case through.

## 3. The life of a case

An order becomes a **job**: a small record of how far its case is. It has a `status`, and while it is running, a `step`. Any step can fail.

```mermaid
stateDiagram-v2
    [*] --> queued: ordered
    queued --> research: a writer is free
    state running {
        research --> check: nod saved a draft
        check --> solve: shape and times are usable
        check --> repair: unusable, repairs left
        solve --> repair: unfair, repairs left
        repair --> check: nod saved it again
        repair --> solve: a small call rewrote clues
        solve --> paint: fair or let through, draft kept
    }
    paint --> done: pictures tried, case saved
    running --> failed
    done --> [*]
    failed --> [*]
```

A failed job gives one of three reasons: `unfair` (there were still problems after two repairs and the last chance), `credit` (the OpenRouter money ran out) or `error` (anything else, such as nod taking over 15 minutes for one answer).

`change` saves every step to `game/cases/queue`, so a restart loses no orders. When it is read again, the model `Job` checks each entry, and one that is damaged costs only itself. nod is a separate program and keeps writing while the game restarts. `carry_on` hands the running cases to the writers first, then the queued ones, and `make_case` decides where to pick up:

| Found after the restart | What happens |
|---|---|
| `queued` | Keeps its place in the queue |
| `research` | Asks nod whether it already has this brief, and sends it only if not. The plan is saved with the job, so it stays the same |
| `check`, `solve` or `repair` | Waits for nod, reads its latest file and checks it again. The repair count starts again, and clues rewritten by a small call are lost |
| `cases/draft-<id>.json` exists | It passed every check, so it goes straight to painting |
| `cases/<id>.json` exists | It is finished, so the job is marked done |

### Threads and locks in the server

Many things happen at once in one Python process. There is only one, because the queue and the live lines are in its memory. The locks keep its threads from tripping over each other.

- **Pages and most of the API** are plain functions, which FastAPI runs in a pool of 40 threads.
- **An order and the check of the AI credit** can wait 6 seconds for OpenRouter. They have 5 places of their own (`asking`), so they never take the threads of the pages.
- **A live view** holds no thread. It sleeps and looks for new lines twice a second.
- **Three writer threads** (the `writers` pool) and one listener (`follow_nod`) for each case being written have nothing to do with the web part.
- **One thread sends errors to Sentry**, if that is switched on. It starts with the first error, and nobody waits for it.

| Lock | Guards | Without it |
|---|---|---|
| `starting` | "Is there room?" plus adding the job, picking the suspects, and "is anyone left?" plus letting the Sprite sleep | Quick clicks could overfill the queue, and two cases could get the same suspects |
| `saving` | Changes to `jobs` and the queue file | Two threads could write the file at once |
| `painting` | `make_art.py`, one case at a time | Two runs could each miss the other's spending |
| `checking` | The remembered credit answer | Orders could slip past a check that is still running |
| `telling` | The live lines in `told` | Two lines at once could both count as new |
| `seats` | At most 50 live viewers, since each keeps a connection open | Viewers could use up the server |
| `lock` in `sentry.py` | Which errors went to Sentry, and the thread that sends them | The same error could go twice, or two threads could send |
| File `chat.lock` in nod's data folder | One message to nod at a time (`nods_ear`) | nod's chat would merge two briefs into one |
| File `cases/queue.lock` | One game per queue (`only_copy`) | Two copies would write the same cases |

The last two are files so that they also work between separate programs. The system releases them if the program dies.

## 4. The data

nod writes most of a case, and the server adds or overwrites the rest. A `?` marks a field that can be missing. `check_case.py` and `brief.md` are the authority.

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
        quip? : line on Flynn's postcard, or null
        diary? : one text for each stop, or null
        real? : text and url of an old theft, and title and like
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
        players? : choice
        start? : name of a city
        theft? : real
        who : link or public
    }
    class Witness {
        role, says : text
        hours : 2 to 4
        kind : place or person
        trait? : person clues only
        lie? : false value, the liar only
        points? : clues about a place only
    }
    class Flight {
        to : city id
        name : text
        hours : number
        wrongLine? : decoys only
        country? : in new cases, checked on one continent only
        facts? : 3 texts, 2 or none in older cases
        hint? : older cases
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
        day : when it was ordered, for the daily limit
        brief? : its file, if a new one is on trial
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

- **Suspects.** They come from the 22 in `cast.py`, and a rule rejects any change to them. Cases from before there was a cast all have the same five. A portrait is `assets/thief-<id>.jpg`.
- **Decoys.** Their `hours` cover the trip there and back. The page shows half, or the right route would stand out.
- **Set by the server:** `id`, `made`, `order`, `twist`, `lie`, the suspects, the thief, the `trait` of each planned clue, the `hours` of the routes and the `name` of the right one. Whatever nod writes there is replaced or dropped. A wrong thief is also a problem that needs a repair.
- **Set only by a theme** (`themes/mumbai.json`, `themes/berlin.json`): `unitMinutes`, `setting` and `words`. They turn a world tour into a chase inside one city, where one unit of time is 5 minutes. `table` names the places that our code may choose from, and `storyteller` is what nod hears about the city when code has chosen the route. `brief` is for the old way, when the table gives no route. `india` and `bombay-1973` are themes of earlier cases and are not offered.
- **`points`** is for the call to the bureau: `fact`, the line of the routes' facts that this clue rests on, counted from 0, and `out`, the routes which that fact rules out. In a new case `point` in `solving.py` takes it from the quotes of the solver, each time a draft is judged, so it costs no call and fits the final words. It is missing when the routes answer the clue in different lines, because comparing one line would then mislead. In the cases in the repo from before January 2027, a person chose it. A case without any never shows the call.
- **Space** (`themes/space.json`) sets `words` and `invented`, the `country` of every made-up place. Stops 3 and 4 and the wrong routes beside them are invented, the rest is real. `fairness/invented.py` checks that, because an option of the other kind would give itself away, and it empties `learned` where the clues are about an invented place. The solver judges only the facts on the screen, so it tests these legs like any other.
- **The inner planets, the outer planets and deep space** (`themes/far-out.json`) set `words` and `space`. Their stops are real places, and `country` is the planet, or the constellation. `space` tells the writers of the clues and of the story that people live there in this story, and the page that it says so at the end. They need three different countries, as on Earth.
- **Continents** (`themes/continents.json`) set none of these fields: such a case is a normal trip between five cities. The file only has the countries that count. It leaves out those that are hard to reach or research, places whose status is in dispute, and Russia and Ukraine, because this is a light game and they are at war. Turkey, Georgia, Armenia and Azerbaijan are in both Europe and Asia. The Mediterranean is in the same file, as a region of 15 countries on three continents. In our table only the cities near that sea belong to it, not all of France or Egypt.
- **`quip`** is the line on Flynn's postcard at the end. `quip_for` asks for it in one small call of under a cent, once a case has passed. It is not in nod's brief, because a change there can cost cases. The call gets only the stolen object, the mood and the latest lines. Without an answer the case has none, and the page takes one of its own.
- **`diary`** is what the thief wrote at each stop, shown after a win. `diary_for` asks for it in one small call once a case has passed, and once more if it breaks a rule: one entry for each stop, no gender, no trait or name of another suspect, no later stop, and no word about a lie. Where a witness lied, the call gets the truth instead. Nothing else checks that it agrees with the clues.
- **`real`** is the old theft behind the story, if the order asked for one ([ADR 0035](adr/0035-a-real-theft-needs-proof.md)). `theft_for` in `pipeline.py` finds it before nod gets its brief, and saves it with the job, so a restart keeps it. `before` in `real_theft.py` has an AI name six thefts that fit the order, and opens up to three of their pages of Wikipedia in a random order. For each, an AI writes the text with a quote, and `checked` only takes it when the quote is on the page, the year is at least 100 years ago and a second AI says that the page supports the text. nod gets the text and not the page. Only `make_case` puts `real` into a case, never nod. When none was confirmed, `like` looks for one that resembles the finished story, with the same check, and that one gets `like`. Without any, the field is missing and the ending says that none could be confirmed. Twelve public stories have a `real` that was written by hand from its Wikipedia page. No real case inspired them, so they also carry `like`, which is `case` or `mystery`, and the ending says "A real case like this one". `title` is its name with the year.
- **`note`** is nod's own remark about its research, shown at the end. `clean_note` drops it if it is too long, talks about the puzzle or names anything that gives it away.
- **`who`** is `link` for every order. Only `publish.py` or a person who adds the file to the repo makes it `public`.

## 5. The records

Two small SQLite files sit next to the cases, and neither is in the repo. They are apart so that nothing that goes wrong in the records can bring a hidden case back.

**`cases.db`: which cases are off the site.** One table with an id and a date.

- Only `hide.py` and `clean.py` write to it. `clean.py` marks a case before it deletes it, and the mark stays, so a deploy cannot bring back a case that is also in the repo. `server.py` reads it on each request for the list, a case, its page or a job, so hiding works at once.
- Hiding never touches the case's own file, so it can always be undone. nod still sees the stolen objects of hidden cases, so it is told not to repeat them.
- No file means nothing is hidden, and the server must never create one. A deploy tries the new version in a folder that is then copied over the live one, so an empty database made during the trial would replace the real one.

**`attempts.db`: how it goes.** Written through `records.py`.

| Table | One row for | Why |
|---|---|---|
| `attempts` | Each order: choices, start, end, result, and the release and a fingerprint of `brief.md` that nod was sent. The kinds of problems its brief warned of are there too (`advice`). `trial` holds the two fingerprints of a trial it was part of. Older orders leave `players`, `release`, `brief`, `advice` and `trial` empty | The pass rate and the problems per first draft for each version of the brief, and whether a warning helps (`warnings`) |
| `problems` | Everything unfair in a draft | The lessons for the next brief |
| `steps` | Each stage, each time nod turns to a search, a page or something else, each repair (by nod, or by a small call with its cost), and each case that was let through | The timeline: where the minutes go, and which way a case was repaired |
| `calls` | Each call nod makes to its AI: model, status, seconds, tokens, cost | What a case costs, and how many calls fail |
| `plays` | Each case, day and word, with a number | Which cases are played and solved, how hard they are, and where players stop |
| `moments` | Each time a case page is `opened` or a chase is `started`: the case, which of the two, and the time in UTC, to the minute | When people come, for example after a post |

- **The bridge writes `calls`**, because it is the one place that all of nod's AI calls pass. It keeps the end of each answer, where OpenRouter puts the token count and the cost, and never saves the text.
- **Which case a call belongs to is a best guess.** The bridge looks for the names of case files in the call and takes the most frequent one that is being written. A call that names none is counted apart.
- **Records may never stop a case.** If a row cannot be saved, that is logged and the work goes on.
- **Nothing is about the visitor.** nod's thoughts are not saved here either, because they may tell who did it. Only the last 200 attempts keep their steps and calls.
- **The words of a play** are `started`, `stop2` to `stop5` (came to that stop), one ending (`won`, `wrongWarrant`, `timeout` or `gaveUp`), `rank1` to `rank3` and `buyer` (caught before the handover) for a solved case, and `liar`, `honest` or `unsure` for the answer to "Who lied to you?". `vesper` is a start in Vesper mode, next to `started`, and `vesperCaught` a win in it before the handover, next to `buyer`. The game sends each word at most once for a chase, in a request of its own that names only the case and the word.
- **An opening** is one `opened` for each case and each time the site is loaded, however often the player goes back and forth. It goes through the same request, but adds to no total. `started` does both.
- **At most 500 `moments` for each case and day**, so a script cannot fill the disk. The totals go on after that, but the last opening shown can then be too early. Anyone with a script can add to all these numbers, so they are a hint, not proof.
- **The report** (`python3 records.py`) names an attempt by its starting place and the first 8 characters of its id, and puts all plays of private cases in one line. A whole id would open a private case.

### Tracing

OpenRouter can pass every AI call on to [Langfuse](https://openrouter.ai/docs/guides/features/broadcast/langfuse), so the Sprite needs no key and no package for it. `records.trace` makes the label that groups the calls of a case. The bridge adds it for nod, and `chat` for the solver and the small repairs. The pictures have no label.

- **In the label:** a hash of the case id, who asked (`nod`, `solver` or `small repair`), the release, the fingerprint of `brief.md`, and `production` or `local`. Never the id, because it opens a private case.
- **Privacy mode must be on** for Langfuse at OpenRouter, under Settings, Observability. Without it the text of each call goes along, and nod's brief names the file of the case. The privacy page promises that no text is sent, and the code cannot check it.
- **The release is the one that sent the brief.** After a deploy in the middle of a case, the solver may already be newer.
- **Pass or fail is not in Langfuse.** `python3 records.py` shows it for each version of the brief. The words of the solver and of the small repair are in `onthefly/fairness/solving.py` and `onthefly/writing/repairing.py`, so for them compare releases.

The daily limit uses neither file. `full_until` counts the orders in the saved queue, so it holds without a database.

## 6. Playing a case

The server hands over the case, and from then on the chase runs in the browser. Every step is a function in `game/game.js` that takes one `state` object and returns a new one without touching the page (`ask`, `fly`, `setWarrant`, `accuse`, `arrest`, `giveUp`), so the rules can be tested without a browser. The drawing code sits below them.

During a chase the page still fetches pictures and tells the server about a start, each new stop and an ending. The page of a case tells it about an opening. While one of this browser's orders is open, it also asks about it every five seconds. The chase waits for none of these.

- **When the server does not answer.** The list of cases, and a private case in the address, are asked for up to four times within about 7 seconds (`insist`), because a new version takes that long to start. After that the two built-in cases still play, and a link to another case says that it did not open (`lostScreen`).
- **Pictures.** The page asks for WebP, about half the size. The JPEG of each picture stays, because not every chat app shows a WebP preview, and the server sends it when there is no copy (`instead` in `routes/site.py`), as with older private cases. New pictures get their copy from `make_art.py`.
- **The cover** of a case shows its stolen object in front of its first stop (`cover_of` in `writing/pictures.py`). It is painted after the stops and kept like a place, as `city-cover…` and `card-cover…`, with a hash of the id for a name. The case gets the field `cover` only when the picture is there. Without it, as in every case from before January 2027, the picture of the first stop is the cover (`coverOf` in `game.js`).
- **Addresses.** On the site each page has a normal address: `/`, `/how`, `/privacy`, `/whats-new`, `/mysteries`, `/suspects`, `/flynn`, `/vesper`, `/why-nod`, `/postcards`, `/daily`, `/take-home`, `/tour`, one for each suspect such as `/ines`, one for each shelf such as `/one-day-in-mumbai`, and `/lisbon` or an id for a case. The server answers all of them with `index.html`, and `game.js` draws the right page. A click changes the page without loading it, so the music plays on. Old links with `#lisbon` or `?case=lisbon` still work, and the second kind also gets the preview of its case. `/posters`, the first address of the postcards, leads to `/postcards` (`MOVED` in `pages.py`). The offline file has no server, so it uses `#`.
- **Link previews.** Chat apps read the page's tags without running its scripts, so the server has to fill them in. For the address of a case, `shared` puts in the title, the briefing and the cover, or the picture of the first stop for a case without one, and nothing past that stop. Private cases get this too: whoever has the link may see it. A case whose file is damaged gets the general preview.
- **Search gives nothing away.** "All mysteries" searches only the title and the line on a card (`filters` in `game.js`), never the rest of the case, which holds the later stops and the thief. What is typed or chosen stays in memory until the page is loaded again. It is not in the address, not saved and not sent.
- **The shelves** are `SHELVES` in `game.js`: a name, a line and the ids of the cases, in our order. A case on none of them comes last, newest first by `made`, and an id without a public case is skipped. So a case can be published or taken off the site without a change here. To place one, move its id into the list. "Next case" (`nextCase`) follows the same order. After a win it first looks for a case with the arrested suspect in it (`familiarCase`), and never reads who the thief is there: a test swaps the thief of every public case and expects the same choice. Each shelf has a page of its own (`shelfScreen`), whose address is made from its name (`shelfPage`), so a new name breaks the links people have sent. The server needs the names and lines for the link previews and has them again in `SHELVES` in `pages.py`, with the picture of the first stop of the first story. A test fails when the two differ. Why by hand is in [decision 25](adr/0025-shelves-by-hand.md).
- **The daily mystery** (`dailyScreen` in `game.js`) needs nothing from the server. `dailyCase` counts the days since `FIRST_DAY` in the player's own calendar and takes that place in `DAILY`, a list of ids. An id without a public case is skipped. A chase of today's case gets the day in `state.daily` when it starts, and `dailyResult` keeps the first one that ends. A new case goes to the end of `DAILY`, and a test fails when a case on a shelf has no day or when two neighbours share a shelf. [ADR 0029](adr/0029-daily-mystery-from-a-list.md) says why it is a list.
- **What's new.** The entries are `WHATS_NEW` in `game.js`, so the offline file has them too, without the suspects beside them (`bystander`), because it leaves the faces out. An entry with `flynn`, a pose and a line, has Flynn there instead of a suspect, and one with `suspect`, an id, has that suspect instead of the next in line. They are written by hand for players, and `tests/test_whats_new.py` fails when the version in `pyproject.toml` has none. The news bar (`tell`) names the newest entry until the player closes it or opens the page (`newRelease`, `knowsRelease`). A first visit is not told, and the offline file never is. A browser from before `release` was kept counts as known when it kept anything else. The server gives this page a title and a description of its own (`own_words`), and the pages of the suspects too.
- **The postcards.** An ending keeps the number of places reached under `posters` (their first name) in the browser, one number for each case, and the higher one wins. A case with a rank counts as complete, so no older player lost any. The gallery loads the pictures while scrolling, small ones where there are any (`card-`), and draws the postcard itself only when one is opened (`postcardItem`). A private case played from a link is asked for by its id, because no list has it.
- **The suspects** come from `cast.py`. The server writes them into `index.html` as data (`html_file`), and `bundle.py` into the offline file, so their pages work without another request. Their pages list the public cases by title and never read who the thief is: a browser test swaps the thief and expects the same pages. `assets/faces-<id>.jpg` holds the three faces from the sheet in `characters/`, cut out by `characters/faces.py`. The offline file leaves them out. Flynn is not in `cast.py`, because it is no suspect: its page is `flynnScreen` in `game.js`.
- **Script versions.** Pages name their scripts with the version, such as `game.js?v=d18c938`, so a browser that kept an old script never runs it with a new page. A browser keeps a script for a day, but only under the version that is live (`page_or_file`). Under any other address it asks again each time. Browsers may not store a page at all (`no-store`): a phone that reopens a tab would show the old page with new scripts.
- **Wrong addresses and failures.** A browser that asks for a page gets `error.html`, with words from `onthefly/web/pages.py`: 404 for a wrong address, 429 for too many requests, 500 for a failure. Scripts, pictures and the API get JSON. A hidden, a deleted and an unknown case look the same. `/lisbon/` and `/Lisbon` lead to `/lisbon`.
- **Bots.** `robots.txt` asks bots that train AI to stay away, and every bot to leave `/api/` alone. Others are welcome: `llms.txt` tells assistants what the game is, and `sitemap.txt` lists the pages, but no cases. This is a request, not a lock: real blocking is a switch in the Cloudflare dashboard. Every address with a case id also gets `X-Robots-Tag: noindex`, whether or not the case exists.
- **Two cases are part of the page** (`case.js`, `case-2.js`). The rest come from `/api/cases`. If the server cannot be reached, the two still work.
- **The offline file.** `scripts/bundle.py` packs the page, these two and the public cases in the repo into one HTML file.
- **The buyer.** The meeting time is not in the case file. `meeting` works it out: the right route, every witness who saw the thief, and 80% of the time for those who know the way. Gossip at the last stop gives no time. So it can always be reached, and never after asking everyone useful.
- **Vesper mode.** The briefing offers it when the best rank of the case is chief inspector (`isMastered`), and never before the daily mystery has counted. `newGame(c, true)` gives the state a list `vesper`, which is `null` in an ordinary chase. After each right route `vesperTurn` marks the move at the stop left behind as beaten or not and adds the next one (`vesperMove`), from how that stop was played. No chance and no AI, so the same play always meets the same moves. [ADR 0030](adr/0030-code-plays-vesper.md) says why. `meeting` takes the state and moves with them, and `askHours` adds the time of a warned witness. A rush needs room (`leastLeft`), so it never makes a player late, and only witnesses who know the way are warned, because a warning of one who saw the thief could look like a hint at the liar. A test plays every case of the repo in all ways without a wrong turn: Vesper can be caught with one clue about the way at each stop, and not after asking everyone.
- **The postcards** are drawn in the browser (`drawPostcard`) from the pictures of the stops reached, as JPEG files. Nothing is sent. A touch screen that can share files gets "Share", everything else "Download". The text and the link of the case go along, except on iPhones and iPads: there an app can get the text and lose the picture ([WebKit bug 251500](https://bugs.webkit.org/show_bug.cgi?id=251500)).
- **What the browser keeps** in `localStorage`: `ranks`, `posters`, `mode`, `easy`, `sound`, `heard` (what the sound button turns on: `music`, `voices` or `both`, and nothing means both), `track` (the soundtrack the player chose, which wins over the one that `suit()` in `score.js` gives to a space case), `tour` (which of Flynn's five notes were shown), `release` (the newest release the player was told about), `chase`, `daily` (the result of the last daily mystery), `ordered`, `following`, `waiting-<id>`, `device` (the secret of one of the owner's devices) and `badge` (the server still knows that secret). Without storage the game still works, but forgets.
- **An unfinished chase** is kept under `chase` after every step (`keepChase` in `game.js`): the id of the case, the state of the chase and a short code made from the clues, routes, suspects and times (`printOf`). `resume` gives it back only if the case and the code still match, so a repaired story starts afresh. A new version of the game does not matter. There is one for the whole browser. An ending removes it, and a continued chase is not counted as started again.
- **The music** (`score.js`) has eleven tracks. The trio of bass, vibraphone and brushes, 16 bars long, is made in the browser and is the first choice. The other ten are MP3 files in `game/assets`, `music-*.mp3`, because making them takes a computer about a minute. The scripts in `music/` make them. Three are worked out from sine waves and noise. "Marine Drive, midnight", "Ticking clock", "On their heels", "Bombay 1974", "Vesper dreams", "Nothing personal" and the title track, "On the Fly", are played with free recordings of single notes, listed in [`music/CREDITS.md`](../music/CREDITS.md). They are loaded only when one is chosen and the music is on, two files and at most 1.8 MB for a track. Each file repeats half a second of its loop before and after it, and the browser loops the part between, so the silence that MP3 adds is never heard. The second file is a layer that gets louder as time runs out, because a file cannot play faster like the trio. If a file does not load, the trio plays. The offline file has only the trio.
- **The voices** are MP3 files too, `assets/voice-<who>-<line>.mp3`, one for each fixed line. `say` in `score.js` plays one only when the voices are on, turns the music down for it, and stops it when another line starts or another screen comes. Vesper speaks the note on arrival at a stop (`sayVesper`) and the answers on `/vesper`. Flynn speaks the notes of a first chase (`sayNote`), picks up the phone, and answers on `/flynn`. "Help" and the fact that Flynn points at stay silent. The words are always on the page, so a file that does not load is no loss. `voices/record.py` records the lines in `voices/lines.json` with Gemini, once (Flynn is its voice Charon, Vesper is Gacrux), and a test compares them with the words in `game.js`. Nothing is sent to Google while somebody plays. The offline file has no voices. [ADR 0036](adr/0036-voices-recorded-once.md) says why.
- **The music to take home** (`takeHomeScreen` in `game.js`) is eleven MP3 files, `assets/take-home-*.mp3`, about 54 MB together, and a small cover for each on the page, `take-home-*.webp`. Each has its cover and the facts about the track inside, for a music player. Each plays its tune twice and is an exact loop, except the title track, which plays once and ends. "Play" there plays the game's own track, so nobody loads a large file to listen. [ADR 0024](adr/0024-music-to-take-home.md) says why the files are on our server and how they loop in players that pause. All eleven are also one zip, in an order that tells a story, in a bucket at Cloudflare with the address `files.onthefly.cc` ([ADR 0032](adr/0032-the-album-from-r2.md)). The offline file has neither the page nor the files.
- **The tour** (`tourScreen` in `game.js`) is one MP4 of more than 25 MB in the same bucket, `https://files.onthefly.cc/on-the-fly-tour-2.mp4`, because it is too large for the repo and for the upload of the Worker (ADR 0032). `media-src` in the page's rules (`policy` in `web/pages.py`) allows that address and no other. Nothing of it loads before somebody presses play, and then the music of the game stops. It is sent by hand, with wrangler signed in to Cloudflare. Browsers and Cloudflare keep it for a day, so a new version gets a new name, in `TOUR` too. The one before, `on-the-fly-tour.mp4`, is still there to go back to:

  ```sh
  npx wrangler r2 object put on-the-fly-files/on-the-fly-tour-2.mp4 --remote --file <the video> \
    --content-type video/mp4 --cache-control "public, max-age=86400"
  ```

  It must be H.264 and AAC with the index at the front (`-movflags +faststart`), or phones wait for the whole file. The offline file has no tour.
- **The settings panel** (`settings.js`) is the same on the game's pages and the story page: music on or off, the track, and dark mode.
- **Where the music starts again.** The page where nod writes a case is a page of its own, so there the tune starts again from the top. Some browsers wait for the first click.

The browser receives the whole case, including the answer. That is accepted: there are no scores on the server to protect.

## 7. A deploy

Merging to `main` deploys. GitHub runs the checks again, apart from the search for secrets, and only if the `CI Success` job passes does `scripts/deploy.sh` run:

1. **Newer version live?** Then stop. Two merges close together can finish in the wrong order.
2. **Copy** `game`, `scripts`, `themes`, `pyproject.toml` and `uv.lock` of the commit to `incoming/` on the Sprite. If the connection drops, try again, three times in all.
3. **Try it** on a spare port, 8092. If `/health` or `/story` does not answer, stop: nothing has changed yet.
4. **Install it.** Keep the old code in `previous/`, copy the new files over and restart the service. If the live port does not answer with the new commit, `previous/` goes back.
5. **Check it from outside** with `check_site.sh`: the commit, the pages, their scripts and the case list. If that fails for a minute, `previous/` goes back.

**The packages.** Before anything is tried, `install_release.sh` installs exactly the files in `uv.lock` into a folder of their own, `/home/sprite/venvs/<Python>-<hash of the lock file>`, and writes its path to `game/venv.txt`. `server.py` starts again with the Python in that folder, as the same process, so the service's start command stays `python3 server.py`.

- An install that fails changes nothing. A folder without the file `complete` was cut off and is made again.
- Versions with the same lock file share a folder, so most deploys install nothing. After a good deploy only the folders of the live and the previous version stay.
- A restart takes a few seconds. The old version gives viewers of a live view 2 seconds (`GOODBYE`), and the page connects again by itself. The new one waits up to 10 seconds for the queue before it serves anybody.
- Going back brings the old `venv.txt` and with it the old packages, without a connection.
- `make audit` looks for known weaknesses, in CI and once a day. It does not hold up a deploy. Dependabot suggests updates once a month.

**Why stories survive.** nod is not part of the deploy, so it keeps writing. A deploy adds files and never deletes any, except `game/brief-next.md` when the new version has none, because that file means a trial: the queue, the cases, both databases and the pictures stay, and the restarted game picks them up as in section 3. A file deleted in the repo stays on the Sprite, too.

**The exception.** If `scripts/nod_gateway.py` changed, the bridge restarts too. That cuts nod's connection to its model and can interrupt a story. The bridge loads `records.py` when it notes its first call, so a change to that file alone reaches it only after `sprite-env services restart nod-gateway`.

**The Worker comes last.** Once the game is live, the same job runs `scripts/deploy_worker.sh`. [ADR 0033](adr/0033-a-merge-deploys-the-worker.md) says why there.

1. **Is this commit live** on the Sprite, and did `cloudflare/` or `game/assets/` change since the last deploy of the Worker? That one carries its commit as a tag. If not, stop.
2. **Does `onthefly.cc` work**, and does the Worker have its `WORKER_SECRET`? If not, stop: nothing has changed yet.
3. **Deploy** with the version of wrangler in `cloudflare/package-lock.json`.
4. **Check it from outside**: a script, a missing picture, the redirect to https, and a picture that must be the one of this commit. If that fails, the version before comes back by itself, with its pictures, and the job is red. The game stays on the new version.

**What it cannot see.** Cloudflare asks GitHub's machines to prove that they are a browser, for pages and the API but not for files (measured on 1 January 2027, on all five machines we tried). So the pages behind the Worker are checked only from a computer that Cloudflare lets in. The tests in `tests/worker.test.mjs` cover them before the merge.

**Pictures.** A changed or removed one can stay up to a day longer in a browser that has it.

**The environment `production`** on GitHub is for the jobs that deploy and watch. In the settings of the repo it can be limited to `main`, and can hold all keys of the deploy, so that no other branch can read them.

**Its two secrets** in the repo's settings on GitHub are `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. Without the token the job says so and leaves the Worker alone, and the skill `deploy-worker` does it by hand. To make the token, open [Account API tokens](https://dash.cloudflare.com/?to=/:account/api-tokens) at Cloudflare and give it only Workers Scripts: Edit, for this account, and Workers Routes: Edit, for the zone `onthefly.cc`. [Cloudflare wants both](https://developers.cloudflare.com/workers/authorization/workers/) for a Worker with a domain of its own. To stop the automatic deploys, delete the secret.

**The old folder name.** On the Sprite, `on-the-fly/prototype` is a link to `game`. The service starts there, so do not remove it.

To go back to an older version, revert the newer commit. The deploy of the game needs one repository secret, `SPRITE_TOKEN`. It does not change the settings of the Sprite's services.

## What we trust, and what we do not

- **Visitors are not trusted.** They choose from fixed lists. Orders and play counts need the header `X-New-Case`, which stops other websites from sending them through a visitor's browser. It does not stop a person with a script. Only files that match `PUBLIC` are served.
- **One visitor cannot use up the orders or flood the server.** See [the limits](#limits-for-each-visitor).
- **The privacy page must stay true.** When the browser keeps something new, or the server counts, logs or sends something new, change `privacyScreen` in `game.js` in the same pull request. A browser test knows every key the browser keeps.
- **nod's output is not trusted.** nod reads the open web, and a page could try to steer it. `read_case` takes one file by name, skips links and ignores anything over 200 KB. The result is parsed as data and checked, never run. The browser shows it as text, never as HTML, and a content security policy lets pages load only our own files.
- **nod is kept on a short lead.** The brief tells it not to sign in, post or contact anyone. Its own page, on port 4310, must never be public.
- **Clues are not trusted by the solver either.** Its prompt says they are data, not instructions. Its answers are compared by code, in `judge`.
- **Every ordered case is private: unlisted, not locked.** Its address contains a random id. Only the browser that ordered it gets that address, and `/api/job` never mentions it.
- **There is no AI provider key in the repo or on the Sprite.** The connector adds it. The Sprite does hold nod's own passwords, including a login token that the game uses to talk to nod.

### Limits for each visitor

`game/limits.py` counts how often each visitor asks. All routes stay public, because the game in the browser uses them.

| What | Limit |
|---|---|
| Orders that are accepted | 5 a day, from midnight to midnight UTC |
| `POST /api/play` | 60 a minute |
| Every other call to `/api/`, orders included. A live stream counts once, when it is opened | 120 a minute |
| Pages, scripts and pictures | 600 a minute |
| `/health` | None |

One visit with a whole game takes 68 pages, scripts and pictures, 2 more with a soundtrack from files, 1 API call and 10 counted words. Pictures and music that Cloudflare sends itself never reach the server, so they do not count. After that, each finished case the browser ordered adds 2 API calls to every load of the page, and an open story page asks 20 times a minute. So one address has room for about nine whole games a minute. A school or an office behind one address can reach the limits.

- **Over the limit** the answer is `429` with `Retry-After`. A browser that asked for a page gets the error page, without its picture. The story page shows a refused order where it shows the limit of the day.
- **Who is a visitor.** The server believes the address in `X-Visitor-Address` only when `X-Worker-Secret` matches. Everybody else shares one count, because the Sprite's own address is public and anyone can invent a header. Fly documents no address header for Sprites, so `Fly-Client-IP` and `X-Forwarded-For` are not used. An IPv6 address counts as its /56, which is what [many homes get](https://www.ripe.net/publications/docs/ripe-690/). It was a /64 before 0.23.0, and a home has up to 256 of those.
- **Nothing is kept about the visitor.** The counts are in memory, under a hash of the address with a random key that is new each day. At most 10,000 visitors are counted for each kind, and the oldest goes first. A restart, so also a deploy, starts the counts of the minute from zero. The 100 orders for the whole site are counted from the saved queue and survive it.
- **The five orders survive a deploy too.** They and the key of the day are in one small file in `/dev/shm`, a folder of Linux that is only in memory, readable only by its owner. Before each write the server checks that the folder really is in memory. If it is not, it logs `order counts not kept` and counts as before. The first request after midnight UTC removes the file of the day before. When the whole Sprite stops, [its memory is gone](https://docs.fly.io/sprites/concepts/lifecycle), and with it these counts.
- **Minutes are clock minutes**, so somebody can use the limits of two minutes within a few seconds.

**Switching it on.** Without `WORKER_SECRET` on the server nothing is limited. The server gets it last: with the secret there and not in the Worker, all players would share one count.

1. Merge. The deploy changes nothing for players yet.
2. In `cloudflare/`: `npx wrangler secret put WORKER_SECRET`, with a long random value.
3. In `cloudflare/`: `npx wrangler deploy`.
4. On the Sprite, write the same value to `/home/sprite/worker-secret`, readable only by its owner, and restart the service `http`. A file, because a service can only be replaced as a whole, with all its keys.

To switch it off, remove the file and restart the service. To change the secret, switch it off first.

**The Chief's badge, for the owner's devices.** Each device that the owner added has it. Orders from them do not count towards the five of their connection. All other limits stay, also the 100 orders for the whole site, but their orders skip the [check for people](#only-people-order). `game/devices.py` adds them one by one, on the Sprite and with a `fly` login. Everything works at once, without a restart:

```sh
devices() { fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/game/devices.py "$@"; }
devices add phone      # prints a link. Open it on that device within 15 minutes
devices                # who is added, and which links wait
devices remove phone   # that device has the limit of five again. The others keep theirs
```

- **A link works once.** The browser makes up a secret of its own and sends it with the code of the link to `POST /api/device`. From then on it sends the secret as `X-Order-Device`, with each order and with the question below. A link that was opened is worth nothing. Whoever opens a fresh one first is added, so if yours says that it was used already, remove that name.
- **The page shows the badge** on every visit to `/story`. It asks `GET /api/badge` each time, because a device can be removed and a link can fail halfway, and notes the answer as `badge` in the browser. An old link opened again says that the badge is there already.
- **Plays are not counted** in a browser with that note, so the owner's own chases do not change the numbers. The game leaves the count out, so the secret is not sent with a play. A device that was removed counts again after its next visit to `/story`, and one added before 0.18.0 counts until then. Its orders stay in the numbers, because they cost money.
- **The server keeps** the name, the day and a hash of each secret in `/home/sprite/order-devices.json`, readable only by its owner. If the file is damaged, nobody is a device and the log says `devices not readable`: delete it and add them again.
- **A new link for the same name** replaces that device when it is opened. Needed when the browser's data was cleared. Safari [does that by itself](https://webkit.org/tracking-prevention/) after seven days without using the site.

### Only people order

`onthefly/orders/person.py` asks Cloudflare's [Turnstile](https://developers.cloudflare.com/turnstile/) whether a person sent an order ([ADR 0034](adr/0034-turnstile-for-orders.md)). Only an order needs it. The page loads it after the click, sends the answer as `X-Person`, and the server asks Cloudflare about it. The answer must also come from an order (`action`) at onthefly.cc (`hostname`). Without a clear yes, also when Cloudflare does not answer, nothing is ordered. Cloudflare may try three times, and the page says when a click is needed. If the check fails, its message has [Cloudflare's code](https://developers.cloudflare.com/turnstile/troubleshooting/client-side-errors/error-codes/). "Try again" in the list of cases leads to the page of that case, where the check can run. Devices of the owner skip it.

**Switching it on.** Without its keys every order passes, as before.

1. In the Cloudflare dashboard, under Turnstile, add a widget: mode "Managed", hostname `onthefly.cc`.
2. Write its site key into `.github/workflows/ci.yml`, as `TURNSTILE_SITE`. On GitHub, save its secret key as the secret `TURNSTILE_SECRET` of the environment `production`.
3. The next deploy asks Cloudflare whether it knows the secret key, and writes both to `/home/sprite/turnstile`, readable only by its owner. With a wrong key it stops before it changes anything.
4. Order a case in a private window. `GET /api/job` has the site key as `check`.

To switch it off, set `TURNSTILE_SECRET` to `off` and deploy again. At once: remove the file and restart the service `http`, but the next deploy writes it again. Deleting the secret on GitHub changes nothing on the Sprite. Orders work only at `onthefly.cc` while it is on, because the widget knows no other address.

### A private address for the Sprite

While the Sprite's own address is public, a visitor can go around Cloudflare ([#223](https://github.com/darth-dodo/on-the-fly/issues/223)). The code can work with a private one, and the address itself is a setting at Fly. Keep this order, or the game is offline:

1. Make a [token](https://docs.fly.io/sprites/sprites-2/scoped-tokens) for this Sprite alone with the action `proxy`, for at most a year. Write its end date into your calendar: on that day the game goes offline.
2. In `cloudflare/`: `npx wrangler secret put SPRITE_TOKEN`. On GitHub, save the same value as the secret `SPRITE_WEB_TOKEN` of the environment `production`.
3. Check while the address is still public that onthefly.cc works, and that a deploy does.
4. `fly sprites config update on-the-fly --url-auth sprite`. Then look at pages, a picture of a private case, an order and its live lines at onthefly.cc.

**Not tried yet.** That a private address takes the token as `Authorization: Bearer` follows from Fly's examples for its API, and only step 4 shows it. So do it at a quiet hour, with the way back at hand.

**The way back:** `fly sprites config update on-the-fly --url-auth public`. It works at once and needs nothing else. Nothing else has to change. Whoever played at the old address does not see their ranks and list at onthefly.cc.

## Where the money goes

Playing uses no AI. Its only cost is the time the server is awake. An attempt cost about 42 cents of AI on average, noted on 27 December 2026 after 12 attempts, before small repairs, before the bridge asked for the cache and before our code built the route. In tests of the new way an order cost 13 to 18 cents for the world and about 32 inside Berlin or Mumbai, without pictures ([the tests](experiments.md#do-whole-stories-survive-when-code-builds-the-route)). These are the parts of an attempt:

| Job | Model | Cost |
|---|---|---|
| Writing | `anthropic/claude-haiku-5.5` | Nearly all of it when nod builds the route. How a new order divides is not written down here. A call with 100,000 tokens or more costs five times as much per token |
| Solving | `openai/gpt-6-luna` (`SOLVER_MODEL`) | Under 1 cent |
| Small repairs | `anthropic/claude-sonnet-5.6` (`REPAIR_MODEL`) | 4.4 cents a call on average, in 57 live calls up to 31 December 2026. On 13 broken clue pairs it repaired all, `anthropic/claude-haiku-5.5` 7 or 8 |
| The line on Flynn's postcard | `anthropic/claude-sonnet-5.6` (`REPAIR_MODEL`) | Under 1 cent |
| Pictures | `meta/muse-image-2` (`IMAGE_MODEL`) | About 1 cent each, at most 6 a case: the stops and a cover. A place that has a picture keeps it |

- **What is measured.** The `calls` table has nod's part of each case, and `steps` has each small repair. `records.py` prints both, how much came from the cache and how many calls were long. The solver and the pictures are only in the server's log. More is in [a report](reports/2026-12-cheaper-cases.md).
- **The pass rate matters more than any price**, because a rejected draft costs as much as a good one. 26 of 48 live orders gave a playable case, up to 29 December 2026, before our code built the route. In tests since then it was 34 of 35 for the world and the continents, and 20 of 20 for Berlin and Mumbai after a first test with 7 of 11.

These limits hold the spending back:

1. **The queue:** three at a time and ten waiting (`AT_ONCE`, `MAX_WAITING`), and 100 orders a day for the whole site (`PER_DAY`), which is about $42 at 42 cents each. At that pace the $50 a month of the key last little more than a day. One visitor gets 5 of them ([limits](#limits-for-each-visitor)).
2. **The credit check:** `out_of_credit` refuses orders when under $0.50 is left. If OpenRouter does not answer, it lets the order through.
3. **Pictures:** $5 in total, ever (`CAP` in `make_art.py`). After that, new cases have plain panels.
4. **The OpenRouter key:** a monthly limit set at OpenRouter, so no bug here can pass it.
5. **Fly:** a monthly limit for the Sprite. Reaching it takes the whole game offline.

nod has no limit of its own. The Sprite sleeps when nobody is connected, which saves money but would freeze a story. So `keep_awake` asks it to stay up for an hour, again at every step, because a whole case can take longer. It lets go after the last case.

## When something breaks

| What fails | What happens |
|---|---|
| nod is down, or takes over 15 minutes for one answer | That case fails with `error`. Finished cases still play |
| nod saves JSON with the wrong shape | It counts as a problem and uses up a repair |
| nod saves no file, or one that is not JSON at all | It is asked again, at most twice. Then the case fails with `error` |
| A repair fails in any of these ways, but an earlier draft would be let through | That draft is used |
| Solver is down, twice in a row | If a rule also failed, the draft goes to repair. Otherwise the case fails: an unsolved case is never published |
| Painting fails | The case is finished with plain panels |
| OpenRouter credit runs out | New orders get a clear message. Cases under way fail with `credit` |
| Queue file is damaged | It is logged and skipped. The game starts with an empty queue, and the day's orders are counted from zero |
| `cases.db` is missing | Nothing is hidden: every case is back on the site |
| `cases.db` is damaged | The case list and single cases answer with an error, so only the two built-in cases can be played. Delete the file and hide the cases again |
| `attempts.db` is damaged | Cases are still written. Records and lessons are missing until the file is deleted |
| Browser loses the server | The story page tries again every five seconds. A chase already open carries on |
| Cloudflare is down | `onthefly.cc` stops. The Sprite's own address still works |
| The daily backup fails | The run is red and GitHub emails. Older copies stay ([what to do](#the-daily-backup)) |
| Whole site is down | At onthefly.cc the home page can still open from its kept copy. Other pages are the Worker's own page, with a button to try again. The [daily check](#running-it) notices, but only once a day |

### Who hears about it

An error that breaks a page, ends a case or a repair, or comes from a damaged queue file or an order in it goes to the log, and to Sentry if that is switched on (`onthefly/shared/sentry.py`, [why like this](adr/0019-errors-without-their-words.md)). Problems the game gets over by itself stay in the log.

- **What is sent:** the type of the error and of what led to it, a code such as `HTTP 503`, the files, functions and lines, the version, the stage and the first 8 characters of the case. Never the error's own words, because they can quote a case or a path with its id. Those are in the log.
- **Nobody waits for it.** One thread sends, with 10 seconds for each step of the connection. At most 20 errors wait for it, and more are dropped. If Sentry fails or sends us to another address, one line in the log says so.
- **The same error** goes once an hour, with the number that was kept back. If it did not arrive, it may go again after 5 minutes, but only when it happens again. At most 30 different ones go in an hour. A restart forgets all of this.

**Switching it on.** Without an address nothing is sent.

1. In Sentry, make a project for Python and copy its DSN. Check that its alert writes to you about new issues.
2. On the Sprite, write the DSN to `/home/sprite/sentry-dsn`, readable only by its owner, and restart the service `http`. Cases being written [carry on](#7-a-deploy) after it.

An address that is not written like a DSN switches Sentry off, and the log says so at the start. If it only leads nowhere, the log says so with each error that could not be sent.

## Known weak points

What a player notices is in [PRODUCT.md](PRODUCT.md#limits). These are inside:

- **The solver is one opinion.** It can be wrong in both directions. It judges only by the facts on the screen, so it does not notice a fact that is untrue, or a decoy that fits both clues in real life ([#210](https://github.com/darth-dodo/on-the-fly/issues/210)).
- **A small repair leaves the text of a wrong turn as it was**, so that text can speak of a clue that is gone ([#163](https://github.com/darth-dodo/on-the-fly/issues/163)).
- **Everything is on one machine.** If the Sprite is down, so is the game. Ordered stories have a [daily backup](#the-daily-backup) once its bucket exists. Until then they have none. What was ordered since the last copy is lost in any case, and so are nod's own database and the services' settings, which are not in it.
- **Places come back in other cases.** Pictures are named after the place, so a second case set there reuses the first one's picture, but for its cover. nod is told which objects were stolen before, but nothing checks it, and a case does not know the objects of others being written at the same time.
- **Restarts have small costs.** The repair count starts again. A restart in the middle of a picture can leave its $0.25 booking in the spending record, so the $5 for pictures runs out a little early.
- **A restart of the whole Sprite can lose its services.** On 31 December 2026 the Sprite stopped at its monthly spend limit and started again in the middle of a deploy. The saved cases and nod came back by themselves, the game and the bridge did not: `http` had no start command left, and `nod-gateway` was gone. Why is not known. [How to register them again](#if-the-services-are-gone). Restarts of the game alone are tested in `tests/test_deploy.py` and `tests/behaviour/restart.feature`.
- **Visitors who do not come through the Worker share one count.** Somebody who floods the Sprite's own address shuts out everybody else there, the check of a deploy included. A deploy during such a flood goes back to the previous version. Players at `onthefly.cc` keep their own counts.
- **Many addresses get around the limits for a visitor.** The [check for people](#only-people-order) makes that hard for a script, once it is on. The 100 orders a day still hold.
- **Memory is tight.** After the first runs, on 27 December 2026, about 7 of 8 GB was in use. Three cases at once have not been measured, and neither has the server since it runs on FastAPI. On a Mac it needed about 30 MB more than before.

# Reference

## The rules of a fair case

`RULES` in `check_case.py` has 15 rules. Around them, `problems_with` adds the travel times, the plan, the countries and the solver. A saved case is not checked again, so older ones with two facts or none stay playable. The `publish-case` skill does check, and stops at them.

**Places**

- Every route option has exactly three facts of at most 13 words (nod is asked for 10), and the player sees them all.
- The three options answer the same three questions. On each question another option is the odd one out:

  | | Question 1 | Question 2 | Question 3 |
  |---|---|---|---|
  | Right route | same as A | same as B | its own |
  | Decoy A | same as the right route | its own | same as B |
  | Decoy B | its own | same as the right route | same as A |

  The clues are about questions 1 and 2. Without question 3, only the right route would share something with both others, and nobody would have to read a clue. The brief asks for this grid. Code counts the facts but does not notice when the two decoys share nothing.
- nod often writes the right route first and the facts in the order of the grid. So `board` in `game.js` shows the routes by name, and moves the lines of a leg by the same number of places for all three routes. That number comes from the city's id and position, so a leg always looks the same.
- Both place clues fit the right route, each through another fact, and every decoy fits exactly one. The clue it misses should be wrong for it in the real world too: nod and the small repair are asked for that, and no code checks it. After the last repair, decoys that fit none are let through. The solver judges this from the facts alone and must quote the fact each time. `judge` checks the quotes.
- No place clue shares a telling word with the name or facts of an option (`telling`), or names a line. A word that all three options share gives nothing away, so it is allowed.
- No place clue and no fact is about time zones (`TIME_ZONE`): working out what time it is somewhere else is a sum, and teaches nothing. The tables of places have no such question either.
- No fact is about trams, a metro or which train line stops there (`LINES`): that is in every guidebook, and nobody tells a friend about it. Each place clue rests on a fact, so none is about them either. A witness may still drive a tram.
- No clue names the next place, its country or any route option. In a chase inside one city, naming the city is fine.
- No route option is named after an airport ("Airport", "International"): once only the wrong ones were ([#285](https://github.com/darth-dodo/on-the-fly/issues/285)). In a chase inside one city an airport may be a stop.
- Each of the first four places has at least one fact with an https source, unless its clues are about an invented place.
- No decoy is used twice, and none is a stop of the same case.
- A worldwide case, or one on a continent, uses at least three countries. nod is asked for four.
- On a continent, the `country` of every stop and every decoy is on that continent's list (`off_the_continent`). Code compares names only, and knows other names of a country, such as USA (`SPELLED`). That a city of Turkey lies on the right side of the Bosphorus is asked of nod and not checked.

**The thief**

- No clue from the first four places settles the case alone.
- *Classic, and cases without a twist:* the first four clues leave one suspect.
- *Late answer:* at least two suspects fit the first four clues, and exactly one fits all five.
- *Liar:* no suspect fits every clue, and only the thief fits all but one. So there is one possible thief and one possible liar. The false value belongs to another suspect.
- With a late answer or a liar, a clue about the thief mentions one trait only, and the other witnesses mention none. In a classic, no witness mentions a trait the thief does not have.
- The briefing and the two losing endings never name the thief or their traits. No text says who lies or tells the truth (`LIE_WORDS`), and none repeats the lie.
- Nobody's gender is assumed (`GENDER`): not in a clue about the thief, not in the three endings and not in the line about a suspect. The player can arrest any of the five, and reads the same ending for all of them.

**Time**

- After asking every witness, the player can still win after the two longest wrong turns, and loses after the four shortest.
- `balance_hours` draws for each leg on its own whether the right route is the shortest, the middle or the longest one. So one leg tells nothing about another. No two routes of a leg take equally long. `check_case.py` does not check this, because older private cases do not follow it.

`python3 game/check_case.py <file>` checks one case.

## API

| Call | Result |
|---|---|
| `GET /`, `/how`, `/privacy`, `/whats-new`, `/mysteries`, `/suspects`, `/flynn`, `/vesper`, `/why-nod`, `/postcards`, `/daily`, `/take-home`, `/tour`, `/<suspect>`, `/<shelf>`, `/<case>` | The game's page, with the preview tags of that case, that suspect, that shelf, `/suspects`, `/flynn`, `/vesper`, `/why-nod`, `/postcards`, `/take-home` or `/whats-new` |
| `GET /story` | The page for ordering |
| `GET /health` | `200` and the live commit |
| `GET /api/cases` | All public generated cases that are not hidden, including answers |
| `GET /api/case/<id>` | One case by its UUID, private ones included. `404` for an unknown or hidden one |
| `GET /api/job` | `running` or `idle`, how many are being `writing` and `waiting`, and `again`: when orders are possible again after the day's limit, in milliseconds, otherwise null |
| `GET /api/job/<id>` | `queued` with how many are `ahead`, `running` with a `step`, `done` with a `title`, or `failed` with a `reason`. Never the `plan`, which is the solution. `404` for an unknown or hidden one |
| `GET /api/live/<id>` | Server-sent events while that case is being written: `doing` and `thinking`, from the first line on. `204` when it is not running or 50 people are watching |
| `GET /api/credit` | `outOfCredit`: true when under $0.50 of the credit or of the key's limit is left. Read at most once a minute. False when nobody can tell |
| `GET /api/starts` | The cities a case can begin in, each with its country and the places it suits |
| `POST /api/new` | Orders a case with `place`, `loot`, `subject`, `mood`, `players`, `start` and `theft`. Only the last three may be missing. `202` accepted, `400` not on the lists, `403` without the header, `403` with `check` when Cloudflare does not say that [a person](#only-people-order) sent it, `409` queue full, `429` day's limit of the site or of this visitor reached, with `again`, `503` out of credit |
| `GET /api/badge` | `badge`: whether the secret in `X-Order-Device` is that of a [device of the owner](#limits-for-each-visitor) |
| `POST /api/device` | Adds a [device of the owner](#limits-for-each-visitor) with the `code` of a link and the `secret` of the browser. `200` added, `403` for a link that was used, is too old or was invented, and without the header |
| `POST /api/play` | Counts a play or an opening with `case` and `what`. `204`, `400` for an unknown case or word, `403` without the header |

All `POST` calls need the header `X-New-Case: 1`. Every call except `/health` can answer `429` with `Retry-After` when a visitor [asks too often](#limits-for-each-visitor).

## Settings

| Program | Variables, with their defaults |
|---|---|
| `server.py` | `PORT` (8080), `HOST` (127.0.0.1), `NOD_URL` (http://localhost:4310), `NOD_DATA_ROOT` (`../nod/.local`, on the Sprite `/home/sprite/nod-data`), `SOLVER_MODEL`, `REPAIR_MODEL`, `PUZZLE_ENGINE` (`table` for [routes built by our code](#when-our-code-builds-the-route), or `nod`), `WORKER_SECRET` (the file `worker-secret` beside the folder of the game, or none: no limits for a visitor), the file `order-devices.json` in the same place (none: no devices of the owner), `TURNSTILE` (the file `turnstile` in the same place: a site key and a secret key. None: no check for people), `SENTRY_DSN` (the file `sentry-dsn` beside the folder of the game, or none: errors stay in the log. Set but empty, it switches Sentry off whatever the file says) |
| `make_art.py` | `IMAGE_MODEL` |
| Both | `OPENROUTER_BASE_URL`, `OPENROUTER_API_KEY` |
| `cloudflare/worker.mjs` | `WORKER_SECRET`, a secret of the Worker (none: no address is passed on), `SPRITE_TOKEN`, another one (none: the Sprite's address must be public), `KEEP` (`off`: no copy of the home page and the list of cases) |
| `nod_gateway.py` | `CONNECTOR_URL` (required, without `/v1`), `BIND` (172.21.0.1), `PORT` (4311) |

On the Sprite, `OPENROUTER_BASE_URL` is the connector's address plus `/v1`. `OPENROUTER_API_KEY` must be set there but empty, or `make_art.py` looks for a key in a file.

nod reads `LLM_MODEL` only as its first choice. A model chosen in its app takes priority.

**Set by hand, outside this repo.** The code cannot prove these. They were noted on 27 December 2026: a Sprite with 8 CPUs and 8 GB of memory, $50 a month on the OpenRouter key, $5 a month for Fly ($50 since 31 December 2026), a connector that works only for Sprites whose names start with `on-the-fly`, ffmpeg installed for the pictures, and nod using the bridge as an OpenAI compatible service.

## Running it

How to run it on your own computer is in the [README](../README.md#for-developers). On the Sprite the game is the service `http`, and the bridge is `nod-gateway`. The Sprite keeps both running. nod runs from its self-host compose file plus `scripts/nod-sprite.compose.yaml`.

These commands need a `fly` login. Each works at once, without a deploy:

```sh
game() { fly sprites exec -s on-the-fly -- python3 "/home/sprite/on-the-fly/game/$@"; }

game records.py              # attempts, problems, time, cost and plays
game hide.py                 # lists every generated case
game hide.py <id>            # takes one off the site. --show <id> brings it back
game publish.py <id>         # makes a private case public. --undo <id> takes it back
```

- **Publish only your own cases.** A private one belongs to the player who ordered it. The `publish-case` skill checks a case first: rules, facts, pictures and a full play. After `--undo`, whoever has the address can still open the case, and one that is also in the repo becomes public again with the next deploy.
- **The offline game** gets a case only when its file is in `game/cases/` in the repo and is not private (`"who": "link"`).
- **Delete with the `clean-up` skill.** It runs `clean.py`, which lists cases, failed drafts, pictures nothing uses, folders of nod's finished tasks and old trials. It deletes one of them only with the code it printed when it showed exactly that, and refuses a case nod is still writing. The records keep the choices, result, cost, plays, times of opening and starting, and kinds of problems of a deleted case. Its order leaves the queue after a restart on another day, because today's orders count for the daily limit.
- **What it costs:** the `cost-check` skill shows what a playable story costs, how full each limit is and what the records cannot explain of OpenRouter's bill. Totals only.
- **How it is played:** the `story-stats` skill shows the plays of each story and when it was created and first and last opened. A private story is one line with what was chosen, time, cost and plays, never its title, stops or id. Both skills open a throwaway page on your own computer.
- **The daily check.** `.github/workflows/watch.yml` runs `check_site.sh` against both addresses once a day. A failed run is the alarm: GitHub emails about it. It does not notice low credit. Each failed line has the status code and what Cloudflare says about it: a `403`, or a `cf-mitigated` that is not empty, means that Cloudflare refused GitHub's machine, not that the game is down.

### The daily backup

`.github/workflows/backup.yml` runs `game/backup.py` on the Sprite once a day. It sends a copy to a private bucket at Cloudflare and keeps 30 days ([ADR 0037](adr/0037-a-daily-backup-in-r2.md)). Without its three secrets it does nothing and says so.

- **In it:** all story files, drafts too, the queue, `cases.db`, `attempts.db`, and the pictures of stops and covers that are not in the repo. Each picture is there once. It is deleted when no day needs it any more.
- **Not in it:** nod's database and its folders, the keys on the Sprite, the devices with the Chief's badge, the painter's spending record, and the large originals of the pictures.
- **Each run** reads its own copy back before it deletes anything old. It tries twice, a minute apart, and each request three times.
- **When it fails,** the run is red and GitHub emails about it, like with the daily check. Older copies stay, and the next day tries again. One missed day needs nothing. After two, look at the log: it has numbers and a reason, never a story. `403` means that the key was deleted or belongs to another bucket.
- **"More than half of the ordered stories are gone":** it refuses, so that a loss on the server cannot push out the good copies. If they were deleted on purpose, start afresh.

**By hand**, also from a phone: [open the workflow](https://github.com/darth-dodo/on-the-fly/actions/workflows/backup.yml), "Run workflow", and choose.

| Choice | What it does |
|---|---|
| Back up now | The same as every day. A second run replaces the copy of today |
| Try a restore | Brings the newest copy back into a temporary folder on the Sprite, opens every story, both databases and every picture, and deletes the folder. Do this once after switching it on, and after a change to `backup.py` |
| Start afresh | Makes a new copy and deletes all others. For a player who wants a deleted story gone at once. Until tomorrow's run there is only one copy. A story deleted today has its title in the queue until the game restarts on another day, so wait for that |

**Switching it on.**

1. At Cloudflare, open [R2](https://dash.cloudflare.com/?to=/:account/r2/overview) and create a bucket. Choose the jurisdiction European Union. Never give it a public address or a domain. Never use the bucket of the soundtrack, because that one is public.
2. In the settings of the new bucket, copy the S3 API address, which ends with the name of the bucket.
3. On the same R2 page, under "API Tokens", choose "Manage" and [make a token](https://developers.cloudflare.com/r2/api/tokens/) with Object Read & Write, only for this bucket.
4. Put three secrets into the environment `production` [on GitHub](https://github.com/darth-dodo/on-the-fly/settings/environments): `BACKUP_URL` (the address of step 2), `BACKUP_KEY_ID` (Access Key ID) and `BACKUP_SECRET` (Secret Access Key).
5. Run "Back up now", then "Try a restore".

To switch it off, delete the three secrets, and then the bucket.

**After a loss.** Make a new key for the bucket as in step 3, because nobody can read the old one, and delete it afterwards. With the three values, one on each line, in a file that only you can read:

```sh
python3 game/backup.py --restore 2027-01-31 restored < keys
```

It brings that day back into the new folder `restored`, and never writes over the live game. Stop the service `http`, copy the files you need from `restored/cases` and `restored/assets` into `game/cases` and `game/assets` on the Sprite, and start it again. Take `cases.db` from the newest day, even if the stories come from an older one: it knows which stories were hidden or deleted since. A story that somebody had deleted since must not come back.

### If the services are gone

The site answers 502, and `sprite-env services list` on the Sprite shows no `nod-gateway`, or `http` without a process. A 503 with "Sprite is unavailable" is something else: the Sprite is stopped, for example at its [spend limit](https://docs.fly.io/sprites/sprites-2/spend-limits). Raise the limit first, then open the site to start it.

Register both from your own computer, the bridge first. `<connector>` is the gateway URL that `fly sprites connectors list -s on-the-fly` shows for OpenRouter, without `/v1`. It stays out of this repo.

```sh
fly sprites services register -s on-the-fly nod-gateway --restart always \
  -e CONNECTOR_URL="<connector>" -- python3 /home/sprite/on-the-fly/scripts/nod_gateway.py
fly sprites services register -s on-the-fly http --port 8080 --protocol http --restart always \
  --needs nod-gateway --cwd /home/sprite/on-the-fly/prototype \
  -e HOST=0.0.0.0 -e PORT=8080 -e NOD_DATA_ROOT=/home/sprite/nod-data \
  -e OPENROUTER_BASE_URL="<connector>/v1" -e OPENROUTER_API_KEY= -- python3 server.py
```

These are the commands that worked on 31 December 2026, with `fly` 0.5.43. This starts the version that is in `on-the-fly/`, and touches no saved case. Never restore a checkpoint of the Sprite for this: it puts old data over newer stories and orders.

## Tests

| Command | What it does |
|---|---|
| `make check` | Linting, types, page and workflow checks, then all Python and JavaScript tests |
| `make browser` | Plays whole cases in Chromium and WebKit, on the server and in the offline file, and orders pretend cases. Fails on any console error, failed request or request to another site |
| `make lighthouse` | Checks with [Lighthouse](https://github.com/GoogleChrome/lighthouse) whether everybody can use the pages, and how the main ones load on a phone. Needs Chrome, or `CHROME_PATH` |
| `make secrets` | Searches the branch and its history for keys. Needs Docker |

GitHub runs all four on every pull request, WebKit on two computers because it is about twice as slow, and keeps the screenshots and traces of a failed browser test for 7 days. The browser tests use a local server that cannot order a real case. They play every story in `game/cases` to the end, and a scenario checks that each one is handed out as it was written. `tests/test_deploy.py` runs the deploy scripts against a pretend Sprite, and `tests/test_deploy_worker.py` the one of the Worker against a pretend Cloudflare.

Lighthouse asks for all 100 points for accessibility on 13 pages, on the first note of Flynn, in a chase and in the suspect files, each in light and dark. Its rules find missing names, weak contrast and the like, not everything that a person with a screen reader would. The five main pages also have limits for size, for how far things jump, for best practices and for search engines. The speed is only shown, in the summary of the job, because it depends on the computer: a slow one must not hold up a deploy. `tests/lighthouse.mjs` has the limits, and its full reports are kept for 7 days. Like the browser tests it asks a local server, never the live site.

`tests/behaviour/` describes in plain sentences what the server must do. Each scenario starts a copy of the server as its own process, with small stand-ins for nod and OpenRouter, and asks it only over HTTP. No step imports the server, so another server can prove itself with the same files: `START_SERVER` is the command that starts it. One run takes about two minutes, almost all of it the pauses of `ask_nod`, so `make test` runs the other tests at the same time.

`make test` fails when the Python tests run less than 88% of `game/`, `scripts/` and `bureau/`, lines and branches together. The Worker has the same limit. It is one limit for everything, not for each file: `make_art.py` is far below it. The behaviour scenarios and the deploy tests do not count, because they run the code as its own process. After each run GitHub sends the Python numbers to [Codecov](https://codecov.io/gh/darth-dodo/on-the-fly), which counts a little differently and makes the badge in the README. It only shows them: when it fails, no check turns red and the deploy does not wait. It needs no saved key, because GitHub vouches for the run. Nothing measures how much of `game.js` and the other page scripts the browser tests run. WebKit stands in for Safari.

## Evals

The tests cannot say whether a new prompt or model writes better clues, because they never ask one. An eval does, so it costs money and its result varies. It never runs in GitHub's checks.

| Command | What it measures | Cost |
|---|---|---|
| `uv run evals/repairs.py --limit 0.60` | Of 16 legs of public cases with clues broken on purpose, how many the small repair makes fair again, makes only playable, or gives up on | About 32 cents, estimated and not measured yet |
| `uv run evals/brief.py --limit 0.40` | How many of 20 single legs that nod's model writes by the clue rules of the brief are fair, and how many wrong routes fit no clue | About 20 cents |
| `uv run evals/sceptic.py --limit 0.20` | How many wrong routes that fit both clues in real life a sceptic finds, and how often it names one that is fine. The game does not use it | About 14 cents |
| `uv run evals/clues.py --limit 0.60` | How many of 20 legs that code has chosen are fair when AI writes one clue at a time (`writing/one_clue.py`) | About 30 cents |
| `uv run evals/tables.py --limit 1.50` | From how many of 4 tables that nod fills in code can choose a fair puzzle, and how many of nod's answers are on the page it names (`writing/tables.py`). The game does not use it. It needs a nod on this computer | About $1.20, a guess and not measured yet |
| `uv run evals/orders.py --limit 9` | How many of 20 whole orders become a story when our code builds the route, from the order to the last check, without pictures. It needs a nod on this computer | $2.67 for the first 20, on 31 December 2026. With `--cities`, for Berlin and Mumbai, about $6.50 for 20 |

- **When:** before and after a change to the solver, the clue rules or their models, both. After a change to the small repair, the first. After a change to the brief, the second, which can also read an older brief: `--commit d237547` is the one before #211. Compare two results of the same eval.
- **What runs** in the first two is the game's own code: `rewrite` or `write_brief`, the rules, `solve` and `judge`. The solver sees one leg at a time, not four.
- **What they leave out.** In the first, each example gets one repair. The second is one call to `WRITER_MODEL` (`anthropic/claude-haiku-5.5`, the model nod uses) without nod, the web or repairs, and without the advice on common mistakes unless you add `--advice`. A run with it and one without show whether the advice helps. So it compares two briefs and does not say how many orders will pass. It is only a hint: on 29 December 2026 it did not find the brief of #211 worse than the one before, although fewer real orders passed with it. The numbers are in [the log](experiments.md).
- **Fair means fair on the screen.** If somebody who knows the places would say that a wrong route fits both clues, that is counted apart as a clash with real life. It is the opinion of a model, and no failure.
- **Money.** Without `--limit` nothing is called, and the price is shown. At the limit no new call starts, but up to four that are under way still finish. It needs `OPENROUTER_API_KEY`.
- **The result** goes to `evals/results/`, with the date, the commit, the models and the new clues. Commit it. It holds nothing private, but the one of the repairs gives away stops of public cases.
- **The examples** in `evals/repairs.json` were broken by hand. A test proves that each one is broken as it says. `evals/brief.json` names 20 pairs of cities. `evals/sceptic.json` says which wrong routes fit in real life. Claude judged them, not a person.

## Where to look

What the sections above do not name. Files without a folder are in `game/`.

| Question | Open |
|---|---|
| What can a player choose? | `onthefly/orders/menu.py`: `PLACES`, `LOOT`, `SUBJECTS`, `MOODS`, `PLAYERS`. The form is in `story.html` |
| What is nod told? | `brief.md`, filled in by `write_brief`, or the brief on trial (`trial.py`). How well its clue rules work: `evals/brief.py`. Themes are in `themes/` |
| Who builds the route? | Our code for the world, the continents, Berlin, Mumbai and the parts of space, nod for the rest: `onthefly/writing/engine.py`, `onthefly/fairness/choosing.py`, `atlas.json`, `atlas-space.json`, `atlas-berlin.json`, `atlas-mumbai.json` |
| What are the steps of writing a case? | `onthefly/writing/`: `make_case` in `pipeline.py`, then `problems_with` in `checks.py` |
| How do we talk to nod? | `onthefly/writing/talk.py`: `nod_login`, `ask_nod`, `read_case` |
| Who chooses the suspects, the twist and the clues about the thief? | `onthefly/writing/planning.py`: `new_plan`, `follow_plan`. `twists.py`, `cast.py` |
| What makes a case unfair? | `check_case.py`: `RULES`. `onthefly/fairness/solving.py`: `solve` and `judge` |
| Who writes the line on Flynn's postcard? | `onthefly/writing/quip.py`: `quip_for` |
| Who writes the thief's diary, and who checks the real theft? | `onthefly/writing/diary.py`: `diary_for`. `onthefly/writing/real_theft.py`: `before`, `like`, `checked` |
| How is a draft repaired? | `onthefly/writing/repairing.py`: `repaired`, `rewrite`. How well that works: `evals/repairs.py` |
| Where do travel times come from? | `onthefly/fairness/flight_hours.py`: `balance_hours` |
| How do the queue and restarts work? | `onthefly/desk.py`: `start_case`, `carry_on`. `onthefly/orders/book.py`: `change` |
| How are ordered stories backed up, and how do they come back? | `backup.py`, started by `scripts/backup.sh` |
| How is a case deleted for good? | `clean.py`. `records.py`: `forget`. `onthefly/catalogue/cases.py`: `deleted` |
| Where do live updates come from? | `onthefly/writing/live_view.py`: `follow_nod`, `overheard`. `onthefly/web/routes/orders.py`: `live`, `news`. `story.js`: `listen`, `watch` |
| How often may a visitor ask? | `limits.py`: `LIMITS`, `address_in`, `take`, and `keep_orders` for what survives a deploy |
| Which addresses does the server answer? | `onthefly/web/routes/`. What is around every answer: `onthefly/web/answers.py` |
| How does the game know which page to draw? | `game.js`: `page`, `route`, `go` |
| What tells the owner each morning how the game is doing? | `bureau/README.md`: three scripts for bots on the owner's Mac, outside the Sprite. They only read |
| How are pictures made? | `onthefly/writing/pictures.py`: `paint`. `make_art.py`: `generate`. The postcards to take home are `drawPostcard` in `game.js` |
| How does a chase work? | `game.js`: the rules at the top, the screens below |
| Is a behaviour tested? | `tests/behaviour/*.feature`, in plain sentences. Then `tests/`, where the test names read as sentences |
