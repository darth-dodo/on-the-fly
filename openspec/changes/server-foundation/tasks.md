# Tasks

Not scheduled. Nothing starts before the owner has chosen a date.

Each group is its own issue and one or more pull requests to `main`, so each goes live by itself. The scenarios of #145 and the browser tests may not change in groups 1 to 5. `make check` and `make browser` pass at the end of every group.

## 0. Before the start

- [ ] 0.1 #143 (small repairs) is merged and live. #137 (guidebook) and #139 (play counts) are merged. Check: a new case went from order to ending with all of them
- [ ] 0.2 The scenarios of #145 are merged and run in CI, and the start command is one setting. Check: they pass on today's server
- [ ] 0.3 Compare them with `specs/` here. Check: every scenario of `public-web` and `case-writing` has a test from the outside, or a line saying which existing test covers it. Missing ones are added against today's server first
- [ ] 0.4 The owner has answered the open questions in `design.md`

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
- [ ] 2.4 `deploy.sh` also sends `pyproject.toml` and `uv.lock`. `install_release.sh` installs into `venvs/`, writes `venv.txt` (ignored by git, like `commit.txt`), and removes unused folders after a good deploy. Check: 2.3 passes
- [ ] 2.5 `server.py` changes to the Python that `venv.txt` names. Still the old web part. Check: `/health` answers, and the process number stays the same
- [ ] 2.6 After the merge, on the Sprite: go back with `--back` and forward again, look at memory and disk before and after, and check that a restart waits until the old process is gone. Check: the numbers are in the issue

The live site still runs today's server, only with another Python.

## 3. FastAPI beside the old web part

- [ ] 3.1 `app.py` with all addresses, the middleware for headers, compression, our own error answers and the live view. Not used live. Check: the scenarios and browser tests pass on both servers in CI
- [ ] 3.2 Scenarios for what is new with threads: 50 viewers, an OpenRouter that never answers, 200 silent connections, a restart with an open live view. Check: each passes on both servers, and each fails when the design's answer to it is taken out
- [ ] 3.3 Start in the order port, queue, serve. Check: with the port taken, the server ends and nod gets no message
- [ ] 3.4 On the Sprite, try it on the spare port with a copy of the live data in a folder of its own, with no way to reach nod or OpenRouter. Check: the same answers as the live server for pages and case list, and memory noted. Delete the copy
- [ ] 3.5 The switch: a pull request of one line. Check: `check_site.sh` for both addresses, the live view through the Worker, and a case that was being written goes on
- [ ] 3.6 Order one case, after asking for the money. Check: it passes from order to ending

Way back: revert 3.5.

## 4. Pydantic at the edges

- [ ] 4.1 Models for an order and a play. Check: scenarios unchanged, same codes and words
- [ ] 4.2 A model for a saved job. Check: a damaged entry costs only itself, and a copy of the live queue loads completely
- [ ] 4.3 A model for the shape of a draft, with sentences for nod. Check: every broken draft in today's tests still becomes a repair and never a crash, and every case in the repo passes

## 5. Pydantic AI, only if it measures up

- [ ] 5.1 #140 is built and has a first result for today's solver. Check: the result is in the repo
- [ ] 5.2 On the Sprite: one small call through the connector with a placeholder key. Check: it answers, and the cost arrives. If not, stop this group
- [ ] 5.3 Solver and small repair through Pydantic AI, with its own repeats switched off. Check: a stand-in that fails counts exactly the calls of today
- [ ] 5.4 Run the evals with text output and with typed output, after asking for the money. Check: no more fair stops refused and no more broken stops let through than today. If neither is as good, close this group and write down why

## 6. SQLModel, only if the owner says yes against the advice

- [ ] 6.1 First decide how the bridge and the scripts on the Sprite get their packages, because they share this code. Check: a decision record
- [ ] 6.2 Replace the functions in `records.py` and `hide.py` one by one. Check: a copy of the live databases gives the same report before and after

## 7. Finish

- [ ] 7.1 Remove the old web part and the choice between both. Check: scenarios and browser tests pass, and going back one version is tested
- [ ] 7.2 A decision record that replaces 0001, with what lost. Update `docs/ARCHITECTURE.md`, `docs/PRODUCT.md` if needed, and the README. Check: no document still says that the game needs no packages
- [ ] 7.3 `openspec archive server-foundation`. Check: `openspec validate --all --strict`
- [ ] 7.4 A release with a name, chosen by the owner
