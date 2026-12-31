# Each visitor has limits, counted by an address we never save

One person or a script could use all 30 orders of the day, and with them the AI credit. So each visitor gets 5 orders a day, and a number of requests a minute. A visitor is an internet address. The server counts under a hash of it, with a random key that is new each day, and keeps both only in memory. This is the one place where the game tells visitors apart. It does not join them to plays or cases, so [0011](0011-count-without-tracking.md) still holds for those.

The server believes an address only from our Cloudflare Worker, which proves itself with a secret. The Sprite's own address is public, and anyone can invent a header. Everybody who comes that way shares one count.

**What lost:**

- **Accounts.** The game has none, and they need personal data.
- **Fly's address header.** Fly documents none for Sprites, so it could be invented.
- **Counts that end with each restart.** This was the first version, and every deploy gave everybody five new orders. The orders of the day are now in a file in `/dev/shm`, which is only in memory ([#282](https://github.com/darth-dodo/on-the-fly/pull/282)).
- **Counting at Cloudflare.** Turned down by the owner on 29 December 2026 ([#278](https://github.com/darth-dodo/on-the-fly/issues/278)). No reason is on record.

**Consequences:** a school or an office behind one address shares one limit. When the whole Sprite stops, the counts are gone. The numbers and how to switch it on are in [ARCHITECTURE.md](../ARCHITECTURE.md#limits-for-each-visitor), and the privacy page says that we count.

**Added on 31 December 2026:** a browser with a pass from the owner has no limit of five orders ([#350](https://github.com/darth-dodo/on-the-fly/issues/350)). The pass is one random value in a file on the server, which a link saves in the browser. Exempting the owner's home address lost, because it changes and does not cover a phone. A cookie lost, because the game promises to have none. The price is that anyone who gets the link has the pass too, so the 30 orders for the whole site also hold for it, and a new file ends every old pass at once.

In the code since 28 December 2026. Without the secret on the server nothing is limited. Written afterwards, on 31 December 2026, from [#172](https://github.com/darth-dodo/on-the-fly/issues/172), [#224](https://github.com/darth-dodo/on-the-fly/pull/224), [#282](https://github.com/darth-dodo/on-the-fly/pull/282).
