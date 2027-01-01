---
name: deploy-worker
description: Use when the automatic deploy of the Cloudflare Worker of onthefly.cc failed or did not run, when the live site shows an old or a deleted picture, or when Abhishek wants to deploy the Worker by hand or take a deploy of it back.
---

# Deploy the Worker

The Worker passes onthefly.cc on to the game, and Cloudflare sends the pictures, the music and the fonts from the copy that its deploy uploads. A merge deploys it, once the game is live: "The Worker comes last" in `docs/ARCHITECTURE.md` has the steps. If it breaks, onthefly.cc is down for everybody.

## 1. Look

```sh
gh run list --workflow CI --branch main --limit 3
gh run view <id> --log | grep deploy_worker -A 40       # the last lines say what happened
curl -s https://onthefly.cc/health                      # the commit of the game
```

- **"CLOUDFLARE_API_TOKEN is missing":** Abhishek makes the token, as `docs/ARCHITECTURE.md` says. Never ask for it in a message.
- **"Authentication error":** the token is too old or may do too little. Abhishek makes a new one.
- **"has no WORKER_SECRET":** without it all players share one limit. "Switching it on" in `docs/ARCHITECTURE.md` has the order.
- **"stays as it is":** nothing of the Worker changed. An old picture is then in the browser, which keeps it for a day.

## 2. By hand

Only after a yes, and one yes is for one deploy. It needs a computer where wrangler is signed in to Cloudflare, normally Abhishek's Mac. If it is not, Abhishek runs `npx wrangler login`. Work in a copy of `main`, so the owner's checkout stays as it is:

```sh
git fetch -q origin main
git worktree add --detach /tmp/deploy-worker FETCH_HEAD && cd /tmp/deploy-worker
scripts/deploy_worker.sh
```

It is the script of the merge, with the same checks and the same way back. From a Mac it also checks the pages, which Cloudflare does not show to GitHub's machines. Afterwards `cd` back and `git worktree remove --force /tmp/deploy-worker`.

## 3. Look at the home page

```sh
for i in 1 2; do curl -s -D - https://onthefly.cc/ | grep -iE 'x-kept-seconds|game\.js'; sleep 5; done
```

The second time has `x-kept-seconds`, and `game.js?v=` names the first 7 characters of the live commit. The old version can stay there for 10 minutes after a merge.

## Take it back

In `cloudflare/`, after `npm ci --ignore-scripts`:

- **Everything:** `npx wrangler rollback`. It brings back the version before, with its pictures.
- **Only the copy of the home page:** `npx wrangler deploy --var KEEP:off`, when that page is wrong and everything else is fine.

Then fix the cause in a pull request. The next merge that changes the Worker, or any merge after a rollback, deploys it again, so a bad Worker that is still on `main` comes back.

## Never

- Never deploy from a branch or with changes that are not merged.
- Never print, change or delete `WORKER_SECRET` or the token.
- Never change routes, domains or settings in the Cloudflare dashboard as part of this.
