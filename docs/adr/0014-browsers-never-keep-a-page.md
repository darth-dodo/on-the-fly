# Browsers never store a page, and scripts carry their version

A page and its scripts must come from the same version. A browser that kept old scripts showed the home page instead of "All mysteries", and a phone that kept an old page showed posters over the whole screen. So pages are sent with `no-store`, and scripts are asked for with the commit in their address.

**Consequences:** `no-cache` looks like enough and is not: a browser may still show a stored page when a tab is opened again. Leaving the site during a chase and coming back starts the page afresh.

**Since 31 December 2026** the chase itself is not lost ([#395](https://github.com/darth-dodo/on-the-fly/issues/395)). The browser keeps the last unfinished one as data, never the page, and the briefing offers to continue it. It is dropped when the story has changed since, so an old chase never meets new clues.

**The Worker does keep the home page,** together with its scripts, so the two never come from different versions ([ADR 0028](0028-home-page-from-cloudflare.md)). Browsers still store no page.

Written on 28 December 2026 from [#119](https://github.com/darth-dodo/on-the-fly/issues/119), [#125](https://github.com/darth-dodo/on-the-fly/issues/125), [#132](https://github.com/darth-dodo/on-the-fly/issues/132).
