# The server runs on FastAPI, in one process, and cases are written in threads

`server.py` had grown to 1,740 lines, and most of its web code did by hand what a framework does: reading addresses, checking input, compressing, streaming. FastAPI and Uvicorn do that now, and the code is split [by domain](../ARCHITECTURE.md#the-domains-of-the-server). There is one process, because the queue, the live lines and the limits are in its memory. Writing a case stays in threads that know nothing of the web part, as they are tested and survive a restart.

**What lost:**

- **Staying without packages** (0001). It would have saved the install in a deploy, but every new address needed more of our own web code.
- **Several processes with the queue in a database.** The slow work is waiting for AI, so load is no reason for it.
- **Writing cases with `async`.** That is a rewrite of the most delicate part for no gain.
- **SQLModel.** Six small tables are written by about twelve short functions, and the bridge and the owner's scripts use those with the system's Python. It would bring them all a package and shorten nothing hard.

**Consequences:** the game no longer starts with a plain `python3`, only through `uv run`. A deploy installs the packages before it switches, and a weakness found in one of them is now ours to fix. `make audit` looks for those every day.

Written on 28 December 2026 from [#144](https://github.com/darth-dodo/on-the-fly/issues/144). Live since 29 December 2026 ([#254](https://github.com/darth-dodo/on-the-fly/pull/254)). How it went is in [the report](../reports/2026-12-move-to-fastapi.md).
