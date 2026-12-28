# Tasks

Not scheduled. Nothing starts before the owner has chosen a date.

Each group is its own issue and one or more pull requests to `main`, so each goes live by itself. The scenarios of #145 and the browser tests may not change in groups 1 to 4. `make check` and `make browser` pass at the end of every group.

## 0. Before the start

- [ ] 0.1 #143 (small repairs) is merged and live. #137 (guidebook) and #139 (play counts) are merged. Check: a new case went from order to ending with all of them
- [ ] 0.2 The scenarios of #145 are merged and run in CI, and the start command is one setting. Check: they pass on today's server
- [ ] 0.3 Compare them with `specs/` here. Check: every scenario of `public-web` and `case-writing` has a test from the outside, or a line saying which existing test covers it. Missing ones are added against today's server first
- [ ] 0.4 Then say everything once: the scenarios of #145 stay, because they run. Delete `specs/public-web` and `specs/case-writing` from this change, and keep `specs/package-deploys` until its tests exist. Check: the change is still valid
- [ ] 0.5 The owner has answered the open questions in `design.md`

## 1. Small modules, without packages

- [ ] 1.1 A test that no file in `game/` or `scripts/` has the name of a standard module, and that `records`, `publish`, `hide`, `clean` and `nod_gateway` import with `python3 -S`. Check: it fails with an empty `game/queue.py`
- [ ] 1.2 Move the solver, the small repair and the credit check into `solving.py`. Check: their tests patch the new module, and none was dropped (count before and after)
- [ ] 1.3 Move the talk with nod, the plan, the brief, the repairs and the pictures into `writing.py`. Check: as above
- [ ] 1.4 Move the queue, the limits and the restart into `orders.py`. Check: as above, and the deploy test with a case in the making passes
- [ ] 1.5 Move pages, headers and API into `web.py`. `server.py` only starts them. Check: scenarios and browser tests unchanged and green, and the old start command works
- [ ] 1.6 Describe the modules in `docs/ARCHITECTURE.md`. Check: every file it names exists

**Stop here and decide again.** The code is easier to read and to change, the game still needs no packages, and nothing below is needed for that to be useful.

## 2. Packages on the Sprite, not used yet

- [ ] 2.1 Add `fastapi` and `uvicorn` to `pyproject.toml` and `uv.lock`. CI runs the Python tests with 3.14 as well. Check: `uv sync --locked` and the tests pass on both versions
- [ ] 2.2 pip-audit in CI and in the daily check, and Dependabot for `uv`. Check: an old version with a known weakness turns the job red, and the deploy does not wait for this job
- [ ] 2.3 Tests in `tests/test_deploy.py` for every scenario of `package-deploys`, with a pretend `uv`. Check: they fail first
- [ ] 2.4 `deploy.sh` also sends `pyproject.toml` and `uv.lock`. `install_release.sh` installs into `venvs/` with the whole command from the design, writes `complete` into the folder at the end, makes a folder without it again, writes `venv.txt` (ignored by git, like `commit.txt`), and removes unused folders after a good deploy. Check: 2.3 passes
- [ ] 2.5 `server.py` changes to the Python that `venv.txt` names. It compares `sys.prefix` with that folder to know that it has switched. Still the old web part. Check: `/health` answers, the process number stays the same, and it switches once and not forever
- [ ] 2.6 After the merge, on the Sprite: go back with `--back` and forward again, look at memory and disk before and after, and note how many open files the service may have (`ulimit -n`). Check: the numbers are in the issue

The live site still runs today's server, only with another Python.

## 3. FastAPI beside the old web part

- [ ] 3.1 `app.py` with all addresses, the middleware for headers around the finished app, compression, our own error answers and the live view. Not used live. Plain `python3 game/server.py` will stop working with the switch, so change `run-game.sh`, `README.md` and `playwright.config.mjs` to `uv run`, and add `uv` to the browser job in CI. Check: the scenarios and browser tests pass on both servers in CI
- [ ] 3.2 Scenarios for what is new with threads: 50 viewers, an OpenRouter that never answers, 200 silent connections, a viewer who leaves and gives the place back, a restart with an open live view. Check: each passes on both servers, and each fails when the design's answer to it is taken out
- [ ] 3.3 Start in the order port, queue, serve. The server tries for 10 seconds to get the lock on the queue before it counts as a second copy, and serves nothing until then. Check: with the port taken, the server ends and nod gets no message. A new server started while the old one waits for a viewer takes up the queue, and no waiting case is lost
- [ ] 3.4 On the Sprite, try it on the spare port with a copy of the live data in a folder of its own, with no way to reach nod or OpenRouter. Check: the same answers as the live server for pages and case list, and memory noted. Delete the copy
- [ ] 3.5 The switch: a pull request of one line. Check: `check_site.sh` for both addresses, the live view through the Worker, and a case that was being written goes on
- [ ] 3.6 Order one case, after asking for the money. Check: it passes from order to ending

Way back: revert 3.5.

## 4. Pydantic at the edges

- [ ] 4.1 Models for an order and a play. Check: scenarios unchanged, same codes and words
- [ ] 4.2 A model for a saved job. Check: a damaged entry costs only itself, and a copy of the live queue loads completely
- [ ] 4.3 A model for the shape of a draft, with sentences for nod. Check: every broken draft in today's tests still becomes a repair and never a crash, and every case in the repo passes

## 5. Finish

- [ ] 5.1 Remove the old web part and the choice between both. Check: scenarios and browser tests pass, and going back one version is tested
- [ ] 5.2 A decision record that replaces 0001, with what lost. Update `docs/ARCHITECTURE.md`, `docs/PRODUCT.md` if needed, and the README. Check: no document still says that the game needs no packages
- [ ] 5.3 `openspec archive server-foundation`. Check: `openspec validate --all --strict`
- [ ] 5.4 A release with a name, chosen by the owner

## Later, only if the owner says yes

No tasks yet. **Pydantic AI** for the solver and the small repair needs a first result of #140, a small call through the connector with a placeholder key, and evals that are no worse than today (decision 13). **SQLModel** is advised against, and would first need a way for the bridge and the scripts on the Sprite to get packages (decision 14). Each would be a change of its own.
