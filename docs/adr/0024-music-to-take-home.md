# Players download the music from our own server

Not live yet: it goes live with the pull request that adds this file.

`/take-home` offers the five soundtracks as FLAC files. They are in this repo and on our server, and each plays its tune twice and then ends.

**What lost:**

- **Downloads from GitHub.** Releases would stay small, but players would leave the site, and GitHub would see each download.
- **The bare loop of the game.** It has no gap in the game, which joins it itself. Other players pause when they repeat a file: about 9 ms in the test in Chrome, and the owner heard it at once.
- **Three rounds instead of two.** About 60 MB in all instead of 40.

**Consequences:** each deploy uploads about 40 MB more, on top of 26, and the repo keeps every version of a file for good. So a file is made again only for a good reason.

Written on 31 December 2026 from [#354](https://github.com/darth-dodo/on-the-fly/issues/354). Four more files came later, and one of the first five went out. Together the eight are about 71 MB.

**Changed on 31 December 2026: each file is a loop again.** The owner wanted the downloads to loop perfectly, and a last chord makes a repeat sound like a restart. A bare loop had failed before, because players such as Spotify pause for a moment when they repeat a file. So now each file is exactly two rounds long, without a last chord, and the music takes a breath in the last quarter of a second. The pause falls into that silence, right before the first beat. The join between the two rounds has no breath and no pause.

**What it costs:** a player that repeats without a pause has the short breath, too, once every two rounds. And a player that does not repeat stops without an ending.

**Changed again on 31 December 2026: MP3 instead of FLAC, with covers and names inside.** From [#414](https://github.com/darth-dodo/on-the-fly/issues/414). The owner wanted a cover and all the facts about a track in a music player, and could not import the FLAC files in Spotify. The MP3 files worked. Both kinds side by side lost, because a player should not have to choose. The files are 38 MB together instead of 71.

**What it costs:** an MP3 leaves out a part of the sound, though hardly anybody hears it at 320 kbit/s. A player that ignores what the file says about its length adds up to 0.05 seconds of silence at the repeat, inside the short breath.

**The title track has an ending, since 1 January 2027.** It tells a whole case, up to the arrest, so its file plays once and is not a loop. In the game it starts again like the others.
