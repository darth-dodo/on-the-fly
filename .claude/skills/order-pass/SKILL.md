---
name: order-pass
description: Use when Abhishek wants to replace, rotate, renew or remove the pass that lets their own browsers order more than five stories a day, when its link got out or is lost, for the link on another phone or computer, or when a browser with the pass is refused at five orders.
---

# The pass for orders

The pass is one secret value on the Sprite. Whoever has its link can order more than five stories a day. How it works is in "A pass for the owner's browsers" in `docs/ARCHITECTURE.md`.

Run from the repo root, with a `fly` login. No restart, no deploy, no AI:

| Abhishek wants | Command | What changes |
|---|---|---|
| A new pass, because the link got out or just to rotate it | `sh .claude/skills/order-pass/order_pass.sh new` | The old pass ends at once, in every browser |
| The link again: a new device, or Safari forgot it | `sh .claude/skills/order-pass/order_pass.sh link` | Nothing |
| Nobody has a pass | `sh .claude/skills/order-pass/order_pass.sh end` | Every browser has the limit of five again |

Being asked to replace or remove it is the yes for that. If it is only lost or refused, start with `link`: `new` also ends the pass in the browsers where it still works.

**The link is a password.** The script puts it on the clipboard of the Mac it runs on and prints nothing secret. `--show` after `new` or `link` prints it instead. Use that only after a yes from Abhishek, for example when they are not at the Mac, and say that the link then stays in the chat. It never goes into the repo, an issue or a pull request.

## Afterwards, tell Abhishek

1. Open the link once in each browser. After `new`, that is every browser that had the old one.
2. The page says "The pass is saved in this browser." It does not check the value.
3. The browser's history keeps the link, so delete it there on a computer that others use.

## When it does not work

- **"No new pass came back":** read the error above it. No `fly` login: only Abhishek can sign in, and the old pass still works. A dropped connection: either pass may be the right one now, so run `new` once more. If that fails too, stop and say so.
- **"There is no pass, or the Sprite could not be reached":** an error about the file means that there is none, so offer `new`. Any other error is the login or the connection.
- **"There is no clipboard here":** this is not the Mac. Nothing was changed. Ask about `--show`.
- **Refused with "Five orders a day":** that browser has an old pass or none. Open the link of `link` there.
- **Refused with "nod has reached its limit of new cases for today":** that is the 30 orders for the whole site. The pass does not lift it.
- **Does it really work?** Only a sixth order on one day from one connection proves it. Each order costs money, so never order one to test it: say that it is not proved.
