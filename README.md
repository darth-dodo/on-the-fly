<h1 align="center">On the Fly</h1>

<p align="center">
  <b>An AI agent writes the mystery. You catch the thief.</b><br>
  A detective game in your browser, and the world is the map.
</p>

<p align="center">
  <a href="https://github.com/darth-dodo/on-the-fly/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/darth-dodo/on-the-fly/ci.yml?branch=main&style=flat-square&label=CI" alt="CI status"></a>
  <a href="https://github.com/darth-dodo/on-the-fly/releases/latest"><img src="https://img.shields.io/github/v/release/darth-dodo/on-the-fly?style=flat-square&label=release" alt="Latest release"></a>
  <a href="#for-developers"><img src="https://img.shields.io/badge/tests-1%2C800%2B-1d5a59?style=flat-square" alt="More than 1,800 tests"></a>
  <a href="https://codecov.io/gh/darth-dodo/on-the-fly"><img src="https://img.shields.io/codecov/c/github/darth-dodo/on-the-fly/main?style=flat-square&label=Python%20coverage" alt="Test coverage of the Python code, measured by Codecov"></a>
  <a href="#licence"><img src="https://img.shields.io/badge/code-MIT-a13a2b?style=flat-square" alt="The code has the MIT licence"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Fly.io%20Sprite-24175B?style=flat-square&logo=flydotio&logoColor=white" alt="Fly.io Sprite">
  <img src="https://img.shields.io/badge/nod%20by%20n8n-EA4B71?style=flat-square&logo=n8n&logoColor=white" alt="nod by n8n">
  <img src="https://img.shields.io/badge/OpenRouter-6566F1?style=flat-square&logo=openrouter&logoColor=white" alt="OpenRouter">
  <img src="https://img.shields.io/badge/Python%203.12%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12 or newer">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white" alt="Pydantic">
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/JavaScript%2C%20no%20framework-F7DF1E?style=flat-square&logo=javascript&logoColor=black" alt="JavaScript without a framework">
  <img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Cloudflare-F38020?style=flat-square&logo=cloudflare&logoColor=white" alt="Cloudflare">
</p>

<p align="center">
  <a href="https://onthefly.cc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/home-dark.jpg">
      <img src="docs/pictures/home-light.jpg" width="860" alt="The home page. A figure in a long coat with a small red bag walks past a brick railway viaduct in Berlin, towards the television tower. The buttons say: Play the Berlin case, and Have nod write yours. Below them are links to the tour and to today's mystery">
    </picture>
  </a>
</p>

<h3 align="center">
  <a href="https://onthefly.cc">Play a case</a> &nbsp;·&nbsp;
  <a href="https://onthefly.cc/tour">Watch the two minute tour</a> &nbsp;·&nbsp;
  <a href="https://onthefly.cc/story">Order your own</a>
</h3>

<p align="center">Free, and no account needed. Made for <a href="https://fly.io/hackmas/">Fly.io Hack-mas 2026</a>.</p>

<p align="center">
  <a href="#how-it-uses-nod-and-flyio">nod and Fly.io</a> &nbsp;·&nbsp;
  <a href="#how-a-case-gets-written">How it works</a> &nbsp;·&nbsp;
  <a href="#for-developers">For developers</a> &nbsp;·&nbsp;
  <a href="#read-more">Docs</a>
</p>

## Where did the thief go?

You are in Seville, and the thief has just left. Two witnesses know something:

> **Night porter:** "They asked for a corkscrew and a map of the hills. One of those is usually enough."
>
> **Dockside cook:** "They packed swimming things for a Christmas on the beach, and asked me to keep the turkey light."

| Bordeaux | Cape Town | Luanda |
|---|---|---|
| Famous vineyards lie all around | Famous vineyards lie close by | Grew rich on offshore oil |
| Midsummer falls in June | Midsummer falls in December | Midsummer falls in December |
| Cars drive on the right | Cars drive on the left | Cars drive on the right |

Only one city fits both clues. You never need to know the place, because the guidebook is open. [Take this case](https://onthefly.cc/1798369295620) to see whether you are right.

Do that four times, work out which of five suspects it was, and make the arrest before time runs out. In some cases, one witness lies.

<p align="center"><img src="docs/pictures/chase.jpg" width="860" alt="A chase in Lisbon. The clock shows 66 hours to the buyer. A money changer has given a clue, one witness knows the way and one saw the thief. Below them are the first cities to choose from, each with three facts"></p>

## How it uses nod and Fly.io

**An agent like nod needs its own computer to work on. Fly.io gave it one.**

- **The agent:** [nod](https://github.com/n8n-io/nod), n8n's open source agent, looks up real places on the web and writes the story around what it finds.
- **The Sprite:** nod and its web browser run on one [Fly Sprite](https://fly.io/sprites), right next to the game. It sleeps when nobody plays.
- **The connector:** OpenRouter. It adds the key to every AI call, so the key is never on the machine.

<p align="center">
  <a href="https://onthefly.cc/tour"><img src="game/assets/share-tour.jpg" width="560" alt="The wall of 22 suspects around the words On the Fly. It leads to the tour"></a><br>
  <a href="https://onthefly.cc/tour">The tour</a>: two minutes with Flynn, the detective
</p>

**Short on time?** Watch the tour, then play [today's mystery](https://onthefly.cc/daily), about ten minutes. A new order usually takes two to five.

## What you get

| | |
|---|---|
| ✍ **[Your own mystery](https://onthefly.cc/story)** | Choose who is playing, where it starts and the mood. nod writes a new case in a few minutes, while you watch it work |
| 🔎 **[More than 50 finished ones](https://onthefly.cc/mysteries)** | Around the world in five days, or across Berlin or Mumbai in one |
| 🗓 **[A daily mystery](https://onthefly.cc/daily)** | The same one for everyone, with a result to share |
| 🏛 **Real thefts** | Cases inspired by an old theft, with the true story and its source at the end |
| 🦊 **[Vesper mode](https://onthefly.cc/vesper)** | A rival who makes the chase harder, once you have solved a case perfectly |
| 📮 **[Postcards](https://onthefly.cc/postcards)** | One to collect from every place you reach |
| 🎷 **[Eleven soundtracks](https://onthefly.cc/take-home)** | From midnight jazz to old Hindi film chases, all our own, free to download |

<p align="center"><img src="docs/pictures/cities.jpg" width="860" alt="The same figure in Lisbon, Mumbai, Seville, Berlin, Hobart and Kraków, by sunset and by night"></p>

## How a case gets written

Nobody marks their own work. Everybody does what they are good at:

<table>
  <tr>
    <td width="33%"><img src="game/assets/how-write.jpg" alt="An android in a black hat and trench coat types at a desk at night"></td>
    <td width="33%"><img src="game/assets/how-test.jpg" alt="Another robot follows footprints with a lantern"></td>
    <td width="33%"><img src="game/assets/how-solve.jpg" alt="Five dark figures behind glass, and a red bag on the floor"></td>
  </tr>
  <tr>
    <td valign="top"><b>It gets planned and written.</b> Our code picks the thief and a fair route. An AI model words the clues about the way. nod researches the five stops and writes the story.</td>
    <td valign="top"><b>Others test it.</b> Code checks 15 rules. Then a model from another company judges the clues without seeing the answer.</td>
    <td valign="top"><b>You solve it.</b> Playing uses no AI at all. The page only reads the finished case.</td>
  </tr>
</table>

**Every case has to earn its place.** What is not fair yet is written again, and only a case that passes reaches you. We keep trying ways to write better ones, and [the experiments](docs/experiments.md) tell how each went.

## For developers

**New to the repo?** Open it in [Claude Code](https://claude.com/claude-code) and type `/guide`: it starts the game, shows you around and helps with a first change.

<details>
<summary><b>What it is built with</b></summary>

| Part | Built with |
|---|---|
| **The agent** | [nod](https://github.com/n8n-io/nod) in Docker, with `claude-haiku-5.5` |
| **The other AI models** | `claude-sonnet-5.6` words the clues, `gpt-6-luna` tests them, and `muse-image-2` paints, all through OpenRouter |
| **The server** | Python, FastAPI and Pydantic on a Fly Sprite. Cases are plain JSON files, with two small SQLite databases beside them |
| **The game** | Plain JavaScript, HTML and CSS: no framework, no build step, no packages |
| **In front** | A Cloudflare Worker for the domain, the pictures and a copy of the home page, and R2 for the album and the tour |
| **The checks** | pytest, pytest-bdd, Playwright, Lighthouse, Ruff, mypy, ESLint, Bandit and zizmor, in GitHub Actions. A merge deploys by itself |

</details>

<details>
<summary><b>How a case gets written, step by step</b></summary>

```mermaid
flowchart TB
  you([You order]) --> plan[Our code picks the thief<br>and a fair route]
  plan --> clues[A model words the clues<br>about the way, one at a time]
  clues --> nod[nod researches the stops<br>and writes the story]
  nod --> check{15 rules in code,<br>then a second AI<br>judges the clues}
  check -- fair --> paint[A third AI<br>paints it]
  paint --> play([Ready to play])
  check -- unfair --> again[Only what failed<br>is rewritten]
  again --> check
  check -- still unfair --> bin([Thrown away])
```

The places and the facts behind the clues come from our own tables, built from Wikipedia: 314 cities, 103 places in Berlin and 93 in Mumbai. There is one hidden kind of chase without a table. For that one, nod builds the route too.

</details>

<details>
<summary><b>Decisions and trade-offs</b></summary>

| Decision | Why | What it costs |
|---|---|---|
| [Nobody marks their own work](docs/adr/0002-nobody-marks-their-own-work.md) | A writer is a poor judge of its own clues, so code and a model from another company decide | Good stories are sometimes thrown away |
| [Code builds the route](docs/adr/0031-code-builds-the-route.md), nod writes the story | A fair puzzle is logic, and a good story needs research and wit | Only places in our tables can be stops, and a mistake in a table reaches players |
| [Everything on one Sprite](docs/adr/0005-one-machine-and-a-bridge.md) | The agent and the game share a folder, and need no storage or message service between them | If the Sprite is down, so is the game |
| [Fixed choices, no free text](docs/adr/0010-fixed-choices.md) | A stranger cannot slip instructions to the agent | You cannot name a friend in your case |
| [Plays are counted, players are not](docs/adr/0011-count-without-tracking.md) | The game needs to know which cases work, not who you are | No accounts, so your ranks stay in one browser |

All of them, with what lost, are in the [decision records](docs/adr/README.md).

</details>

<details>
<summary><b>Run it locally</b></summary>

**Play offline.** This puts the whole game and all public cases, more than 50, into one file, `on-the-fly.html`. Open it in a browser, with no server and no network:

```sh
python3 scripts/bundle.py
```

**Run the server.** With [uv](https://docs.astral.sh/uv/), run this and open http://localhost:8080. It installs the packages, and Python too if yours is older than 3.12:

```sh
uv run --no-dev python game/server.py
```

</details>

<details>
<summary><b>Write new cases</b> (more setup, and it costs money)</summary>

The scripts assume the author's folder layout:

- a working checkout of [nod](https://github.com/n8n-io/nod) in `../nod`, with Docker running and Node 24.21 or newer
- an OpenRouter API key, in the `.env` file named at the top of `run-game.sh`
- ffmpeg, for the pictures

Then, in two terminals:

```sh
LLM_MODEL=anthropic/claude-haiku-5.5 ./run-nod.sh
./run-game.sh
```

Every attempt is paid from your OpenRouter account, also when the case is thrown away.

</details>

<details>
<summary><b>Tests and coverage</b></summary>

| Tests | How many | Coverage |
|---|---|---|
| Python: the rules, the server, the scripts, the deploys | 1,506 | 94% of lines and branches |
| JavaScript: the game's rules and the Cloudflare Worker | 310 | 100% of the Worker's lines. The game's is not measured |
| Browser: whole chases, on a phone and a laptop | 293 | Each one in Chromium and in WebKit |

Counted on 2 January 2027. GitHub runs all of them on every pull request, and refuses one that brings Python or the Worker under 88%.

```sh
make install                              # needs uv and Node 24 or newer
make check                                # lint, security rules and all tests except the browser ones
npx playwright install chromium webkit    # once, for the next line
make browser                              # plays the game in Chromium and WebKit, and tries the offline file
make lighthouse                           # accessibility, size and speed, needs Chrome
```

The browser tests play every story in the repo to the end. Lighthouse asks for all 100 points for accessibility, in light and dark.

The server needs FastAPI, Pydantic and Uvicorn. Everything else in `pyproject.toml` and `package.json` only checks the game, and the pages need nothing.

</details>

## Read more

| Document | For |
|---|---|
| [Product](docs/PRODUCT.md) | What a player can do, the rules, privacy, limits, and what is not built yet |
| [Architecture](docs/ARCHITECTURE.md) | How it works, with diagrams, the API, deploys and running the live site |
| [Decision records](docs/adr/README.md) | Why it is built this way, and what lost |
| [Experiments](docs/experiments.md) | What we tried to get fairer cases, with the results |
| [Design](docs/DESIGN.md) | How it looks, and why |
| [Changelog](CHANGELOG.md) | What changed in each version. A pull request adds its lines in [changelog.d](changelog.d/README.md) |

<details>
<summary><b>Reports</b></summary>

[Making cases cheaper](docs/reports/2026-12-cheaper-cases.md) · [faster loading](docs/reports/2026-12-faster-loading.md) · [moving the server to FastAPI](docs/reports/2026-12-move-to-fastapi.md) · [the stories, ranked](docs/reports/2026-12-stories-ranked.md) · [thirty stories for the front](docs/reports/2027-01-thirty-stories.md)

</details>

## Licence

**The code** has the [MIT licence](LICENSE): use it, change it and share it, and keep the notice.

**Not under MIT, all rights reserved:** the stories, the pictures and covers, the characters (Flynn, Vesper and the suspects), the recorded voices, and the music, also its tunes in the scripts. You may play the game, and keep and play the music you download. Ask before you use them in something of your own. The work of others keeps its own licence, see [CREDITS.md](CREDITS.md).

## Credits

Inspired by the mysteries of Dan Brown and Agatha Christie, by the city by city *Noir* books of Akashic Books, by *Where in the World Is Carmen Sandiego?* and by the board game *Scotland Yard*. On the Fly is an independent project, not connected to any of them. Its characters, cases and pictures were made for this game.

Cases are researched and written by [nod](https://github.com/n8n-io/nod), made by [n8n](https://n8n.io). The game runs on [Fly.io Sprites](https://fly.io/sprites).

The tunes are our own. Some are played with recorded notes from [tonejs-instruments](https://github.com/nbrosowsky/tonejs-instruments) (CC BY 3.0) and FluidR3 by Frank Wen (MIT). The fonts are Jost and Courier Prime (SIL Open Font License). The pictures were drawn with Meta's Muse. [CREDITS.md](CREDITS.md) names everybody, and says what each licence asks for.
