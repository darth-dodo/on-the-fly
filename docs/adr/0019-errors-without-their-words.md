# Errors go to Sentry without their words, and without a package

**Status:** live since 29 December 2026 ([tried on the Sprite](https://github.com/darth-dodo/on-the-fly/issues/109)). A server without the address of a project sends nothing.

When the game broke, only the server's log knew. Now an error that breaks a page or a case is also sent to [Sentry](https://sentry.io), which writes to the owner. `onthefly/shared/sentry.py` does it with Python's standard library: one message, sent by a thread of its own.

An error's own words can quote a case, nod, or a path with the id of a private case. So they stay in the log. Sentry gets the type of the error, a code such as `HTTP 503`, the places in the code, the version, the stage and the first 8 characters of the case.

**What lost:**

- **`sentry-sdk`.** It collects much more by itself, such as the request and the values of variables, and each of those would have to be switched off and stay off. We need one kind of message.
- **The Sentry connector of the Sprite.** [Fly describes it](https://fly.io/sprites/ecosystem/) as a way to read errors. The writing it allows is for releases, cron monitors and user feedback. It also serves only organizations in the US region, and ours is in the EU.
- **Sending every line of the log that names an error.** Most of those are handled: a second try, a repair, plain panels. Only what breaks a page, ends a case or a repair, or damages the queue is sent.

**Consequences:** the cause in Sentry is a type and a place, and the full words still need the server's log. The same error is sent once an hour, with how often it was kept back in between. One that did not arrive is not kept: it goes only if it happens again. Errors in the browser and in nod itself are not covered.

Written on 29 December 2026 from [#109](https://github.com/darth-dodo/on-the-fly/issues/109).
