# The whole soundtrack is a zip in a bucket at Cloudflare

Not live yet: it goes live with the pull request that adds this file.

The ten tracks are also one zip of about 50 MB. It is in an R2 bucket, `on-the-fly-files`, with the address `files.onthefly.cc`. Everything in that bucket is public. A script makes the zip from the files in the repo, and somebody sends it by hand.

**What lost:**

- **With the other music, in the Worker's upload.** No file there may be larger than [25 MiB](https://developers.cloudflare.com/workers/platform/limits/).
- **In the repo and on our server.** Each version would add 50 MB to the repo for good and to every deploy, for sound that is there already.
- **A Worker that puts the zip together for each download.** It needs no bucket, but it is code between every player and the game, for a file that hardly ever changes.

**Consequences:** the zip does not follow a changed track by itself. R2 is free up to [10 GB, and sending costs nothing](https://developers.cloudflare.com/r2/pricing/).

Written on 1 January 2027 from [#434](https://github.com/darth-dodo/on-the-fly/issues/434).
