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

### 13. Pydantic AI for our own AI calls: yes

Decided by the owner on 28 December 2026, to give the inputs and outputs of these calls a fixed structure. It covers the small repair and the solver. nod stays the writer.

**Types alone do not make a case fair.** In a test of today's small repair with real models, on the draft of a rejected case, every new text passed our coded rules. The problems went from 8 to 3 and stayed there, so the case would still have been thrown away. What was left were clues that the solver could not lead back to a fact. In one leg new words alone could not help, and the model did not answer `null`. So the benefit is a known shape and less lost work, not more fair cases, and nothing may rely on the model saying `null`.

The evals of #140 are the check before each of the two goes live, not a condition for building it.

Everything marked "tried" ran against a pretend OpenRouter. No real AI call was made.

**What goes in.** A `Leg` has the city where its witnesses stand, its `Option`s (normally `option_1` to `option_3`, each with a name and its facts, `fact_1` to `fact_3`), its `Clue`s (normally two, each with role and words), and what the prompt needs today: the next stop, the line after a wrong turn, the taken words. The solver gets the same models without the next stop, the lines and the roles. An `Objection` has its text, its leg, and the clues and roles it is about. The prompt text is built from these models. First they produce exactly today's text, which a test compares. Only then the output changes.

The input models also take a draft that breaks our rules: any number of options, facts and clues, or none. The solver is asked about those too, so that nod hears everything at once. The answer keeps its fixed shape: fields for something the draft does not have are ignored, and a fourth fact cannot be named. That can cost one objection too many, but only in a draft that our rules refuse anyway.

**What comes out.**

```python
class Fit(BaseModel):  # solver: which fact proves the clue, or null
    clue_1: Fact | None  # Fact = Literal["fact_1", "fact_2", "fact_3"]
    clue_2: Fact | None


class LegVerdict(BaseModel):
    option_1: Fit
    option_2: Fit
    option_3: Fit
    outside_1: str | None  # what a player would have to know
    outside_2: str | None
    gives_away: bool


class LegRepair(BaseModel):  # small repair, made for each request
    grid: Grid  # clue_1, clue_2: the options each fits. Written before the words
    new: NewWords | None  # null: no words can save this leg
```

`NewWords` is made for each request with `create_model`. It has a field for each clue that was asked for, and one for a role only where a role was asked for. So nothing else can be answered.

The solver names a fact by its number instead of copying it. A copy that is not word for word costs a second call today, and that can no longer happen. But copying may also help the model to judge, so the evals must show that this is no worse. If it is worse, the text of the fact comes back as a string, and today's comparison with it.

**How the answer is asked for: `NativeOutput`.** The provider keeps to the schema while it writes.

- **Thinking stays.** Tried: the request carries `reasoning` with today's effort beside the schema, for both models.
- **`ToolOutput` lost.** With thinking, Pydantic AI can only offer the tool to Claude and not force it, so an answer in plain text is refused. If the tool is forced, OpenRouter silently drops the thinking (Pydantic AI's documentation). With less thinking the solver turned down fair cases twice as often.
- **`PromptedOutput` lost.** It adds the schema to our prompt, and nothing makes the model keep to it.
- **Written out, never left to the library:** `NativeOutput(..., strict=True)`. For the same bare type it chose the native way for Sonnet and a forced tool for Luna. And as soon as a field has a default, which a missing word needs, it sends `strict: false` and the field is no longer required (both tried).
- **`require_parameters: true` is needed.** OpenRouter's list says that both models support `structured_outputs`. But of the five providers of claude-sonnet-5.6, two do not (28 December). This setting keeps our calls away from them.

**The schema holds nothing from the case.** Anthropic compiles each new schema before the model starts, for up to 180 seconds, and answers 429 when there are too many different ones. So names and facts are in the prompt, and the schema only knows `option_2` and `fact_1`. The solver has one schema for all cases. The repair has one for each set of clues it was asked for, and most second questions are a new one too. That is fine for a few orders a day, and the evals note how long the first call with a new schema takes. Descriptions are part of the schema, so they are fixed too.

**What a type guarantees, and what stays our code.**

- **Type:** the shape, every leg, option and clue answered, only known numbers, a role only where it was asked for.
- **Our code:** the rules in `check_case.py`, the length of a clue, words that clash, `fact_3` of an option that has two facts, and everything about fairness. Anthropic does not enforce lengths, and no type knows whether a clue is fair.

**Paid work is never thrown away for its shape.** This happened with a real case: an extra field `note`. Tried with the models above:

- An extra field is ignored, at every depth.
- A word that is missing or of the wrong type becomes an empty text. Our rules refuse just that one, and the good ones stay.
- The grid is in the schema but not checked when read (`SkipValidation`). It helps the model to think, and we never use it. When it was checked, one wrong option in it lost all the good words.
- A leg without `new` counts as unanswered, not as `null`. Only a written `null` sends the leg to nod.

**The second try stays our own loop.** An output validator with `ModelRetry` was tried as the alternative. It is not simpler:

- It asks for the whole first schema again, so the model rewrites the good clues too, and pays for them. In the try it changed a good one. Our own store of good clues is needed all the same.
- If the second call fails, the run ends with an error and the first answer is only in that store.

In our loop the second question continues the conversation (`message_history`) with a smaller type: only the clues that are still wrong. One budget of two calls for each small repair, as today. Pydantic AI sends the model's thinking back with it, which today's code does not. That is what Anthropic expects, but it adds tokens, so the evals note the cost.

**No hidden repeats.** `max_retries=0` for the client, `retries={"output": 0}` for the agent, and `UsageLimits(request_limit=1)` for each run. Tried: a 503 and an unreadable answer were one call each. Our own rules for a second call stay the only ones. Today's limits for each call stay too: 20,000 tokens with the thinking, and 300 seconds. Both are set by us, because the client would wait 600.

**The cost of every call reaches `records.py`.** Each run gets its own `RunUsage`, so cost and tokens are known even when the answer is refused or cut off (tried). It becomes a row in `calls`, like nod's calls, with two new columns: the thinking tokens, and a mark that the call is our own. Without the mark, the report of the repairs would add a refused small repair to nod's part, which starts in the same second, and count it twice. So that report leaves marked rows out. A table that exists gets the columns with `ALTER TABLE`, because `CREATE TABLE IF NOT EXISTS` adds none. Today the solver's cost is only in the server's log, and the thinking of neither call is kept. Older versions name the columns they write, so they work with the new ones.

**The connector.** Pydantic AI refuses an empty key, and on the Sprite the key is empty, because the connector adds the real one. A placeholder word then goes out as `Authorization: Bearer <word>`, where today no such header is sent. It must be tried on the Sprite before anything is built on it. If the connector does not replace it, an HTTP client of our own removes the header.

**Loaded only when needed.** Loading it costs about 65 MB and less than a second. So `solving.py` imports it inside the functions that call an AI, and a server that writes no case, like the trial of a deploy, never loads it. Three writer threads at once worked (45 calls, no error).

**Tests** use `FunctionModel` and `TestModel`, with `ALLOW_MODEL_REQUESTS = False`. `TestModel` needs a profile that allows native output. The stand-in for OpenRouter in the scenarios answers in the new shape when the request has a schema. The scenarios themselves do not change.

**What speaks against it:** 11 more packages and the memory, for two kinds of call. The code gets clearer, not much shorter: reading and checking the shape goes, while the prompts, the rules and the loop stay. And a schema can change how a model judges, which only the evals can show.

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
- **[Tests are changed together with the code and hide a mistake]** The scenarios and browser tests may not change in groups 1 to 5. The review checks this.
- **[A typed answer makes the solver stricter or milder]** It decides which cases are thrown away. So the evals of #140 run before it goes live, and it goes live alone, so that one revert takes it back.
- **[The provider refuses or delays a schema]** It counts as a failed call under today's rules: the solver is asked once more, and a small repair goes to nod. A case is never saved without a verdict.

## Migration

Groups 1 to 6 in `tasks.md`. Going back is a revert of the last merge, or `install_release.sh --back` on the Sprite. No saved file changes its form, except for two more columns in the records (decision 13), so an older version can read everything a newer one wrote. Before the switch, a copy of the live queue, cases and databases is loaded by the new server on a separate folder. The copy stays on the Sprite.

## Open Questions

For the owner:

1. **When:** A, B or C in the proposal?
2. **SQLModel:** leave it out, as advised, or build it all the same?
3. **Release:** small merges and one named release at the end, as advised, or one branch and one switch?

To be found out while building: memory and the limit of open files on the Sprite. Whether the connector accepts a placeholder key. Whether the solver judges as well with numbers of facts as with copied ones. How long a schema takes to compile.
