# Cloudflare sends the pictures, the music and the fonts of the repo itself

Not live yet: it goes live with the next deploy of the Worker.

Every picture used to come from the Sprite. Measured once in Berlin, on 31 December 2026, a picture took 143 to 562 ms to begin, and Cloudflare itself answered in about 20 ms. So each deploy of the Worker uploads the committed files of `game/assets/` as [static assets](https://developers.cloudflare.com/workers/static-assets/), whose requests are [free and not limited](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/).

**What lost:**

- **A cache at Cloudflare.** It needs no upload, but it helps only after somebody nearby has asked for the same file. With few players, many would still wait.
- **Uploading the pictures of private cases too.** They stay on the Sprite, and only what is public in this repo is copied.

**Consequences:** the Worker is deployed by hand, so a changed or removed picture stays as it was on `onthefly.cc` until somebody does that. A new one comes from the Sprite until then. No file may be larger than 25 MiB. The Sprite keeps all files, for its own address and as the way back.
