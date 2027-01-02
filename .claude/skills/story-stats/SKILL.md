---
name: story-stats
description: Use when Abhishek asks for story stats, story analytics, plays, how far players get, which stories are popular, when stories were created or opened, or how many private stories were created. Only reads the live records.
---

# Story stats

Run from the repo root, with a `fly` login. It takes a few seconds, changes nothing on the server and calls no AI. It prints the numbers and opens them as a page in the browser:

```sh
python3 .claude/skills/story-stats/stats.py
```

**It shows only players, since the launch on 2 January 2027** (`LAUNCH` in `stats.py`, a whole day in UTC). Orders from a browser with the Chief's badge are left out, and plays from one were never counted. For everything, with our own orders and the days before, add `--all`. What nod gets wrong is always told for all orders, because who ordered does not matter there.

The page is one file in a temporary folder, made new each time and thrown away by the system. It loads nothing and nothing is uploaded: publish it only when Abhishek asks.

## Report

The page shows the numbers, so say only what stands out, in this order:

1. **Plays:** started, won, lost, given up, and without an ending. An open chase and a closed tab look the same, so never call those "given up": that is only for the button. A chase from before the button came (#197) is never counted as one.
2. **How far:** where the numbers drop from one stop to the next.
3. **Private stories:** how many there are, what people chose, minutes, cost and plays.
4. **Orders:** finished against thrown away.
   For each mistake nod is warned about, the output also says how often its first draft had it after a warning and without one. A warning helps only if the first share is clearly smaller. Call it a hint, not proof, because nod is warned only while a mistake is common. Under 20 orders on each side, call it a small sample.
5. **Openings:** when stories were created, and first and last opened.

- Read the first line of the output: a zero from before that date means "not counted", not "nobody".
- The second line says since when openings are counted. At most 500 openings and starts are saved for each story and day, so after a rush the last opening can be too early.
- Under 20 plays, say that it is a small sample.
- A play of ours without the badge, such as in the browser inside another app, looks like one of a player. An order from before this was marked says nothing about whose it was.
- The counters know no players. Never guess who played or ordered. Anybody with a script can add to them, so they are a hint, not proof.
- The cost is nod's part only. For the whole bill use `cost-check`, and for problems, time and calls `game/records.py`.

## Private stories

The text and the page never show their title, link, stops or id, only what was chosen. Do not look them up for a report. Keep the lines about single private stories out of the repo, issues and pull requests, because they are public. Totals are fine.
