---
name: publish-case
description: Use when Abhishek wants to put a private On the Fly case on the site for everyone, or asks whether a case is good enough to publish. Checks its rules, facts, pictures and a full play, and publishes only after a yes.
---

# Publish a case

A public case is what strangers judge the game by. The server already proved that this one is fair. It never looked at the pictures, and nobody has read the texts.

**The id of a private case is its key.** Never show it, and never write it, the title or the places into the repo, an issue or a pull request. The commands below take the title, so you never need the id.

Run from the repo root, with a `fly` login, `ffmpeg` and `npm ci` done. `<folder>` is a new folder in the scratchpad.

## 1. Which case

`python3 .claude/skills/publish-case/case.py` lists the private cases. They can belong to other players: use only the one Abhishek named. If the name is unclear, ask.

## 2. Collect

```sh
python3 .claude/skills/publish-case/case.py "<title>" <folder>
node .claude/skills/publish-case/play.mjs <folder>
```

They change nothing on the site. The first prints the rule check, every text, and for each fact the closest sentences of its source. The second plays the case on a phone and a laptop, without counting as a play.

## 3. Judge

- **Facts:** each number, name and date must be in the source sentences shown. If they are not, read the saved page in `<folder>`. A fact the page does not support is a stop.
- **Clues:** each place clue must follow from the facts of that stop, and fit only the right route.
- **Pictures:** open `<folder>/pictures.jpg`. It has the stops in route order. Say what each one shows before you compare it with the name. A famous building from another city is a stop. So is writing.
- **Texts:** read them as a stranger. Does each ending fit what just happened? Is anything unkind, or about a real person?
- **Play:** open the screenshots of the two endings and of one stop. Any line the player printed as a problem is a stop.

## 4. Report, then ask

First every stop, then smaller flaws, then what is fine, in short lines. Show the pictures. Then ask in one sentence whether to publish this case, by its title.

Wrong pictures can be drawn again with `game/make_art.py "city-<id>=<name>, <country>. <scene>"`, about 1 cent each. They go live with a pull request. Wrong texts cannot be fixed here: advise against publishing.

## 5. Publish, only after a yes to this case

`python3 .claude/skills/publish-case/case.py --publish "<title>"`

It checks that the case is on the public list. `--undo "<title>"` takes it back.
