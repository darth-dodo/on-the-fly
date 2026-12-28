# nod keeps its small model, and our bridge turns on the cache

nod sends about 80,000 tokens with each call, mostly text it has just sent, and paid the full price each time. Its library sets cache marks only when it knows that it talks to OpenRouter, and behind our bridge it does not know. So the bridge adds the marks.

**Considered options**
- Changing nod: it is somebody else's project, and it has no setting for this.
- Sonnet 5.6 for everything: about 20 times the price for each token. Even if every first draft passed, it would cost more.
- Reporting a smaller context window, to stay under the 100,000 tokens where Haiku gets five times dearer: nod's instructions and tools take about 50,000 tokens alone, so it would shorten its memory every few steps and empty the cache each time.

**Status:** accepted, not live yet. In review as #138. The measurements are in [the report](../reports/2026-12-cheaper-cases.md).

Written on 28 December 2026 from [#134](https://github.com/darth-dodo/on-the-fly/issues/134), [#138](https://github.com/darth-dodo/on-the-fly/issues/138).
