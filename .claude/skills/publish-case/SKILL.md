---
name: publish-case
description: Use when Abhishek wants to put a private On the Fly case on the site for everyone, or asks whether a case is good enough to publish. Checks its rules, facts, pictures and a full play, and publishes only after a yes.
---

# Publish a case

A public case is what strangers judge the game by. The server already proved that this one is fair. It never looked at the pictures, and nobody has read the texts.

**The id of a private case is its key.** Never show it, and never write it, the title or the places into the repo, an issue or a pull request. The commands below take the title, so you never need the id.

Run from the repo root, with a `fly` login, `ffmpeg`, and `npm ci` and `npx playwright install chromium` done. `<folder>` is a new folder in the scratchpad, never in the repo: it holds the key.

## 1. Which case

`python3 .claude/skills/publish-case/case.py` lists the private cases. They can belong to other players: use only the one Abhishek named. If the name is unclear, ask.

## 2. Collect

```sh
python3 .claude/skills/publish-case/case.py "<title>" <folder>
node .claude/skills/publish-case/play.mjs <folder>
```

They change nothing on the site. The first prints every text, for each fact the closest sentences of its source, and at the end the stops it found. The second plays the case on a phone and a laptop, without counting as a play.

## 3. Judge

- **Facts:** each number, name and date must be in the source sentences shown. If they are not, read the saved page in `<folder>`. A fact the page does not support is a stop.
- **Clues:** each place clue must follow from the facts of that stop, and fit only the right route. Read why each other route is wrong: the reason must rest on a clue the player got. It must also be true in the world: a city that only seems wrong because the board leaves something out is a stop.
- **The call to the bureau:** `points` of a clue says which line of facts to compare (`fact`, from 0) and which routes it rules out (`out`). After a change to a clue, a fact or a route by hand, put it right too, or take it out: a wrong one misleads the player.
- **Pictures:** open `<folder>/pictures.jpg`. It has the stops in route order. Say what each one shows before you compare it with the name. A famous building from another city is a stop. So is writing. `<folder>/cover.jpg` shows the stolen object in front of the first stop: another object, writing, or a later stop behind it is a stop. An older case has no cover of its own.
- **Texts:** read them as a stranger. Does each ending fit what just happened? Is anything unkind, or about a real person?
- **Play:** open the screenshots of the two endings and of one stop. Any line it printed as a problem is a stop. It does not play the "out of time" ending, so read that text.

## 4. Rate

No story goes public without a rating. Follow steps 1 to 3 of `rate-and-merge` with `<folder>/case.json`. They write nothing into the repo.

## 5. Report, then ask

First every stop, then smaller flaws, then what is fine, in short lines. Then the rating, the rank, the shelf and the story that would leave the 35. Show the pictures. Then ask in one sentence whether to publish this case, by its title.

Wrong pictures can be drawn again, about 1 cent each: `python3 game/make_art.py "<the text after 'picture:'>"`. This makes the `.webp` copies too, so commit both kinds. The new files name the places, so commit them only once the case is public. Say so when you ask: after a yes, publish and open the pull request with the pictures at once. The merge puts them on onthefly.cc. Wrong texts cannot be fixed here: advise against publishing.

## 6. Publish, only after a yes to this case

`python3 .claude/skills/publish-case/case.py --publish <folder>`

It checks that the case is on the public list. It refuses if the case is not the one you checked. `--undo <folder>` takes it back. A new story can take 10 minutes to appear on the home page of onthefly.cc, and in a quiet place it comes with the second visit ([why](../../../docs/adr/0028-home-page-from-cloudflare.md)).

The case now waits on the last shelf of "All mysteries", "Fresh from nod". Put its case file and its pictures into the repo, in the same pull request as its place: step 4 of `rate-and-merge` puts it on its shelf, gives it a day as the daily mystery and moves number 36 down. A test fails for a case in the repo without a rating.
