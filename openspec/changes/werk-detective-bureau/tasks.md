# Tasks

Starts on 30 December 2026. Groups 1, 3 and 4 need the owner's Mac. Group 2 can be built at the same time as group 1, but its bot files (2.6) wait for the results of group 1. Until Hack-mas closes on 2 January 2027 at 09:00 (#118), a merge waits until no story is being written and the site is checked after it. After each group the live site works, and nothing on it has changed.

## 1. Try the risky parts, build nothing

- [ ] 1.1 Install Werk and connect the Claude plan. Check: a thread answers, and says which skills it sees with a temporary `.agents/skills` link
- [ ] 1.2 A test bot runs `fly sprites exec -s on-the-fly -- python3 /home/sprite/on-the-fly/game/records.py` through a script and one exact rule. Check: a routine does it with nobody there, and the same script with an argument asks first
- [ ] 1.3 The same bot with the limits of "The rest of each bot is shut". Check: with nobody there it writes `message.txt`, and is refused a web page in the browser, a `curl`, `fly`, a second file, and a script of the same name in another folder
- [ ] 1.4 The four connectors, each with access that only reads. Check: with nobody there, each answers one question of the table in `design.md`, and refuses one harmless change. One that cannot is left out and noted
- [ ] 1.5 A test bot hands a report to a second one by routine. Check: three of three tries start the second one, also when Werk was closed at that time
- [ ] 1.6 Write the results into `design.md`. Check: if 1.2 or 1.3 fails, stop here and tell the owner. If 1.5 fails, take the way without Poirot

## 2. The files in the repo, one pull request

- [x] 2.1 `AGENTS.md`, `CLAUDE.md` and the link `.agents/skills`. Check: each rule stands in `guide` or `docs/` already, a test finds all skills through the link, and the deploy tests pass
- [x] 2.2 An option for `cost-check` that opens no page. Check: a test with the option opens nothing, and one without it still does
- [x] 2.3 `bureau/morning.py`. Check: a test with a fake `fly` in which one source fails still prints the others and names the missing one, a second run prints the difference, and no output has part of a case id
- [x] 2.4 `bureau/deploys.py`. Check: a test for each scenario of "An alert only when a deploy went wrong", with a fake GitHub and a fake site
- [x] 2.5 `bureau/post.py`. Check: tests refuse a whole id, 8 characters of one, a link and a long text, and no output contains the webhook address
- [ ] 2.6 The three bot files and `bureau/README.md`. Check: a test reads each file, finds only fields of Werk's format and no secret or home folder, and every script it names exists
- [ ] 2.7 A line in `changelog.d/` and the bureau in `docs/ARCHITECTURE.md`. Check: `make check`, and a review by someone who did not write it

## 3. Set up the bureau

- [ ] 3.1 The private channel, the Slack app and the webhook address in the keychain. Check: `post.py` sends a test message, and the phone shows it
- [ ] 3.2 The clone for the bureau, the three bots, their limits, exact rules and connectors, and Maigret as lead. Check: the owner ticks each line of `bureau/README.md`
- [ ] 3.3 A dry run. Check: a briefing by routine, one with the records switched off, one alert with a likely cause from a made-up old commit, and one refused message with an id

## 4. Two weeks of use

- [ ] 4.1 Note each day whether the briefing came, was right and was useful. Check: a short list in the issue, with totals only
- [ ] 4.2 Compare the use of the Claude plan with a week before. Check: the number is in the issue, and the connectors are used less if it is too much
- [ ] 4.3 The owner decides: keep, change or stop. Check: the decision is in the issue
- [ ] 4.4 Archive this change with `openspec archive werk-detective-bureau`. Check: `openspec validate --all --strict`
