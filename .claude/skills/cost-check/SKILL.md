---
name: cost-check
description: Use when asked what On the Fly costs, its unit economics, cost per case or per play, how much AI or Fly budget is left, or whether a spending cap is close.
---

# Cost check

Run from the repo root. It only reads, needs a `fly` login and takes a few seconds:

```sh
python3 .claude/skills/cost-check/cost_check.py
```

## Report, in this order

1. **Cost per playable case**: all AI spending divided by cases that passed, so rejected cases are included.
2. **Pass rate**: passed out of attempts. It moves the cost more than the choice of model does.
3. **Cost per attempt**.
4. **The cap that runs out first**, and what players would notice. Judge it by the attempts still covered: spending comes in bursts, so a daily average hides it.

Say which figures are measured (AI) and which are estimated (server, from Fly's list prices). With under 20 attempts, call it a small sample.

## Caps

| Cap | When it is reached |
|---|---|
| Fly, monthly | The Sprite stops, so the whole game is offline |
| OpenRouter credit, whole account | New cases fail. Other projects use the same credit |
| Pictures, $5 all time | New cases have plain panels |
| OpenRouter key, monthly | New cases fail |

## What the script misses

- Cases the live log does not count, such as private trials. Their cost is in the AI total, so leaving them out makes every attempt look too dear. Pass them as `cost_check.py <attempts> <passed>`. For December 2026 that is `4 1`: two private Berlin trials, one Berlin and one Prague homepage case, and one case that passed on the old Node server.
- Attempts older than the last 5,000 log lines. Compare with the case files if the count looks low.
- A play uses no AI. Its only cost is the time the server is awake, about 16 cents an hour, shared by everyone playing.
