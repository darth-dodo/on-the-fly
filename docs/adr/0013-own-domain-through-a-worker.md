# Our own domain goes through a small Cloudflare Worker

A Sprite cannot have a domain of its own and refuses requests with another host name. A Worker of a few lines passes `onthefly.cc` on to the Sprite.

**Considered options**
- A proxy in a Fly app: one more server to run.
- A plain redirect: players would end up on the old address.

**Consequences:** the `sprites.app` address is not redirected, because a browser keeps ranks and private cases for each address apart, and a redirect would hide them. Deploys use that address, so they do not depend on Cloudflare. The Worker is deployed by hand (until [0033](0033-a-merge-deploys-the-worker.md)). The domain does not renew by itself, by choice.

Written on 28 December 2026 from [#94](https://github.com/darth-dodo/on-the-fly/issues/94), [#95](https://github.com/darth-dodo/on-the-fly/issues/95), [#98](https://github.com/darth-dodo/on-the-fly/issues/98).
