# A deploy adds files and never deletes any

Saved cases, pictures, the queue and the databases live beside the code on the Sprite, so a deploy copies new files over the old ones and removes nothing.

**Consequences:** a file deleted in the repo stays on the Sprite until somebody removes it there. **Never revert #46**, which renamed `prototype/` to `game/`: the older deploy script does not know the link left behind, and going back could overwrite the queue and the hidden list with older copies. Fix forward instead.

Written on 28 December 2026 from [#3](https://github.com/darth-dodo/on-the-fly/issues/3), [#46](https://github.com/darth-dodo/on-the-fly/issues/46), [#123](https://github.com/darth-dodo/on-the-fly/issues/123).
