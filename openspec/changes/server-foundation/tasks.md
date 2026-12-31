# Tasks

Started on 28 December 2026, as a stack of pull requests that the owner merges one by one.

Each group is its own issue and one or more pull requests to `main`, so each goes live by itself. The scenarios of #145 and the browser tests may not change in groups 1 to 5. `make check` and `make browser` pass at the end of every group.

## 0. Before the start

- [x] 0.1 #137 (guidebook), #139 (play counts) and #143 (small repairs) are merged and live. Check: a new case went from order to ending with all of them
- [x] 0.2 The scenarios of #145 are merged and run in CI, and the start command is one setting. Check: they pass on today's server
- [x] 0.3 Compare them with `specs/` here. Check: every scenario of `public-web` and `case-writing` has a test from the outside, or a line saying which existing test covers it. Missing ones are added against today's server first
- [ ] 0.4 Then say everything once: the scenarios of #145 stay, because they run. Delete `specs/public-web` and `specs/case-writing` from this change, and keep `specs/package-deploys` and `specs/ai-answers` until their tests exist. Check: the change is still valid
- [x] 0.5 The owner has answered: start now, as a stack of pull requests that are merged one by one, with domains instead of flat modules, and packages are welcome. SQLModel stays out, as advised

## 1. Domains, without packages

Built as packages by domain in `game/onthefly/` instead of four flat modules, as the owner asked. `docs/ARCHITECTURE.md` lists them.

- [x] 1.1 A test that no file in `game/` or `scripts/` has the name of a standard module, and that `records`, `publish`, `hide`, `clean` and `nod_gateway` import with `python3 -S`
- [x] 1.2 Move the code of `server.py` into the domains. Check: the tests patch the new modules, none was dropped (340 in `tests/test_server.py` before and after), scenarios unchanged and green, and the old start command works
- [x] 1.3 A test that a domain only uses the ones before it. Check: it fails when `fairness` imports from `writing`
- [x] 1.4 Describe the domains in `docs/ARCHITECTURE.md`

**The planned stop.** The owner decided to go on. The code is easier to read and to change, the game still needs no packages, and nothing below is needed for that to be useful.

## 2. Packages on the Sprite, not used yet

- [x] 2.1 Add `fastapi` and `uvicorn` to `pyproject.toml` and `uv.lock`. CI runs the Python tests with 3.14 as well. Check: `uv sync --locked` and the tests pass on both versions
- [x] 2.2 pip-audit in CI and in the daily check, and Dependabot for `uv`. Check: an old version with a known weakness turns the job red, and the deploy does not wait for this job
- [x] 2.3 Tests in `tests/test_deploy.py` for every scenario of `package-deploys`, with a pretend `uv`. Check: they fail first
- [x] 2.4 `deploy.sh` also sends `pyproject.toml` and `uv.lock`. `install_release.sh` installs into `venvs/` with the whole command from the design, writes `complete` into the folder at the end, makes a folder without it again, writes `venv.txt` (ignored by git, like `commit.txt`), and removes unused folders after a good deploy. Check: 2.3 passes
- [x] 2.5 `server.py` changes to the Python that `venv.txt` names. It compares `sys.prefix` with that folder to know that it has switched. Still the old web part. Check: `/health` answers, the process number stays the same, and it switches once and not forever
- [ ] 2.6 After the merge, on the Sprite: go back with `--back` and forward again, look at memory and disk before and after, and note how many open files the service may have (`ulimit -n`). Check: the numbers are in the issue

At this point the live site ran the old server, only with another Python.

## 3. FastAPI beside the old web part

- [x] 3.1 `app.py` with all addresses, the middleware for headers around the finished app, compression, our own error answers and the live view. Not used live. Plain `python3 game/server.py` will stop working with the switch, so change `run-game.sh`, `README.md` and `playwright.config.mjs` to `uv run`, and add `uv` to the browser job in CI. Check: the scenarios and browser tests pass on both servers in CI
- [x] 3.2 Scenarios for what is new with threads: 50 viewers, an OpenRouter that never answers, 200 silent connections, small answers on a connection that stays open, a viewer who leaves and gives the place back, a restart with an open live view. Check: each passes on both servers, and each fails when the design's answer to it is taken out
- [x] 3.3 Start in the order port, queue, serve. The server tries for 10 seconds to get the lock on the queue before it counts as a second copy, and serves nothing until then. Check: with the port taken, the server ends and nod gets no message. A new server started while the old one waits for a viewer takes up the queue, and no waiting case is lost
- [ ] 3.4 On the Sprite, try it on the spare port with a copy of the live data in a folder of its own, with no way to reach nod or OpenRouter. Check: the same answers as the live server for pages and case list, and memory noted. Delete the copy. **Not done before the switch.** Old and new were compared on one computer instead (#265). Memory is still open
- [ ] 3.5 The switch: a pull request of one line. Check: `check_site.sh` for both addresses, the live view through the Worker, and a case that was being written goes on. **Live since #254**, both addresses and the live view work. Still open: a restart of the live site while a case is being written. The tests cover it
- [x] 3.6 Order one case, after asking for the money. Check: it passes from order to ending. Done on 29 December 2026, with a case from Europe

Way back: revert 3.5.

## 4. Pydantic at the edges

- [x] 4.1 Models for an order and a play. Check: scenarios unchanged, same codes and words
- [x] 4.2 A model for a saved job. Check: a damaged entry costs only itself. A copy of the live queue is loaded after the merge of 4.2, because only the owner can reach it
- [ ] 4.3 A model for the shape of a draft, with sentences for nod. Check: every broken draft in today's tests still becomes a repair and never a crash, and every case in the repo passes

## 5. Pydantic AI for our own AI calls

Before 5.4 goes live, the evals of #140 must exist, with a first result for today's code. Each run costs a little, so the amount is asked for first.

- [ ] 5.1 With `curl`, so no package is needed yet, on the Sprite: one small call through the connector with a placeholder key and a schema. Check: it answers, and cost and thinking tokens arrive. If the header is refused, try without it, and 5.3 removes it in the HTTP client
- [ ] 5.2 The input models, still with today's calls. Check: for every case in the repo, and for drafts with four facts, no facts and a missing clue, the text of both prompts is the same as before, letter for letter
- [ ] 5.3 Add `pydantic-ai-slim[openrouter]` to `pyproject.toml` and `uv.lock`, and one function that makes a call and notes it. Not used yet. The deploy imports the package once in a process of its own before the switch. The two new columns in `calls`, and the report of the repairs leaves our own calls out. Check: a package that cannot be imported stops the deploy, a records file from before gets the columns and keeps its rows, and a refused small repair is not in nod's part
- [ ] 5.4 The small repair through Pydantic AI: output types, our own loop for the second try, no hidden repeats, today's limits for tokens and time, a row in `calls` for every call. Check: every scenario of `ai-answers` that is about the repair passes, first seen failing, and a server that writes nothing has not loaded the package
- [ ] 5.5 Evals of the repairs. Check: at least as many broken clues come back fair as today, and the cost is noted, and how long the first call with a new schema takes. Then merge, and watch the next real case
- [ ] 5.6 The solver through Pydantic AI, with numbers of facts. Check: the scenarios of `ai-answers` about the solver pass
- [ ] 5.7 Evals of the solver. Check: no more fair stops refused and no more broken stops let through than today. If it is worse, try copied facts. If that is worse too, do not merge it and tell the owner
- [ ] 5.8 Only after both have written real cases without trouble: remove `chat` and the reading of answers by hand. Check: nothing else in the game calls an AI for text

Way back: revert the small repair (5.4) or the solver (5.6), each alone. After 5.8, revert that first.

## 6. Finish

- [x] 6.1 Remove the old web part and the choice between both. Check: scenarios and browser tests pass, and going back one version is tested
- [x] 6.2 A decision record that replaces 0001, with what lost. Update `docs/ARCHITECTURE.md`, `docs/PRODUCT.md` if needed, and the README. Check: no document still says that the game needs no packages
- [ ] 6.3 `openspec archive server-foundation`. Check: `openspec validate --all --strict`
- [ ] 6.4 A release with a name, chosen by the owner

## Later, only if the owner says yes

No tasks yet. **SQLModel** is advised against, and would first need a way for the bridge and the scripts on the Sprite to get packages (decision 14). It would be a change of its own.
