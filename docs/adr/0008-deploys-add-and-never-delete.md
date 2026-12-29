# A deploy adds files and never deletes any

Saved cases, pictures, the queue and the databases live beside the code on the Sprite, so a deploy copies new files over the old ones and removes nothing.

That saved cases and pictures are never removed has been the rule since the first deploy script ([#3](https://github.com/darth-dodo/on-the-fly/pull/3)). Why they stay beside the code is not on record. [#48](https://github.com/darth-dodo/on-the-fly/issues/48) planned to move only the list of hidden cases, and [#51](https://github.com/darth-dodo/on-the-fly/pull/51) left it in place, because moving it could have brought a hidden case back.

**Consequences:** a file deleted in the repo stays on the Sprite until somebody removes it there. **Never revert [#46](https://github.com/darth-dodo/on-the-fly/pull/46)**, which renamed `prototype/` to `game/`: the older deploy script does not know the link left behind, and going back could overwrite the queue and the hidden list with older copies. Fix forward instead.

**One exception since 29 December 2026:** `game/brief-next.md` goes when the new version does not have it. The file means that a new brief is on trial, so a leftover would keep the trial running. It is in the repo, so nothing is lost.

Written on 28 December 2026 from [#3](https://github.com/darth-dodo/on-the-fly/issues/3), [#46](https://github.com/darth-dodo/on-the-fly/issues/46), [#123](https://github.com/darth-dodo/on-the-fly/issues/123).
