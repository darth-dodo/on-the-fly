# On the Fly

A browser detective game. You chase a thief from place to place by questioning witnesses, working out where the thief went next, and naming the right suspect before time runs out. An AI agent researches and writes new cases.

**Play it: https://on-the-fly-canvf.sprites.app**

Made for the Fly.io Hack-mas 2026. The finished cases are ready to play. Pick one from the home page or from "All mysteries", or have nod write a new one: pick Worldwide, Mumbai or Berlin, what was stolen, what the clues are about and the mood, and whether everyone can play it or only people with the link. Three are written at a time, and the rest wait in a queue.

**State on 27 December 2026:** the game is live and public. Two new cases have been attempted on the Sprite. The first was turned down as unfair. The second passed every check after one repair, was painted, and can be played. The older cases were written on a Mac, and several were edited by hand.

## How a case gets written

1. **[nod](https://github.com/n8n-io/nod)**, n8n's open source personal agent, researches the places on the public web and writes the case as a JSON file.
2. **Code** sets fair travel times and checks 12 rules, for example that no clue names the next stop.
3. **A solver from another company** judges every route against the clues, without being told the answer. nod writes with a Claude model and the solver is an OpenAI model, so the writer does not mark its own work.
4. If there are problems, nod gets two chances to fix them. A third unfair draft is thrown away.
5. **An image model** paints each stop. If a picture fails, the case still plays.

Playing a case uses no AI. The checks catch unfair cases, not dull ones: see the open quality problem in the [spec](docs/SPEC.md).

## Why a Sprite

- nod needs a real computer: it runs as several Docker containers, including a browser. The Sprite runs those and the game side by side.
- The game reads the file nod saves straight from a shared folder.
- A Sprite pauses when idle. The game asks it to stay awake while a case is being written.
- The OpenRouter key stays in a Sprite connector, so no AI provider key is stored on the machine.

## Run it locally

**Just play.** Open `prototype/index.html` in a browser. Two cases work with no server and no network.

**Play all saved cases.** With Python 3.12 or newer, run this and open http://localhost:8080. It needs no packages:

```sh
python3 prototype/server.py
```

**Write new cases.** This takes more setup, and the scripts assume the author's folder layout:

- a working checkout of [nod](https://github.com/n8n-io/nod) in `../nod`, with Docker running and Node 24.21 or newer
- `../cantastorie/.env` containing `OPENROUTER_API_KEY=...`. That is another project, used here only for the key
- ffmpeg, for the pictures

Then, in two terminals:

```sh
LLM_MODEL=anthropic/claude-haiku-5.5 ./run-nod.sh
./run-game.sh
```

New cases cost real money on your OpenRouter account, about 40 cents an attempt, and an unfair case is thrown away.

## Tests

```sh
make install                              # needs uv and Node 24 or newer
make check                                # lint, security rules and all tests except the browser ones
npx playwright install chromium webkit    # once, for the next line
make browser                              # plays the game in Chromium and WebKit, and tries the offline file
```

`package.json` and `pyproject.toml` list only tools that check the game. The game and its server need none of them.

The server is tested in Python. The game itself runs in the browser, so its rules are tested with Node, and whole games are played with Playwright. The browser tests use a local server and never order a real case.

To build the whole game as one offline file, `on-the-fly.html`, run `python3 scripts/bundle.py` from the repo root.

## Continuous integration and deployment

GitHub Actions runs `make lint` with `make secrets`, `make test` and `make browser` side by side on every pull request. If a browser test fails, its screenshots and traces are kept for 7 days. One last job, `CI Success`, passes only if all of them did. After a merge to `main` the checks run again, and if `CI Success` passes, `scripts/deploy.sh`:

1. stops if a newer version is already live,
2. copies the commit to the Sprite and tries it on a spare port,
3. installs it and checks it on the Sprite,
4. checks the public address: the commit, both pages, their scripts and the case list. If step 3 or 4 fails, it goes back to the previous version.

A deploy never waits for stories. The game saves its queue, and after a restart it picks up the cases nod is still writing. To go back to an older version, revert the newer commit. `tests/test_deploy.py` runs these scripts against a pretend Sprite.

Once a day, GitHub runs `scripts/check_site.sh` against the public address. If the site is down the run fails, and GitHub emails whoever last changed the schedule. It does not notice low OpenRouter credit.

To take a case off the site, or bring it back with `--show`, run this. It works at once. Without an id it lists every generated case. If `prototype/cases/cases.db` is ever damaged, delete it and hide the cases again.

```sh
fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/prototype/hide.py <id>
```

Saved cases and pictures on the Sprite are never removed. The deploy needs one repository secret, `SPRITE_TOKEN`, a Fly token limited to this Sprite. It does not change nod itself or the settings of the Sprite's services.

## Versions

[CHANGELOG.md](CHANGELOG.md) lists what changed in each version. A pull request adds its lines as a file in [changelog.d](changelog.d/README.md), and the `release-manager` skill collects them into a version, a tag and a GitHub release. Merging deploys, with or without a release.

## How it is deployed

Everything runs on one Fly Sprite. The game is a Sprite service on port 8080, the only public part. nod runs from its self-host compose file plus `scripts/nod-sprite.compose.yaml`, which shares its workspace folder with the game. A second service, `scripts/nod_gateway.py`, lets nod's server container, and not its browser, use the OpenRouter connector.

How the parts work together, with diagrams, is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). How it looks, and why, is in [docs/DESIGN.md](docs/DESIGN.md). Settings, security, costs and known gaps are in [docs/SPEC.md](docs/SPEC.md).

## Credits

Cases are researched and written by [nod](https://github.com/n8n-io/nod), made by [n8n](https://n8n.io).
