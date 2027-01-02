# We count plays and know nothing about players

During a chase the game sends single words, such as `started`, `stop3` or `won`, and the server adds one to a total for that case, day and word. There is no visitor id, cookie, address or time of day.

**Considered options:** one row for each play would answer more questions, but it would describe people.

**Consequences:** we cannot tell five players from one player with five chases, and anyone with a script can add to the numbers. They are a hint, not proof. If a case is played only once on a day, that day's totals describe that one chase.

**Added on 28 December 2026:** totals could not tell whether anybody came after a post. The server now also saves one row each time a case is opened or started: the case, which of the two, and the time to the minute. Still no visitor id, cookie or address, and nothing links two rows. The price is that the times of a private case with one player can show when that person played, so the privacy page says it ([#190](https://github.com/darth-dodo/on-the-fly/issues/190)).

**Added on 31 December 2026:** the owner's own chases changed the numbers of a small game. A browser with the Chief's badge ([0020](0020-limits-from-an-address-we-forget.md)) no longer sends its plays. The game decides this in the browser, because a secret sent with every play would let the server tell who played. Plays from before stay in the totals, since nobody can tell whose they were.

**Added on 2 January 2027:** after the launch the numbers should be about players. An order from a browser with the badge is now marked as the owner's, without saying which device. The stats leave it out, and everything from before 2 January 2027. Nothing was deleted, so `--all` still shows it. A second set of counters for tests would have needed every device to say what it is.

**Beside this:** the limits for each visitor do count by address, only in memory and never joined to a play ([0020](0020-limits-from-an-address-we-forget.md)).

Written on 28 December 2026 from [#71](https://github.com/darth-dodo/on-the-fly/issues/71), [#73](https://github.com/darth-dodo/on-the-fly/issues/73), [#139](https://github.com/darth-dodo/on-the-fly/pull/139).
