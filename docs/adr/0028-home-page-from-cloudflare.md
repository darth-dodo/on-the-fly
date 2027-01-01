# Cloudflare keeps the home page, its scripts and the list of public cases for a while

The Sprite sleeps when nobody plays, and a visitor used to wait for it to wake up. Measured once, on 31 December 2026, the home page began after 2.1 seconds, and the next files after 0.3 to 0.4. Now the Worker keeps a copy. For 10 minutes it does not ask the Sprite at all. After that a visitor still gets the copy at once, and the Worker fetches a new one behind it. After 12 hours a copy is gone.

**What is kept:** `/` without a query, `/api/cases`, and scripts with their version. The list is in `kept` in `cloudflare/worker.mjs`. No address with a case id is on it, so nothing about a private case can get in.

**How page and scripts stay together** ([ADR 0014](0014-browsers-never-keep-a-page.md)): the page is kept only after each of its scripts came in exactly its version, and it is sent only while all of them are still there. In the middle of a deploy nothing is kept. Browsers are still told `no-store`.

**What lost:**

- **Uploading the page with the Worker**, like [the pictures](0027-pictures-from-cloudflare.md). Somebody deploys the Worker by hand (until [0033](0033-a-merge-deploys-the-worker.md)), so each merge would leave an old page behind.
- **Workers KV**, one store for the whole world. It needs a new resource and counts writes. It is the next step if many players come from places where nobody else plays.
- **[Workers Cache](https://developers.cloudflare.com/workers/cache/)**, which works without code. It decides by the headers of every answer, so it would also keep pictures of private cases, and it cannot check that a page has its scripts.

**Consequences:**

- After a deploy, or when a case is published, hidden or deleted, the home page can show the old state: to anybody for 10 minutes, and once in each place for up to 12 hours. The link to a hidden or deleted case stops working at once, but its story is still in the kept list.
- [The store is one for each of Cloudflare's places](https://developers.cloudflare.com/workers/runtime-apis/cache/), so the first visitor in each place still waits.
- It saves waiting more than money: a visit after more than 10 minutes still wakes the Sprite, only nobody waits for it.
- While the Sprite is away, the home page still opens. Other pages do not.

**The way back:** `npx wrangler deploy --var KEEP:off` sends everything to the Sprite again and keeps the small pictures. `npx wrangler rollback` takes back the whole deploy.
