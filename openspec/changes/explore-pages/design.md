# Design

## Suspects

- **The data is `game/cast.py`, written into `index.html` by the server.** It is what new cases are made from, and about 1 KB compressed. Lost, after the review of the first version: `GET /api/suspects`, because a slow answer held up every page, and a failed one turned a shared link to a suspect into the home page. Lost: collecting the suspects from the public cases in the browser, because Perin Ghadiali and Nabil Fanous are in none, and older cases have other lines about the same person. Lost: a second list in JavaScript, because two lists drift apart.
- **An address is one word, `/ines`.** The page finds its pictures and scripts by relative paths, and the links inside the game expect one word, as in `/lisbon`. Lost: `/suspects/ines`, which needs every path changed for nothing a player notices. A test checks that no suspect shares a word with a page or a built-in case. All other cases have a number or a long random id.
- **The mysteries on a suspect's page are the ones "All mysteries" shows in this browser**, in one order for everyone: by title. So a private case never appears to anybody else. The list says "A suspect in", and the page takes nothing from the field `thief`.
- **Is naming the five a spoiler? No.** The suspect file shows all five from the first stop. How often somebody was the thief would be one, so no number is shown. In the 12 public cases of nod on 29 December, one suspect was the thief four times.
- **The site shows only the three faces of each sheet (#281).** The front, side and back help to draw a suspect the same way again, but give a player nothing. `characters/faces.py` cuts the faces out into `game/assets/`. A page loads one such picture, and the list loads only portraits, the later ones while scrolling. The offline file leaves the faces out.
- **"They", and descriptions without a gender**, as decided in #268. The pictures are described by hair and accessory, which are also what a player needs.

## Posters

- **Reached places are saved at the ending, as one number for each case**, beside the ranks in the browser. That is when the posters are given today. Lost: saving at every stop, because the game promises that leaving a chase ends it.
- **A saved rank counts as all five.** Only a solved case has one, and a case is solved at the fifth place. So earlier players find their gallery filled.
- **The higher number wins**, so a later, shorter chase never takes a poster away.
- **The first poster is open to all**, because the tile, the link preview and the briefing show that place already.
- **Missing posters are only counted.** Lost: grey frames. With 14 mysteries a new visitor would see more than 50 of them, and `docs/DESIGN.md` says to leave space empty.
- **A tile is the plain picture with its name. The poster file is drawn on demand**, when a player opens one, by the code the ending uses. Drawing every poster of 1200 by 1500 pixels at once would be too much for a phone.
- **What is hidden is hidden from the page, not from a curious developer.** The case files with every route are already sent to the browser. This does not change that.

## Risks

- **More to look at, less to play.** So neither page is in the header or on the home page, and each leads to a case.
- **A page that gives a thief away.** One test swaps the thief in a case and expects exactly the same pages.
- **Two pictures of one person that differ.** Portrait and faces stand side by side for the first time. Each pair is looked at before the pull request, and one that differs too much shows only the portrait.
