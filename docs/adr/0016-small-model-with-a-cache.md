# nod keeps its small model, and our bridge turns on the cache

**Status:** accepted, live since 28 December 2026 ([#138](https://github.com/darth-dodo/on-the-fly/pull/138)). The saving is not measured yet. The measurements are in [the report](../reports/2026-12-cheaper-cases.md).

nod sends about 80,000 tokens with each call, mostly text it has just sent, and paid the full price each time. Its library sets cache marks only when it knows that it talks to OpenRouter, and behind our bridge it does not know. So the bridge adds the marks.

**Considered options**
- Changing nod: it is somebody else's project, and it has no setting for this.
- Sonnet 5.6 for everything: 20 times the price for each token sent below 100,000 tokens and 4 times above, so about 8 times for the calls we measured. We estimate that better first drafts would not make up for that. It was not tested.
- Reporting a smaller context window, to stay under the 100,000 tokens where Haiku gets five times dearer: nod's instructions and tools take about 50,000 tokens alone, so it would shorten its memory every few steps and empty the cache each time.

Written on 28 December 2026 from [#134](https://github.com/darth-dodo/on-the-fly/issues/134), [#138](https://github.com/darth-dodo/on-the-fly/issues/138).
