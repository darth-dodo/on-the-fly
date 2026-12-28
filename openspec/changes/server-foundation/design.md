# Design

## Context

Measured on 28 December 2026, on a Mac with Python 3.14.3 and the newest versions on that day: FastAPI 0.169.1, Uvicorn 0.58.0, Starlette 1.11.2, Pydantic 2.14.4, Pydantic AI (slim) 2.84.0, SQLModel 0.0.53. "Tried" below means a small server or script that was run for this plan, not a page that was read.

What shapes the design:

- The queue, the live lines and the locks are in the memory of one process.
- Three writer threads run for many minutes each. nod itself is outside and goes on when the game restarts.
- The Sprite has Python 3.14.8 and `uv`. Its services are set by hand and start `python3 server.py` in `on-the-fly/prototype`, a link to `game`.
- A deploy copies files over the live folder and never deletes any.
- `nod_gateway.py`, `records.py`, `publish.py`, `hide.py` and `clean.py` run on their own with the system's `python3`.

## Goals / Non-Goals

**Goals**
- Someone new finds the queue, the solver or a page by the name of a file.
- After every group the live site works, and one revert goes back.
- The scenarios of #145 pass on the old and on the new server without a change.

**Non-Goals**
- More than one process or machine, another database, Redis, accounts.
- Changes to the page, the rules of a fair case, the prompts, or nod.
- Generated API pages. Nobody but our own page uses the API.

## Decisions

### 1. One Uvicorn process

`jobs`, `told`, the limits and the lock on the queue live in memory, so a second process would see another queue and take orders past the limit. Load is no reason either: the slow work is waiting for AI.

**Lost:** several workers with the queue in SQLite or Redis. It solves a problem we do not have, and `only_copy` would need a replacement.

### 2. Case writing stays in threads

`make_case` waits, sleeps and reads files. The three threads and their locks are tested, also across restarts. They start and end independently of FastAPI.

The start file opens the port first, then takes up the queue, then serves, by handing the open socket to Uvicorn. That is today's order, with one addition: it tries for up to 10 seconds to get the lock on the queue, before it serves anything (decision 6). With FastAPI's `lifespan` alone the queue would start before the port is known to be free, and a server that then fails to start could already have sent something to nod.

**Lost:** making the pipeline `async`. It is a rewrite of the most delicate part for no gain. FastAPI's background tasks: they belong to a request and do not survive a restart.

### 3. Which routes are plain `def`, and a small pool for AI

Routes are plain `def`, except the live view, `/api/credit` and the two `POST` routes. Those are `async`. The `POST` routes read the body, for 30 seconds at most, and then all three run today's function in a thread. `/api/credit` and `/api/new` use a limiter with 5 places.

Starlette runs `def` routes in a pool of 40 threads. Today every request has its own thread, without a limit. That difference is the largest risk of the move:

- **The live view.** Tried with the stream as a normal generator that waits, as today: with 50 viewers, a page did not answer within 8 seconds. As an `async` generator that sleeps between looks at the new lines: 2 milliseconds with the same 50 viewers. So the live view is `async` and looks twice a second. The limit of 50 viewers stays.
- **The check of the AI credit.** It may take 6 seconds, and everyone waits behind one lock. 40 people on the front page would fill the pool. So those two routes get the limiter of their own (`anyio.CapacityLimiter`), which a plain `def` route cannot have.

**Lost:** everything `async`. One forgotten blocking call would then stop the whole site, while a blocking `def` route stops one of 40. A larger pool: it moves the limit and does not remove it.

### 4. One list of what FastAPI must not do by itself

Tried on a new app, and all different from today's server:

- `HEAD` on a `GET` route answers 405. Pages and files need both methods. Uptime checks and link previews use it.
- `/docs` and `/openapi.json` are public. Switched off.
- `/a/` leads to `/a` with 307 and an address that contains the host. Switched off (`redirect_slashes=False`). Our own 301 stays.
- Wrong input answers 422 with a copy of the input and its own wording. Our words and codes stay, through our own handlers for errors.
- Addresses arrive decoded, so `/%6cisbon` would become a second address of `/lisbon`. Today it is a 404. The raw path is matched, as now.
- Unknown methods answer 405, today 501, and `GET /api/new` answers 405, today 404. Nobody depends on it, so this is accepted.
- Uvicorn logs every address, and with it the ids of private cases. Switched off (`access_log=False`).
- Answers are HTTP/1.1 instead of 1.0, so connections stay open and the live view comes in chunks. Accepted. The Worker in front must be tried with it.
- A connection that never sends a request stays open. It was still open after 34 seconds, today it ends after 30. It holds no thread, but it holds an open file. With only 128 of them allowed, the review saw the new server still failing after 35 seconds, while today's answered again after 40. So the limit on the Sprite is looked up in group 2, and a scenario with 200 such connections checks the rest.

The body of a `POST` is read by hand up to 1,000 bytes, after the header `X-New-Case` was checked. FastAPI would read a body of any size first.

Security headers, `X-Robots-Tag` and `Cache-Control` go on in one small ASGI middleware, so that no route and no error can forget them. It is wrapped around the finished app, not added with `add_middleware`: Starlette answers a 500 outside of those, and that answer had none of our headers (tried both ways).

### 5. Starlette's compression, and a plain stream

`GZipMiddleware` with `minimum_size=1` and level 6. It leaves pictures and `text/event-stream` alone by default (Starlette's documentation), and an empty 204 stayed empty when tried.

The live view is a `StreamingResponse`. FastAPI's own `EventSourceResponse` sends `Cache-Control: no-cache`, while ours must say `no-store, no-transform`, so that nothing between us and the browser packs or keeps the lines.

### 6. A restart does not wait for viewers

Tried: with one open live view, Uvicorn does not end on a stop signal until the viewer leaves. With `timeout_graceful_shutdown=2` it was gone after 2.2 seconds, even with a writer thread busy for a minute. Browsers connect again by themselves.

Ctrl+C in development keeps today's immediate exit, or Python would wait for the writers.

**The next server has to wait for the lock.** While Uvicorn waits for a viewer, its port is already free (tried). So a new server can start, find the queue locked by the old one, and leave it alone for as long as it lives. Today the old one ends at once. Therefore a new server tries for 10 seconds before it counts as a second copy. It serves nothing in that time: an order saved before the old queue is loaded would overwrite it.

### 7. One environment for each lock file, outside the live folder

```
/home/sprite/
  venvs/<python version>-<start of the lock file's hash>/
  incoming/   game/venv.txt names its environment
  on-the-fly/ game/venv.txt
  previous/   game/venv.txt
```

`install_release.sh` installs into that folder with the Sprite's own Python, then writes `venv.txt` beside `commit.txt`. The folder is made where it stays, because environments contain their own path.

```sh
UV_PROJECT_ENVIRONMENT=<folder> UV_PYTHON_DOWNLOADS=never \
  uv sync --frozen --no-dev --no-build --python "$(command -v python3)"
```

The install ends by writing a file `complete` into the folder. A folder without it is deleted and made again. `uv sync` alone does not notice missing files: with one file of FastAPI deleted, it reported success and the import still failed (tried).

- **Going back is one step.** Code and `venv.txt` travel together, so `previous` points to its own packages.
- **Hashes.** `uv.lock` holds one for every file. Tried with a changed hash: `uv` refused to install. `--no-build` means that no package runs its own code during the install.
- **Same lock file, same folder.** Most deploys change no package. They find a complete folder and install nothing.
- **Old folders.** After a good deploy, all but those of the live and the previous version are deleted. They hold nothing but packages. This is the one exception to "a deploy never deletes", and it never looks inside the live folder.
- **Space.** On a Mac 12 MB for the web part and 51 MB with Pydantic AI. The Sprite has far more free.

**Python 3.14:** all packages of this plan have ready-made files for Python 3.14 on Linux (`uv pip compile` with `--only-binary :all:` for that platform). CI must run the tests with 3.14 too, because the Sprite does.

**Lost:** packages inside the live folder (copying over them mixes two versions), a container (nod's are there, but the game's folders, its keep-awake command and its service are not), and installing with `pip` into the system.

### 8. The start file switches to the environment by itself

`server.py` stays the name that the service starts. If `venv.txt` is there, it replaces itself (`os.execv`) with the Python of that environment. It knows that it has switched when `sys.prefix` is that folder. Comparing the paths of the two Pythons does not work, because both lead to the same file (tried). The process number stays the same (tried), so services and the trial on the spare port work as before. Without `venv.txt` it runs as it is, which is how `uv run python game/server.py` starts it on a developer's computer.

The settings of the service on the Sprite do not change. So going back to a version without packages also just works.

**Lost:** a new start command in the service. It is set by hand outside the repo, and an old version could not be started with it.

### 9. No module may be called `queue`

#144 names a module "queue". A file `game/queue.py` hides Python's own `queue`, and `ThreadPoolExecutor` then fails at import (tried). It would be worse than a failed deploy: files are never deleted, so it would also break the version we go back to. The module is called `orders`. A test compares all names in `game/` and `scripts/` with `sys.stdlib_module_names`.

### 10. Old and new web part side by side for a while

`web.py` (today's) and `app.py` (FastAPI) use the same modules. One line in the start file chooses, and an environment variable overrides it for tests. The scenarios of #145 run against both. The switch is a pull request of one line, and so is the way back. The old one goes in the last group.

**Lost:** one long branch with everything and a single switch, as #144 says. Every other change would conflict with it for as long as it lives, and nothing would be proven live until the most dangerous moment. The big release can still be one: small merges, one name at the end.

### 11. What runs on its own stays without packages

`records.py`, `publish.py`, `hide.py`, `clean.py`, `nod_gateway.py` and what they import (`check_case.py`) must work with the system's Python. Today they do: each imports with `python3 -S`, which hides all packages. That command becomes a test.

- The bridge keeps nod connected to its model. It must not depend on a deploy of the game or on an environment that may be replaced.
- The commands in the documentation and in the skills stay as they are.

So Pydantic stays out of `check_case.py`. The models sit at the edges, in `orders`, `web` and `writing`.

### 12. Pydantic at the edges, plain dictionaries inside

Models for an order, a play, a saved job, and the shape of a draft. A draft is checked before our rules read it, and each mistake becomes a sentence for nod with the place in the file. Today every such mistake is one vague message with Python's error.

Saved cases keep all their fields, also unknown ones, because old cases must load. The rules of a fair case stay our own code and work on the same dictionaries.

**Lost:** models everywhere. All rules, tests and old files would change at once, for no safety that the edges do not give.

### 13. Pydantic AI: later, only if the owner says yes, and behind the measurements

Tried against a pretend OpenRouter:

- **Address and key.** `OpenRouterProvider(base_url=..., api_key=...)` works with the connector's address. An empty key is refused, and on the Sprite the key is empty, because the connector adds the real one. So it gets a placeholder word. That sends `Authorization: Bearer <word>`, where today no such header is sent. Whether the connector replaces it must be tried on the Sprite first.
- **Cost.** `result.usage.cost` was the cost that OpenRouter reported, the number we log today.
- **Repeated calls.** The client underneath sends a failed call up to 3 times by itself. Wrong output is asked for again, 2 calls in all. Our own code already repeats once, so these would multiply. Both are switched off, and our rule stays the only one.
- **Typed answers change the question.** By default the answer is asked for as a tool call, and with `PromptedOutput` a text and a format are added to our prompt. The solver decides which cases are thrown away, and #137 tuned its prompt by measuring. So typed answers are a change of the solver, not of the plumbing.

Therefore: first the evals of #140, on today's code. Then Pydantic AI, with plain text output and then with typed output. The better one stays, if it is at least as good as today's.

**An honest view:** what it replaces is one function of about 15 lines (`chat` in #143), for about 65 MB of memory and 11 more packages. It pays off if more kinds of AI call follow. For two calls it is a matter of taste.

### 14. SQLModel: later, only if the owner says yes, and advised against

There are two databases with six small tables. They are written by about ten short functions in `records.py` and two in `hide.py`.

- The bridge, `hide.py`, `clean.py` and `publish.py` use these functions with the system's Python. With SQLModel all of them would need the environment, against decision 11.
- The hard parts are the reports and "a broken record never stops a case". Neither gets shorter.
- It adds about 25 MB of memory and does not change a table by itself: moving a column would need yet another tool.
- Records, the other idea, had its last release in March 2024.

It would earn its place with real accounts, relations or a larger database. Until then: `sqlite3`. **This is the owner's choice**, because it was asked for.

### 15. Pydantic Evals: not for the start

#140 starts with the standard library, as planned. Pydantic Evals would never be on the Sprite, so it can replace that script later.

### 16. Updates and known weaknesses

- **Dependabot** with `package-ecosystem: "uv"` (supported, says GitHub's documentation), once a month in one grouped pull request, and at once for a known weakness. Such a pull request passes all checks and is merged by the owner like any other.
- **pip-audit** on the exported lock file, in CI and in the daily check of the live site, because a weakness is usually found after the merge. Tried on this set of packages: none known on that day. In CI it must not stop the deploy of an urgent repair, so it runs beside the checks the deploy waits for.

## Memory

Peak of a process after the import, second run, on a Mac:

- Python alone: 12 MB. With today's standard modules: 22 MB. Today's whole server after one request: 33 MB.
- FastAPI and Uvicorn: 50 MB
- the same with Pydantic AI: 115 MB
- the same with SQLModel instead: 75 MB

So about 30 MB more for the web part and about 95 MB more with Pydantic AI. During a deploy a second copy runs for some seconds. The Sprite had about 1 GB free on 28 December, and three cases at once have not been measured. It is measured there in group 2.

## Risks / Trade-offs

- **[A route blocks all others]** Decision 3, and a scenario with 50 viewers and an OpenRouter that never answers.
- **[The install fails or takes long]** It happens before the switch. The old version runs until the trial has answered.
- **[The package server cannot be reached]** No deploy with new packages then. Deploys without new packages find their folder and need no download. Group 2 checks that.
- **[The switch loses a case]** The same queue file and the same steps, tested with a real restart from the old to the new server while a case is written, and back.
- **[Tests are changed together with the code and hide a mistake]** The scenarios and browser tests may not change in groups 1 to 4. The review checks this.

## Migration

Groups 1 to 5 in `tasks.md`. Going back is a revert of the last merge, or `install_release.sh --back` on the Sprite. No saved file changes its form, so an older version can read everything a newer one wrote. Before the switch, a copy of the live queue, cases and databases is loaded by the new server on a separate folder. The copy stays on the Sprite.

## Open Questions

For the owner:

1. **When:** A, B or C in the proposal?
2. **SQLModel:** leave it out, as advised, or build it all the same?
3. **Pydantic AI:** later with the condition of decision 13, or only when there are more AI calls?
4. **Release:** small merges and one named release at the end, as advised, or one branch and one switch?

To be found out while building: memory and the limit of open files on the Sprite. Whether the connector accepts a placeholder key matters only for Pydantic AI.
