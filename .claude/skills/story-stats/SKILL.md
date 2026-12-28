---
name: story-stats
description: Use when Abhishek asks for story stats, story analytics, plays, how far players get, which stories are popular, or how many private stories were created. Only reads the live records.
---

# Story stats

Run from the repo root, with a `fly` login. It takes a few seconds, changes nothing and calls no AI:

```sh
python3 .claude/skills/story-stats/stats.py
```

## Report

1. **Plays:** started, won, lost, and without an ending. An open chase and a closed tab look the same, so never call them "gave up".
2. **How far:** where the numbers drop from one stop to the next.
3. **Private stories:** how many there are, what people chose, minutes, cost and plays.
4. **Orders:** finished against thrown away.

- Read the first line of the output: a zero from before that date means "not counted", not "nobody".
- Under 20 plays, say that it is a small sample.
- The counters know no players. Never guess who played or ordered. Anybody with a script can add to them, so they are a hint, not proof.
- The cost is nod's part only. For the whole bill use `cost-check`, and for problems, time and calls `game/records.py`.

## Private stories

The script never prints their title, link, stops or id, only what was chosen. Do not look them up for a report. Keep the lines about single private stories out of the repo, issues and pull requests, because they are public. Totals are fine.
