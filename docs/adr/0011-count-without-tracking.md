# We count plays and know nothing about players

During a chase the game sends single words, such as `started`, `stop3` or `won`, and the server adds one to a total for that case, day and word. There is no visitor id, cookie, address or time of day.

**Considered options:** one row for each play would answer more questions, but it would describe people.

**Consequences:** we cannot tell five players from one player with five chases, and anyone with a script can add to the numbers. They are a hint, not proof. If a case is played only once on a day, that day's totals describe that one chase.

Written on 28 December 2026 from [#71](https://github.com/darth-dodo/on-the-fly/issues/71), [#73](https://github.com/darth-dodo/on-the-fly/issues/73), [#139](https://github.com/darth-dodo/on-the-fly/pull/139).
