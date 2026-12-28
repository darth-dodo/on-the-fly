# Tasks

One issue (#197) and one pull request. The site works after it and can go back by reverting it.

## 1. The rules

- [ ] 1.1 `giveUp` ends the chase from every stop, adds no hours and changes no rank. Check: Node tests, first and last stop, liar and late cases
- [ ] 1.2 The liar's text stays silent. Check: a Node test that fails without the change

## 2. The page

- [ ] 2.1 The button and the question, with "Keep chasing" first. Check: browser tests for confirm, cancel, Escape and focus, in Chromium and WebKit
- [ ] 2.2 The ending with posters, route and facts. Check: a browser test that looks for the thief, the liar and every later stop in the whole page
- [ ] 2.3 Offline and in the downloaded file. Check: the existing tests of both, with a given up chase
- [ ] 2.4 Screenshots of the stop, the question and the ending, on a phone and a laptop, light and dark. Check: the owner sees them in the pull request

## 3. The totals

- [ ] 3.1 `gaveUp` is accepted and counted once. Check: Python tests
- [ ] 3.2 The story stats show it. Check: their tests, and that "no ending" no longer includes it

## 4. Words

- [ ] 4.1 Product, architecture and design documents, and the privacy page is still true. Check: the review reads each sentence against the code
- [ ] 4.2 After the merge: `openspec archive give-up-a-chase`, in the next pull request that touches the game. Check: `openspec validate --all --strict`
