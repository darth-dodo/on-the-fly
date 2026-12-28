<h1 align="center">On the Fly</h1>

<p align="center">
  <b>An AI agent writes the mystery. You catch the thief.</b><br>
  A detective chase through real places, in your browser.
</p>

<p align="center">
  <a href="https://onthefly.cc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/home-dark.jpg">
      <img src="docs/pictures/home-light.jpg" width="860" alt="The home page. A figure in a long coat walks down a steep street in Lisbon with a small red bag. The button says: Play the Lisbon case">
    </picture>
  </a>
</p>

<h3 align="center"><a href="https://onthefly.cc">Play it now</a></h3>

<p align="center">
  <a href="#how-a-case-gets-written">How a case gets written</a> &nbsp;·&nbsp;
  <a href="#why-a-sprite">Why a Sprite</a> &nbsp;·&nbsp;
  <a href="#run-it-locally">Run it locally</a> &nbsp;·&nbsp;
  <a href="docs/ARCHITECTURE.md">Architecture</a>
</p>

<p align="center">Made for <a href="https://fly.io/hackmas/">Fly.io Hack-mas 2026</a></p>

## The game

Something has been stolen, and the thief is already on the move. Question witnesses, work out where they went next, and name the right suspect before time runs out. Some chases cross the world in five days. Others cross Mumbai or Berlin in one.

<p align="center"><img src="docs/pictures/chase.jpg" width="860" alt="A chase in Lisbon. The clock shows 125 hours left. A money changer has given a clue, and three departures are on the board"></p>

Played them all? Have nod write a new one: press "Surprise me", or pick the place, what was stolen, what the clues are about and the mood. Then watch it work, live.

<p align="center"><img src="docs/pictures/cities.jpg" width="860" alt="The same figure in Lisbon, Mumbai, Seville, Berlin, Hobart and Kraków, by sunset and by night"></p>

## How a case gets written

<table>
  <tr>
    <td width="33%"><img src="game/assets/how-write.jpg" alt="A small robot types at a desk at night"></td>
    <td width="33%"><img src="game/assets/how-test.jpg" alt="Another robot follows footprints with a lantern"></td>
    <td width="33%"><img src="game/assets/how-solve.jpg" alt="Five dark figures behind glass, and a red bag on the floor"></td>
  </tr>
  <tr>
    <td valign="top"><b>nod writes it.</b> <a href="https://github.com/n8n-io/nod">nod</a>, n8n's open source personal agent, reads about real places on the web and writes a chase through five of them.</td>
    <td valign="top"><b>Another AI tests it.</b> A model from a different company must solve the case without the answer. If a clue is unfair, nod has to fix it.</td>
    <td valign="top"><b>You solve it.</b> Playing uses no AI at all. The page only reads the finished case.</td>
  </tr>
</table>

```mermaid
flowchart LR
  you([You choose]) --> nod[nod researches<br>and writes]
  nod --> rules{12 rules<br>in code}
  rules --> solver{A second AI<br>tries to solve it}
  solver -- fair --> paint[Painted]
  paint --> play([Ready to play])
  rules -- broken --> nod
  solver -- unfair --> nod
  solver -- "unfair three times" --> bin([Thrown away])
```

**It is strict.** nod gets two chances to fix a draft. In December 2026, 2 of 12 attempts became a case you can play, at about 42 cents of AI per attempt. nod writes with a Claude model and the solver is an OpenAI model, so the writer does not mark its own work.

**It is not perfect.** The checks catch unfair cases, not dull ones: see the open quality problem in the [spec](docs/SPEC.md). The older cases were written on a Mac, and several were edited by hand.

## Why a Sprite

- **nod needs a real computer.** It runs as several Docker containers, including a browser. A [Fly Sprite](https://fly.io/sprites) runs those and the game side by side.
- **They share a folder.** The game reads the file nod saves, straight from disk.
- **It sleeps when nobody plays.** The game asks it to stay awake while a case is being written.
- **No AI key on the machine.** The OpenRouter key stays in a Sprites connector.

## Run it locally

**Just play.** Open `game/index.html` in a browser. Two cases work with no server and no network.

**Play all saved cases.** With Python 3.12 or newer, run this and open http://localhost:8080. It needs no packages:

```sh
python3 game/server.py
```

**Write new cases.** This takes more setup, and the scripts assume the author's folder layout:

- a working checkout of [nod](https://github.com/n8n-io/nod) in `../nod`, with Docker running and Node 24.21 or newer
- an OpenRouter API key, in the `.env` file named at the top of `run-game.sh`
- ffmpeg, for the pictures

Then, in two terminals:

```sh
LLM_MODEL=anthropic/claude-haiku-5.5 ./run-nod.sh
./run-game.sh
```

New cases cost real money on your OpenRouter account, about 40 cents an attempt, and an unfair case is thrown away.

## For developers

How the parts work together, with diagrams, is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). How it looks, and why, is in [docs/DESIGN.md](docs/DESIGN.md). Settings, security, costs and known gaps are in [docs/SPEC.md](docs/SPEC.md).

<details>
<summary><b>Tests</b></summary>

```sh
make install                              # needs uv and Node 24 or newer
make check                                # lint, security rules and all tests except the browser ones
npx playwright install chromium webkit    # once, for the next line
make browser                              # plays the game in Chromium and WebKit, and tries the offline file
```

`package.json` and `pyproject.toml` list only tools that check the game. The game and its server need none of them.

The server is tested in Python. The game itself runs in the browser, so its rules are tested with Node, and whole games are played with Playwright. The browser tests use a local server and never order a real case.

To build the whole game as one offline file, `on-the-fly.html`, run `python3 scripts/bundle.py` from the repo root.

</details>

<details>
<summary><b>Continuous integration and deployment</b></summary>

GitHub Actions runs `make lint` with `make secrets`, `make test` and `make browser` side by side on every pull request. If a browser test fails, its screenshots and traces are kept for 7 days. One last job, `CI Success`, passes only if all of them did. After a merge to `main` the checks run again, and if `CI Success` passes, `scripts/deploy.sh`:

1. stops if a newer version is already live,
2. copies the commit to the Sprite and tries it on a spare port,
3. installs it and checks it on the Sprite,
4. checks the public address: the commit, both pages, their scripts and the case list. If step 3 or 4 fails, it goes back to the previous version.

A deploy never waits for stories. The game saves its queue, and after a restart it picks up the cases nod is still writing. To go back to an older version, revert the newer commit. `tests/test_deploy.py` runs these scripts against a pretend Sprite.

Once a day, GitHub runs `scripts/check_site.sh` against both public addresses. If the site is down the run fails, and GitHub emails whoever last changed the schedule. It does not notice low OpenRouter credit.

To put one of your own private cases on "All mysteries", or take it back with `--undo`. It works at once too. Whoever has its address can still open it after `--undo`, and a case that is also in the repo becomes public again with the next deploy.

```sh
fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/game/publish.py <id>
```

To take a case off the site, or bring it back with `--show`, run this. It works at once. Without an id it lists every generated case. If `game/cases/cases.db` is ever damaged, delete it and hide the cases again.

```sh
fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/game/hide.py <id>
```

To see how many attempts at a new case passed, why the others failed, where the time went, and how often each case was started, solved and lost:

```sh
fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/game/records.py
```

https://onthefly.cc is a small Cloudflare Worker that passes each request on to the Sprite, because a Sprite has no domains of its own. It is not part of a deploy. After a change in `cloudflare/`, run `npx wrangler deploy` in that folder.

A deploy never removes saved cases and pictures on the Sprite. The skill `clean-up` does, after a yes for each. The deploy needs one repository secret, `SPRITE_TOKEN`, a Fly token limited to this Sprite. It does not change nod itself or the settings of the Sprite's services.

</details>

<details>
<summary><b>What runs on the Sprite</b></summary>

Everything runs on one Fly Sprite. The game is a Sprite service on port 8080, the only public part. nod runs from its self-host compose file plus `scripts/nod-sprite.compose.yaml`, which shares its workspace folder with the game. A second service, `scripts/nod_gateway.py`, lets nod's server container, and not its browser, use the OpenRouter connector.

</details>

<details>
<summary><b>Versions</b></summary>

[CHANGELOG.md](CHANGELOG.md) lists what changed in each version. A pull request adds its lines as a file in [changelog.d](changelog.d/README.md), and the `release-manager` skill collects them into a version, a tag and a GitHub release. Merging deploys, with or without a release.

</details>

## Credits

Cases are researched and written by [nod](https://github.com/n8n-io/nod), made by [n8n](https://n8n.io). The game runs on [Fly.io Sprites](https://fly.io/sprites).
