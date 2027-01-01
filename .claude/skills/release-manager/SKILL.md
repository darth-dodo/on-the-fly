---
name: release-manager
description: Use when Abhishek asks for an On the Fly release, a version, a tag, release notes or a changelog update, or asks what has changed since the last release.
---

# Release manager

A release is a name for code that is already on `main`. Merging deploys, so a release never ships new code by itself.

Before every commit, push, pull request, tag or release, run `TZ=Europe/Berlin date`. Monday to Friday, 08:00 to 17:59: stop, and say what is ready locally.

## 1. Is there something to release?

- `git fetch origin --tags` and work from `origin/main`.
- CI on the latest `main` is green: `gh run list --workflow CI --branch main --limit 1 --json conclusion,headSha`.
- `changelog.d/` has fragments besides its README. Compare them with `git log <last tag>..origin/main --format=%s`, and write the missing ones.

## 2. Pick the version

- Any `feat:` or breaking change since the last tag: raise the middle number. Otherwise raise the last one.
- 1.0.0 only when Abhishek says so.

Give the release a name: short, sounds like one of our cases, and hints at its biggest change, such as v0.2.0 The Private Eye for private cases. The tag stays `vX.Y.Z`.

Write the entry for the What's new page too: 1 to 4 lines of at most 120 characters that say what a player gets, in short plain sentences with a little dry humour. Only what is true. No tests, costs or tools, and no thief, route or private case. Do not copy the changelog.

Show Abhishek the version, its name, its changelog lines and the entry word for word, and wait for a yes.

## 3. Release pull request

1. `git worktree add ../on-the-fly-release -b chore/release-vX.Y.Z origin/main`
2. Set `version` in `pyproject.toml`, then run `uv lock`.
3. Move each fragment's lines into their sections in `CHANGELOG.md`, with the pull request number at the end: `git log --diff-filter=A --format=%s -- <file>`. Then `git rm` the fragment.
4. Name the section `## [X.Y.Z] The Name - YYYY-MM-DD`, leave an empty `## [Unreleased]` above it, and update the links at the bottom.
5. Add the entry at the top of `WHATS_NEW` in `game/game.js`, with the same version and name, and no date. A suspect stands beside it: the next in line, or the one whose id you give as `suspect`. Only if the release is about Flynn, `flynn` with a pose and a line puts it there instead, and the same goes for `vesper`. Flynn is confident, sharp and dry. `tests/test_whats_new.py` fails without it.
6. `make check`, then a pull request titled `chore(release): vX.Y.Z` with that section and the entry as its body.
7. Stop. Abhishek merges.

## 4. After the merge

1. Wait until `/health` on the live site shows the merge commit.
2. `git tag -a vX.Y.Z <merge commit> -m "vX.Y.Z"`, then `git push origin vX.Y.Z`.
3. `gh release create vX.Y.Z --verify-tag --title 'vX.Y.Z "The Name"' --notes-file <the version's section>`
4. Report the version, the release link and what `/health` said.

## Never

- Tag a commit that is not on `main`, or move or delete a pushed tag.
- Release while CI on `main` is red.
- Rewrite a bad release. Fix it in the next one.
