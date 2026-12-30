---
name: cost-check
description: Use when asked what On the Fly costs, its unit economics, cost per case or per play, how much AI or Fly budget is left, or whether a spending cap is close.
---

# Cost check

Run from the repo root, with a `fly` login. It takes a few seconds, changes nothing on the server and calls no AI. It prints the numbers and opens them as a page in the browser:

```sh
python3 .claude/skills/cost-check/cost_check.py
```

Add `--no-page` to print only the numbers.

The page is one file in a temporary folder, made new each time and thrown away by the system. It loads nothing and nothing is uploaded: it shows the balance of the account, so keep it out of the repo, issues and pull requests, because they are public. Its look comes from `story-stats`.

## Report, in this order

1. **Cost per playable story**: what the AI cost for all orders, divided by the stories that passed, so rejected ones are included.
2. **Pass rate**: passed out of attempts. It moves the cost more than the choice of model does.
3. **Cost per attempt**.
4. **The cap that runs out first**, and what players would notice. Judge it by the stories still covered: spending comes in bursts, so a daily average hides it. The server costs by the hour, so it is not in that comparison: the output adds it when it is 75% full.
5. **What the records do not explain** of OpenRouter's bill, if it is much.

Say which figures are measured (AI) and which are estimated (server, from Fly's list prices), and since when. With under 20 attempts, call it a small sample. If a source could not be read, the output names it and the rest still counts.

## Caps

| Cap | When it is reached |
|---|---|
| Fly, monthly | The Sprite stops, so the whole game is offline |
| OpenRouter credit, whole account | New cases fail. Other projects use the same credit |
| Pictures, $5 all time | New cases have plain panels |
| OpenRouter key, monthly | New cases fail |

## Where the figures come from

- **nod's calls and small repairs**: the tables `calls` and `steps` in `attempts.db`, since 28 December 2026. Each part is divided by the attempts since it was first counted.
- **The second AI and the pictures**: the live log, which forgets old lines. That is why they have a date of their own.
- **The bill**: OpenRouter tells only today and this month. Attempts from before the records, the line on Flynn's postcard (under a cent each), and anything else that used the key, are in the bill but not in the tables: the page shows them as "not in our records".
- **nod, while no story was written**: calls that name no story of the live game. Test orders from another copy of the game land here too, unless a live story was being written then. They are not in the cost of a story. nod's other work during an order cannot be told apart and is.
- **A play** uses no AI. Its only cost is the time the server is awake, about 16 cents an hour, shared by everyone playing.
