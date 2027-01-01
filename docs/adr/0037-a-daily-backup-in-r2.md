# Ordered stories are copied to a private bucket at Cloudflare once a day

**Status:** in the code, and off until the bucket and its key exist.

Stories that players ordered were only on the Sprite, so one broken disk or one wrong command could lose them all. Once a day a job on GitHub wakes the Sprite, which sends its stories, the queue, both databases and the pictures that the repo lacks to an R2 bucket of their own. Copies stay for 30 days. The owner chose Cloudflare.

**What lost:**

- **The bucket of the soundtrack** ([0032](0032-the-album-from-r2.md)). Everything in it is public, and ordered stories are private ([0009](0009-ordered-cases-are-private.md)).
- **Checkpoints of the Sprite.** They are at the same company as the original, and restoring one puts old data over everything.
- **A timer on the Sprite.** It sleeps when nobody plays, the key would lie next to nod, which reads the open web, and nobody would hear about a failure. GitHub already has keys and sends an email when a run fails. It gives the key to the Sprite for one run only.
- **Sending the stories through GitHub.** Its machines and logs are not the place for private stories.
- **One file with everything for each day.** The pictures are nearly all of it and do not change, so 30 copies of each would cost money for nothing. Each picture is there once.
- **Rewriting 30 old copies when a story is deleted.** That is a lot of code that hardly ever runs. Instead a deleted story leaves with the last copy that has it, after 30 days at most, and "Start afresh" deletes all older copies at once for somebody who cannot wait.

**Consequences:**

- Up to a day of orders can be lost.
- The key may also delete, because old copies must go. Whoever steals it can read and destroy the backup, but nothing else at Cloudflare.
- Copies are deleted by the next good run. If the backup stops for good, the last copies stay until the bucket is deleted, which the privacy page does not allow for long.
- R2 is free up to [10 GB and a million uploads a month](https://developers.cloudflare.com/r2/pricing/), shared with the soundtrack. A story has about 1.5 MB of pictures, an estimate from the pictures in the repo. So that is enough for some thousands of stories. After that a GB costs about 2 cents a month.

Written on 1 January 2027 from [#468](https://github.com/darth-dodo/on-the-fly/issues/468).
