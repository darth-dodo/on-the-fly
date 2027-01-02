# Design system

How On the Fly looks, and why. Read this before changing a page or making a picture.

**Status:** all pages have this look, light and dark. The briefing and the chase have its colours, but keep their older shapes: shadows, headings in capitals and brick buttons.

## The idea

A mystery told in travel posters. Someone in a long coat is always just leaving, with a red bag and a long shadow.

1. **One strong thing per screen.** If a page needs a second big idea, it needs a second page.
2. **The picture tells the story.** No props drawn around it: no magnifying glass, pinboard, string or paper clips. We tried them, and they looked cheap and cluttered.
3. **Plain words.** Say what happens. No slogans and no made-up quotes.
4. **Flynn is the character, nod gets the thanks.** Flynn is the detective, a mustard android in a black trench coat and hat, and our own character. It guides new players, says the funny lines and has a postcard on the ending. **Flynn is confident, sharp and dry:** the best detective in the room, and calm about it. Its lines are proud, deadpan or a little silly ("Flawless."), and they tease the case, the thief or the odd object. nod is the AI agent that writes the cases, and the game is a wrapper around it. It is made by n8n, so it is not ours to give a face: we name it, link to it and thank it, never joke at its expense, and do not draw it. The AI that tests its cases is the teal robot with the lantern.

## Colour

| Name | Value | Use |
|---|---|---|
| Navy | `#14203a` | Text on light colours, shadows, the dark band |
| Cream | `#f6ead0` | Light page, text on dark colours |
| Card | `#fdf6e4` | Panels inside the game, in light mode |
| Mustard | `#e0a432` | The main button. Never small text on teal or cream |
| Brick | `#a13a2b` | The red bag, and buttons inside the game. Never on teal |
| Teal | `#1d5a59` | The band in light mode |
| Deep teal | `#123c40` | Dark page |

### Light and dark

All pages use these roles, never the colours directly. The clock, the board of routes and a trip between two places are navy in both modes.

| Role | Light | Dark | Contrast, light and dark |
|---|---|---|---|
| `ground`, the page | cream | deep teal | |
| `ink`, text on it | navy | cream | 13.6 and 10.1 |
| `band`, a full-width section | teal | navy | |
| `bandink`, text on it | cream | cream | 6.6 and 13.6 |
| the main button | mustard | mustard | |
| its text | navy | navy | 7.3 and 7.3 |
| `edge`, its border | navy | mustard | 13.6 and 5.5 against the page |
| `panel`, a card inside the game | card | navy | text on it: 15.0 and 13.6 |
| `accent`, small text on a panel | brick | mustard | 6.2 and 7.3 |

- The first visit follows the device's setting. The button in the header changes it, and the choice is remembered on all of them, also during a chase.
- **Light is sunset, dark is night.** The home page has such a pair for six cities: Berlin, Mumbai, Lisbon, Seville, Hobart and Kraków. Its other eight cities show the picture of their first stop. Those and all other pictures are the same in both modes.
- Text needs a contrast of at least 4.5, or 3 when it is 24 px or larger.

## Type

| Use | Font | Size |
|---|---|---|
| Headings, buttons, names | Futura, then our copy of Jost | Page heading 33 to 56 px, line height 1.14 |
| Reading | Iowan Old Style, then Palatino, Georgia, or the device's own serif | 17 to 19 px, line height 1.45 |
| Clues, notes, case titles on pictures | American Typewriter, then our copy of Courier Prime | 16 to 20 px |

- A device with Futura and American Typewriter, such as a Mac, uses its own. Others, such as Android phones, load ours from `game/assets/font-*.woff2`, about 63 KB. Letters still differ a little between devices: leave room. [ADR 0026](adr/0026-fonts-from-our-own-server.md) says why.
- A `-more` file has the rarer letters, such as the ń in Poznań, and loads only when a page shows one.
- New pages use normal capitals in headings. The game's own screens still use all capitals.
- No text is smaller than 14 px, and sentences have at least 16. Browser tests check this and the contrast on every screen of a chase.
- Typewriter lettering means "this is evidence". Do not use it for decoration.

### Easier to read

The "Aa" button in the header works on every page, also during a chase. All text becomes Verdana, or the device's own plain font where Verdana is missing. Letters are 0.12em further apart, words 0.16em, and lines are 1.5 high. There are no all-capitals and no italics. It is off at first, the choice is remembered, and postcards to take home stay as they are.

- **No OpenDyslexic:** [15 studies together](https://strathprints.strath.ac.uk/97732/1/Azzarello-etal-AD-2026-Does-font-improve-reading-in-dyslexic-children-meta-analysis.pdf) show no reliable effect of dyslexia fonts on speed or accuracy. [Wider spacing](https://pmc.ncbi.nlm.nih.gov/articles/PMC3396504) halved the errors of dyslexic children in one study.
- A new part must also fit with it on. One browser test plays a whole chase that way at 320, 390 and 1280 px.

## Layout

- Content is at most 1180 px wide, with 24 px at the sides. The big city picture runs to the edge of the window.
- It works from 320 px up without sideways scrolling. On a phone everything becomes one column, with the headline and button first and the picture after them.
- Flat shapes. Corners are square, or 2 px on buttons. No gradients, no blur, no soft shadows.
- Leave space empty. Do not fill it.

## Parts

- **Main button:** mustard, 56 px high, 2 px border. One per section. It says what will happen: "Play the Lisbon case".
- **Quieter button:** the same size without the fill, in `ink`. Only on the home page: "Have nod write yours" under the play button. Nothing else stands beside these two. Under them are two lines of text, with a link to the tour and one to today's mystery. The tour is only a link there, because a video would slow the page down and compete with the play button.
- **Main button that is off:** no fill, with its text and border in a softer `ink` (text contrast 6.3). The reason stands next to it.
- **Second choice:** an underlined link.
- **Links** have the colour of the text around them and an underline, never the blue of the browser.
- **Header:** the name on the left. On the right "All mysteries", sound, easier to read, and settings. On a narrow phone "All mysteries" moves to a line of its own. Icons are 24 px inside a 44 px button, and each has a spoken name.
- **Settings:** a panel over the page, also during a chase, at most 520 px wide. It has "Dark mode", "Play voices", "Play music", and the eleven soundtracks with a line about each: first the title track on its own, and then three moods, "Slow and smoky", "Dark and hypnotic" and "On the chase". Each group folds, and only the one with the chosen track is open at first. On "The soundtrack" all four start open. Everything counts at once, and choosing a soundtrack plays it. Under them stands "Download the music", an underlined link, except during a chase. "Easier to read" is not in here: who needs it should not have to search. The error page has no panel and keeps its own button for dark mode.
- **City picture:** starts in Berlin and goes through 14 cities, `HERO` in `game/game.js`. It changes every 4 seconds and shows the case title in the lower left corner. Pressing it shows the next city and stops the changing. Only the picture on screen and the next one are downloaded. Until a picture is here, a tiny blurred copy of it, which is part of `game.js`, fills its place. The button always names the city on screen, and the picture waits while someone points at that button or reaches it with the keyboard.
- **Postcard to take home:** an upright JPEG, 1200 by 1500 pixels, the same in light and dark mode. The middle of the stop's picture sits on cream paper, with a thin navy line around it. Below it stands the place in large navy capitals, on one line or two, whichever is larger. The last line, in teal, has the case title in typewriter letters on the left and "onthefly.cc" on the right. Nothing else: people share a postcard because it is a nice picture, so the sales line stays in the text that goes with it. No large area stays empty. The ending shows each one as a small postcard with "Download" or "Share" under it: the last place and Flynn's, and after "Show the others" six in a row, or two on a phone.
- **Ending:** the portrait of the arrested, what happened, the rank and one main button, all on the first screen of a phone. "Next case" is the main button after a win, "Play again" after anything else. After a win, one line above the buttons says when the arrested suspect is in the next case too. After a loss "Where the trail went cold" comes next. Then two postcards, and beside them, or below on a phone, after a win "The true story", and then closed rows: the thief's diary where there is one, the lie, "How the clues worked" after a loss, and "How the case was built". The page stays short: a new part becomes a row, or replaces something.
- **The true story:** open, after a win only, because it is what people remember and tell others. First a real case with its year, in two to five plain sentences, and its source. Then three facts from three stops of the chase with theirs, and the others in a closed row. The heading over the real case says "The real case behind it" only when it inspired the story. Otherwise it says "A real case like this one", or "A real mystery like this one" when nothing was stolen. One sentence then says that the crime of the story is invented, and whether a real one inspired it. A story without a real case starts with that sentence.
- **Closed rows on the ending:** one line each in bold 20px letters, with a thin line below. The heading says the outcome where it can, such as "You caught the liar.", so nobody has to open it.
- **Where the trail went cold:** plain and short, and never a reproach. Clues stand in typewriter letters, as in the notebook, and hours in two columns. After a wrong arrest it shows one clue that does not fit, because one is enough, and the others open below it.
- **Thanks on the ending:** the last lines thank nod, the agent that writes the cases, and offer to order one. They do not say that nod wrote this case, because that is not true for London. nod's note is in "How the case was built", in typewriter letters.
- **Who was arrested:** "About Ines" stands underlined below the portrait on the ending. A tap on either opens the dialog of the postcards with the three expressions, the one line and the five traits. It lies over the result, because leaving the page would lose it, and says nothing about the case.
- **Flynn's postcard:** instead of a picture it has Flynn's line in large letters on mustard, teal, brick or navy, and below it "Says Flynn". Each case keeps its colour.
- **Vesper:** the buyer in Vesper mode, and Flynn's rival: a cream android with a navy bob, one cream streak in the hair and a navy coat. Vesper is glamorous, amused and a step ahead, never cruel. A note stands above the witnesses, on a panel with a brick line at its left, and beside it the pose of the move: a finger on the lips, a pocket watch or a cut telephone cord. Vesper frowns at the last stop when the player beat the last move, and laughs or waves on the ending. After a wrong turn in Vesper mode Flynn frowns. What Vesper writes is in typewriter letters, and what it means for the player is in bold below.
- **Continuing a chase:** on the briefing, right under the title, so that it is on the first screen of a phone. One line says the stop, the time and how long until the buyer comes. "Continue your chase" is the main button, with "Start over" beside it.
- **Giving up:** a plain underlined "Give up the chase", last on the screen of a stop and never next to the routes, because a loud one makes people stop. It asks once, in the same dialog as the suspect files but at most 560 px wide. "Keep chasing" is the main button and comes first.
- **Trail:** a dashed line of stops under the clock, with "Stop 2 of 5" beside it, or above it on a phone. A yellow dot for each stop reached, a red square for a wrong turn, an empty dot with "?" for the next stop and an empty dot for each one after it. A wrong turn is not one of the five.
- **Trip between two places:** one of four pictures fills the page and moves slowly for 2.6 seconds, sideways on a flight and forwards in a taxi. Day or night follows the clock of the chase. The names and the clock are on a cream card at the bottom left, or at the top on a phone. It never shows the next place, and shows no real landmark, because that would be a clue.
- **Guidebook:** three plain facts (two in older cases) under each route on the board, always open, in a smaller size inside the route's own thin border. They are not part of the button, so a screen reader reads them as a list called "About" and the place. No icons and no headings: with three routes on a phone it must stay calm.
- **The way to the routes:** the board asks "Where did the thief go next?" and says what to do. On a phone it repeats the clues about the place on a cream card above the routes. After the first of them a brick button on a navy bar stays at the bottom, "Choose the next city", until the board is in view.
- **The call to the bureau:** between the clues and the routes. First a button with a dashed mustard border, quieter than the routes, with its cost on the right like every other choice. After the call a cream card with Flynn on the phone takes its place, and the fact to compare turns mustard in all three routes, so the marking says nothing about the right one. With "Easier to read" on a phone the picture is left out.
- **Flynn's notes:** in a first chase only. A card with Flynn in one of its poses on teal, "Flynn, 1 of 5", at most three short sentences, one brick button that says what it does, and an underlined "Skip the tour". It lies at the bottom left, on a phone over the full width. What it is about has a mustard frame, and the rest except the clock is dimmed but can still be pressed. On an upright phone the page scrolls so that the clue is not hidden behind it, and a very small or low screen leaves out the picture. The note about the warrant is the same card inside the suspect files, above the suspects. "Done" stays at the top of the files while they move. "Help", an underlined word in the header at every stop, shows the notes again: "Next" leads from one to the next, and the page moves to the part that each is about.
- **Mystery tile:** the cover as a 3:2 picture, the title, and one line such as "Five days around the world, from Lisbon". Below it, in bold, "Somebody lies" for a case with a liar. No box around it.
- **The daily mystery:** (`/daily`) the date, the cover of the case, the title and one main button: "Take today's case", and later "Share your result". The result is a row of 28 px squares with an `ink` border, one for each stop, in green `#4f9a5b`, mustard, brick or empty. The words below say the same, so nobody needs the colours. The ending shows the same row under the rank.
- **Shelf:** (`/mysteries`) a heading, one dry line and a row of smaller mystery tiles, five across on a laptop. On a phone it is a row to swipe, and the next tile looks in from the right. With "Easier to read" the tiles stand below each other instead, so nothing is cut off. No arrows and no box. The heading leads to the page of the shelf, and "Share" stands underlined after the line, or below it on a phone. That page has the large tiles of a mystery, "Share" as a button with an edge, and "See all" with the number of mysteries at the end. The first tile is the one we like best, but the page does not say so, unless it is a special edition.
- **Special edition:** a case with `"edition": "special"`. Its mustard label, "Special edition", stands above the title on its tile and on its own page. Its tile fills a whole row: a large picture, and beside it the title, the briefing and "Take the case". A shelf that one of them leads is a navy band to both edges of the window in both modes, so it looks finished with a single story. On a laptop one more story below it has its words beside its picture, and from two on they are ordinary tiles. Use it rarely: two bands on one page and neither is special.
- **Search and filters:** one row above the shelves: a search field, the same place menu as under "Choices" and, once a mystery is solved, the button "Not solved yet", filled with `ink` while it is on. All 48 px high with a 2 px `ink` border. Below stands how many mysteries are shown, or one dry line and "Show all mysteries". While somebody looks for something, the shelves make room for one list, "What fits". On a phone the search has its own line. A list of three or fewer has none of this.
- **News bar:** under the header. It says that an ordered case is ready or has failed, and once per release that there is a new one. A case comes first. "All mysteries" and the story page show the state of cases themselves, and a chase is never interrupted. Navy with cream text in both modes, one short sentence, one mustard button and "Close". When "Try again" is refused, the sentence becomes the reason. It takes its own space at the top of the page and stays at the edge of the window while the page moves, so someone reading further down sees it too.
- **Story page:** words on the left and one picture to the edge of the window, at least 600 px high. On a phone the picture comes under the first words and button. The picture shows the state: nod at the typewriter while ordering and waiting, the five suspects when the case is ready, the lone suitcase when it failed.
- **Error pages:** the layout of the story page. The heading says what happened, one or two sentences say what to do, and nothing hides the problem behind a joke. A wrong address leads to the home page, a failure on our side offers to try again first. Too many requests asks for a minute's patience. The first two show the lone suitcase at the airport, the third no picture, because that would be refused too. When the server is gone, the page comes from Cloudflare with a scene drawn in SVG, because no photo can be loaded: the same suitcase on an empty platform, at sunset or at night. It follows the device's light or dark setting, not the button.
- **Panel for the start:** a dialog of at most 720 x 780 px, or the whole window on a phone. The title, "Close" and the search stay at the top. Below them: "Anywhere", twelve pictures in rows of three, the continents with their number of cities, and Berlin and Mumbai. A continent opens in the same panel, with each country on a row and its cities as square buttons. What was typed is underlined in the results. It opens with the title in focus and not the search, because a phone would cover half of it with its keyboard. A list of 314 cities in one menu was too long to look through.
- **Choices:** two questions, the rest folded away. The story page asks "Who is playing?" and "Inspired by a real theft?" above its one button, and a closed "Choose more" below it holds the start and three short lists. The start is one wide button with a 2 px `ink` border: the answer in bold, a line below it, "Change", and a small picture if the city has one and the window is wider than 380 px. The others are round buttons in two columns. After a city was chosen, "And where does it go?" follows in one column. The chosen answer is bold. The hidden mood "Space" takes the free cell beside "Noir", with one line of text below it, so nothing above it moves.
- **Stages:** a tick for done, a mustard dot for now, nothing for what is still to come. Only the current one has a second line.
- **Suspects:** (`/suspects`) square portraits with the name below, five in a row, or two on a phone. The page of one has the portrait beside the name, one line and five traits, then three expressions in a row (smiling, surprised, annoyed), at most 900 px wide, then mystery tiles. Under the portrait stands an underlined "Question Ines". A tap on either changes the face to surprised ("Me?"), to annoyed with a short excuse, and back. The only way in is an underlined link on "All mysteries", next to the one to the postcards.
- **Flynn's page:** (`/flynn`) built like the page of a suspect. The picture shows Flynn waving. "Question Flynn" changes the face with each answer: thinking ("I ask the questions here."), on the phone ("Sorry, I have to take this."), frowning ("Vesper said what?"), tired ("No further questions."), and waving again. On a phone it is a square, so the name is on the first screen. Then six upright poses with a line each, two in a row on a phone, and a thank you to nod. The ways in are the name "Flynn" on `/suspects` and on `/how`.
- **Vesper's page:** (`/vesper`) the same page (`androidPage`), with five answers: a finger on the lips, the watch, frowning, laughing and waving goodbye. The six poses say what each move of Vesper mode answers. The pages of the two rivals link to each other.
- **Why nod:** (`/why-nod`) one sentence of thanks, then three tiles as on "How it works", on the plain page: what nod looks up, writes and finishes. Below them "When you order a case" has three more in words only. Two short parts of text follow, and one main button. The pictures are abstract, because nod is not ours to draw: loose ribbons come together, cross and become one. No face, no figure, no logo, no pink, which is n8n's colour, and no dots joined by lines, which look like its logo.
- **Gallery:** (`/postcards`) how many postcards were collected, then one row for each mystery with a finished chase: its title, "3 missing" while some are, and square pictures with the name below, six in a row, or two on a phone. Then follows "Play it again". Each row is a group that folds, like the ones on "The soundtrack". All are open at first, and a closed one stays closed until the page is loaded again. Above them stand the search and filters of "All mysteries", with "Some missing" as the button once a row is complete. A search shows single postcards by their place, or a whole row by its title, opens closed groups while it lasts, and never finds a place that was not reached. No box around them. Missing ones leave no empty frame. Below a line, "Still to collect" is one shelf with all other mysteries, each with its one postcard, the place and the title, which leads to the mystery. It is a row to move sideways, on a laptop too, and with "Easier to read" the tiles stand below each other instead. A postcard opens large in the same dialog as the suspect files, with "Download" or "Share" under it.
- **The tour:** (`/tour`) one sentence, the video, at most 1000 px wide, and one main button to play. It has the controls of the browser, and the wall of suspects as its picture until it is pressed. Nothing plays by itself.
- **Privacy:** (`/privacy`) one column of short parts, text only.
- **What's new:** (`/whats-new`) the same column. Each release is a closed case: its name as a heading, "Case 0.9.0, closed", and at most four short bullets. Only the newest is open. The others show the name with a small arrow, the case line and a smaller portrait, and a tap on the name opens or closes one. A small square portrait of a suspect stands at the right. A tap changes the face from smiling to surprised ("Me?") to annoyed, with a short excuse. A release can choose its suspect, otherwise it is the next in line. Beside a release about Flynn stands Flynn instead, in one of its poses, with a line of its own, or a few that come one tap after another. This is a small secret, so nothing on the page points to it.
- **How it works:** a page of its own (`/how`), so the home page stays short. Three pictures with a short heading and at most three sentences each.
- **Rejected case:** the heading on the left and four short steps on the right, with a line above each. One column on a narrow window. No picture. The clues are real, so they are in typewriter letters and word for word.

## Movement

- Pictures fade in 0.8 seconds. Nothing slides, spins or bounces.
- When the device asks for reduced motion, the city changes only when it is pressed.

## Pictures

All of them are made with `game/make_art.py`, which holds the shared style and the spending cap. One costs about one US cent. Each picture has a WebP copy, which the game shows. The abstract ones on "Why nod" are drawn by code instead, for free, with `node scripts/why_nod_art.mjs`. For pictures added by hand, `python3 game/make_art.py --webp` makes the missing copies for free.

- Flat screen print in navy, brick, mustard, cream and teal, with light paper grain, filling the whole frame.
- No words, letters, numbers, flags or logos, and nobody who resembles a real person.
- Real places must be recognisable.

| Kind | Shape | Scene |
|---|---|---|
| Big city picture, light | Square | Sunset in broad flat bands, one low mustard sun, sunlit walls, very long navy shadows |
| Big city picture, dark | Square | Navy night, crescent moon, warm windows, one pool of lamplight |
| How it works | 3:2 | Late evening, one lamp or spotlight, one clear subject |
| Place in a case | 3:2 | As in `game/CONTRACT.md`, with nobody in the foreground |
| Cover of a case | 3:2 | A film noir poster with one idea: the stolen object, lit against a dark, empty field. See below |
| Place in space | 3:2 | The real place large in the middle, as its facts in `game/atlas-space.json` describe it, and one small station, boat or rocket. In deep space no ground |
| Suspect | Square | As in `game/CONTRACT.md` |

**A cover is a poster for a crime, not a picture of each word in the title.** `COVER` in `game/make_art.py` tells the painter so. A cover is good when all of these are true:

- **One idea.** You can say it in one sentence, such as "a torch finds the locket, and its shadow is a bell". Light, a shadow, a reflection or what is inside the object carries it.
- **One hero.** The object is the brightest shape and looks like a real thing of its kind. Nothing else competes, above all no big sun.
- **Dark and empty.** One flat dark field fills at least half of the picture. No clouds, birds or leaves to fill it.
- **The place whispers.** The first place is one small outline, far away or through a window.
- **It works small.** Look at it 160 pixels wide, and cut to 5:2 as on a phone.

The painter finds an idea by itself from the object and the place. For a story that matters, write the idea as a sentence and give it to `make_art.py` in place of the object's name.

A shared link to a case shows its cover, or the picture of its first stop when it has none. The usual picture for other links, `game/assets/share.jpg`, is 1200 by 630 pixels: the Lisbon sunset on the right, and the name and headline on cream on the left. "The soundtrack" has `share-take-home.jpg` in the same size: on teal, a record slides out of a sleeve with the Berlin night of "Nothing personal" on it. Both are screenshots of a small page, so their words are real text in our fonts and not painted. "The tour" has `share-tour.jpg`, the first picture of the video. A suspect has their portrait, and Flynn the desk. `PICTURES` in `game/onthefly/web/pages.py` lists them.

**The icon is Flynn's face.** On a phone's home screen it is cut from the front pose on the sheet, `game/assets/home-icon.jpg`, 180 by 180 pixels. In a browser tab it is an SVG with the same tilted hat, on the same muted teal as the sheet, but without the seam, the nose and the brown eyes, because at 16 pixels they blur. Its eyes sit on whole pixels at that size, so keep them there. The three pages and `cloudflare/page.mjs` each hold a copy, and a test checks that the copies are the same.

In the big city pictures there is one small figure, seen from behind: long navy coat, brimmed hat, small brick red bag, long shadow falling towards us.

A new picture of Flynn or a suspect starts from their sheet in `characters/`, with `characters/draw.py`. Words alone give a different face every time.

A suspect's hair and accessory are clues, so a picture of one must match `game/cast.py`: Ines wears green gloves, not teal ones.

## Before a page is done

- Looked at in light and dark, at 390 and 1280 px.
- Every button is at least 44 px high and works with the keyboard, with a visible outline.
- Pictures that say something have a description. Decorative ones have an empty one.
- The words are true. The older cases were partly edited by hand and London was not written by nod, so it does not appear under "An AI agent writes the mystery".
