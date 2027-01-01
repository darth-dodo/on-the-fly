# Voices are recorded once, from fixed lines

With the sound on, Vesper speaks in Vesper mode and on `/vesper`, and Flynn in the notes of a first chase, on the phone and on `/flynn`. Vesper is Nasreen and Flynn is Draco, both by Deepgram, and the owner picked them from pages of samples. Each line is a text of our own, recorded once, and its MP3 file is in this public repo like the music. So playing still needs no AI, costs nothing and tells no other company about a visit ([ADR 0011](0011-count-without-tracking.md)). The 25 lines cost about 5 cents.

**What lost:**

- **Speech made while somebody plays.** It could also read the clues of every case aloud, but each play would cost money, wait for an answer and send the text of a private case away.
- **The voice of the browser** (`speechSynthesis`). It is free and needs no files, but sounds different on every device, and not like Vesper.
- **A switch of its own for the voices.** They follow the sound button, which is off until the player turns it on.

**Consequences:**

- [Deepgram's terms](https://deepgram.com/terms) (6 August 2026) claim no ownership of a recording and allow its use outside their service (3.4, 3.5). They forbid passing it off as a human, so the settings panel, `/flynn`, `/vesper` and the briefing of Vesper mode say that a computer made the voices. Every new speaker needs the same words.
- A changed line must be recorded again. A test fails when the words in `game.js` and in `voices/lines.json` differ, but it cannot hear whether the file is an old one. [`voices/README.md`](../../voices/README.md) says how.
- No test hears whether a line sounds good, so a person listens before a change is merged.

Written on 1 January 2027 from [#453](https://github.com/darth-dodo/on-the-fly/issues/453).
