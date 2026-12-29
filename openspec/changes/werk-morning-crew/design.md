# Design

Facts about Werk come from its code, read on 29 December 2026. Nobody has run it with this repo yet, so task group 1 tries the risky parts before anything is built.

## Fixed scripts, not free commands

The Bookkeeper needs `fly sprites exec`, which can do anything on the live server. So no bot gets a rule for it. Each bot may run one exact command, and the script decides what happens:

| Script | Does | Used by |
|---|---|---|
| `crew/numbers.sh` | `records.py` on the Sprite, `cost-check` without its page, one run of `check_site.sh`, and the last result of `live.sh` | Bookkeeper |
| `crew/live.sh` | Compares `main` with the live version, then runs `check_site.sh` | Guard |
| `crew/post.sh` | Sends the file `message.txt` from the bot's own folder to Slack | Chief, Guard |

`numbers.sh` keeps the totals of the last report in a small file outside the repo and prints the difference, because `records.py` only knows totals of all time. It leaves out the block "The last ten" and calls the briefs of a trial "old" and "new". So the bots never see part of a case id.

Werk has [rules for one exact command](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/permissions.ts), and such a rule can also let it run outside Werk's sandbox, which `fly` may need. A command that merely starts the same way is not covered.

Lost: the skills as they are, with a rule for `fly sprites exec *`. One wrong or manipulated answer could then change the live game.

The scripts run from a clone that only the crew uses. Otherwise a half-finished branch in the owner's working folder would change what the bots run. The rules name the scripts by their full path, because Werk compares only the text of a command: `sh crew/post.sh` would allow any file of that name in any folder. The clone is not one of the bots' folders, so they cannot change it, and the owner updates it by hand. Lost: updating it by itself, because newly merged code would then run on the Mac and the Sprite with nobody looking.

## The rest of each bot is shut

The policy "Ask first" is not enough. In Werk's [code](https://github.com/n8n-io/werk/blob/main/packages/core/src/control/policy/approval-policy.ts) it still lets commands that only read run without a question, and a new bot may use the browser freely. A bot that was talked into it could read a login on the Mac and send it away. So each bot also gets:

- no network for its own commands. The three scripts run outside the sandbox and keep theirs,
- no connected apps, and rules that refuse the browser and `fly`,
- one rule that lets it write `message.txt` in its own folder, or an unattended message would wait for a yes.

Group 1 tests whether each of these can be set for one bot alone. If one cannot, the owner decides whether it may be set for all of Werk, before anything is built.

## A webhook, not Werk's Slack connection

`post.sh` sends to a Slack [incoming webhook](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/). A webhook belongs to one channel and cannot read anything. Its address is a secret. It is kept in the Mac's keychain, never in the repo, and the script never prints it.

Lost: Werk's own Slack connection. It signs in as the owner, so a bot could read and write wherever the owner can. Slack also does not normally notify people about messages sent in their own name.

## What the script checks before it posts

`post.sh` refuses a message that is longer than 1,500 characters, contains the id of a case or its first 8 characters, or contains a link to a page of a case. It cannot tell 8 such characters from other codes, so it refuses all of them, and commits are written with 7. The bots are also told to leave out titles, places and clues of private stories. No script can recognise a title, so that part depends on the bot, and the channel stays private.

The Bookkeeper does not use `failed-orders`, because its output quotes clues of private stories. `records.py` already names the kinds of problems and the results. For one failed order, the owner asks a normal thread.

## Guard looks at GitHub first

Werk's [triggers](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/host-api/triggers.ts) see commits on the Mac, not merges on GitHub. So Guard wakes each hour and `live.sh` asks GitHub for the newest commit on `main`:

1. Same commit as the last good check: stop, without touching the site. The Sprite can keep sleeping.
2. Younger than 45 minutes: stop, because the checks and the deploy may still run.
3. Otherwise the live commit must be the same, and `check_site.sh` must pass for onthefly.cc.

The last good commit and the last alert are kept in a small file outside the repo. The same problem is reported once, and once more when it is solved.

45 minutes is a first guess: the deploy may take [up to 15](https://github.com/darth-dodo/on-the-fly/blob/main/.github/workflows/ci.yml) after the checks. Several merges in a row can take longer. Group 4 corrects it if it causes false alarms.

So Guard answers one question: did the last deploy work? A site that breaks later is noticed by the next briefing and by the daily watch on GitHub.

Lost: checking the site each hour. It would wake the Sprite 24 times a day for nothing.

## The report wakes the Chief

The Bookkeeper starts at 08:30 and hands its report to the Chief, and that message starts the Chief. Only one bot has a morning routine, so a late start of the Mac still gives one briefing in the right order.

Lost: a Chief that asks the others and waits ten minutes. A bot in Werk does not wait for an answer, and nothing would wake it when none comes. The price: when the Bookkeeper fails, no briefing comes at all, and Werk shows the failed run. The two weeks of use tell whether that happens.

## Three bots, not one

One bot with three routines would be simpler and would do for this wave. The owner chose a crew, and waves 2 and 3 add seven bots that report to the Chief, so the hand-over is tried now while a mistake costs only a bad message.

If the hand-over is unreliable in group 1, the Chief runs `numbers.sh` itself, and the Bookkeeper follows with wave 2. The Slack message is the same.

Also lost: a plain timer on the Mac without AI. It could send the numbers, but not say which of them matters today.

## Bot files

`crew/chief.json`, `crew/bookkeeper.json` and `crew/guard.json` use Werk's [format for sharing bots](https://github.com/n8n-io/werk/blob/main/packages/protocol/src/host-api/bot-share.ts). It carries the name, job, model and routines. It leaves out permissions, folders and who reports to whom, so `crew/README.md` lists what the owner sets by hand.

The files are the original. An import makes a new bot and does not update the old one, as far as the code shows. So for a change the owner edits the bot in Werk after the pull request is merged, and `crew/README.md` says so.

Each bot gets the smallest Claude model that passes its dry run.

## Skills and house rules

- Werk reads a project's skills only from [`.agents/skills`](https://github.com/n8n-io/werk/blob/main/packages/core/src/skills/skills.ts). A link in the repo leads from there to `.claude/skills`, so there is one copy.
- Werk reads [`AGENTS.md`](https://github.com/n8n-io/werk/blob/main/packages/core/src/intelligence/context/context-block.ts). Claude Code reads `CLAUDE.md`, which gets one line that points to it. Cantastorie does the same.
- `AGENTS.md` stays short: the rules of the skill `guide` that every change must follow, what costs money, and what is private.

## Risks

- **The Mac sleeps.** Werk's routines [run only while Werk is open](https://github.com/n8n-io/werk/blob/main/packages/host/src/bots/bot-guidance.ts). A missed one runs once at the next start. So the bots are a comfort, and GitHub's emails stay the alarm.
- **A question nobody answers.** Werk [skips a step](https://github.com/n8n-io/werk/blob/main/packages/host/src/bots/unattended.ts) after 30 minutes without an answer. The exact rules are there so that no question comes up.
- **Werk changes quickly.** It is a research preview. The scripts work without it, so moving to another tool costs only the bot files.
- **The plan's limits.** Guard wakes 24 times a day. Group 4 measures its use, and every third hour is the first thing to try if it is too much.
- **A bot is talked into something.** Records contain text written by nod from web pages. With the limits above, the worst result should be a wrong message in a private channel.
