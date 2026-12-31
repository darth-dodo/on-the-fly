# AI calls are traced in Langfuse without their text, and prompts stay in the repo

**Status:** live since 28 December 2026. It is switched on and off at OpenRouter, where Privacy Mode must stay on.

OpenRouter already sees every AI call and can pass the numbers on to Langfuse, so the game needs no package and no new key. The calls only carry a label with a hash of the case. The text stays out, because nod's brief names the file of a private case.

**Considered options**
- LangSmith: its free plan shows traces for 14 days, Langfuse's for 30, OpenRouter's guide for it lists no field for the release, and hosting it ourselves needs an enterprise contract.
- Hosting Langfuse on the Sprite: its services ask for more memory than the Sprite has.
- Prompts in Langfuse: `repair_prompt` cuts its rules out of `brief.md` by exact phrases, so an edit there could break repairs without a test or a review. A fingerprint of the brief with each order lets us compare versions instead.

**Consequences:** a clue cannot be read in Langfuse. That still needs the server's log. Langfuse's free plan hides calls after 30 days but does not delete them, and only its larger plans can delete by age. That is one more reason to send no text.

Written on 28 December 2026.
