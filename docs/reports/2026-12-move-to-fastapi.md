# Moving the server to FastAPI, December 2026

The game's server was one Python file of 1,748 lines on the standard library. We are moving it to [FastAPI](https://fastapi.tiangolo.com/) in seven pull requests, without a change for players until the fifth.

**Where it stands on 29 December 2026:** six of seven are merged, and the site runs on FastAPI since [#254](https://github.com/darth-dodo/on-the-fly/pull/254).

## How we approached it

- **Behavior first (BDD).** We wrote down what a visitor gets as plain scenarios, before touching the server. They talk to a running server over HTTP, so the same scenarios judge the old one and the new one.
- **Parts named after the game (DDD).** The code is split by what it is about, not by framework layer: `orders`, `catalogue`, `fairness`, `writing`, `desk` and `web`, on top of a small `shared`. A [test](../../tests/test_layers.py) stops a part from reaching into one above it.
- **Both servers side by side.** The new one was built next to the old one, and a setting picks which one runs. The switch is one line, and so is the way back.
- **Small and boring.** Still one process, with cases written in threads. Every merge goes live, so each pull request had to be safe alone.

The layout borrows from FastAPI's guide to [bigger applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/), [Habla Hermano](https://github.com/darth-dodo/habla-hermano) and [Cocktail Cache](https://github.com/darth-dodo/cocktail-cache). The full plan is in [issue #144](https://github.com/darth-dodo/on-the-fly/issues/144) and [openspec](../../openspec/changes/server-foundation/proposal.md).

## How we broke it down

1. [#246](https://github.com/darth-dodo/on-the-fly/pull/246), merged: 16 more scenarios, 37 in all, against the old server.
2. [#247](https://github.com/darth-dodo/on-the-fly/pull/247), merged: the big file is split by domain. Nothing else changes.
3. [#248](https://github.com/darth-dodo/on-the-fly/pull/248), merged: a deploy installs packages, and tries the new version before it switches.
4. [#253](https://github.com/darth-dodo/on-the-fly/pull/253), merged: the FastAPI server, unused by the site.
5. [#254](https://github.com/darth-dodo/on-the-fly/pull/254), merged: **the switch**, the only one that changes what visitors reach.
6. [#255](https://github.com/darth-dodo/on-the-fly/pull/255), merged: Pydantic checks orders, the saved queue and play records as they come in.
7. [#256](https://github.com/darth-dodo/on-the-fly/pull/256), open: the old server goes.

## What the tests found

- **A hidden delay.** Small answers on an open connection took 44 ms on FastAPI instead of 1, because of how asyncio treats our socket. A browser test failed only on the new server and led us there ([#253](https://github.com/darth-dodo/on-the-fly/pull/253)).
- **A test that proved nothing.** Our first speed test also passed without the fix. After that we removed each protection once, to see a test fail.
- **An old bug.** One damaged entry in the saved queue could stop every other case after a restart. [#255](https://github.com/darth-dodo/on-the-fly/pull/255) fixes it.

## What we left out

- **Docker:** too much for one small server.
- **Pydantic AI, and a model for nod's drafts:** they change how cases are written, so they wait for a measured eval ([#256](https://github.com/darth-dodo/on-the-fly/pull/256)).

## After the switch

- **The same answers.** On 29 December we asked both servers for the pages, words and posters of all 12 older stories, 788 requests in all. Everything a player gets was the same. Only the empty answer of a live view that is over lost two headers it did not need.
- **The live site.** A European case ordered on [onthefly.cc](https://onthefly.cc) was written in about nine minutes. The live board followed every stage, and the case can be played to the end.
- **In CI.** Every older story is now read over HTTP and played in two browsers on each pull request.

**Not known yet:** how much memory the new server uses on the live machine, and how it does over several days.
