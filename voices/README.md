# Voices

The fixed lines that the game speaks, as `game/assets/voice-<who>-<line>.mp3`. `lines.json` has the words and the voice of each speaker, and `record.py` records what has no file yet. Vesper is `flux-nasreen-en` and Flynn is `aura-2-draco-en`, both by [Deepgram](https://deepgram.com/).

```sh
python3 voices/record.py path/to/.env        # only counts the lines and says what they cost
python3 voices/record.py path/to/.env --yes  # records them
```

- **The key** is `DEEPGRAM_API_KEY` in that file. The script sends it only to Deepgram and never prints it. Recording costs money, so it needs a yes from Abhishek.
- **After a change of a line:** change it in `game/game.js` and in `lines.json`, delete its file and record again. A test compares the words.
- **Names** have only small letters and hyphens, because the server sends no other files (`PUBLIC` in `game/onthefly/web/pages.py`).
- **Listen before you commit.** A test can only see that a file is there.
- **The voice is not a human**, and the game says so, because [Deepgram's terms](https://deepgram.com/terms) ask for it (3.5). [ADR 0036](../docs/adr/0036-voices-recorded-once.md) has the reasons.
