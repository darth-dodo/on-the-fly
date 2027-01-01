# Decision records

Why the game is built like this. Each file is one decision that is hard to undo or surprising without its story, and had a real alternative. How things work today is in [ARCHITECTURE.md](../ARCHITECTURE.md).

Numbers 1 to 16 were written afterwards, on 28 December 2026, and 20 to 23 on 31 December, from issues, pull requests and commits. Where no reason is on record, they say so.

**A new one** belongs in the pull request that makes the decision. If the choice is still being tried, wait for the result: until then the plan in `openspec/` or [the experiments](../experiments.md) are enough. Take the next number and write a title, one to three sentences on what and why, and what lost, if that helps the next reader. While it is not live, a status line comes first. When a decision is replaced, keep the file and say what replaced it.

- [0001](0001-no-runtime-packages.md) The game needs no packages to run (replaced by 0018)
- [0002](0002-nobody-marks-their-own-work.md) Nobody marks their own work
- [0003](0003-nothing-nod-writes-is-trusted.md) Nothing nod writes is trusted
- [0004](0004-code-plans-the-thief.md) Code plans the thief, nod only writes the sentences
- [0005](0005-one-machine-and-a-bridge.md) Everything runs on one Sprite, and nod reaches its AI through our bridge
- [0006](0006-files-and-two-small-databases.md) Cases and the queue are files, with two small databases beside them
- [0007](0007-deploys-never-wait-for-stories.md) Three cases at a time, and deploys that never wait for them
- [0008](0008-deploys-add-and-never-delete.md) A deploy adds files and never deletes any
- [0009](0009-ordered-cases-are-private.md) Every ordered case is private, and publishing is our own step
- [0010](0010-fixed-choices.md) Visitors choose from fixed lists and type nothing
- [0011](0011-count-without-tracking.md) We count plays and know nothing about players
- [0012](0012-race-the-buyer.md) A race against the buyer instead of a shorter deadline
- [0013](0013-own-domain-through-a-worker.md) Our own domain goes through a small Cloudflare Worker
- [0014](0014-browsers-never-keep-a-page.md) Browsers never store a page, and scripts carry their version
- [0015](0015-facts-on-the-board.md) Clues rest on facts the player can see
- [0016](0016-small-model-with-a-cache.md) nod keeps its small model, and our bridge turns on the cache
- [0017](0017-trace-without-text.md) AI calls are traced in Langfuse without their text, and prompts stay in the repo
- [0018](0018-fastapi-with-threads.md) The server runs on FastAPI, in one process, and cases are written in threads
- [0019](0019-errors-without-their-words.md) Errors go to Sentry without their words, and without a package
- [0020](0020-limits-from-an-address-we-forget.md) Each visitor has limits, counted by an address we never save
- [0021](0021-new-briefs-on-real-orders.md) A new brief for nod is tried on real orders, against the old one
- [0022](0022-flynn-is-the-face.md) Flynn is the face of the game, and nod is thanked but not drawn
- [0023](0023-soundtracks-of-our-own.md) Players choose the soundtrack, and all of it is our own
- [0024](0024-music-to-take-home.md) Players download the music from our own server
- [0025](0025-shelves-by-hand.md) The mysteries stand on shelves that we fill by hand
- [0026](0026-fonts-from-our-own-server.md) Fonts come from our own server, and only where the device has none
- [0027](0027-pictures-from-cloudflare.md) Cloudflare sends the pictures, the music and the fonts of the repo itself
- [0028](0028-home-page-from-cloudflare.md) Cloudflare keeps the home page, its scripts and the list of public cases for a while
- [0029](0029-daily-mystery-from-a-list.md) The daily mystery comes from a list of public cases, and the browser picks it
- [0030](0030-code-plays-vesper.md) Our code plays Vesper, not an AI
- [0031](0031-code-builds-the-route.md) Our code builds the route of an ordered case, and nod writes the story around it
- [0032](0032-the-album-from-r2.md) The whole soundtrack is a zip in a bucket at Cloudflare
- [0033](0033-a-merge-deploys-the-worker.md) A merge deploys the Worker too, after the game
- [0034](0034-turnstile-for-orders.md) Cloudflare's Turnstile checks that a person orders
- [0035](0035-a-real-theft-needs-proof.md) A real theft behind a story is shown only with proof from Wikipedia
- [0036](0036-voices-recorded-once.md) Voices are recorded once, from fixed lines
- [0037](0037-a-daily-backup-in-r2.md) Ordered stories are copied to a private bucket at Cloudflare once a day
