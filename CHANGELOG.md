# Changelog

All notable changes to On the Fly are listed here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow [Semantic Versioning](https://semver.org/).

Pull requests add a file in `changelog.d/` (see its README) instead of editing this one. The `release-manager` skill moves those lines here when a version is released.

## [Unreleased]

## [0.26.0] The Thief Who Came In from the Cold - 2027-01-02

<img src="game/assets/vesper-watch.jpg" width="240" alt="Vesper, an android with a navy bob and a cream streak in the hair, with a watch">

Ten new mysteries for a day in Berlin or in Mumbai, real thefts that are checked first, and a tour for everybody who is new.

### Added
- Five new mysteries, three for a day in Berlin and two for a day in Mumbai (#489)
- Five more mysteries, two for a day in Berlin and three for a day in Mumbai (#493)
- Twelve well-known cities instead of six to start a story in: Buenos Aires, New York City, Mexico City, London, Berlin and Mumbai are new (#486)
- A page with the tour, a video in which Flynn shows you around the game (#491)
- A link to the tour on the home page and at the bottom of every page (#494)
- If no real theft could be confirmed, the ending says so (#485)

### Changed
- The tour goes around the world, and shows how two clues lead to the next city (#495)
- Mysteries inside Berlin and inside Mumbai are written the faster way, with a route from our own list of places (#471)
- Eight older mysteries moved to the shelf "Explore more mysteries" (#489, #493)

### Fixed
- A story inspired by a real theft should rarely miss it now: the theft is found and confirmed before nod writes, and others are tried (#485, #488)
- The ending of a case says in one clear sentence what it takes to become chief inspector (#487)
- Our list of places in Mumbai no longer gives Mount Mary Church a year that no page confirms, and names both train lines near the Jogeshwari Caves (#493)
- What's new says that the guidebook is in new cases, because some older ones have none (#492)

### Internal
- A new README for people who see the game for the first time, and documents that say how cases are written since our code builds the route (#496)
- A shorter README with the stack and the test coverage, the technical parts folded, and the right number of cases that work offline (#498)
- The test coverage of the Python code goes to Codecov, which makes the badge in the README (#498)
- A browser test that no page scrolls sideways on a 320 px phone (#492)

## [0.25.0] True Noir - 2027-01-01

<img src="game/assets/flynn-think.jpg" width="240" alt="Flynn, a mustard android in a black trench coat and hat, thinks">

The stories get real: five mysteries begin with a theft that happened, and a win tells you what is true.

### Added
- Five new mysteries, each inspired by a theft that really happened, in a collection of their own, "Inspired by real thefts" (#479)
- After a win, "The true story" shows the real facts behind the clues, and in twelve stories a real old case like the one you solved (#475)
- The title track of the soundtrack, "On the Fly": a ticking clock, a riff that will not let go, and a chase up to the arrest. It is number one of eleven, and the only one with an ending (#480)
- A page that says why nod, what it does in a new case and who does the rest, with abstract pictures (#472). It also says what nod does for an order: it follows your wishes, looks for a real theft and lets you watch (#483)

### Changed
- "Inspired by a real theft?" stands above "Send nod to work", so everyone sees it (#482)
- A search for a city that is not in the game says that the bureau has no branch there yet (#481)
- Music and voices have a switch each in the settings, so you can hear one without the other (#477)
- The cover of a new story is a dark poster with one clear idea, and no longer an object in front of a skyline (#476)
- The Sunken Bell Locket has a new cover (#476)
- Six more mysteries have new covers, among them The Thirteenth Chutney and The Wattle Lark Brooch (#478)
- 35 mysteries stand in front on "All mysteries" instead of 30 (#479)
- Sharper lines for Flynn on its page, on the waiting page, in What's new and on the postcards (#465)
- The privacy page says that a deleted story can stay in our backup for up to 30 days (#469)

### Fixed
- "How it works" no longer says that nod plans the route and repairs every clue, because our code and other models do most of that now (#472)

### Internal
- A daily backup of ordered stories in a private bucket at Cloudflare, off until the bucket exists (#469)
- The code has the MIT licence. The stories, pictures, characters, voices and music stay all rights reserved (#473)
- CREDITS.md names everybody whose work is in the game, and the offline file holds the licences of its fonts (#466)
- The browser test for less motion waits for the cases, so it no longer fails now and then (#467)

## [0.24.0] Dial V for Vesper - 2027-01-01

<img src="game/assets/vesper-cord.jpg" width="240" alt="Vesper, an android with a navy bob and a cream streak in the hair, smiles and holds up a cut telephone cord">

Flynn and Vesper have voices, and the city where your story starts is easier to find.

### Added
- With the sound on, Flynn and Vesper speak. A computer made the voices, and the text always stays (#454)

### Changed
- Where a story starts is one question with a panel: type a city or a country, take one of six pictures, or look through a continent (#462)
- After you chose a city, you say whether the chase goes around the world or stays near (#462)
- The home page opens in Berlin, and 14 cities take turns there instead of six (#458)
- Eight public mysteries have clues about history, nature, flags and letters instead of sums with time zones (#461)
- New mysteries never ask what time it is in another city (#461)

### Fixed
- The story page says how long a new story really takes: usually two to five minutes (#464)
- An order no longer stops when Cloudflare's check for people needs a second try or a click (#459)
- Vesper's eyelashes no longer look like a second pupil (#463)

### Internal
- A script records the fixed lines of a voice once, so playing needs no AI (#454)

## [0.23.0] Grand Theft Atlas - 2027-01-01

<img src="game/assets/flynn-read.jpg" width="240" alt="Flynn, the android detective in a hat and a coat, smiles over an open book">

Choose where a story starts, base it on a real theft, and read the thief's diary when it is over.

### Added
- Choose the city where your story starts, from 314 cities (#452)
- A story can be inspired by a real theft, and after a win you read what really happened (#452)
- After a win in a new case you can read the thief's diary, the same chase from the other side (#452)
- A private way to report a weakness, in SECURITY.md (#447)

### Changed
- nod writes up to 100 cases a day for the whole site. It was 30 (#447)
- In a case that only you have seen, a source is a link only when it leads to Wikipedia (#447)

### Fixed
- The five orders a day now count for a whole home, also with IPv6 (#447)

### Internal
- A skill, `rate-and-merge`, rates every story before it goes public, puts it at its rank among the 30 best and moves the lowest one to "Explore more mysteries" (#446)
- The ratings of all 38 public stories stand in one file, and a test fails for a story without one (#446)
- The order page can ask Cloudflare Turnstile whether a person orders, and accepts only answers from onthefly.cc itself (#447, #451)
- A deploy puts the keys of the check for people on the server (#456)
- The server stops reading a request that is longer than it may be (#447)
- Browsers remember to open the site only with https (#447)
- The Worker and the deploys can send a token to the Sprite (#447)
- hide.py says how to clear Cloudflare's copy of the list (#447)
- The deploy uses the environment "production", so its keys can belong to main alone (#447)
- A repaired package in the tool that deploys the Worker, and the audit looks there too (#447)

## [0.22.0] Thirty to Catch a Thief - 2027-01-01

<img src="game/assets/card-covercbfokgpgemamjafgghmh.jpg" width="320" alt="The cover of The Wattle Lark Brooch: a pale green brooch shaped like a songbird">

The 30 best mysteries come first, and the new ones play fairer.

### Added
- Eight new mysteries, from The Wattle Lark Brooch in Auckland to The Ashwood Mbira in Luanda (#444)
- The groups on the postcards page fold, and a search, a place menu and "Some missing" help to find a postcard (#439)
- The whole soundtrack as one download, in an order that tells the story of a case (#436)

### Changed
- "All mysteries" starts with the 30 best stories, and eight others stand at the bottom under "Explore more mysteries" (#444)
- Witnesses in new mysteries tell of one odd thing that the thief did (#441)

### Fixed
- Clues in new mysteries no longer need birthstones, the latitude of other cities, the height of monuments or brands (#441)
- The title of a new mystery names the object that is stolen in it (#441)
- An order is no longer lost when one clue about the side of the road is turned down again and again (#441)
- New mysteries no longer get the letters on the shop signs of Kolkata, Kochi, Leh and Bandar Seri Begawan wrong (#437)

### Internal
- A merge can also deploy the Worker at Cloudflare, check it from outside and take it back when it does not work. It starts once the Cloudflare keys are stored at GitHub (#443)
- The notes on the new engine compare it with the right live orders: 29 of 53 became a story before, not 9 of 20 (#442)
- The picture of a chase in the README shows how the game looks now (#440)

## [0.21.0] See You, Space Detective - 2027-01-01

<img src="game/assets/card-horseheadnebula.jpg" width="320" alt="A postcard of the Horsehead Nebula in deep space">

Two mysteries to play in space, and far more places up there to order one.

### Added
- A special edition in deep space, The Starlight Bell. The places and their facts are real, and only the people who live there are made up (#433)
- The collection "Nowhere on Earth", for mysteries in space, with a page to share (#433)
- A second mystery in space, The Halcyon Locket, among the inner planets and on the Moon (#433)
- Postcards from nine places in space, for stories that stop there: Olympus Mons, Tycho Crater, the Maxwell Mountains, Titan, Europa, Enceladus, the Crab Nebula, the Horsehead Nebula and the Andromeda Galaxy (#432)
- A space case starts with the track "See you, space detective", until you choose a soundtrack yourself (#431)
- Order a mystery around the Mediterranean, from Tangier to Alexandria (#426)
- The Sealed Honeycake Recipe of Marrow Alley, a mystery around the Mediterranean and the first public one whose route comes from our own table (#430)
- Every new mystery gets a cover of its own, with the stolen object in the place where the chase begins (#429)

### Changed
- The hidden space mood has more places to go: the inner planets, the outer planets and deep space, with real places and real facts. Its bounty hunter is slick now, and no longer broke (#428)
- New mysteries begin in a place where none began lately (#429)
- Four mysteries in Mumbai that shared two pictures each have a cover of their own (#429)

### Fixed
- In a new story, no witness mentions a pastry or a pickle any more when that points to the wrong suspect (#431)
- Vesper's eyes with the pocket watch and the telephone, and one eye of an annoyed Wilma (#425)

### Internal
- The tests keep only the files of failed tests from the last run, so they no longer fill the disk (#423)
- The browser tests play on a fixed day, so the daily mystery of the real day cannot break them (#425)
- The deploy tests give a new version more time to start, so a busy machine does not fail them (#425)

## [0.20.0] From Vesper, with Love - 2026-12-31

<img src="game/assets/vesper.jpg" width="320" alt="Vesper, an android with a navy bob and a cream streak in the hair, holds up an envelope">

The buyer has a name, a face and plans of their own. And there is one mystery a day for everyone.

### Added
- Vesper mode, in beta. Solve a case as chief inspector, and you can play it against Vesper, the buyer, who answers how you play with a move at three stops (#417, #424)
- Vesper has a face: an android with a cream streak in the hair, in seven poses, and Flynn can frown too (#417)
- Vesper has a page, like Flynn, and answers questions there, more or less (#417)
- A daily mystery, the same for everyone, with a result to share that gives nothing away (#418)
- Two soundtracks about Vesper: "Vesper dreams", slow and hypnotic, and "Nothing personal", where the beat drops. Both can be downloaded with a cover (#424)

### Changed
- Haroon Attarwala stands beside Wish You Were Here on the What's new page (#422)
- Ordered mysteries for the world and the continents take their route from a table of 314 checked places, so far fewer of them are thrown away. In our tests, 25 of 25 became a story, against 9 of 20 live orders before (#421)
- "Take it home" is now called "The soundtrack", and shows the covers. There and in "Settings", the tracks stand under three moods that fold (#424)
- "Dark mode" stands above the music in "Settings" (#424)

### Fixed
- When nod marks a wrong route of an ordered mystery as the way to the next stop, our code puts that right (#422)
- Links have the colour of the text around them, so the link to Vesper on the briefing can be read (#424)

### Internal
- Vesper mode is offered on today's daily mystery only after the first finished chase, which is the one that counts (#422)
- The check with Lighthouse gives Chrome more time to start (#424)

## [0.19.0] Wish You Were Here - 2026-12-31

<img src="game/assets/thief-haroon.jpg" width="160" alt="Haroon Attarwala, one of the suspects">

Covers for the music, and a calmer page for the postcards.

### Added
- The music to take home has a cover for each track, and its name, genre and credits, for your music player (#415)

### Changed
- A track you download is an MP3 instead of a FLAC file, which is about half the size, and has a proper name, such as "On the Fly - Bombay 1974.mp3" (#415)
- The postcards page is calmer. Yours come first, and the mysteries you have not played share one shelf below them (#410)

### Internal
- The report on faster loading has the numbers of the live site after 0.18.0 (#419)

## [0.18.0] Ten Seconds to Midnight - 2026-12-31

<img src="game/assets/thief-nabil.jpg" width="160" alt="Nabil Fanous, one of the suspects">

An audit of what made the game slow to open, and the fixes for it.

### Changed
- Pictures are about half the size, so pages load faster, most of all on phones (#390)
- The home page opens at once, even when the server is asleep, after the first visitor in each part of the world (#390)
- A link to a case shows its first picture sooner (#390)
- Music and fonts come from a place near the player, since the Cloudflare Worker of 0.17.0 is deployed (#383)
- On What's new only the newest release is open, and a tap on a name opens an older one (#412)
- The preview of onthefly.cc in a chat says "Free to play", and no longer mentions the browser (#406)

### Fixed
- The footer no longer jumps while a page loads (#390)
- The order page shows the Chief's badge on every visit, and an old link no longer looks as if the badge was missing (#411)
- A link to a case waits when the server is just starting, and says so if it does not answer, instead of showing the home page (#390)

### Removed
- The address /api/most-played, which the game no longer used (#390)

### Internal
- The Cloudflare Worker keeps the home page, its scripts and the list of public cases for a while (#390)
- Plays from browsers with the Chief's badge are not counted (#411)
- GitHub checks accessibility on every page and in a chase, in light and dark, and shows the speed of the main pages (#413)
- A report on what made the game slow to open, and what helped, in docs/reports (#413)
- The story stats no longer name stops of private stories that were in space instead of on Earth, or the other way round
- The Safari tests share two computers, and a slow download of their system packages is tried again, from another server (#390, #408)
- The record on pictures from Cloudflare has the speed after the deploy, and the skill `deploy-worker` what its first use taught (#407)

## [0.17.0] The Unfinished Chase - 2026-12-31

<img src="game/assets/thief-evaristo.jpg" width="160" alt="Evaristo Luz, one of the suspects">

Small things that got in the way, and a few that were missing.

### Added
- A chase can be continued after the page was loaded again, which a phone does by itself in the background (#402)
- After a win, the next case has the suspect you just arrested in it again, when there is one you have not solved (#401)
- Each collection of mysteries, such as "One day in Mumbai", has a page of its own and a "Share" button. The link shows its name and a picture in chats (#397)
- A link to "Take it home" shows a picture and a text of its own in chats (#399)
- Flynn's face as the icon in the browser tab and on the home screen of a phone (#403)

### Changed
- A second visit on the same day no longer loads the scripts again (#383)
- A shared result says what the game is, and dares your friend to beat you (#394)
- A shared postcard brings the link to its story, except from an iPhone or iPad (#394, #400)

### Fixed
- The horse of Kala Ghoda has no rider, like the statue that stands there today (#394)

### Internal
- The Cloudflare Worker can send pictures, music and fonts from a place near the player, once it is deployed (#383)
- A skill, `deploy-worker`, deploys the Cloudflare Worker with checks before and after (#383)
- A failed site check says which status code came back, and whether Cloudflare refused it (#404)

## [0.16.0] उस टैक्सी का पीछा करो! (Follow That Taxi!) - 2026-12-31

<img src="game/assets/thief-bhavesh.jpg" width="160" alt="Bhavesh Kapasi, one of the suspects">

Three fast soundtracks for a chase, and music to take home that loops.

### Added
- Three fast soundtracks for a chase. "Ticking clock" is a thriller for an orchestra, "On their heels" is for a small band, and "Bombay 1974" sounds like an old Hindi film. You can download them, too (#386)

### Changed
- The music to take home loops. Put a file on repeat, and its end fits its start (#386)

### Removed
- The soundtrack "After hours". It was "Midnight trumpet" with another instrument (#386)

### Internal
- The documents say how to start the game's services again when the server has lost them (#389)

## [0.15.0] The Queen's Necklace - 2026-12-31

<img src="game/assets/thief-revathi.jpg" width="160" alt="Revathi Natarajan, one of the suspects">

Six new mysteries in Mumbai and Thane, a soundtrack to go with them, and a clearer way through a chase.

### Added
- Five new mysteries in Mumbai: The Monsoon Barometer, about science, The Brass Ghost of Ballard Pier, about the history of the city, The Lantern Over Sion Lane, about art, The Ninefold Tanpura Affair, about music and theatre, and The Thirteenth Chutney, about food (#357)
- A special edition set in Thane, The First Whistle to Thane, about its lakes, its fort and the first train (#357)
- Two new suspects from Mumbai, Bhavesh Kapasi and Revathi Natarajan (#388)
- A sixth soundtrack, "Marine Drive, midnight", Bombay noir with a low saxophone, an electric guitar and congas. You can download it, too (#363)
- The trail at the top shows all five stops and says "Stop 2 of 5", so you can plan your time (#382)
- In a first chase, Flynn also explains the arrest warrant and the clock, which moves only when you act (#374)
- "Help" at the top of every stop, where Flynn explains the game again (#374)
- All mysteries has six shelves picked by hand, with the best stories first, and "Next case" follows them (#372)
- A story in which a witness lies says so on All mysteries (#372)

### Changed
- The result page is about half as long. The result, the next step and two postcards come first, and the lie, the clues and how the case was built open with a tap (#378)
- "Done" stays in view while you look through the suspects (#374)
- "How it works" also names the Noir books of Akashic Books, one for each city, as an inspiration (#379)
- Flynn's face fits each answer when questioned, instead of Flynn turning around (#385)

### Fixed
- Android phones and other devices without our fonts now load them from our server, so headings and clues look as they should (#380)

### Removed
- The menu "Sort" on All mysteries, because the shelves do its job (#372)

### Internal
- The browser test of the page addresses waits until the cases are known, so a slow answer no longer fails it (#376)
- A release can choose the suspect who stands beside it on the What's new page (#387)
- A report that ranks all the stories, in docs/reports (#372)

## [0.14.0] The Chief's Badge - 2026-12-31

Flynn has a page, players hear about a new release, and the owner's devices get the Chief's badge.

### Added
- The Chief's badge. The owner can give it to single devices, each with a link that works once, and they order more than five stories a day (#358)
- A page about Flynn, the detective of the game, who turns around when questioned (#362)
- A returning player is told once about each new release, with a link to What's new (#367)

### Changed
- The news that an ordered case is ready stays in view while you scroll (#367)
- The line about nod at the bottom of every page is gone. "How it works" says who nod is (#365)

### Fixed
- The wrong turns of The Mopane Honeycomb Hunt talk about the places again, instead of clues and facts (#371)
- The briefing of The Velvet Metronome says five days, and the one of The Pneumatic Owl Affair no longer warns of a witness who tells the truth (#371)

### Internal
- The tests on GitHub run on one Python version, 3.14, the one on the server, and no longer on 3.12 too (#369)

## [0.13.0] Play It Again, Flynn - 2026-12-31

Players can take the music home, three older mysteries have fairer routes, and an ordered story gets more chances before it is thrown away.

### Added
- A page to download the five soundtracks as FLAC files, "Take it home" (#352)
- Flynn stands beside "The Android in Black" on the What's new page, and answers when tapped (#360)

### Changed
- When only the clues of an ordered story are unfair, they are reworded up to three more times before it is thrown away (#343)

### Fixed
- Three wrong routes that also fit both clues in real life, in The Ember Tortoise, The Velvet Metronome and The Mopane Honeycomb Hunt (#347)

### Removed
- The Case of the Starlight Lamp (#341)

### Internal
- A browser with a pass from the owner can order more than five stories a day (#351)
- The web part from before FastAPI is gone (#256)
- An eval of a sceptic that looks twice for wrong routes that also fit in real life. It is not good enough for the game (#344)
- Decision records for the limits, the trials of nod's brief, Flynn and the soundtracks, and a rule for when to write one (#348)
- The plan for puzzles built by code now also covers the clues (#345)
- Code can choose a fair route and the fact behind each clue from a table. No story uses it yet (#346)
- AI can write one clue at a time for a route that code has chosen, and the table has livelier questions. No story uses it yet (#353)
- Code can check a table of places that nod fills in against the pages it names. No story uses it yet (#353)

## [0.12.0] The Android in Black - 2026-12-31

<img src="game/assets/flynn-wave.jpg" width="160" alt="Flynn, a mustard yellow android in a black hat and trench coat, waves">

Flynn, an android in a black coat, is the detective of the game. It shows new players around, takes one call in each chase, and a lost chase now explains itself.

### Added
- Meet Flynn, the detective of the game, an android in a black coat and hat who shows new players around (#332)
- In a first chase, Flynn explains the witnesses, the routes and the suspects in three short notes, which you can skip (#327)
- Stuck on a clue? Phone the bureau once in each chase, and Flynn marks the fact to compare, for two hours of your time (#334)
- After a lost chase, "Where the trail went cold" shows which clue did not fit, where your time went and how the clues worked (#320)
- A fourth mood hides on the order page. Whoever likes it dark, and says so more than once, will find it (#337)
- A settings panel with five soundtracks to choose from, from the jazz trio to synth noir (#339)

### Changed
- nod no longer has a drawing. The ending thanks it, and How it works links to it (#332)
- The routes ask "Where did the thief go next?" and say what to do, and on a phone a button leads to them, with your clues right above (#327)
- Dark mode is now in the settings panel, no longer a button of its own in the header (#339)

### Fixed
- In The Sealed Tamarind Broth and The Tidewater Sextant, no wrong route fits both clues in real life any more (#320)
- The word "false" no longer stands at the bottom of a chase before the first clue about the route (#334)
- In a first chase, a call to the bureau closes Flynn's open note, which dimmed the answer (#338)

### Internal
- The browser test of nod's notes waits until the page is drawn again after the suspect files (#327)
- The browser test of nod's notes no longer depends on a fast browser, and waits for Safari's engine to scroll (#330, #333)
- Two test suites that run at the same time no longer take each other's port (#334)
- The scripts that make the new soundtracks are in `music/` (#339)

## [0.11.0] The Raised Eyebrow - 2026-12-30

A button makes every page easier to read, and the chase follows dark mode. The suspects answer when tapped, the result page is calmer, and a new mystery crosses Africa.

### Added
- A button that makes every page easier to read, with a plain font, more space between letters and lines, and no all-capitals (#311)
- Tap the portrait of a suspect on their page to question them. They are surprised, then annoyed (#315)
- Tap the portrait on the result page to see who you arrested: three expressions, one line and their traits (#315)
- The Saltmarsh Concertina of Ruby Bend, a chase through Africa, from Accra to Lusaka (#301)
- nod has its own place on the result page, with its note and its postcard (#304)

### Changed
- The briefing and the chase follow light and dark mode, and their small text is larger (#313)
- The result page is calmer. How it went and the next step come first, and the route and the facts open on request (#304)
- The posters to take home are called postcards. Old links and the ones players have earned still work (#299)
- nod's line on its postcard shows the brilliant detective it is, and no longer jokes about itself (#305)

### Fixed
- A new version of the game no longer gives everybody five new orders for the day (#282)
- The story page says how long a case really takes, five to fifteen minutes, and no longer counts the rules wrong (#302)
- The home page shows a blurred city while the picture loads, not an empty green block (#316)
- Screen readers no longer read a stray colon in links such as "Play again" on the postcards page and in "Your cases" (#316)
- The Lamplight Harmonium no longer has two chai sellers in one place, or a Sunday bookseller on a Tuesday (#314)
- The Lamplight Harmonium no longer has two ice cream sellers (#317)
- The Cloudberry Harp of Stern Lane no longer calls it Tuesday on an arrival, whatever the clock says (#314)
- In new stories, the witnesses in one place always have different names, and none is tied to a day of the week (#314)

### Internal
- The documents and skills say what the code does today (#297)
- Three new skills: check a change, find out why an order failed, and help when a deploy goes wrong (#297)
- A plan for a Detective bureau, three n8n Werk bots that report each morning how the game is doing (#307)
- The scripts of the Detective bureau, which will tell the owner each morning what needs attention, and `AGENTS.md` with the rules of this repo for every agent (#312)

## [0.10.0] The Rogues' Gallery - 2026-12-29

Meet the suspects: every one of the 20 now has a page. A gallery fills up with the posters of the places you reach, five new mysteries cross five continents, and nod adds a line of its own to the posters.

### Added
- The Tallowwood Charango Trail, a chase through South America, from Ouro Preto to Montevideo (#284)
- The Tern-Light Tideline, a chase through Oceania, from Darwin to Funafuti (#284)
- The Cloudberry Harp of Stern Lane, a chase through Europe, from Glasgow to Thessaloniki (#276)
- The Saffron Pearl of Kettle Lane, a chase through Asia, from Kathmandu to Lhasa (#276)
- The Glasswind Serpentine Affair, a chase through North America, from Mexico City to Halifax (#276)
- A gallery of posters, which fills up with the places you reach. Every mystery starts with one (#279)
- A page with all 20 suspects, and one for each with a portrait, three expressions and the mysteries they are in (#275, #283)
- One more poster at the end of a chase, with a funny line from nod. Each new case gets a line of its own (#260)

### Changed
- "What's new" is a log of closed cases, without dates. A suspect stands beside each release (#289)
- The posters are larger on a laptop, in rows of three (#260)

### Fixed
- After a restart, one damaged entry in the queue no longer stops the other cases (#255)
- "Try again" orders a case that could not be written again with one tap, and the new order replaces the failed one (#290)
- The endings and the lines about the suspects no longer assume that somebody is a man or a woman, and nod can no longer write that (#268)
- A double tap on "Give up the chase" no longer skips the ending on a slow device (#275)
- A quotation mark in the wrong place no longer throws a whole order away. nod is asked to save its file again (#258)
- nod can no longer name the routes of a new case after airports (#293)

### Internal
- The behaviour scenarios also cover addresses, headers, compression, broken orders, 50 viewers, a stuck AI service, a restart while somebody watches and answers without a pause (#246)
- The server's code is split by domain in `game/onthefly/`, and `server.py` only starts it. Nothing behaves differently (#247)
- A deploy installs the game's packages before it switches, and going back brings back the old ones (#248)
- A second web part on FastAPI passes the same scenarios, unit and browser tests as the old one (#253)
- The server runs on FastAPI (#254)
- Orders, plays and saved orders are checked by Pydantic models (#255)
- A short report on the move to FastAPI, in docs/reports (#263)
- Every older story is read and played to the end on each pull request (#265)
- The documents describe the server on FastAPI (#267)
- Each order saves which mistakes nod was warned about, and the records show whether it still made them (#264)
- The eval of nod's brief can add that advice, to test whether it helps (#264)
- A plan for a loop that improves nod's brief, one measured change at a time (#264)
- A new brief for nod can be tried on every second order, and the records say whether to keep it (#268)
- The first trial of a new brief: nod plans which clue each route fits before it writes (#277)
- A log of every experiment with nod's brief, in docs/experiments.md (#277)
- The improve-nod skill runs one turn of the loop that makes nod better (#280)
- A proposal to let code choose the routes of a story from checked facts (#280)
- A plan for pages about the suspects and a gallery of posters (#274)
- An eval compares two versions of nod's brief on single legs (#251)
- Errors that break a page or a case can go to Sentry, without their words, the whole id of the case or anything about a visitor (#300)

## [0.9.0] The Usual Questions - 2026-12-28

Ordering a case is down to one simple question: who is playing? Three new mysteries take the chase through South America, Oceania and North America, and the list of mysteries now starts with a bit of everywhere.

### Added
- An order can say who is playing, and nod writes with that in mind (#238)
- One connection can order five cases a day, so one visitor cannot use up the orders of everybody (#224)
- A "Sort" menu on "All mysteries": A bit of everywhere, Newest, Most played and Easiest first (#226)
- The Tidal Opal Brooch of Pampa Row, a chase through South America, from Ushuaia to Iquique (#239)
- The Brine Theorbo of Mata Hill, a chase through Oceania, from Sydney to Port Moresby (#239)
- The Weeping Orchard Triptych, a chase through North America, from Quebec City to Granada in Nicaragua (#239)

### Changed
- The privacy page says which numbers about the AI go to Langfuse, and that no text does (#243)
- Ordering a case asks one question. Place, loot, clues and mood are folded away under "Choose more", and "Surprise me" is gone, because the one button does the same (#238)
- The home page has "Play" and a quieter "Have nod write yours". "How it works" moved to the bottom (#238)
- The privacy page says that an order keeps who is playing (#238)
- The privacy page says how the server counts requests without saving who asks (#224)
- "All mysteries" starts with one case from everywhere that you have not solved: one worldwide, one from each continent, one in Mumbai and one in Berlin (#226)
- A new picture of Ushuaia, with its snowy mountains (#239)

### Fixed
- The Tidewater Sextant is listed under Europe, where all its cities are, and no longer under "Worldwide" (#232)
- The music plays on while nod is asked to write a case, and that page has the sound button too (#241)
- nod looks for wrong routes that fit one of the two clues again. After the last change to this, most orders were thrown away (#245)
- Arresting the wrong person in The Lamplight Harmonium ends with a text that fits (#235)

### Internal
- An eval measures how many broken clues the small repair makes fair again (#244)
- Every order keeps the release and a fingerprint of nod's brief, and `records.py` shows the pass rate for each version (#243)
- AI calls carry a label without the case id, so OpenRouter can pass their numbers on to Langfuse (#243)
- nod's brief is now `game/brief.md` instead of `brief.txt`, with the same words (#243)
- Limits for each visitor on every page and API route, off until `WORKER_SECRET` is set on the server and in the Worker (#224)
- The server reads the secret of the Worker from a file (#228)
- The browser tests run on Playwright 1.66.1, because its older WebKit crashed on GitHub now and then and held up a deploy (#231)
- A deploy tries the upload to the Sprite again when the connection drops (#231)
- nod is told what the ending after a wrong arrest is about (#235)

## [0.8.0] The One That Got Away - 2026-12-28

A thief can get away now, and you still go home with something: give up a chase, and the posters of the places you reached are yours. Where you do go on, only the clues tell the right route. And with more mysteries to play, there is a way to find the one you want.

### Added
- A chase can be given up, and the posters of the places reached are yours to keep (#199)
- Search and filters on "All mysteries" (#203)
- A "What's new" page with the changes of each release, in plain words (#204)
- A privacy page in plain words, linked at the bottom of the pages (#168)
- The records keep when a story was opened and started, without anything about who (#192)

### Changed
- Every route in the public cases has a third fact (#186)
- "How it works" also names Dan Brown and Agatha Christie as inspirations (#194)

### Fixed
- The guidebook alone no longer gives the right route away. Every pair of routes now shares a fact, so the clues decide (#186)
- The right route is no longer always the first one on the board. Routes are in alphabetical order (#186)
- The two wrong routes no longer stand out by using the same words, and six facts are more exact (#191)
- The longest trip is no longer the right one more often than the others (#195)
- nod is asked for wrong routes that are wrong in real life too, not only because the guidebook leaves something out (#211)
- The Tin Cuckoo Caper has a guidebook, clues that need some thought, and wrong routes that are wrong in real life too (#221)
- On a phone, a long place name next to "Misses the buyer" no longer makes the page wider than the screen (#220)
- The picture of Mumbai shows the Gateway of India, not a harbour in another country (#218)

### Internal
- A `guide` skill helps people who are new to the repo run the game, find their way and make a first change (#216)
- The product and architecture documents were checked against the code and corrected (#212)
- The `cost-check` skill opens its numbers as a throwaway page, and measures the cost of a story from the records (#171)
- The cost page names the server when its cap is nearly full, and no longer reports false gaps (#185)
- The check before publishing a case takes the right route again, now that the board is sorted by name (#206)

## [0.7.0] The Paper Trail - 2026-12-28

The facts are on paper now. You no longer need to know a city to catch the thief: a guidebook beside every route has all you need. New stories can be set on one continent, and far fewer of them should be thrown away.

### Added
- A guidebook. Every route shows two or three facts about the place, and they are enough to solve every clue (#137)
- A menu for the place of a new story, now with six continents next to the whole world, Mumbai and Berlin (#162)
- The server also counts how far chases get, which ranks are earned, how often the thief is caught before the handover, and who players accuse of lying. Only totals for each case and day, with nothing about the player (#139)

### Changed
- The clues of all public cases, so that none needs knowledge of the city (#137)
- A draft whose only fault is the words of a clue is repaired by one small AI call, not by nod (#143)

### Fixed
- Most new stories were thrown away. A wrong route that fits no clue makes a stop easier, not unfair, so it no longer costs the story (#160)
- A repair that fails or makes a playable draft worse no longer costs the story (#160)
- A slip or a timeout of the solver no longer costs a repair or a fair case (#143)
- The server stays awake for a case that takes longer than an hour (#143)
- Skipping only the local gossip at the last stop no longer beats the buyer (#148)

### Internal
- nod's AI calls use the cache, so text it sends again costs a tenth (#138)
- `records.py` shows how much came from the cache, and how many calls were long (#138)
- A skill, `clean-up`, shows stale cases, pictures and files on the server and deletes what gets a yes (#123)
- A `story-stats` skill shows plays, and private stories without giving them away. It opens its numbers as a throwaway page (#153, #157)
- 20 scenarios in plain sentences check the server from the outside, as its own process and without real AI (#149)
- The checks fail when the tests run less than 88% of the Python code or of the Cloudflare Worker (#158)
- Decision records for the choices so far, and a report on making cases cheaper (#142)
- A plan for the move to FastAPI, Pydantic, Pydantic AI and small modules, in `openspec/`. Nothing is built or scheduled yet (#146, #151)

## [0.6.0] The Calling Card - 2026-12-28

The game has an address of its own, and every chase leaves something behind: a poster for each place you reached, and links that show their case.

### Added
- The game has its own address, https://onthefly.cc. The old one still works (#98)
- Take the posters of a case home. After an ending, each stop you reached has one to download, or to share on a phone (#106)
- A shared link to a case shows its title, its briefing and a picture of its first stop (#105)
- A wrong address or a failure shows a page in the style of the game that leads back, instead of a line of code (#112)
- `/lisbon/` and `/Lisbon` lead to `/lisbon` (#112)
- `robots.txt` asks bots that train AI to stay away, `llms.txt` describes the game, and private cases stay out of search engines (#112)
- "How it works" names the two classics that inspired the game, Carmen Sandiego and Scotland Yard (#127)

### Changed
- "How it works" has its own page, linked from the home page. The home page is shorter and downloads less (#93)
- Pages have normal addresses, such as `/lisbon` and `/mysteries`, instead of `#` links. Old links still work (#97)
- nod may use a place again in another case, so Berlin and Mumbai cases do not run out of well-known places (#113)

### Fixed
- "All mysteries" no longer shows the home page when the browser kept an old script (#119)
- A page says that it is loading, instead of looking like an empty home page (#119)
- Old links with ?case= show the title and picture of their case in chat apps (#119)
- Going back while the cases are loading no longer leaves the loading page on the screen (#125)
- Posters no longer fill the whole screen on a phone that had kept an older page (#132)

### Internal
- `records.py` shows where the time went while nod wrote a case (#101)
- `records.py` shows how many AI calls nod made for a case, how many failed and what they cost (#102)
- A product document instead of the spec, and a refreshed architecture, README and pictures (#111)

## [0.5.0] The Getaway - 2026-12-28

Every chase is now a race you can lose without losing the case.

### Added
- The thief meets a buyer at a fixed time. Be there first and you catch both, come late and you can still catch the thief (#91)
- A choice that would be too late says "Misses the buyer" before you make it (#91)
- Once you know something about the thief, the notebook says that you can skip the others who saw them, except where that is bad advice (#91)

### Changed
- A witness says "Saw the thief" or "Knows the way" before you spend time on a question (#91)
- In the last hours before the meeting the clock turns red and the music gets faster (#91)
- A sharp detective gets there before the buyer, instead of leaving a witness unasked (#91)

### Internal
- A `publish-case` skill checks a private case (rules, facts, pictures, a full play) before it goes on the site (#89)

## [0.4.0] The Red-Eye - 2026-12-28

Name the witness who lied, earn a rank for each case, and look out of the window on the way.

### Added
- In a case with a liar, the game asks "Who lied to you?" when you make the arrest. The ending shows the lie crossed out (#84)
- A rank for each solved case, from detective to chief inspector. Your browser remembers the best one, and "All mysteries" shows what you have solved (#85)
- nod has six remarks for every longer stage in each mood, and changes them every 20 seconds while you wait (#69)

### Changed
- A trip between two places fills the page with a picture, above the clouds or in a taxi, by day or by night (#87)

### Fixed
- New pictures show the real place, not one that looks like it (#83)
- The clock and the music no longer give away a wrong turn during the trip (#87)

### Internal
- `publish.py` puts a finished private case on the site with one command, and `--undo` takes it back (#72)
- How often each case is started, solved and lost is counted, with nothing about the player (#73)
- Character sheets of nod and all 20 suspects, and a script that draws new pictures from them (#68)

## [0.3.0] The Usual Suspects - 2026-12-27

New cases have a twist, and 20 suspects to choose from. Now and then a witness lies.

### Added
- Every new case has a twist about the thief: a late answer, a liar or the classic. The briefing says which one, and the ending explains who lied (#65)
- 15 new suspects. Every new case has five of the 20, and at least three locals in Mumbai and Berlin (#65)
- The Tidewater Sextant, a chase from Ghent to Salzburg in which one witness lies (#65)
- "Surprise me" on the story page orders a case in one click (#64)

### Changed
- The offline game packs only the portraits its cases use (#65)
- The story page has the new look, with the same light and dark mode as the home page (#64)
- A ready case has a "Copy link" button, and a failed one a "Try again" button that brings back its choices (#64)
- Witness cards no longer have a coloured stripe on the left (#63)

### Fixed
- A worldwide case no longer turns into a chase inside one city (#65)

### Internal
- Our code plans what each witness says about the thief and proves that it is fair. nod only writes the sentences (#65)
- nod is told what went wrong most often in the latest cases, and "Berlin" may be said in a Berlin chase (#65)

## [0.2.0] The Private Eye - 2026-12-27

Every case you order is now private, and the site tells you when it is ready.

### Added
- A new home page, with a big picture of a city that changes every few seconds (#43)
- "How it works", which shows how nod writes a case and how it is tested (#43)
- A page with all mysteries (#43)
- A light and a dark mode for the home page and the list of mysteries (#43)
- Links to Hack-mas and the code at the bottom of the page (#43)
- "Your cases" on the page with all mysteries: what is waiting, being written, ready to play or failed (#54)
- You can read nod's thoughts while it writes your private case (#54)
- A bar says when the case you ordered is ready or could not be written. It never interrupts a chase (#60)
- "Try again" after a failed case brings back the same place, theft, subject and mood (#60)
- "Next case" at the end of a case, and a Share button that never names the thief (#57)
- The home page shows a real case that was thrown away: the unfair clue, what the second AI said, and how nod repaired it (#58)
- At most 30 new cases a day for the whole site. The story page says when new ones are possible again (#51)
- The Ember Tortoise, a case from Hobart to Honolulu, is part of the offline game too (#50)
- Shared links show a title, a text and a picture, and the browser tab has an icon (#47)

### Changed
- A case opens on a briefing with a picture of its first stop, and the Back button works between pages (#43)
- The home page no longer offers to watch a case someone else ordered (#43)
- Every new case is private. Only the browser that ordered it lists it, and anyone with its link can play it (#54)
- At a stop on a phone or in a narrow window, the picture is lower, so the witnesses are on the first screen (#57)

### Fixed
- nod's closing note no longer talks about the clues, which could contradict the case (#57)
- The last hour on the time bar no longer breaks over two lines (#57)
- Pictures no longer show as yellow blocks while they load, and the next stop's picture is ready on arrival (#57)

### Internal
- A new README with pictures (#43)
- Every attempt at a new case is recorded, with what was unfair, and `records.py` prints a summary (#51)
- A design system in `docs/DESIGN.md`: colours, light and dark modes, type, layout and how pictures are made (#40)
- The architecture document explains the database of hidden cases (#45)
- The game's code moved from `prototype/` to `game/` (#46)
- Releases have a name

## [0.1.0] The First Case - 2026-12-27

The first numbered version: everything built so far.

### Added
- A detective chase game in the browser: question witnesses, choose where to go next, and name one of five suspects before time runs out
- Cases written by nod, n8n's open source agent, on a Fly Sprite (#1)
- A story page where players choose the place and what the clues are about, and a Python server that needs no packages (#2, #3)
- A new home page, and cases only their player can see (#4)
- An optional background score that changes with the chase (#6), made warmer and less repetitive (#10, #11)
- A live view of what nod is doing and thinking while it writes (#7)
- A message when nod is out of credit, with a finished case to play instead (#16)
- Three cases written at a time, and up to ten more in a queue (#26)
- Four new cases, with present-day Mumbai first on the home page (#30)
- One command to take a case off the site or bring it back (#36, #38)
- An architecture document with diagrams (#35)

### Changed
- An unfair case now gets two repairs instead of one, and small format slips are fixed in code (#28)
- The queue survives a restart, so a deploy never waits for stories or cuts one off (#29)
- The home page loads 596 KB instead of 1.6 MB (#37)
- The cost check shows the OpenRouter credit that is left (#25)

### Fixed
- Deploys try the new version first, check the public site, and go back if it fails (#14)

### Internal
- Every pull request is tested and played in Chromium and WebKit, and the live site is checked once a day (#3, #23)
- Checks for types, page errors, workflow security and leaked keys (#31)

[Unreleased]: https://github.com/darth-dodo/on-the-fly/compare/v0.26.0...HEAD
[0.26.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.23.0...v0.24.0
[0.23.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/darth-dodo/on-the-fly/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/darth-dodo/on-the-fly/releases/tag/v0.1.0
