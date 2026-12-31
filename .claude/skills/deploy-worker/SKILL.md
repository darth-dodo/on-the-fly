---
name: deploy-worker
description: Use when Abhishek wants to deploy the Cloudflare Worker of onthefly.cc, after a merge that changed cloudflare/ or game/assets/, when the live site shows an old or a deleted picture, or to take a deploy of the Worker back.
---

# Deploy the Worker

The Worker passes onthefly.cc on to the game, and Cloudflare sends the pictures, the music and the fonts from the copy that this deploy uploads. A merge does not deploy it. If it breaks, onthefly.cc is down for everybody.

It needs a computer where wrangler is signed in to Cloudflare, normally Abhishek's Mac.

## 1. Get ready

Work in a copy of `main`, so the owner's checkout stays as it is:

```sh
git fetch -q origin main
git worktree add --detach /tmp/deploy-worker FETCH_HEAD && cd /tmp/deploy-worker
git rev-parse HEAD; curl -s https://onthefly.cc/health    # must be the same commit
cd cloudflare
npx wrangler whoami
npx wrangler secret list                                  # must name WORKER_SECRET
npx wrangler deployments list                             # the newest is at the bottom, and is the way back
npx wrangler deploy --dry-run                             # also fills public/, which the next line counts
find public/assets -type f | wc -l; git -C .. ls-files game/assets | wc -l    # must be equal
```

wrangler says "Read" and a number that is 2 higher than the count. That is right.

Stop and say why if one of these is not right:

- **Another commit at `/health`:** the merge is not live yet. Wait for its deploy, or see `deploy-trouble`.
- **Not signed in:** Abhishek runs `npx wrangler login` and allows it in the browser. Never ask for a token or a password.
- **No `WORKER_SECRET`:** without it all players share one limit. "Switching it on" in `docs/ARCHITECTURE.md` has the order.

## 2. Ask, then deploy

Say in one or two sentences what will be new since the last deploy: `git log --oneline --since="<its date>" -- cloudflare game/assets`. One yes is for one deploy. If Abhishek already asked for exactly this one, that is the yes.

```sh
npx wrangler deploy
```

## 3. Look

```sh
sh ../scripts/check_site.sh https://onthefly.cc
curl -sI https://onthefly.cc/assets/share.jpg                                       # 200, with an etag
curl -s -o /dev/null -w '%{http_code}\n' https://onthefly.cc/assets/no-such.jpg     # 404, from the game
curl -sI http://onthefly.cc/ | head -3                                              # 301 to https
npx wrangler secret list                                                            # still names WORKER_SECRET
for i in 1 2; do curl -s -D - https://onthefly.cc/ | grep -iE 'x-kept-seconds|game\.js'; sleep 5; done
```

Only Cloudflare's own copy has an `etag`. The game sends none. Give the change a minute before you call it broken. The first request for a picture is slow, the next ones are fast.

The last line shows the home page twice. The second time has `x-kept-seconds`, and `game.js?v=` names the first 7 characters of the live commit. After a merge without a deploy of the Worker, the old version can stay there for 10 minutes. If the home page is wrong and everything else is fine, `npx wrangler deploy --var KEEP:off` switches only that copy off.

**Something is wrong:** run `npx wrangler rollback` at once. It brings back the version before, with its pictures. Then tell Abhishek, and fix the cause in a pull request.

**All is well:** say what is live, then `cd` back and `git worktree remove --force /tmp/deploy-worker`.

## Never

- Never deploy from a branch or with changes that are not merged.
- Never print, change or delete `WORKER_SECRET`.
- Never change routes, domains or settings in the Cloudflare dashboard as part of this.
