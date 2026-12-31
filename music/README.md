# Music

These scripts make the soundtracks in `game/assets`, `music-*.mp3`. The jazz trio is not here: the browser makes it itself, in `game/score.js`.

```sh
uv run --no-project --with numpy==2.5.3 python music/make.py            # all, in about two minutes
uv run --no-project --with numpy==2.5.3 python music/make.py /tmp noir  # one, into another folder
uv run --no-project --with numpy==2.5.3 python music/make.py flac       # the tunes without loss, into music/flac
```

It needs `ffmpeg`. The same version of numpy and ffmpeg gives the same files, byte for byte.

- **No recordings.** Every sound is worked out from sine waves and noise, and the tunes are our own. Nothing here has a licence of somebody else.
- **`noir.py`, `jazz.py`, `space.py`:** the chords, the tune and the instruments of each track. **`studio.py`:** what they share, and how a loop closes without a gap.
- **Two files for a track.** `hurry` makes the second layer, which gets louder as time runs out. It has the length of its tune.
- **After a change of length:** set `seconds` of the track in `game/score.js`. It must be a whole number of samples at 44.1 and at 48 kHz, so a multiple of 1/300 second.
- **Listen before you commit.** A test can measure loudness and clicks, but not whether it sounds good.

## The FLAC files

`flac/` has the tune of all five soundtracks in CD quality, to keep and to play elsewhere. The game does not load them, and a deploy leaves them out. Each is one round of the loop and starts again without a gap.

Four come from the scripts, and are the same sound the MP3 files in the game are made of. `jazz-trio.flac` is a recording of what `game/score.js` plays while a player reads clues, once through its 16 bars. The browser plays it a little differently each time, so no script makes this file again.
