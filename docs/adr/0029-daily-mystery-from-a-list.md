# The daily mystery comes from a list of public cases, and the browser picks it

Each day has one mystery, the same for everyone, so that players can compare how it went. It comes from a list of public cases in `game.js` that we order by hand. The browser counts the days since 1 January 2027 and takes that place in the list. After the last case the list starts again.

**What lost:**

- **A new case from nod every day.** That is what a daily mystery should be one day. But about half of all orders still fail, each costs money, and a person should read a case before everyone gets it. A day without a mystery would end the habit.
- **The server picks.** It would need a new answer from the API, and the page would wait for it, for something a date already decides.
- **A number made from the date.** No list to keep, but the same case could come twice in a week, or five days in Mumbai in a row.
- **One moment for the whole world.** The day would change in the middle of the evening for some players. So it changes at each player's own midnight, and the date in a shared result says which day it was.

**Consequences:** with 27 cases, one comes back after 27 days. A new case belongs at the end of the list, and once the list has started again, adding one moves the days to other cases. Whoever reads `game.js` can see what comes tomorrow, but these cases are public anyway. A player may have solved the case of the day before, and the page says so only to them. The result is kept in the browser and never sent, as in [0011](0011-count-without-tracking.md), so there is no ranking of players, and nothing stops anyone from making up a result.

Written on 31 December 2026 for [#77](https://github.com/darth-dodo/on-the-fly/issues/77).
