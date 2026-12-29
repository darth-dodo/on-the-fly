---
name: failed-orders
description: Use when a story order failed, was thrown away as unfair or takes too long, or when Abhishek asks why a case was rejected. Only reads the live records.
---

# Failed orders

Both commands need a `fly` login, change nothing and call no AI.

1. **Find the order.** The block "The last ten" shows each one with its result. Its name ends in 8 characters:

   ```sh
   fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/game/records.py
   ```

2. **Ask about that one**, with its 8 characters at the end of the first line:

   ```sh
   fly sprites exec -s on-the-fly --stdin -- python3 - 12345678 \
     < .claude/skills/failed-orders/order.py
   ```

   It prints the result, the problems of each draft, the stages and repairs with their times, and the answers of nod's AI calls.

## What it means

| Result | The problems say | Do |
|---|---|---|
| `unfair` | What was wrong with each draft. The last draft decides | Nothing is broken: the checks did their work. One order is no pattern. For what comes back in many orders, use `improve-nod` |
| `credit` | Mostly nothing | The OpenRouter credit ran out. Only Abhishek can add some. `cost-check` shows what is left |
| `error` | `stopped without a file` or `stopped with a broken file` | nod was asked three times. Seldom: leave it. Often: open an issue |
| `error` | `stopped after 15 minutes` | nod was too slow. Look for long gaps between the stages |
| `error` | `stopped: ...` | Our code, the second AI or the connection to nod failed. The text names the error. Find it in `game/onthefly/`, or see whether a deploy ran at that time |
| `not finished` | Nothing yet | It waits or is being written. A restart does not lose it |

AI calls "without a full answer" or with another status than 200 point to OpenRouter or the bridge, not to nod.

- **Never order the story again to see whether it works.** Each order costs money: ask first.
- **Never make a check softer** because an order failed.
- **The problems quote clues of private stories.** Tell Abhishek what kind of problem it was. Never put a quote, a place, a title or the 8 characters into the repo, an issue or a pull request. They are public.
