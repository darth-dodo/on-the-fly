# Browsers never store a page, and scripts carry their version

A page and its scripts must come from the same version. A browser that kept old scripts showed the home page instead of "All mysteries", and a phone that kept an old page showed posters over the whole screen. So pages are sent with `no-store`, and scripts are asked for with the commit in their address.

**Consequences:** `no-cache` looks like enough and is not: a browser may still show a stored page when a tab is opened again. Leaving the site during a chase and coming back starts the page afresh.

Written on 28 December 2026 from [#119](https://github.com/darth-dodo/on-the-fly/issues/119), [#125](https://github.com/darth-dodo/on-the-fly/issues/125), [#132](https://github.com/darth-dodo/on-the-fly/issues/132).
