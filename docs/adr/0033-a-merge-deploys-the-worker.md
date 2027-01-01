# A merge deploys the Worker too, after the game

The Worker was deployed by hand, so after a merge the old pictures stayed on `onthefly.cc` until somebody had time, a computer with a login, and the list of checks. Now the deploy job does it with `scripts/deploy_worker.sh`, once the game is live, and only when something of the Worker changed.

**In the same job as the game**, not in one of its own: GitHub lets only one job wait in a queue and cancels the others, so two kinds of jobs in one queue could cancel a deploy of the game. Without a shared queue the game could change while the Worker is checked.

**What lost:**

- **[Workers Builds](https://developers.cloudflare.com/workers/ci-cd/builds/)**, where Cloudflare watches the repo. It needs no token at GitHub, but it does not know whether our checks passed or whether the game is live, and it does not go back when the site breaks.
- **Waiting until the pages can be checked too.** Cloudflare refuses GitHub's machines there, and its free bot protection [allows no exceptions](https://developers.cloudflare.com/bots/get-started/bot-fight-mode/). Files go the same way through the Worker, so they show most of what can break.

**Consequences:** GitHub holds a token that can change all Workers of the account. A Worker that breaks only the pages can go live and is not taken back by itself. This replaces "deployed by hand" in [0013](0013-own-domain-through-a-worker.md), [0027](0027-pictures-from-cloudflare.md) and [0028](0028-home-page-from-cloudflare.md).
