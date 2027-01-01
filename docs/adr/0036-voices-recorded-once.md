# Voices are recorded once, from fixed lines

With the sound on, Vesper speaks in Vesper mode and on `/vesper`, and Flynn in the notes of a first chase, on the phone and on `/flynn`. Flynn is Charon and Vesper is Gacrux, two voices of Google's Gemini, and the owner picked them from a page with samples of all 30. Each line is a text of our own, recorded once, and its MP3 file is in this public repo like the music. So playing still needs no AI, costs nothing and tells no other company about a visit ([ADR 0011](0011-count-without-tracking.md)). The 25 lines cost about 5 cents.

**What lost:**

- **Deepgram.** All 25 lines were recorded with its voices Nasreen and Draco first, and the owner did not like them in the end. Gemini also takes a style in words, such as "a low, velvety voice".
- **Speech made while somebody plays.** It could also read the clues of every case aloud, but each play would cost money, wait for an answer and send the text of a private case away.
- **The voice of the browser** (`speechSynthesis`). It is free and needs no files, but sounds different on every device, and not like Vesper.
- **A narrator for the openings and the cities.** We tried four places. The owner left it out for now.

**Music and voices have a switch each** in the settings. They shared one at first, and the owner split it on the day the voices went live. The sound button stays one button for both, off until the player turns it on.

**Consequences:**

- Google [claims no ownership](https://ai.google.dev/gemini-api/terms) of what Gemini makes, but forbids [passing it off as the work of a human](https://policies.google.com/terms/generative-ai/use-policy) to deceive (4.5). So the settings panel, `/flynn`, `/vesper` and the briefing of Vesper mode say that a computer made the voices. Every new speaker needs the same words.
- A changed line must be recorded again. A test fails when the words in `game.js` and in `voices/lines.json` differ, but it cannot hear whether the file is an old one. [`voices/README.md`](../../voices/README.md) says how.
- The same line sounds a little different each time it is recorded, and Gemini's accents are only asked for in words. No test hears that, so a person listens before a change is merged.

Written on 1 January 2027 from [#453](https://github.com/darth-dodo/on-the-fly/issues/453).
