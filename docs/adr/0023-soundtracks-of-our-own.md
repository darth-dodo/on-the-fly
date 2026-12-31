# Players choose the soundtrack, and all of it is our own

The settings panel has five soundtracks. The jazz trio stays the first choice, and the browser makes it itself. The other four are MP3 files, because making them takes a computer about a minute. Scripts in `music/` make them from sine waves and noise. There are no recordings and no borrowed tunes, so nothing in this public repo has somebody else's licence.

A file cannot play faster the way the trio does when time is short. So each has a second layer that gets louder instead, such as a pulse or bongos.

**What lost:**

- **One new soundtrack for everybody.** The owner wanted a choice.
- **Making all five in the browser.** The new ones take too long to work out there.
- **Dark mode as a button of its own in the header.** Four icons do not fit at 320 px, so it moved into the panel. "Easier to read" kept its button, because who needs it should not have to search.

**Consequences:** the game has 5.1 MB more files, but a browser loads only the chosen track, at most 1.5 MB, and only with the music on. If a file does not load, the trio plays. The offline game has only the trio. No test hears whether a track sounds good, so a person listens before a change is merged.

Live since 31 December 2026. Written afterwards, on the same day, from [#336](https://github.com/darth-dodo/on-the-fly/issues/336), [#339](https://github.com/darth-dodo/on-the-fly/pull/339).

**Changed on 31 December 2026: recordings of single notes are allowed.** The first version of a sixth soundtrack, "Marine Drive, midnight", followed the rules above, and the owner turned it down. They wanted a smoky saxophone, and one made from sine waves does not sound like one. So this track uses recorded notes with a free licence (CC BY 3.0 and MIT), and the owner agreed. The tune is still our own, and a script still makes it.

- **What it costs:** the site must name whose recordings they are. `/take-home`, the FLAC file and [`music/CREDITS.md`](../../music/CREDITS.md) do.
- **Not covered:** recorded tunes, loops and songs, and other licences. Those would be a new decision.

Two changes came right after it: "After hours" went out, because it was "Midnight trumpet" with another instrument, and three fast tracks for a chase came in. That makes eight, and more would make the panel long.
