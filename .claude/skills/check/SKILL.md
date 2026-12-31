---
name: check
description: Use when a change to On the Fly is finished and you are about to say that it works, commit it or open a pull request, or when asked to run all checks.
---

# Check

Runs lint, all tests, the browser tests and Lighthouse, each as a part of its own, and prints the exit code of each. It needs `make install` once, and `npx playwright install chromium webkit`, and Chrome for Lighthouse, or its path in `CHROME_PATH`. It takes about eight minutes and prints nothing until the end, so run it in the background:

```sh
sh .claude/skills/check/check.sh
```

- **It passed only if the last line says PASSED.** Report the exit code of each part. "82 passed" in a log is not enough: a part can print that and still fail.
- **FAILED:** read the log of each part with another code than 0, in the folder that the output names. Fix the cause, never skip the test. Then run everything again, because a fix can break another part.
- **Is it your code?** It checks the checkout it stands in, and names it at the end.
- **Files changed while it ran?** Then it says nothing about them. Run it again.
- **A browser test that timed out** can be a busy computer: [#196](https://github.com/darth-dodo/on-the-fly/issues/196) is a known one, on the "Skip" button of the travel screen. Repeat that test alone before you call it that:

  ```sh
  npx playwright test --project=webkit -g "part of its name"
  ```

  Passed alone: say which test it was, and that it failed in the full run. Failed again: it is a real failure.

The search for keys is not part of it: `make secrets` needs Docker, and GitHub runs it on every pull request.
