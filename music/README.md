# Music

These scripts make the soundtracks in `game/assets`, `music-*.mp3`. The jazz trio is not here: the browser makes it itself, in `game/score.js`.

```sh
uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py            # all, in about three minutes
uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py /tmp noir  # one, into another folder
uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py flac       # the files to take home
uv run --no-project --with numpy==2.5.3 --with mido==1.3.3 python music/make.py labels     # only their covers and facts
```

It needs `ffmpeg`, and for the recorded instruments `fluidsynth` and its sound font: `apt install ffmpeg fluidsynth fluid-soundfont-gm`. The first run loads the recorded notes from npm, about 3 MB, into `music/samples`. The same versions give the same files, byte for byte.

- **The tunes are our own.** In `noir.py`, `jazz.py` and `space.py` every sound is worked out from sine waves and noise. `marine.py`, `chase.py` and `bollywood.py` are played with recordings of single notes from `samples.py`. Whose they are, and what their licences ask for: [CREDITS.md](CREDITS.md).
- **`noir.py`, `jazz.py`, `space.py`, `marine.py`, `chase.py`, `bollywood.py`:** the chords, the tune and the instruments of each track. **`samples.py`:** the recorded instruments. **`studio.py`:** what they share, and how a loop closes without a gap.
- **Two files for a track.** `hurry` makes the second layer, which gets louder as time runs out. It has the length of its tune.
- **After a change of length:** set `seconds` of the track in `game/score.js`. It must be a whole number of samples at 44.1 and at 48 kHz, so a multiple of 1/300 second.
- **Listen before you commit.** A test can measure loudness and clicks, but not whether it sounds good.

## The files to take home

`game/assets/take-home-*.flac` are what players download at `/take-home`, in CD quality. The game itself does not play them.

- **Exact loops.** Each file plays its tune twice, and its end fits its start. Many players, such as Spotify, pause for a moment when they repeat a file. So the music fades in the last quarter of a second, and the pause falls into silence, right before the first beat.
- **The jazz trio** is recorded from `game/score.js` in a browser, at its calm tempo. `make.py flac trio` runs `trio.mjs` for it, and that needs `npm install` and `npx playwright install chromium`.
- **Covers and facts.** Each file holds its cover from `covers/`, and its title, genre, tempo, number and credits from `TITLES` in `studio.py`. After a change to those, run `make.py labels`: it takes seconds and copies the sound bit for bit.
- **The covers** are 1200 by 1200 pixels, drawn with Muse in the style of `game/make_art.py`. The titles are real text, set in Jost on a small page, and in [Shrikhand](https://fonts.google.com/specimen/Shrikhand) for "Bombay 1974". Each also has "onthefly.cc" on it.
- **After a change:** the page shows the size of each file, from `MEGABYTES` in `game/game.js`. A test compares them.
