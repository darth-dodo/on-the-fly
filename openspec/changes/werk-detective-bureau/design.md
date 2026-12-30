# Design

Facts about Werk come from its code, read on 29 December 2026. Nobody has run it with this repo yet, so task group 1 tries the risky parts before anything is built.

## Fixed scripts, not free commands

Poirot needs `fly sprites exec`, which can do anything on the live server. So no bot gets a rule for it. Each bot may run one exact command, and the script decides what happens:

| Script | Does | Used by |
|---|---|---|
| `bureau/morning.py` | `records.py` on the Sprite, `cost-check` without its page, one run of `check_site.sh`, and the last result of `deploys.py` | Poirot |
| `bureau/deploys.py` | Compares `main` with the live version, then runs `check_site.sh` | Marple |
| `bureau/post.py` | Sends the file `message.txt` from the bot's own folder to Slack | Maigret, Marple |

`morning.py` keeps the totals of the last report in a small file outside the repo and prints the difference, because `records.py` only knows totals of all time. The state of a day is kept once, so a second run compares with the same report. It uses only three named parts of the output, because "The last ten", the timeline and the plays show the start of ids, places or titles, and it calls the briefs of a trial "old" and "new". So the bots never see part of a case id.

They are Python, not shell, because that makes them easy to test, and the repo has it already.

Werk has [rules for one exact command](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/permissions.ts), and such a rule can also let it run outside Werk's sandbox, which `fly` may need. A command that merely starts the same way is not covered.

Lost: the skills as they are, with a rule for `fly sprites exec *`. One wrong or manipulated answer could then change the live game.

The scripts run from a clone that only the bureau uses. Otherwise a half-finished branch in the owner's working folder would change what the bots run. The rules name the scripts by their full path, because Werk compares only the text of a command: `python3 bureau/post.py` would allow any file of that name in any folder. The clone is not one of the bots' folders, so they cannot change it, and the owner updates it by hand. Lost: updating it by itself, because newly merged code would then run on the Mac and the Sprite with nobody looking.

## The rest of each bot is shut

The policy "Ask first" is not enough. In Werk's [code](https://github.com/n8n-io/werk/blob/main/packages/core/src/control/policy/approval-policy.ts) it still lets commands that only read run without a question, and a new bot may use the browser freely. A bot that was talked into it could read a login on the Mac and send it away. So each bot also gets:

- no network for its own commands. The three scripts run outside the sandbox and keep theirs,
- no connected apps but the ones in the next part, and rules that refuse the browser and `fly`,
- one rule that lets it write `message.txt` in its own folder, or an unattended message would wait for a yes.

A bot in Werk has [its own rules and apps](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/host-api/bots.ts), but the network may be a setting for all of Werk. Group 1 tests whether each of these can be set for one bot alone. If one cannot, the owner decides whether it may be set for all of Werk, before anything is built.

## Connectors to find a cause, which only read

The owner asked for connectors, so that a bot can say why something broke and not only that it did. Werk's [list](https://github.com/n8n-io/werk/blob/main/packages/mcp/src/catalog.ts) has all four:

| Connector | Bot | Answers | Limited by |
|---|---|---|---|
| GitHub | Marple | Which step of the checks or the deploy failed | [Read-only mode](https://github.com/github/github-mcp-server/blob/main/docs/server-configuration.md) of GitHub's server, which wins over every other setting |
| Sentry | Marple, Poirot | Which error is new, and where in the code | An address for [one project](https://mcp.sentry.dev/), and only reading allowed at sign-in, if it offers that |
| Cloudflare | Marple | Whether requests or errors jumped | [An API token](https://developers.cloudflare.com/agents/model-context-protocol/cloudflare/servers-for-cloudflare/) that can only read analytics of onthefly.cc |
| Langfuse | Poirot | Which AI step got slower or dearer | [A key of the project](https://langfuse.com/docs/api-and-data-platform/features/mcp-server) that can only read, if the plan offers one, because its server also writes |

Two locks, not one: the access itself can only read, and each connector is set to "read" in the bot, where Werk [refuses every tool](https://github.com/n8n-io/werk/blob/main/packages/host/src/bots/bot-gate.ts) that does not call itself read-only. Werk trusts what the connector says about itself, so that lock alone is not enough. A connector that cannot get the first lock is left out, and the owner is told.

- **Only when there is something to explain.** Marple opens them after a failed check, Poirot when a number stands out. On a quiet day nobody does.
- **A likely cause, called likely.** The message names the connector it comes from, or says that no cause was found.
- **What they can see.** Sentry and Langfuse get no text of a case ([0019](../../../docs/adr/0019-errors-without-their-words.md), [0017](../../../docs/adr/0017-trace-without-text.md)). Cloudflare can show addresses of pages with the id of a private case, and addresses of visitors. `post.py` refuses the ids, and the bots are told to give totals only.
- **Cloudflare may drop out.** Its server has a few tools for its whole API, so Werk may count reading as a change. Group 1 tests it. An exact rule for that tool is allowed only together with the token that can only read.
- **Sentry is quiet until it is switched on** with the address of a project on the Sprite.

Maigret gets none. It writes from what Poirot hands over.

Lost: connectors that may also change things, such as closing an error or starting a deploy again. That belongs to wave 2, with its own yes. Also lost: the connector for Fly, because its access can change the live server.

## A webhook, not Werk's Slack connection

`post.py` sends to a Slack [incoming webhook](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/). A webhook belongs to one channel and cannot read anything. Its address is a secret. It is kept in the Mac's keychain, never in the repo, and the script never prints it.

Lost: Werk's own Slack connection. It signs in as the owner, so a bot could read and write wherever the owner can. Slack also does not normally notify people about messages sent in their own name.

## What the script checks before it posts

`post.py` refuses a message that is longer than 1,500 characters, has more than ten lines, contains the id of a case or its first 8 characters, or contains a link to a page that could be a case. A message that was sent is deleted, so none goes twice. It cannot tell 8 such characters from other codes, so it refuses all of them, and commits are written with 7. The bots are also told to leave out titles, places and clues of private stories. No script can recognise a title, so that part depends on the bot, and the channel stays private.

Poirot does not use `failed-orders`, because its output quotes clues of private stories. `records.py` already names the kinds of problems and the results. For one failed order, the owner asks a normal thread.

## Marple looks at GitHub first

Werk's [triggers](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/host-api/triggers.ts) see commits on the Mac, not merges on GitHub. So Marple wakes every six hours, at 01:30, 07:30, 13:30 and 19:30, and `deploys.py` asks GitHub for the newest commit on `main`:

1. Same commit as the last good check: stop, without touching the site. The Sprite can keep sleeping.
2. Younger than 45 minutes: stop, because the checks and the deploy may still run.
3. Otherwise the live commit must be the same, and `check_site.sh` must pass for onthefly.cc.

The last good commit and the last alert are kept in a small file outside the repo. The same problem is reported once, and once more when it is solved. It counts as reported only when `post.py` has sent a message that names its commit, so an alert is not lost when Slack does not answer.

Werk has no [rhythm of six hours](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/host-api/schedule.ts), so Marple gets four daily routines. The one at 07:30 gives the briefing at 07:45 a fresh result.

45 minutes is a first guess: the deploy may take [up to 15](https://github.com/darth-dodo/on-the-fly/blob/main/.github/workflows/ci.yml) after the checks. Several merges in a row can take longer. Group 4 corrects it if it causes false alarms.

So Marple answers one question: did the last deploy work? A site that breaks later is noticed by the next briefing and by the daily watch on GitHub.

Lost: looking each hour. An alert would come sooner, but it wakes the bot 24 times a day. Now an alert can come almost seven hours after a merge. GitHub's own email about a failed run comes sooner, if it is switched on. Also lost: checking the site each time, which would wake the Sprite for nothing.

## The report wakes Maigret

Poirot starts at 07:45 and hands its report to Maigret, and that message starts Maigret. Only Poirot has a routine for the briefing, so a late start of the Mac still gives one briefing in the right order.

Lost: Maigret asking the others and waiting ten minutes. A bot in Werk does not wait for an answer, and nothing would wake it when none comes. The price: when Poirot fails, no briefing comes at all, and Werk shows the failed run. The two weeks of use tell whether that happens.

## Three bots, not one

One bot with three routines would be simpler and would do for this wave. The owner chose a bureau, and waves 2 and 3 add seven bots that report to Maigret, so the hand-over is tried now while a mistake costs only a bad message.

If the hand-over is unreliable in group 1, Maigret runs `morning.py` itself, and Poirot follows with wave 2. The Slack message is the same.

Also lost: a plain timer on the Mac without AI. It could send the numbers, but not say which of them matters today.

## Bot files

`bureau/maigret.json`, `bureau/poirot.json` and `bureau/marple.json` use Werk's [format for sharing bots](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/host-api/bot-share.ts). It carries the name, job, model, routines, and the connectors with how far a bot may go in each. It leaves out permissions, sign-ins, folders and who reports to whom, so `bureau/README.md` lists what the owner sets by hand.

The files are the original. An import makes a new bot and does not update the old one, as far as the code shows. So for a change the owner edits the bot in Werk after the pull request is merged, and `bureau/README.md` says so.

Each bot gets the smallest Claude model that passes its dry run.

## Skills and house rules

- Werk reads a project's skills only from [`.agents/skills`](https://github.com/n8n-io/werk/blob/main/packages/core/src/skills/skills.ts). A link in the repo leads from there to `.claude/skills`, so there is one copy.
- Werk reads [`AGENTS.md`](https://github.com/n8n-io/werk/blob/main/packages/core/src/intelligence/context/context-block.ts). Claude Code reads `CLAUDE.md`, which gets one line that points to it. Cantastorie does the same.
- `AGENTS.md` stays short: the rules of the skill `guide` that every change must follow, what costs money, and what is private.

## Risks

- **The Mac sleeps.** Werk's routines [run only while Werk is open](https://github.com/n8n-io/werk/blob/main/packages/host/src/bots/bot-guidance.ts). A missed one runs once at the next start. So the bots are a comfort, and GitHub's emails stay the alarm.
- **A question nobody answers.** Werk [skips a step](https://github.com/n8n-io/werk/blob/main/packages/host/src/bots/unattended.ts) after 30 minutes without an answer. The exact rules are there so that no question comes up.
- **Werk changes quickly.** It is a research preview. The scripts work without it, so moving to another tool costs only the bot files.
- **The plan's limits.** Marple wakes four times a day and the briefing once. A look with connectors reads more text than the scripts give. Group 4 measures the use.
- **A bot is talked into something.** Records contain text written by nod from web pages, and a connector can show text from strangers, such as a comment on GitHub or the name of a visitor's browser. With the limits above, the worst result should be a wrong message in a private channel.
