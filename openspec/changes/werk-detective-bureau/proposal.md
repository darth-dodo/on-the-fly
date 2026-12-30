# The Detective bureau: three Werk bots that say each morning what needs attention

**Status: proposed on 29 December 2026.** The owner wants to start on 30 December 2026, before Hack-mas closes (#118), to raise the quality and ship more features sooner.

## Why

Knowing how On the Fly is doing takes several commands by hand: `game/records.py` for orders and nod's trial, `cost-check` for money, `check_site.sh` for the site. They need the owner's `fly` login, so Claude's cloud threads cannot run them.

[n8n Werk](https://github.com/n8n-io/werk) is an agent workspace that runs on the owner's Mac, with bots that wake on a schedule. Its bots can use that login. This is the first of three waves the owner asked for on 29 December 2026: see everything, build faster, then a better game with more players.

## What Changes

```
 Poirot: orders, trial, money, site --> Maigret: one message --> private Slack channel
                                                                          ^
 Marple: did the newest version go live? --- alert, only when it did not ---'
```

- **Poirot, the bookkeeper,** reads the records and the costs once a day, and tries the site.
- **Marple, the guard,** looks every six hours whether the newest version on `main` is live and works.
- **Maigret, the chief,** turns Poirot's report into one short Slack message each morning, and starts with what needs the owner.
- **Three fixed scripts** are the only commands the bots may run without asking. Two read, one posts to Slack.
- **Read-only connectors** help to find the cause of a problem: GitHub, Sentry and Cloudflare for Marple, Sentry and Langfuse for Poirot.
- **The bots' files live in this repo**, so a change to a bot is reviewed like code. The owner imports them into Werk.
- **`AGENTS.md`** holds the house rules, and `.agents/skills` leads to our skills, so Werk and other agents find both.

## What stays the same

- For players: everything. No page, limit or check changes, and nothing new is installed on the Sprite.
- The daily watch on GitHub (`watch.yml`) and its emails. They work when the Mac is off, the bots do not.
- The bots change nothing: no order, file in the repo, issue, pull request, merge or deploy.

## The owner's choices

Decided on 29 December 2026:

1. **A bureau, not one bot.** All ten bots are wanted, in waves. Each wave gets its own change.
2. **Trust grows in steps:** report, then open pull requests, then merge docs and tests. Each step needs its own yes. This wave only reports. Wave 2 (Planner, Fixer and Reviewer) is planned as soon as group 3 works, and does not wait for the two weeks of group 4.
3. **Messages come through Slack.**
4. **The owner's Claude plan pays for the bots.** They never use the game's OpenRouter credit.
5. **The setup lives in this public repo**, without secrets, balances or private stories.

Decided in the review on 30 December 2026:

6. **The briefing comes at 07:45** each day, by the clock of the Mac.
7. **Marple looks every six hours**, not every hour.
8. **The bots get connectors to debug things.** They only read, because the owner also kept the rule that the bureau only reads and reports.
9. **The bots are named after detectives:** Maigret, Poirot and Marple. Each shows its job beside the name. Together they are the Detective bureau.

Still open, with a proposal:

10. **When a spending cap counts as close:** when it covers fewer than 20 more stories.

## Capabilities

### New Capabilities
- `bureau-messages`: what the briefing and the alerts say, when they come, and what happens when a source or the Mac is not there.
- `bureau-boundaries`: what the bots may run, and what they never do or reveal.

### Modified Capabilities
None.

## Impact

- **Repo:** `AGENTS.md`, `CLAUDE.md`, `.agents/skills`, a folder `bureau/`, tests, and an option for `cost-check` that opens no browser page.
- **The owner's Mac:** Werk installed, three bots imported, one Slack app with one webhook, sign-ins with read access for four connectors, and a clone of the repo that only the bureau uses.
- **Money:** nothing on the game's accounts for AI. Reading the records wakes the Sprite for a moment each day.
- **Out of scope:** pull requests by bots, code review, story checks, posts, Cloudflare traffic alerts, and the side panel in Werk. They belong to later waves.
