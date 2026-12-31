# Faster loading, December 2026

The pictures and scripts of the game took long to load. This is what we measured, what we changed in 0.17.0 and 0.18.0, and where we were wrong.

The game runs on **the Sprite**, a small server that sleeps when nobody plays. Players reach it through **the Worker**, a small program of ours at Cloudflare, which has computers close to most players.

**In short:** every picture came from the Sprite, although Cloudflare stood in between. Now Cloudflare sends them itself. A picture that was asked for before in the same part of the world starts after about 80 milliseconds instead of 190. The first request there got slower, not faster. Since 0.18.0 the home page opens the same way.

## What was slow

Measured on 31 December 2026, before the change:

- **Cloudflare was near, the Sprite was not.** From a computer in Berlin, Cloudflare answered in about 20 milliseconds. A picture took 143 to 562 to start, because each one was fetched from the Sprite.
- **The scripts were loaded again on every visit,** about 57 KB, although they change only with a release.
- **The pictures were large.** A city is 149 KB on average. In a sample of 12, the same picture as WebP had about 61 KB.
- **A sleeping server** began to send the home page after 2.1 seconds.

## What we changed

| Release | Change | Decision |
|---|---|---|
| 0.17.0 | Cloudflare keeps all pictures and sends them without asking the Sprite. The browser keeps the scripts for a day | [ADR 0027](../adr/0027-pictures-from-cloudflare.md) |
| 0.18.0 | The game shows WebP pictures, together 11 MB instead of 23 MB | |
| 0.18.0 | A link to a case asks for the list of cases earlier, and the footer no longer jumps | |
| 0.18.0 | The Worker keeps the home page, its scripts and the list of public cases, so they open while the server sleeps | [ADR 0028](../adr/0028-home-page-from-cloudflare.md) |

## What it brought

**0.17.0, on the live site.** The time until a picture starts, from Berlin, in milliseconds:

| Picture | Before | First request after | Later requests |
|---|---|---|---|
| Accra | 184 to 192 | 534 | 76 to 83 |
| Kyoto | 182 to 194 | 299 | 76 to 91 |
| Card of Kraków | 193 to 198 | 374 | 71 to 84 |

Eight pictures together took 0.87 seconds before, 0.82 the first time after, and then 0.16.

**0.18.0, on the live site.** The time until an answer starts, from Berlin, in milliseconds. The first number of each row is the first request:

| Address | Before | After |
|---|---|---|
| Home page | 514, 202, 198, 183, 190 | 253, 74, 71, 80, 83, 76 |
| List of cases | 226, 223, 209, 216, 215 | 77, 78, 75, 79, 83, 76 |

All answers after the change came from the copy at Cloudflare, and the server was awake before it. Two WebP pictures took 1222 and 265 milliseconds the first time, and 70 to 83 after that.

**0.18.0, tried before the release.** On a simulated slow phone, a link to a case shows its picture after 1.7 seconds instead of 2.6. The layout shift, which says how far things jump while a page loads, fell from 0.26 to 0.001. Google calls [anything up to 0.1 good](https://web.dev/articles/cls).

## Where we were wrong

We expected the first visitor in each place to gain as well, because Cloudflare has the pictures already. It does not work like that: the first request took 265 to 1222 milliseconds, longer than from the Sprite. Only the next ones are fast. With few players, many visits are still a first one.

## What we do not know yet

- These are single runs from one computer in Berlin and one in the United States, not the times of real players.
- How long a picture stays close to a player when nobody asks for it.
- How the home page feels on the live site while the server sleeps. We only tried that before the release, with the game stopped.

## So that it stays fast

[Lighthouse](https://github.com/GoogleChrome/lighthouse), a free tool from Google, now looks at the main pages on every pull request. The first run, on our own computer and as a simulated phone:

| Page | Speed, of 100 | Largest picture or text | Size |
|---|---|---|---|
| Home | 98 | 2.3 s | 355 KB |
| All mysteries | 96 | 2.7 s | 1003 KB |
| Lisbon | 99 | 2.0 s | 247 KB |
| How it works | 98 | 2.2 s | 286 KB |
| The story | 100 | 1.5 s | 143 KB |

All five have 100 points for accessibility, best practices and search engines. A page that gets too heavy, jumps or shuts somebody out fails the check. The speed is only shown, because it depends on the computer. [ARCHITECTURE.md](../ARCHITECTURE.md#tests) has the rules.
