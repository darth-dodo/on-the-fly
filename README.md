<h1 align="center">On the Fly</h1>

<p align="center">
  <b>An AI agent writes the mystery. You catch the thief.</b><br>
  A detective chase through real places. Free to play.
</p>

<p align="center">
  <a href="https://onthefly.cc">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/home-dark.jpg">
      <img src="docs/pictures/home-light.jpg" width="860" alt="The home page. A figure in a long coat with a small red bag walks past a brick railway viaduct in Berlin, towards the television tower. The two buttons say: Play the Berlin case, and Have nod write yours">
    </picture>
  </a>
</p>

<h3 align="center"><a href="https://onthefly.cc">Play it now at onthefly.cc</a></h3>

<p align="center">
  An AI agent called <a href="https://github.com/n8n-io/nod">nod</a> writes the cases.<br>
  Our code and an AI model from another company check that each new one is fair.
</p>

<p align="center">
  <a href="docs/PRODUCT.md">The product</a> &nbsp;·&nbsp;
  <a href="docs/ARCHITECTURE.md">Architecture</a> &nbsp;·&nbsp;
  <a href="docs/DESIGN.md">Design</a> &nbsp;·&nbsp;
  <a href="#run-it-locally">Run it locally</a>
</p>

<p align="center">Made for <a href="https://fly.io/hackmas/">Fly.io Hack-mas 2026</a></p>

## The game

Something has been stolen, and the thief is on the way to a buyer. Question witnesses, work out where the thief went next, and name one of five suspects before time runs out. In some cases, one witness lies.

<p align="center"><img src="docs/pictures/chase.jpg" width="860" alt="A chase in Lisbon. The clock shows 66 hours to the buyer. A money changer has given a clue, one witness knows the way and one saw the thief. Below them are the first cities to choose from, each with three facts"></p>

Some chases cross the world in five days. Others cross Mumbai or Berlin in one.

<p align="center"><img src="docs/pictures/cities.jpg" width="860" alt="The same figure in Lisbon, Mumbai, Seville, Berlin, Hobart and Kraków, by sunset and by night"></p>

Or [have nod write yours](https://onthefly.cc/story): say who is playing and send nod to work. You can watch it work.

## How a case gets written

<table>
  <tr>
    <td width="33%"><img src="game/assets/how-write.jpg" alt="An android in a black hat and trench coat types at a desk at night"></td>
    <td width="33%"><img src="game/assets/how-test.jpg" alt="Another robot follows footprints with a lantern"></td>
    <td width="33%"><img src="game/assets/how-solve.jpg" alt="Five dark figures behind glass, and a red bag on the floor"></td>
  </tr>
  <tr>
    <td valign="top"><b>nod writes it.</b> n8n's open source agent reads about real places on the web and writes a chase through five of them.</td>
    <td valign="top"><b>Others test it.</b> Code checks 15 rules. Then a model from another company judges the clues without seeing the answer.</td>
    <td valign="top"><b>You solve it.</b> Playing uses no AI at all. The page only reads the finished case.</td>
  </tr>
</table>

```mermaid
flowchart TB
  you([You order]) --> nod[nod researches<br>and writes]
  nod --> check{Code and a<br>second AI check}
  check -- fair --> paint[A third AI<br>paints it]
  paint --> play([Ready to play])
  check -- "unfair: repair it,<br>at most twice" --> nod
  check -- still unfair --> bin([Thrown away])
```

**It is strict.** Of the first 48 orders on record, up to 29 December 2026, 26 became a case you can play. An attempt cost about 42 cents of AI on average, noted on 27 December 2026.

**It is not perfect.** The checks catch unfair cases, not dull ones. The older cases were partly edited by hand, and nod did not write the London one.

## Why a Sprite

nod needs a real computer: it runs as six Docker containers, one of them a web browser. A [Fly Sprite](https://fly.io/sprites) runs those next to the game, so the two can share a folder. It sleeps when nobody plays, stays awake while a case is being written, and never holds the key to the AI models.

## Run it locally

**Just play.** Open `game/index.html` in a browser. Two cases work with no server and no network.

**Play all saved cases.** With [uv](https://docs.astral.sh/uv/), run this and open http://localhost:8080. It installs the packages, and Python too if yours is older than 3.12:

```sh
uv run --no-dev python game/server.py
```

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
<summary><b>Run the tests</b></summary>

```sh
make install                              # needs uv and Node 24 or newer
make check                                # lint, security rules and all tests except the browser ones
npx playwright install chromium webkit    # once, for the next line
make browser                              # plays the game in Chromium and WebKit, and tries the offline file
make lighthouse                           # accessibility, size and speed, needs Chrome
```

The server needs FastAPI, Pydantic and Uvicorn. Everything else in `pyproject.toml` and `package.json` only checks the game, and the pages need nothing. To build the whole game as one offline file, `on-the-fly.html`, run `python3 scripts/bundle.py`.

</details>

## Read more

- **New to the repo?** Open it in [Claude Code](https://claude.com/claude-code) and type `/guide`: it starts the game, shows you around and helps with a first change
- [PRODUCT.md](docs/PRODUCT.md): what a player can do, the rules, privacy, limits, and what is not built yet
- [ARCHITECTURE.md](docs/ARCHITECTURE.md): how it works and why, with diagrams, the API, deploys and running the live site
- [Decision records](docs/adr/README.md): why it is built this way, and what lost
- [Making cases cheaper](docs/reports/2026-12-cheaper-cases.md): where nod's money went, with the measurements
- [Faster loading](docs/reports/2026-12-faster-loading.md): what made the game slow to open, what we changed, and the measurements
- [Moving the server to FastAPI](docs/reports/2026-12-move-to-fastapi.md): how we split the work, and what the tests found
- [The stories, ranked](docs/reports/2026-12-stories-ranked.md): which ones are good, why, and which texts to fix
- [Thirty stories for the front](docs/reports/2027-01-thirty-stories.md): the scores behind the shelves since January 2027
- [Experiments with nod's brief](docs/experiments.md): what we tried to get better first drafts, also what lost
- [DESIGN.md](docs/DESIGN.md): how it looks, and why
- [CHANGELOG.md](CHANGELOG.md): what changed in each version. A pull request adds its lines in [changelog.d](changelog.d/README.md)

## Licence

**The code** has the [MIT licence](LICENSE): use it, change it and share it, and keep the notice.

**Not under MIT, all rights reserved:** the stories, the pictures and covers, the characters (Flynn, Vesper and the suspects), the recorded voices, and the music, also its tunes in the scripts. You may play the game, and keep and play the music you download. Ask before you use them in something of your own. The work of others keeps its own licence, see [CREDITS.md](CREDITS.md).

## Credits

Inspired by the mysteries of Dan Brown and Agatha Christie, by the city by city *Noir* books of Akashic Books, by *Where in the World Is Carmen Sandiego?* and by the board game *Scotland Yard*. On the Fly is an independent project, not connected to any of them. Its characters, cases and pictures were made for this game.

Cases are researched and written by [nod](https://github.com/n8n-io/nod), made by [n8n](https://n8n.io). The game runs on [Fly.io Sprites](https://fly.io/sprites).

The tunes are our own. Some are played with recorded notes from [tonejs-instruments](https://github.com/nbrosowsky/tonejs-instruments) (CC BY 3.0) and FluidR3 by Frank Wen (MIT). The fonts are Jost and Courier Prime (SIL Open Font License). The pictures were drawn with Meta's Muse. [CREDITS.md](CREDITS.md) names everybody, and says what each licence asks for.
