# Proposal

**Status: the site runs on FastAPI since 29 December 2026.** Groups 1 to 4 of the [tasks](tasks.md) are built, apart from 4.3 and three checks on the Sprite. Group 5, Pydantic AI, is not started and waits for a measured eval. What follows is the plan as it was written before. How it went is in [the report](../../../docs/reports/2026-12-move-to-fastapi.md). Tracked in [#144](https://github.com/darth-dodo/on-the-fly/issues/144).

## Why

The game has passed prototype and MVP. Its server has not.

- `game/server.py` holds everything in about 1,560 lines, and it keeps growing: web pages, queue, the talk with nod, the solver, the small repair.
- What comes in from visitors, nod and other models is checked by hand, each time in its own way.
- Most tests reach into that one file. Of the 102 test functions in `tests/test_server.py`, 36 send requests to a server, and only 12 of those leave the inside of the module alone. So they cannot prove that a new server behaves like the old one.

## What Changes

- **Small modules.** `server.py` becomes a short start file. Beside it: `web`, `orders` (queue and limits), `writing` (nod and repairs) and `solving` (our own AI calls). `records.py` and `check_case.py` stay.
- **Packages on the Sprite, for the first time.** Installed from the lock file into a folder for each version, before the switch. Going back takes the old packages with the old code.
- **FastAPI and Uvicorn** serve the pages and the API, in one process.
- **Pydantic** checks an order, a play, a saved job, and the shape of what nod writes.
- **Pydantic AI** makes our own AI calls, the small repair and the solver, with typed inputs and outputs. Decided by the owner. nod stays the writer. Before each of the two goes live, the evals of [#140](https://github.com/darth-dodo/on-the-fly/issues/140) must show that it is no worse than today. Types give the answers a known shape. They do not make a case fair: that stays with our rules and the solver.
- **Checks for packages** in CI: known weaknesses, and pull requests for updates.
- **BREAKING (internal):** the game no longer runs with Python alone. This replaces decision record 0001.

**Later, only if the owner says yes:** SQLModel. It was part of the idea in #144, and `design.md` says why it is advised against.

## What stays the same

- The page, its look, every address, the API and its answers, and the files of cases, queue and records.
- Who decides that a case is fair, how many repairs it gets, and the limits on orders.
- Case writing goes on through a restart, and a deploy never waits for it.
- The scripts that run on their own on the Sprite (`records.py`, `publish.py`, `hide.py`, `clean.py`, `nod_gateway.py`) keep working with plain `python3`.

## Capabilities

Nothing is written down as an OpenSpec capability yet, so all four are new. The first two describe what the server does today. The other two are new behaviour.

The scenarios of #145 will say the first two again, as tests that run. Then those stay, and `public-web` and `case-writing` are deleted here (task 0.4).

### New Capabilities
- `public-web`: what the outside sees: pages, API, headers, compression, redirects, the live view, and that slow AI calls never hold up a page.
- `case-writing`: how an order becomes a case: queue, limits, restarts, repairs, and what never counts as fair.
- `ai-answers`: how our own AI calls ask and answer, what they cost, and that paid work is never lost for its shape.
- `package-deploys`: how a version with packages is installed, tried, switched and taken back.

### Modified Capabilities
None.

## Impact

- **Code:** `game/server.py` and new modules, `scripts/deploy.sh`, `scripts/install_release.sh`, `pyproject.toml`, `uv.lock`, CI. Nothing in `game/*.js`, `game/*.html` or `cloudflare/`.
- **Tests:** the scenarios of [#145](https://github.com/darth-dodo/on-the-fly/issues/145) and the browser tests stay as they are and prove the change. The tests that patch the inside of `server.py` (88 places) must follow the code into its new modules. That is the largest part of the first group.
- **Memory:** measured on a Mac, see `design.md`. The web part adds about 30 MB. Pydantic AI adds about 65 MB, but only once a case is written. nod and its six containers use most of the Sprite's memory, so it is measured there too before the switch.
- **Running cost:** none for the packages. One new case is ordered after the switch, and the money for it is asked for before. So is the money for the evals.

## Risk

- **The live stream and slow AI calls.** Built the obvious way, 50 people watching a case stop every page for everyone. This was tried and seen, and the design avoids it.
- **The first packages at run time.** 14 packages for the web part, 25 with Pydantic AI. Each is someone else's code on a machine that can spend money.
- **More ways for a deploy to fail.** So the install happens before anything is switched, and a failed one changes nothing.
- **The solver may judge differently.** It decides which cases are thrown away, and a schema can change its answers. So it is measured before it goes live.
- **What it does not bring.** Players notice nothing. The server has no known speed or load problem that this solves. The gain is for whoever changes it next.

## When to pick this up

Hack-mas closes on Saturday, 2 January 2027 at 09:00 Berlin time.

- **A. After Hack-mas, from the weekend of 2 and 3 January.** One group after the other, each live and watched before the next starts, and one named release at the end. That weekend is a start, not a promise that all of it fits.
- **B. In pieces, whenever a change touches that part.** Least disturbance. But for a long time there are two ways of doing things, and "later" may be never.
- **C. Only the module split (group 1).** No packages, no new way to deploy, and most of the gain in reading and changing the code. The rest can still follow.

**Recommendation: A, with a stop after group 1.** Before Hack-mas closes, a change of server can only cost the entry something. After group 1 the owner decides again, with the split in hand. If the answer is no, C was done and nothing is lost.

**Before the start:** the scenarios of #145 must be merged, because they describe the code that is split. #137, #139, #142 and #143 are merged already. The evals of #140 before Pydantic AI goes live.
