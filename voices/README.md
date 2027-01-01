# Voices

The fixed lines that the game speaks, as `game/assets/voice-<who>-<line>.mp3`. `lines.json` has the words of each speaker, the voice and its style, and `record.py` records what has no file yet. Flynn is `Charon` and Vesper is `Gacrux`, both by [Gemini](https://ai.google.dev/gemini-api/docs/speech-generation), through OpenRouter.

```sh
python3 voices/record.py path/to/.env        # only counts the lines and says what they cost
python3 voices/record.py path/to/.env --yes  # records them. Needs ffmpeg
```

- **The key** is `OPENROUTER_API_KEY` in that file. The script sends it only to OpenRouter and never prints it. Recording costs money, so it needs a yes from Abhishek.
- **After a change of a line:** change it in `game/game.js` and in `lines.json`, delete its file and record again. A test compares the words.
- **Names** have only small letters and hyphens, because the server sends no other files (`PUBLIC` in `game/onthefly/web/pages.py`).
- **Listen before you commit.** A test can only see that a file is there, and the same line sounds a little different each time.
- **The voice is not a human**, and the game says so, because [Google's rules](https://policies.google.com/terms/generative-ai/use-policy) forbid to hide it (4.5). [ADR 0036](../docs/adr/0036-voices-recorded-once.md) has the reasons.
