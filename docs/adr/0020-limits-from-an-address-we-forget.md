# Each visitor has limits, counted by an address we never save

One person or a script could use all 30 orders of the day, and with them the AI credit. So each visitor gets 5 orders a day, and a number of requests a minute. A visitor is an internet address. The server counts under a hash of it, with a random key that is new each day, and keeps both only in memory. This is the one place where the game tells visitors apart. It does not join them to plays or cases, so [0011](0011-count-without-tracking.md) still holds for those.

The server believes an address only from our Cloudflare Worker, which proves itself with a secret. The Sprite's own address is public, and anyone can invent a header. Everybody who comes that way shares one count.

**What lost:**

- **Accounts.** The game has none, and they need personal data.
- **Fly's address header.** Fly documents none for Sprites, so it could be invented.
- **Counts that end with each restart.** This was the first version, and every deploy gave everybody five new orders. The orders of the day are now in a file in `/dev/shm`, which is only in memory ([#282](https://github.com/darth-dodo/on-the-fly/pull/282)).
- **Counting at Cloudflare.** Turned down by the owner on 29 December 2026 ([#278](https://github.com/darth-dodo/on-the-fly/issues/278)). No reason is on record.

**Consequences:** a school or an office behind one address shares one limit. When the whole Sprite stops, the counts are gone. The numbers and how to switch it on are in [ARCHITECTURE.md](../ARCHITECTURE.md#limits-for-each-visitor), and the privacy page says that we count.

**Added on 31 December 2026:** the owner's own devices have the Chief's badge, and no limit of five orders ([#356](https://github.com/darth-dodo/on-the-fly/issues/356)). Each one is added with a link that works once, and has a secret of its own, so a link that was opened, or is older than 15 minutes, is worth nothing, and one device can be removed alone. For a few hours before, one shared link did this for everybody who had it ([#350](https://github.com/darth-dodo/on-the-fly/issues/350)). Three other ways lost. The owner's home address changes and does not cover a phone. A login at Cloudflare sets a cookie, and the game promises to have none. Accounts lost for the reason above. The price is that the server now knows a few browsers by name, but only those the owner added, and it does not write down their orders.

**Changed on 1 January 2027:** an IPv6 visitor is a /56 and no longer a /64, because one home can have 256 of those and could take all orders of the day. The site takes 100 orders a day and no longer 30.

In the code since 28 December 2026. Without the secret on the server nothing is limited. Written afterwards, on 31 December 2026, from [#172](https://github.com/darth-dodo/on-the-fly/issues/172), [#224](https://github.com/darth-dodo/on-the-fly/pull/224), [#282](https://github.com/darth-dodo/on-the-fly/pull/282).
