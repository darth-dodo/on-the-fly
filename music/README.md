# Music

These scripts make the soundtracks in `game/assets`, `music-*.mp3`. The jazz trio is not here: the browser makes it itself, in `game/score.js`.

```sh
uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py            # all, in about five minutes
uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py /tmp noir  # one, into another folder
uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py home       # the files to take home
```

It needs `ffmpeg`, and for the recorded instruments `fluidsynth` and its sound font: `apt install ffmpeg fluidsynth fluid-soundfont-gm`. The first run loads the recorded notes from npm, about 6 MB, into `music/samples`. The same versions give the same files, byte for byte.

- **The tunes are our own.** In `noir.py`, `jazz.py` and `space.py` every sound is worked out from sine waves and noise. `marine.py`, `chase.py`, `bollywood.py`, `vesper.py` and `title.py` are played with recordings of single notes from `samples.py`. Whose they are, and what their licences ask for: [CREDITS.md](CREDITS.md).
- **`noir.py`, `jazz.py`, `space.py`, `marine.py`, `chase.py`, `bollywood.py`, `vesper.py`, `title.py`:** the chords, the tune and the instruments of each track. **`samples.py`:** the recorded instruments. **`studio.py`:** what they share, and how a loop closes without a gap.
- **Two files for a track.** `hurry` makes the second layer, which gets louder as time runs out. It has the length of its tune.
- **After a change of length:** set `seconds` of the track in `game/score.js`. It must be a whole number of samples at 44.1 and at 48 kHz, so a multiple of 1/300 second.
- **Listen before you commit.** A test can measure loudness and clicks, but not whether it sounds good.

## The files to take home

`game/assets/take-home-*.mp3` are what players download at `/take-home`, with 320 kbit/s. The game itself does not play them.

- **Exact loops.** Each file plays its tune twice, and its end fits its start. An MP3 has a little silence around its sound, and the file says how much, so a player can leave it out. Many players, such as Spotify, pause for a moment when they repeat a file. So the music fades in the last quarter of a second, and the pause falls into silence, right before the first beat. Only the title track plays once, because it has an ending.
- **The jazz trio** is recorded from `game/score.js` in a browser, at its calm tempo. `make.py home trio` runs `trio.mjs` for it, and that needs `npm install` and `npx playwright install chromium`.
- **Covers and facts.** Each file holds its cover from `covers/`, and its title, genre, tempo, number and credits from `TITLES` in `studio.py`. After a change to those, make the files again. That also makes the small cover for the page; then run `python3 game/make_art.py --webp`.
- **The covers** are 1200 by 1200 pixels, drawn with Muse in the style of `game/make_art.py`. The titles are real text, set in Jost on a small page, and in [Shrikhand](https://fonts.google.com/specimen/Shrikhand) for "Bombay 1974". Each also has "onthefly.cc" on it.
- **The whole album** is a zip at `https://files.onthefly.cc/on-the-fly-soundtrack.zip`, which "The soundtrack" links to. `album.py` makes it from the files, in the order of its `STORY`. It is not in the repo, and it does not change by itself: after a change to a file, make it and send it again, with wrangler signed in to Cloudflare. [ADR 0032](../docs/adr/0032-the-album-from-r2.md) says why it has a place of its own.

  ```sh
  python3 music/album.py /tmp
  npx wrangler r2 object put on-the-fly-files/on-the-fly-soundtrack.zip --remote --file /tmp/on-the-fly-soundtrack.zip \
    --content-type application/zip --cache-control "public, max-age=86400" \
    --content-disposition 'attachment; filename="On the Fly - The Soundtrack.zip"'
  ```
- **After a change:** the page shows the size of each file, from `MEGABYTES` in `game/game.js`. A test compares them.
