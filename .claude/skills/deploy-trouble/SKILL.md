---
name: deploy-trouble
description: Use when a deploy of On the Fly failed, the live site shows an old version or does not answer, or somebody wants to go back to an older version.
---

# Deploy trouble

How a deploy works is in "A deploy" in `docs/ARCHITECTURE.md`. A failed one normally leaves the old version running, so look first.

## 1. Look

```sh
curl -s https://onthefly.cc/health                        # the commit that is live
git fetch -q origin && git rev-parse origin/main          # the commit that should be
sh scripts/check_site.sh https://onthefly.cc              # do the pages answer?
gh run list --workflow CI --branch main --limit 5
gh run view <id> --log-failed
```

If onthefly.cc fails, check `https://on-the-fly-canvf.sprites.app` too. If that one works, the trouble is at Cloudflare or in the Worker. The skill `deploy-worker` has the way back. The line of `check_site.sh` then has the status code. A `403`, or a `cf-mitigated` that is not empty, means that Cloudflare refused the machine that asked. Its **Security events** show why, by the `cf-ray`.

## 2. What the run says

| In the run | What it means | Do |
|---|---|---|
| `deploy` was skipped | A check failed or was cancelled. A browser download that hangs is known ([#164](https://github.com/darth-dodo/on-the-fly/issues/164)) | Hang or known flaky test: run it again. Otherwise fix it |
| `exec_stream_lost`, then "The upload failed, trying again" | The connection dropped ([#130](https://github.com/darth-dodo/on-the-fly/issues/130)). The upload is tried three times since [#231](https://github.com/darth-dodo/on-the-fly/pull/231) | Red after three: run it again |
| `deploy` was cancelled | A newer merge took its place | Nothing. Look at the newer run |
| `exec_stream_lost` while packages are installed, or after "Trying ... on a spare port" | It dropped during the install, which is not repeated | Look at `/health` first. Old commit and the site works: run it again |
| "A newer version ... is already live" | Two merges finished in the other order | Nothing |
| "could not be installed" or "does not start", "Nothing was changed" | The old version runs | Read the error above it, fix it in a new pull request |
| "The previous version is live again" | The new one was unhealthy and was taken back | The same |
| "The Worker was not deployed", "The Worker was not changed" or "Nothing was changed", after the game went live | The line says why: no token, no secret, or the site did not work before | The game is fine. See the skill `deploy-worker` |
| "The deploy failed or the new Worker does not work, going back" | The game is live, the Worker and its pictures are the old ones again | Read the lines above it, fix it in a new pull request |
| "ONTHEFLY.CC DOES NOT WORK" | The old Worker does not work either | Tell Abhishek at once |
| "THE GAME IS DOWN" | Neither version answers | Tell Abhishek at once |

**Run it again**, only after a yes, because it deploys, and only the newest run on `main`: `gh run rerun <id> --failed`.

**Go back to an older version:** revert the newer commit in a pull request. Abhishek merges it, and that deploys. Never use an old deploy for that: it stops when `/health` shows a newer commit, but when the site does not answer it installs the old version.

## Never

- Never delete or change files on the Sprite by hand. A deploy adds files and deletes none, except an old `game/brief-next.md`. Cases, queue and records live in the same folder.
- Never revert [#46](https://github.com/darth-dodo/on-the-fly/pull/46), which renamed the folder to `game/`, and never remove the link `prototype`. Fix forward.
- Never skip a check to get a deploy through.
