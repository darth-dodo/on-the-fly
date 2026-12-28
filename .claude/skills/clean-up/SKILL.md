---
name: clean-up
description: Use when Abhishek wants to clean up On the Fly or nod, delete a case or an old story for good, remove stale files, unused pictures or old trials, or free space on the Sprite. Shows what is stale and deletes only what gets a yes.
---

# Clean up

Deleting cannot be undone. To take a case off the site and keep it, use `game/hide.py` instead.

**The id of a private case is its key.** The command never prints it. Never write a private title or place into the repo, an issue or a pull request.

## 1. Look

```sh
fly sprites exec -s on-the-fly -- env NOD_DATA_ROOT=/home/sprite/nod-data python3 /home/sprite/on-the-fly/game/clean.py
```

This changes nothing. Tell Abhishek in plain words what is there: cases by title with age and plays, failed drafts, unused pictures, folders of nod's finished tasks, old trials, and the space each takes. Say what you would delete and why. Being old or unplayed is a reason to ask, not to delete: a private case can belong to another player.

## 2. Show what would go

Add one name to the command: `"<title>"`, `pictures`, `tasks` or a trial such as `trial-17`. It still changes nothing. Show the result.

If two cases have the same title, ask for the address of the right one and use the last part of it.

## 3. Ask, then delete

Ask for each one separately and by its title or name. One yes is for one name. Only then:

```sh
fly sprites exec -s on-the-fly -- env NOD_DATA_ROOT=/home/sprite/nod-data python3 /home/sprite/on-the-fly/game/clean.py --delete "<title>"
```

- "nod is still writing this case": wait until it is finished. Never work around it.
- "Stopped by ...": run the same command again. It finishes what is left.
- Afterwards look again, and say what is gone. A picture can stay in the cache of Cloudflare for a day.

## 4. A case that is also in the repo

The command says so. The case is off the site at once and stays off, but each deploy copies its file back until the repo loses it too. Say this when you ask, and after the yes open a pull request:

1. Find the file: `grep -lF "<title>" game/cases/*.json`. Remove it with `git rm`.
2. For each `id` in its `cities`, remove `game/assets/city-<place>.jpg` and `card-<place>.jpg`, but only if `grep -rlw <place> game themes --include='*.js*' --include='*.html'` finds nothing else.
3. Add a changelog line, run `make check`, and open the pull request. Abhishek merges.
4. Once it is live, look again. If the case is back on the list as `hidden`, delete it once more, then `pictures`.

## Never

Never delete anything by hand on the Sprite. The game, `previous`, `incoming`, `next`, the records, the spending ledger, nod, its database and Docker are not stale, and the command does not list them.
