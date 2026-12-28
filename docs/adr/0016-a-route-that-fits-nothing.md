# A wrong route that fits no clue does not sink a finished case

A good wrong route fits one of the two clues. nod is asked to repair one that fits none, but if it is the only problem after the last repair, the case is accepted: the right route is still clear, and the stop is only a bit easier.

**Considered options:** refusing the case, as before. A Berlin test was thrown away for this alone.

**Consequences:** every other problem still refuses a case, above all a wrong route that fits both clues. We count how often this happens.

**Status:** accepted, not live yet. Being built for #135.

Written on 28 December 2026 from [#135](https://github.com/darth-dodo/on-the-fly/issues/135), [#137](https://github.com/darth-dodo/on-the-fly/issues/137).
