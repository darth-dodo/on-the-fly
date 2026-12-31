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

**Changed again on 31 December 2026: covers and names inside the files.** From [#414](https://github.com/darth-dodo/on-the-fly/issues/414). The owner wanted a cover and all the facts about a track in a music player. They are in the FLAC files themselves, because a player looks nowhere else. The sound is the same, bit for bit. It cost one more version of all eight files in the repo, about 73 MB, and about 0.3 MB more to download for each.
