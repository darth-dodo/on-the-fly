# How On the Fly works

This is the map of the system: the parts, how they talk, and why they are built this way. What the game is and what a player can do is in [PRODUCT.md](PRODUCT.md). Where a document and the code disagree, trust the code. There are no spoilers here.

Why it was decided this way, and what lost, is in the [decision records](adr/README.md). How we made cases cheaper is in [a report](reports/2026-12-cheaper-cases.md).

- **Understand it:** [in one minute](#in-one-minute), [what runs where](#1-what-runs-where), [ordering a case](#2-ordering-a-case), [the life of a case](#3-the-life-of-a-case), [the data](#4-the-data), [the records](#5-the-records), [playing](#6-playing-a-case), [a deploy](#7-a-deploy)
- **Judge it:** [trust](#what-we-trust-and-what-we-do-not), [money](#where-the-money-goes), [failures](#when-something-breaks), [weak points](#known-weak-points)
- **Look it up:** [fairness rules](#the-rules-of-a-fair-case), [API](#api), [settings](#settings), [running it](#running-it), [tests](#tests), [where to look](#where-to-look)

## In one minute

A story is a **case**: one JSON file with five places, the witnesses, the routes and the answer. There are two halves, and they only meet at that file:

- **Playing** is plain JavaScript in the browser. It uses no AI, so it costs almost nothing, is fast and works offline.
- **Writing** is a pipeline on one small cloud machine. An AI agent researches and writes the case, code checks it, a second AI judges its clues, and a third AI paints it.

The main idea is that **nobody marks their own work**. The agent that writes a case never decides whether it is fair. Code and a model from another company do, and a case that stays unfair is thrown away.

| Word | Meaning |
|---|---|
| nod | [n8n's open source personal agent](https://github.com/n8n-io/nod). It can search the web, open pages and save files. It writes the cases |
| Brief | The instructions sent to nod, built from `game/brief.txt`, the player's choices and our plan |
| Draft | A case nod has saved that has not passed the checks yet |
| Leg, decoy | A leg is the step from one place to the next. Each leg offers three routes: the right one and two decoys |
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
    server --> records
    server -->|"brief, repairs"| nodserver
    nodserver --- others
    others -->|"nod saves its file"| shared
    shared -->|"server reads it"| server
    nodserver -->|"model calls"| bridge
    bridge -->|"numbers of each call"| records
    bridge -->|"passed on"| connector
    server -->|"solver, pictures"| connector
    connector --> router
    nodserver -->|"search, read"| web
    classDef public fill:#ffe0b3,stroke:#a85b00,color:#102a43
    class server public
    classDef docker fill:#d9f2ee,stroke:#1f7a6d,color:#102a43
    class nodserver,others docker
```

- **The server** (`game/server.py`) serves the pages and the API and runs the pipeline. It uses only Python's standard library, so there is nothing to install or update. The cases and the queue are plain files. With one machine and at most 13 open orders, that is enough.
- **The Worker** (`cloudflare/worker.mjs`) exists because a Sprite has no domains of its own.
  - It passes path, query, method, headers and body on unchanged, always to the one address written in it, so no request can steer it to another server.
  - A visit over `http` is sent to `https`.
  - It fetches with `no-store`. Otherwise Cloudflare tells browsers to keep scripts for hours, and a new page would run with old ones.
  - It keeps nothing. The [free plan](https://developers.cloudflare.com/workers/platform/limits/) allows 100,000 requests a day.
- **The Sprite's own address**, `on-the-fly-canvf.sprites.app`, still works and is not redirected, because a browser keeps ranks and private cases for each address apart. Deploys use it too, so they do not depend on Cloudflare.
- **The bridge** (`scripts/nod_gateway.py`) exists because only the Sprite itself can reach the connector, and nod lives in containers. It answers only nod's outbound network and plain `/v1/` paths. nod's browser container opens untrusted pages and is refused, because it must not be able to spend money. It also marks what Claude should cache: the tools, the instructions and the latest message. Text read from the cache costs a tenth. nod's library sets these marks only when it knows that it talks to OpenRouter, and behind the bridge it does not.
- **The shared folder** comes from `scripts/nod-sprite.compose.yaml`. It puts nod's workspace at a path on the Sprite that `server.py` can read.

nod never runs game code, and the server never runs anything nod wrote.

## 2. Ordering a case

This is what happens after a click on `/story`. The order is answered at once, long before the case exists. The page then learns about progress in two separate ways.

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
        S-->>B: Reading example.org
    and The work
        Note over W: pick suspects, thief,<br/>twist and person clues
        W->>N: POST /api/messages with the brief
        N->>O: research and write
        W->>N: GET /api/state every 4 s: done?
        Note over W: read the file,<br/>fix slips, set times,<br/>check 14 rules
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
    B->>S: GET /api/case/id or /api/cases
```

Why it works this way:

- **Fixed choices.** `start_case` accepts only values from its own lists, so a stranger cannot slip instructions to nod. The page ignores the second half of a double click, because each order costs money.
- **Code plans the clues about the thief.** `twists.py` picks five of the 20 suspects, a twist, the thief and a set of clues that is proved fair before nod starts. nod only writes the sentences. `follow_plan` writes the plan into each draft, so the rules compare nod's sentences with our plan and not with nod's own idea of it. nod is told which clue is wrong on purpose, or it would put it right.
- **The plan gives little away.** At most three suspects return from the case before, and the thief is never the last one. Whoever has been guilty least often is more likely. Mumbai and Berlin get at least three locals. A late answer must be possible for at least four of the five, or that twist would point at the thief. If a twist is impossible, another one takes its place.
- **nod tells us little, so we poll.** `ask_nod` sends a message, then asks every four seconds whether a task that mentions this file is still working. If nod stops without saving, it is told to carry on, at most twice. Its chat merges messages that arrive together, so briefs go in one at a time.
- **Code does what code is good at.** AI is poor at arithmetic, so `balance_hours` sets the travel times, as near to nod's as the rules allow. A trip is always 5 to 13 hours one way, so short hops on one continent take longer in the game than in life. nod is asked for cities far apart. `tidy` fixes harmless slips, such as a hyphen in an id. The few repairs are then spent on clues.
- **Rules and solver report together.** `problems_with` collects both lists, because there are only two repairs. The solver is skipped when the draft has no usable shape or times. Each problem is a sentence for nod that also carries data for our code (`Problem`): the place clues whose words cause it, and its kind where code decides differently.
- **A bad clue does not need an agent.** If every problem is about the words of place clues, `rewrite` asks a model once, with the legs, their facts and the objections, but without web access. Code takes over only the new words of those clues, and a new role only where a word of the role is what clashes, so the facts on the board and the sources in `learned` stay as they were. That a new clue claims nothing beyond those facts is not checked by code: the prompt demands it, and the solver only counts a clue that leads to a fact on the board. Each new text is checked on its own (`slips`). What is missing or breaks a coded rule gets one second try, with the objections, and the rest is kept. If that fails too, nod repairs the draft instead, in the same round and from its own file. Refused texts are in the server's log, so we can learn from them. The model may also answer that no words can save a leg. Then nod gets the draft at once, and is told that this leg needs another wrong route or other facts.
- **Two repairs in all** (`REPAIRS`), whoever makes them, so a case never gets endless tries. A small repair counts as soon as the solver sees it. If the solver then still objects, nod makes the next one and is told the new words, because its own file still has the old ones.
- **One kind of objection does not cost a case.** After the last repair, wrong routes that fit no clue are let through, on any leg (`forgivable`). A repair can also fail or make a draft worse, so the last draft with nothing else wrong is kept and used then. The site's owner decided this on 28 December 2026. Until the last repair it is a problem like the others. When what is wrong would be let through anyway, both repairs can be small calls, and nod is asked only if one is refused. Any other problem next to it still refuses the case. The records count how often this happens.
- **The solver's slips are not nod's.** An inexact quote, a cut answer or a timeout gets a second question (`objections`). If that fails too, real problems still go to repair. Without any, the case stops with `error`: nod cannot repair the solver, and an unsolved case must never count as fair.
- **nod learns from earlier attempts.** `lessons()` counts what went wrong in at least two of the last 20 finished attempts, and adds our advice on the three most common problems to the next brief. The words are always ours. A draft belongs to a private case and holds text from web pages, so nothing from it is ever copied into another brief.
- **The live lines are decoration.** They pass through a narrow filter, `overheard`, which removes the names of case files, because an id is the key to a private case. If they fail, the case carries on. The remarks "nod says" are fixed lines from `voice.py`.

## 3. The life of a case

An order becomes a **job**: a small record of how far its case is. It has a `status`, and while it is running, a `step`. Any step can fail.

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
        repair --> solve: a small call rewrote clues
        solve --> paint: fair, draft kept
    }
    paint --> done: pictures tried, case saved
    running --> failed
    done --> [*]
    failed --> [*]
```

A failed job gives one of three reasons: `unfair` (there were still problems after two repairs), `credit` (the OpenRouter money ran out) or `error` (anything else, such as nod taking over 15 minutes for one answer).

`change` saves every step to `game/cases/queue`, so a restart loses no orders. nod is a separate program and keeps writing while the game restarts. `carry_on` hands the running cases to the writers first, then the queued ones, and `make_case` decides where to pick up:

| Found after the restart | What happens |
|---|---|
| `queued` | Keeps its place in the queue |
| `research` | Asks nod whether it already has this brief, and sends it only if not. The plan is saved with the job, so it stays the same |
| `check`, `solve` or `repair` | Waits for nod, reads its latest file and checks it again. The repair count starts again, and clues rewritten by a small call are lost |
| `cases/draft-<id>.json` exists | It passed every check, so it goes straight to painting |
| `cases/<id>.json` exists | It is finished, so the job is marked done |

### Threads and locks in server.py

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

## 4. The data

nod writes most of a case, and the server adds or overwrites the rest. A `?` marks a field that can be missing. Nearly everything a player sees hangs from `City`. `check_case.py` and `brief.txt` are the authority.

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
        who : link or public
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
        country? : in new cases, checked on one continent only
        facts : 3 texts, 2 in older cases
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

- **Suspects.** They come from the 20 in `cast.py`, and a rule rejects any change to them. Cases from before there was a cast all have the same five. A portrait is `assets/thief-<id>.jpg`.
- **Decoys.** Their `hours` cover the trip there and back. The page shows half, or the right route would stand out.
- **Set by the server:** `id`, `made`, `order`, `twist`, `lie` and the suspects. Whatever nod writes there is replaced or dropped.
- **Set only by a theme** (`themes/mumbai.json`, `themes/berlin.json`): `unitMinutes`, `setting` and `words`. They turn a world tour into a chase inside one city, where one unit of time is 5 minutes. `india` and `bombay-1973` are themes of earlier cases and are not offered.
- **Continents** (`themes/continents.json`) set none of these fields: such a case is a normal trip between five cities. The file only has the name of each continent and the countries that count. The list leaves out countries that are hard to reach or research and places whose status is in dispute. It also leaves out Russia and Ukraine, because this is a light game and they are at war. Turkey, Georgia, Armenia and Azerbaijan are in both Europe and Asia.
- **`note`** is nod's own remark about its research, shown at the end. `clean_note` drops it if it is too long, talks about the puzzle or names anything that gives it away.
- **`who`** is `link` for every order. Only `publish.py` or a person who adds the file to the repo makes it `public`.
- `/api/job/<id>` adds `ahead`, the number of cases in front, and leaves out `plan`, which is the solution.

## 5. The records

Two small SQLite files sit next to the cases. SQLite comes with Python. They are apart so that nothing that goes wrong in the records can bring a hidden case back. Neither is in the repo. A local server makes its own `attempts.db`.

**`cases.db`: which cases are off the site.** One table with an id and a date.

- Only `hide.py` and `clean.py` write to it. `clean.py` marks a case before it deletes it, and the mark stays, so a deploy cannot bring back a case that is also in the repo. `server.py` reads it on each request for the list, a case, its page or a job, so hiding works at once.
- The case's own file is never touched, so hiding can always be undone. nod still sees the stolen objects of hidden cases, so it does not repeat them.
- No file means nothing is hidden, and the server must never create one. A deploy tries the new version in a folder that is then copied over the live one, so an empty database made during the trial would replace the real one.

**`attempts.db`: how it goes.** Written through `records.py`.

| Table | One row for | Why |
|---|---|---|
| `attempts` | Each order: choices, start, end, result | The pass rate |
| `problems` | Everything unfair in a draft | The lessons for the next brief |
| `steps` | Each stage, each time nod turns to a search, a page or something else, and each repair: by nod, or by a small call with its cost | The timeline: where the minutes go, and which way a case was repaired |
| `calls` | Each call nod makes to its AI: model, status, seconds, tokens, cost | What a case costs, and how many calls fail |
| `plays` | Each case, day and word, with a number | Which cases are played and solved, how hard they are, and where players stop |
| `moments` | Each time a case page is `opened` or a chase is `started`: the case, which of the two, and the time in UTC, to the minute | When people come, for example after a post |

- **The bridge writes `calls`**, because it is the one place that all of nod's AI calls pass. It keeps the end of each answer, where OpenRouter puts the token count and the cost, and never saves the text.
- **Which case a call belongs to is a best guess.** The bridge looks for the name of a case file in the call and takes the most frequent one that is being written. A call that names none is counted apart.
- **Records may never stop a case.** If a row cannot be saved, that is logged and the work goes on.
- **Nothing is about the visitor.** nod's thoughts are not saved either, because they may tell who did it. Only the last 200 attempts keep their steps and calls.
- **The words of a play** are `started`, `stop2` to `stop5` (came to that stop), one ending (`won`, `wrongWarrant`, `timeout` or `gaveUp`), `rank1` to `rank3` and `buyer` (caught before the handover) for a solved case, and `liar`, `honest` or `unsure` for the answer to "Who lied to you?". The game sends each word at most once for a chase, in a request of its own that names only the case and the word.
- **An opening** is one `opened` for each case and each time the site is loaded, however often the player goes back and forth. It goes through the same request as the words of a play, but adds to no total. `started` does both.
- **At most 500 `moments` for each case and day**, so a script cannot fill the disk. The totals go on after that, but the last opening shown can then be too early.
- **Plays and openings are a hint, not proof.** Anyone with a script can add to the numbers.
- **The report** (`python3 records.py`) names an attempt by its starting place and the first 8 characters of its id, and puts all plays of private cases in one line. A whole id would open a private case.

The daily limit uses neither file. `full_until` counts the orders in the saved queue, so it holds without a database.

## 6. Playing a case

The server hands over the case, and from then on the chase runs in the browser. Every step is a function in `game/game.js` that takes one `state` object and returns a new one without touching the page (`ask`, `fly`, `setWarrant`, `arrest`, `giveUp`), so the rules can be tested without a browser. The drawing code sits below them.

During a chase the page still fetches pictures and tells the server about a start, each new stop and an ending. The page of a case tells it about an opening. While one of this browser's orders is open, it also asks about it every five seconds. The chase waits for none of these.

- **Addresses.** On the site each page has a normal address: `/`, `/how`, `/privacy`, `/whats-new`, `/mysteries`, and `/lisbon` or an id for a case. The server answers all of them with `index.html`, and `game.js` draws the right page. A click changes the page without loading it, so the music plays on. The first version used `#lisbon` and `?case=`, and those links still work. The offline file has no server, so it still uses `#`.
- **Link previews.** Chat apps read the page's tags without running its scripts, so the server has to fill them in. For the address of a case, `shared` puts in the title, the briefing and the picture of the first stop, and nothing past that stop. Private cases get this too: whoever has the link may see it. A case whose file is damaged gets the general preview.
- **Search gives nothing away.** "All mysteries" searches only the title and the line on a card (`filters` in `game.js`), never the rest of the case, which holds the later stops and the thief. What is typed or chosen stays in memory until the page is loaded again. It is not in the address, not saved and not sent.
- **What's new.** The entries are `WHATS_NEW` in `game.js`, so the offline file has them too. They are written by hand for players, and `tests/test_whats_new.py` fails when the version in `pyproject.toml` has none. The server gives this page a title and a description of its own (`whats_new`).
- **Script versions.** Pages name their scripts with the version, such as `game.js?v=d18c938`, so a browser that kept an old script never runs it with a new page. Browsers may not store a page at all (`no-store`): a phone that reopens a tab would show the old page with new scripts. An old link such as `/?case=lisbon` gets the preview of its case too.
- **Wrong addresses and failures.** A browser that asks for a page gets `error.html`, with words from `server.py`: 404 for a wrong address, 500 for a failure. Scripts, pictures and the API get JSON. A hidden, a deleted and an unknown case look the same. `/lisbon/` and `/Lisbon` lead to `/lisbon`. When the Sprite does not answer, or something in front of it answers 502, 503, 504 or 520 to 530, the Worker shows its own page (`cloudflare/page.mjs`).
- **Bots.** `robots.txt` asks bots that collect pages to train AI to stay away, and every bot to leave `/api/` alone. Search engines, link previews and assistants that open a page for a person are welcome, and `llms.txt` tells those assistants what the game is. `sitemap.txt` lists the pages for search engines, but no cases. This is a request, not a lock: real blocking is a switch in the Cloudflare dashboard. Every address with a case id also gets `X-Robots-Tag: noindex`, whether or not the case exists.
- **Two cases are part of the page** (`case.js`, `case-2.js`). The rest come from `/api/cases`. If the server cannot be reached, the two still work.
- **The offline file.** `scripts/bundle.py` packs the page, these two and the public cases in the repo into one HTML file.
- **The buyer.** The meeting time is not in the case file. `meeting` works it out: the right route, every witness who saw the thief, and 80% of the time for those who know the way. Gossip at the last stop gives no time. So it can always be reached, and never after asking everyone useful.
- **What the browser keeps** in `localStorage`: `ranks`, `mode`, `sound`, `ordered`, `following` and `waiting-<id>`. Without storage the game still works, but forgets.
- **The music** (`score.js`) is made in the browser: a trio of bass, vibraphone and brushes, 16 bars long. No sound file is loaded.

The browser receives the whole case, including the answer. A curious player can find it in the browser's tools. That is accepted: there are no scores on the server to protect.

## 7. A deploy

Merging to `main` deploys. GitHub runs the checks again, apart from the search for secrets, and only if the `CI Success` job passes does `scripts/deploy.sh` run:

1. **Newer version live?** Then stop. Two merges close together can finish in the wrong order.
2. **Copy** the commit to `incoming/` on the Sprite.
3. **Try it** on a spare port, 8092. If `/health` or `/story` does not answer, stop: nothing has changed yet.
4. **Install it.** Keep the old code in `previous/`, copy the new files over and restart the service. If the live port does not answer with the new commit, `previous/` goes back.
5. **Check it from outside** with `check_site.sh`: the commit, the pages, their scripts and the case list. If that fails for a minute, `previous/` goes back.

**Why stories survive.** nod is not part of the deploy, so it keeps writing. The queue, the cases, both databases and the pictures are never deleted, and the restarted game picks them up as in section 3. The trial copy runs in its own folder, so it cannot touch the live queue.

**The exception.** If `scripts/nod_gateway.py` changed, the bridge restarts too. That cuts nod's connection to its model and can interrupt a story. The bridge loads `records.py` when it notes its first call, so a change to that file alone reaches it only after `sprite-env services restart nod-gateway`.

**The Worker is not part of a deploy.** After a change in `cloudflare/`, run `npx wrangler deploy` in that folder.

**The old folder name.** On the Sprite, `on-the-fly/prototype` is a link to `game`. The service starts there, so do not remove it.

To go back to an older version, revert the newer commit. The deploy needs one repository secret, `SPRITE_TOKEN`. It does not change nod or the settings of the Sprite's services.

## What we trust, and what we do not

- **Visitors are not trusted.** They choose from fixed lists. Orders and play counts need the header `X-New-Case`, which stops other websites from sending them through a visitor's browser. It does not stop a person with a script. Only files that match `PUBLIC` are served.
- **The privacy page must stay true.** When the browser keeps something new, or the server counts, logs or sends something new, change `privacyScreen` in `game.js` in the same pull request. A test knows every key the browser keeps.
- **nod's output is not trusted.** nod reads the open web, and a page could try to steer it. `read_case` takes one file by name, skips links and ignores anything over 200 KB. The result is parsed as data and checked, never run. The browser shows it as text, never as HTML, and a content security policy lets pages load only our own files.
- **nod is kept on a short lead.** The brief tells it not to sign in, post or contact anyone. Its own page, on port 4310, must never be public.
- **Clues are not trusted by the solver either.** Its prompt says they are data, not instructions. Its answers are compared by code, in `judge`.
- **Every ordered case is private: unlisted, not locked.** Its address contains a random id. Only the browser that ordered it gets that address, `/api/job` never mentions it, and anyone with the link can play.
- **There is no AI provider key in the repo or on the Sprite.** The connector adds it. The Sprite does hold nod's own passwords, including a login token that the game uses to talk to nod.

## Where the money goes

Playing uses no AI. Its only cost is the time the server is awake. These are the parts of an attempt, as noted on 27 December 2026:

| Job | Model | Cost |
|---|---|---|
| Writing | `anthropic/claude-haiku-5.5` | Nearly all of it, about 40 cents |
| Solving | `openai/gpt-6-luna` (`SOLVER_MODEL`) | Under 1 cent |
| Small repairs | `anthropic/claude-sonnet-5.6` (`REPAIR_MODEL`) | About 1 cent a leg. On 13 broken clue pairs it repaired all, `anthropic/claude-haiku-5.5` 7 or 8 |
| Pictures | `meta/muse-image-2` (`IMAGE_MODEL`) | About 1 cent each, 5 or 6 a case |

- **An attempt cost about 42 cents** on average, noted on 27 December 2026 after 12 attempts. Since then the `calls` table measures nod's part of each case, and `records.py` prints how much came from the cache and how many calls were long. From 100,000 tokens on, a call to Haiku 5.5 costs five times as much per token.
- **The pass rate matters more than any price**, because a rejected draft costs as much as a good one. Of those 12 attempts, 2 passed. Of the first 12 in `attempts.db`, up to 28 December 2026, 5 passed. Both are small samples.

These limits hold the spending back:

1. **The queue:** three at a time and ten waiting (`AT_ONCE`, `MAX_WAITING`), and 30 orders a day for the whole site (`PER_DAY`), which is about $12.60.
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
| nod saves a file that is not JSON at all | The case fails with `error`, without a repair |
| Solver is down, twice in a row | If a rule also failed, the draft goes to repair. Otherwise the case fails: an unsolved case is never published |
| Painting fails | The case is finished with plain panels |
| OpenRouter credit runs out | New orders get a clear message. Cases under way fail with `credit` |
| Game restarts | Orders carry on (section 3). Live lines start afresh |
| Queue file is damaged | It is logged and skipped. The game starts with an empty queue, and the day's orders are counted from zero |
| `cases.db` is missing | Nothing is hidden: every case is back on the site |
| `cases.db` is damaged | The case list and single cases answer with an error, so only the two built-in cases can be played. Delete the file and hide the cases again |
| `attempts.db` is damaged | Cases are still written. Records and lessons are missing until the file is deleted |
| Browser loses the server | The story page tries again every five seconds. A chase already open carries on |
| Cloudflare is down | `onthefly.cc` stops. The Sprite's own address still works |
| New version is bad | The deploy puts the old one back (section 7) |
| Whole site is down | At onthefly.cc a browser gets the Worker's own page, with a button to try again. `.github/workflows/watch.yml` notices, but only once a day |

## Known weak points

- **Fair is not the same as good.** The checks catch unfair cases, not dull or clumsy ones. That is why every order starts private, and a person decides what becomes public.
- **The solver is one opinion.** It is asked once for each draft, and again only if its answer is unusable. It can be wrong in both directions. It judges from the facts on the screen, so it does not notice a fact that is untrue.
- **One visitor can spend a lot.** There is no limit per person. One person can use up the day's 30 orders, and nobody else can order until midnight UTC.
- **Everything is on one machine.** If the Sprite is down, so is the game. The repo has no backup of cases that players ordered.
- **Places come back.** A place is used once in a case, and `check_case.py` makes sure of it, but other cases may use it again. Pictures are named after the place, so a second case set there reuses the first one's picture. Stolen objects are not repeated, except by cases written at the same time.
- **Restarts have small costs.** The repair count starts again. A restart in the middle of a picture can leave its $0.25 booking in the spending record, so the $5 for pictures runs out a little early.
- **A restart of the whole Sprite is untested.** To do: restart it and confirm that nod, the bridge, the game and the saved cases come back. Restarts of the game alone are tested in `tests/test_deploy.py`.
- **Memory is tight.** After the first runs, on 27 December 2026, about 7 of 8 GB was in use. Three cases at once have not been measured.

# Reference

## The rules of a fair case

`RULES` in `check_case.py` has 14 rules. Around them, `problems_with` adds the travel times, the plan and the solver. In plain words:

**Places**

- Every route option has exactly three facts of at most 13 words (nod is asked for 10), and the player sees them all. A saved case is not checked again, so older private ones with two facts stay playable. The `publish-case` skill does check, and stops at them.
- The three options answer the same three questions. On each question another option is the odd one out:

  | | Question 1 | Question 2 | Question 3 |
  |---|---|---|---|
  | Right route | same as A | same as B | its own |
  | Decoy A | same as the right route | its own | same as B |
  | Decoy B | its own | same as the right route | same as A |

  The clues are about questions 1 and 2. Without question 3, the right route was the only one with something in common with both others, and nobody had to read a clue ([#170](https://github.com/darth-dodo/on-the-fly/issues/170)). The brief asks for this grid. Code counts the facts but does not notice when the two decoys share nothing: the same answer can be given in other words.
- nod often writes the right route first and the facts in the order of the grid. So `board` in `game.js` shows the routes by name, and moves the lines of a leg by the same number of places for all three routes. That number comes from the city's id and position, so a leg always looks the same.
- Both place clues fit the right route, each through another fact, and every decoy fits exactly one. The clue it misses should be wrong for it in the real world too: nod and the small repair are asked for that, and no code checks it. After the last repair, decoys that fit none are let through, on any leg. The solver judges this from the facts alone and must quote the fact each time. `judge` checks the quotes.
- No place clue shares a telling word with the name or facts of an option (`telling`), or names a line. A word that all three options share gives nothing away, so it is allowed.
- No clue names the next place, its country or any route option. In a chase inside one city, naming the city is fine.
- Each of the first four places has at least one fact with an https source.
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

**Time**

- After asking every witness, the player can still win after the two longest wrong turns, and loses after the four shortest.
- `balance_hours` draws for each leg on its own whether the right route is the shortest, the middle or the longest one. Each is right one time in three, and one leg tells nothing about another. No two routes of a leg take equally long. `check_case.py` does not check this, because older cases do not follow it.

`python3 game/check_case.py <file>` checks one case.

## API

| Call | Result |
|---|---|
| `GET /`, `/how`, `/privacy`, `/whats-new`, `/mysteries`, `/<case>` | The game's page, with the preview tags of that case or of `/whats-new`. `game.js` draws what the address asks for, and the home page if it knows no such case |
| `GET /story` | The page for ordering |
| `GET /health` | `200` and the live commit |
| `GET /api/cases` | All public generated cases that are not hidden, including answers |
| `GET /api/case/<id>` | One case by its UUID, private ones included. `404` for an unknown or hidden one |
| `GET /api/job` | `running` or `idle`, how many are being `writing` and `waiting`, and `again`: when orders are possible again after the day's limit, in milliseconds, otherwise null |
| `GET /api/job/<id>` | `queued` with how many are `ahead`, `running` with a `step`, `done` with a `title`, or `failed` with a `reason`. `404` for an unknown or hidden one |
| `GET /api/live/<id>` | Server-sent events while that case is being written: `doing` and `thinking`, from the first line on. `204` when it is not running or 50 people are watching |
| `GET /api/credit` | `outOfCredit`: true when under $0.50 of the credit or of the key's limit is left. Read at most once a minute. False when nobody can tell |
| `POST /api/new` | Orders a case with `place`, `loot`, `subject` and `mood`. `202` accepted, `400` not on the lists, `403` without the header, `409` queue full, `429` day's limit reached, `503` out of credit |
| `POST /api/play` | Counts a play or an opening with `case` and `what`. `204`, `400` for an unknown case or word, `403` without the header |

Both `POST` calls need the header `X-New-Case: 1`.

## Settings

| Program | Variables, with their defaults |
|---|---|
| `server.py` | `PORT` (8080), `HOST` (127.0.0.1), `NOD_URL` (http://localhost:4310), `NOD_DATA_ROOT` (`../nod/.local`, on the Sprite `/home/sprite/nod-data`), `SOLVER_MODEL`, `REPAIR_MODEL` |
| `make_art.py` | `IMAGE_MODEL` |
| Both | `OPENROUTER_BASE_URL`, `OPENROUTER_API_KEY` |
| `nod_gateway.py` | `CONNECTOR_URL` (required, without `/v1`), `BIND` (172.21.0.1), `PORT` (4311) |

On the Sprite, `OPENROUTER_BASE_URL` is the connector's address plus `/v1`. `OPENROUTER_API_KEY` must be set there but empty, or `make_art.py` looks for a key in a file.

nod reads `LLM_MODEL` only as its first choice. A model chosen in its app takes priority.

**Set by hand, outside this repo.** The code cannot prove these. They were noted on 27 December 2026: a Sprite with 8 CPUs and 8 GB of memory, $50 a month on the OpenRouter key, $5 a month for Fly, a connector that works only for Sprites whose names start with `on-the-fly`, ffmpeg installed for the pictures, and nod using the bridge as an OpenAI compatible service.

## Running it

The game is the Sprite service `http`, and the bridge is `nod-gateway`. The Sprite keeps both running. nod runs from its self-host compose file plus `scripts/nod-sprite.compose.yaml`.

These commands need a `fly` login. Each works at once, without a deploy:

```sh
game() { fly sprites exec -s on-the-fly -- python3 "/home/sprite/on-the-fly/game/$@"; }

game records.py              # attempts, problems, time, cost and plays
game hide.py                 # lists every generated case
game hide.py <id>            # takes one off the site. --show <id> brings it back
game publish.py <id>         # makes a private case public. --undo <id> takes it back
```

- **Publish only your own cases.** A private one belongs to the player who ordered it. The `publish-case` skill checks a case first: rules, facts, pictures and a full play.
- **Delete with the `clean-up` skill.** It runs `clean.py`, which lists cases, failed drafts, pictures nothing uses, folders of nod's finished tasks and old trials. It deletes one of them only with the code it printed when it showed exactly that. It refuses a case nod is still writing. In the records stay the choices, result, cost, plays, times of opening and starting, and kinds of problems of a deleted case. Its order leaves the queue after a restart on another day, because today's orders count for the daily limit.
- After `--undo`, whoever has the address can still open the case. One that is also in the repo becomes public again with the next deploy.
- To have a case in the offline game too, add its file to `game/cases/` in the repo with `"who": "public"`.
- The `cost-check` skill prints and opens, as a throwaway page on your own computer, what a playable story costs, how full each limit is and which one is closest, and what the AI was paid for. Totals only, and it shows what the records cannot explain of OpenRouter's bill.
- The `story-stats` skill prints and opens, as a throwaway page on your own computer, the plays of each story, when it was created and first and last opened, and one line for each private story: what was chosen, time, cost and plays, never its title, stops or id.
- **The daily check.** GitHub runs `check_site.sh` against both addresses once a day. A failed run is the alarm: GitHub emails about it. It does not notice low credit.

## Tests

| Command | What it does |
|---|---|
| `make check` | Linting, types, page and workflow checks, then all Python and JavaScript tests |
| `make browser` | Plays whole cases in Chromium and WebKit, on the server and in the offline file, and orders pretend cases. Fails on any console error, failed request or request to another site |
| `make secrets` | Searches the branch and its history for keys. Needs Docker |

GitHub runs all three on every pull request. If a browser test fails, its screenshots and traces are kept for 7 days. The browser tests use a local server that cannot order a real case. `tests/test_deploy.py` runs the deploy scripts against a pretend Sprite.

`tests/behaviour/` describes in plain sentences what the server must do. Each scenario starts a copy of the server as its own process, with small stand-ins for nod and OpenRouter, and asks it only over HTTP. No step imports the server, so another server can prove itself with the same files: `START_SERVER` is the command that starts it. One run takes nearly two minutes, almost all of it the pauses of `ask_nod`, so `make test` runs the other tests at the same time.

`make test` fails when the Python tests run less than 88% of `game/` and `scripts/`, lines and branches together. The Worker has the same limit. It is one limit for everything, not for each file: `make_art.py`, which mostly pays for pictures, is far below it. The behaviour scenarios and the deploy tests do not count, because they run the code as its own process. Node measures only the Worker files that a test loads.

Gaps: nothing measures how much of `game.js` and the other page scripts the browser tests run. WebKit stands in for Safari. Firefox, a real phone and a screen reader have not been tried.

## Where to look

Files without a folder are in `game/`.

| Question | Open |
|---|---|
| What can a player choose? | `server.py`: `PLACES`, `LOOT`, `SUBJECTS`, `MOODS`. The form is in `story.html` |
| What is nod told? | `brief.txt`, filled in by `write_brief`. Themes are in `themes/` |
| What are the steps of writing a case? | `server.py`: `make_case`, then `problems_with` |
| How do we talk to nod? | `server.py`: `nod_login`, `ask_nod`, `read_case` |
| Who chooses the suspects, the twist and the clues about the thief? | `server.py`: `new_plan`, `follow_plan`. `twists.py`, `cast.py` |
| What makes a case unfair? | `check_case.py`: `RULES`. `server.py`: `solve` and `judge` |
| How is a draft repaired? | `server.py`: `repaired`, `rewrite` |
| Where do travel times come from? | `server.py`: `balance_hours` |
| How do the queue and restarts work? | `server.py`: `start_case`, `change`, `carry_on` |
| How is a case hidden or made public? | `hide.py`, `publish.py`. `server.py`: `listed` |
| How is a case deleted for good? | `clean.py`. `records.py`: `forget`. `server.py`: `deleted` |
| Where do live updates come from? | `server.py`: `follow_nod`, `overheard`, `Handler.live`. `story.js`: `listen`, `watch` |
| What does nod "say" on the story page? | `voice.py`: `LINES` |
| Where are time, cost and plays recorded? | `records.py`. `scripts/nod_gateway.py`: `note` |
| Which addresses does the server answer? | `server.py`: `Handler.read` and `Handler.start` |
| How does the game know which page to draw? | `game.js`: `page`, `route`, `go` |
| What does a shared link show? | `server.py`: `shared` |
| How are pictures made? | `server.py`: `paint`. `make_art.py`: `generate` |
| How does a chase work? | `game.js`: the rules at the top, the screens below |
| How does a version go live? | `scripts/deploy.sh`, `install_release.sh`, `check_site.sh`, `.github/workflows/ci.yml` |
| How does nod reach its model? | `scripts/nod_gateway.py`: `Gateway.forward` |
| What stands in front of the Sprite? | `cloudflare/worker.mjs` |
| Is a behaviour tested? | `tests/behaviour/*.feature`, in plain sentences. Then `tests/`, where the test names read as sentences |
