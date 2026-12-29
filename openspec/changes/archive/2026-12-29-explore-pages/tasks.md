# Tasks

Two issues and two pull requests. After each, the site works and can go back by reverting it.

## 1. Suspects (#272)

- [x] 1.1 The suspects from `cast.py` as data in the page. Check: a Python test for all 20 and for exactly the fields a player may see
- [x] 1.2 The addresses `/suspects` and one for each suspect, with title, description and preview picture. Check: Python tests, also for a wrong address and for words used twice
- [x] 1.3 The faces from the sheets (first whole sheets, changed in #281). Check: a test that each suspect has one, its size, and that the offline file has none. Portrait and sheet of each suspect compared by eye
- [x] 1.4 The list and the page of one suspect. Check: browser tests in Chromium and WebKit, also for a suspect in no public mystery and for a blocked storage
- [x] 1.5 Nothing gives a thief away. Check: a browser test that swaps the thief of a case and finds the same pages, also after the case was solved
- [x] 1.6 The link on "All mysteries", none during a chase, and all of it in the offline file. Check: browser tests
- [x] 1.7 Keyboard, screen reader names, light and dark, 390 and 1280 px. Check: browser tests, and screenshots for the owner in the pull request
- [x] 1.8 Product, architecture and design documents, sitemap and `llms.txt`. Check: the review reads each sentence against the code

## 2. Posters (#273)

- [x] 2.1 Reached places are saved at every ending, the higher number wins, and a rank counts as all. Check: Node tests, also for broken saved data
- [x] 2.2 The gallery, and one poster opened to download or share. Check: browser tests in Chromium and WebKit
- [x] 2.3 No later place is named before it was reached. Check: a browser test that looks for every such name in the text, picture names and descriptions of the page
- [x] 2.4 The links on "All mysteries" and the ending, none during a chase, and all of it in the offline file. Check: browser tests
- [x] 2.5 Keyboard, screen reader names, light and dark, 390 and 1280 px. Check: as in 1.7
- [x] 2.6 The privacy text names what is kept. Check: the review compares it with what the browser saves
- [x] 2.7 Product, architecture and design documents, sitemap and `llms.txt`. Check: as in 1.8

## 3. After both

- [x] 3.1 `openspec archive explore-pages`, in the next pull request that touches the game (#298, which also changed "poster" to "postcard" in the spec). Check: `openspec validate --all --strict`
