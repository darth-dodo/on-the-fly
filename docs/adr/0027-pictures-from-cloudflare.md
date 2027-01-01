# Cloudflare sends the pictures, the music and the fonts of the repo itself

Every picture used to come from the Sprite. Measured once in Berlin, on 31 December 2026, a picture took 143 to 562 ms to begin, and Cloudflare itself answered in about 20 ms. So each deploy of the Worker uploads the committed files of `game/assets/` as [static assets](https://developers.cloudflare.com/workers/static-assets/), whose requests are [free and not limited](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/).

**What lost:**

- **A cache at Cloudflare in front of the Sprite.** We expected uploaded files to be fast for the first player in a place too. They are not: see below. What is left of the reason: they do not need the Sprite at all, so they load while it sleeps or restarts, and they do not count towards its limits.
- **Uploading the pictures of private cases too.** They stay on the Sprite, and only what is public in this repo is copied.

**Measured after the deploy**, once, from Berlin on the same day. A picture that somebody nearby had just loaded began after 71 to 92 ms, before it was 182 to 198. Eight at once took 0.16 s, before it was 0.87. But the first request for a picture in a place was slower than before, 299 to 534 ms, because Cloudflare fetches it from its own store first.

**Consequences:** the Worker is deployed by hand (until [0033](0033-a-merge-deploys-the-worker.md)), so a changed or removed picture stays as it was on `onthefly.cc` until somebody does that. A new one comes from the Sprite until then. No file may be larger than 25 MiB. The Sprite keeps all files, for its own address and as the way back.
