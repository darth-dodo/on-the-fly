# The stories, ranked, December 2026

"All mysteries" had grown to 21 stories in one long grid. Claude played and ranked all of them, so that the page could be put in order. There are no spoilers here: no thief, no liar and no next stop.

**In short:** the first stories are mostly better than the later ones, and the page showed most of them at the bottom. They now stand on six shelves, the best first ([decision 25](../adr/0025-shelves-by-hand.md)).

## The ranking

One reader's judgement of three things: how varied and fair the puzzles are, how good the writing is, and how well the journey holds together.

| Rank | Story | Why |
|---|---|---|
| 1 | [The Heavy Luggage Affair](https://onthefly.cc/london) | The sharpest clues, the best jokes and the best ending. The model for the others |
| 2 | [The Case of the Silent Nightingale](https://onthefly.cc/lisbon) | Every stop asks a different kind of question, and every city has a personality |
| 3 | [The Lamplight Harmonium](https://onthefly.cc/010dc617-74a2-47e5-8e08-9434d75a7df5) | The best chase in one city. You solve it by picturing the place |
| 4 | [The Velvet Metronome](https://onthefly.cc/e8de8a69-6f50-4121-ba20-45bb62d8ec23) | Clever clues and a wild route. One mistake in the briefing |
| 5 | [The Tidewater Sextant](https://onthefly.cc/b6424e9c-999f-4aec-a2e0-50c6148f8f06) | The best story with a liar, and real noir. The ending is weak |
| 6 | [The Sealed Tamarind Broth](https://onthefly.cc/c9d02937-25fd-4c1b-9b15-51d2233ffe78) | A stolen soup recipe, funny witnesses, varied clues |
| 7 | [The Ember Tortoise](https://onthefly.cc/1798374116488) | Lovely clues between a plain opening and a plain ending |
| 8 | [The Case of the Glass Astrolabe](https://onthefly.cc/1798369295620) | Strong clues, but the arrivals are flat |
| 9 | [The Tin Cuckoo Caper](https://onthefly.cc/98c1e6ca-62e1-45e9-8f83-0f5acef2dafc) | Short, cosy and charming. The best of Berlin |
| 10 | [The Gramophone Lark Affair](https://onthefly.cc/1a44f41d-bb75-4656-9d42-b0a500dae4c0) | Good Berlin detail, and the funniest text for losing |
| 11 | [The Pneumatic Owl Affair](https://onthefly.cc/9314053b-211d-4f26-899f-dc2f4efa663a) | Close to the Lark, a little drier. One mistake in the briefing |
| 12 | [The Weeping Orchard Triptych](https://onthefly.cc/1f2615a0-2b84-4696-ade4-b782d83de015) | The best of the later ones, with four different questions about history |
| 13 | [The Brine Theorbo of Mata Hill](https://onthefly.cc/6dc605eb-9449-4cd5-8424-3458414babd1) | Unusual places and dry humour, but heavy on dates |
| 14 | [The Saltmarsh Concertina of Ruby Bend](https://onthefly.cc/d5d610d4-735e-49a4-a211-eb8933333610) | Good history and a warm ending. Some clues only state a fact |
| 15 | [The Tallowwood Charango Trail](https://onthefly.cc/e8fe014d-8c2b-42a9-bc6f-b976b2f2b895) | A great route, but the witnesses ask the puzzle out loud |
| 16 | [The Cloudberry Harp of Stern Lane](https://onthefly.cc/e26740e3-bbd6-4b98-ac00-c365103ad132) | Beautiful cities, but the same kind of puzzle at every stop |
| 17 | [The Glasswind Serpentine Affair](https://onthefly.cc/b2b1a2f1-97f2-4a0a-8b4c-7087ca1e3d25) | Moody arrivals. The clues repeat themselves |
| 18 | [The Tidal Opal Brooch of Pampa Row](https://onthefly.cc/1db5253b-f89b-44c9-ad4f-d6a497fa3c48) | A fine route, but the clues are easy to match |
| 19 | [The Saffron Pearl of Kettle Lane](https://onthefly.cc/aaae5e5d-236a-4625-b6a5-28aa205d3190) | The same puzzle four times |
| 20 | [The Tern-Light Tideline](https://onthefly.cc/e842b762-300c-488f-a422-3b9b3a769841) | Clues that hardly differ, and few jokes |
| 21 | [The Mopane Honeycomb Hunt](https://onthefly.cc/f1772cfe-53f0-4f84-872a-091fa813de04) | The text of most wrong turns reads like notes from our checker |

Five more Mumbai stories were waiting in [#357](https://github.com/darth-dodo/on-the-fly/pull/357) and have no rank yet. All of them would be in the upper half, The Ninefold Tanpura Affair first.

Players choose differently. On 31 December 2026 the [most played](https://onthefly.cc/api/most-played) story was The Saffron Pearl of Kettle Lane, number 19 here. It stood third on the page, which may be the reason.

## What we saw

- **The later stories repeat themselves.** The best ones ask a different kind of question at every stop. The lower ones ask the same one again.
- **Jokes went missing on wrong turns.** In ranks 13 to 21 a wrong turn mostly says which clue fits and which does not. In the first eleven it is a small joke that explains the same thing.
- **Older does not mean that nod wrote better.** Some of the older stories were edited by hand, and nod did not write the London one ([PRODUCT.md](../PRODUCT.md#private-and-public-cases)).

## What to fix

The first three are in [#371](https://github.com/darth-dodo/on-the-fly/pull/371).

- **The Mopane Honeycomb Hunt:** seven of its eight wrong turns talk about clues and facts instead of the place.
- **The Velvet Metronome:** the briefing gives you one Tuesday, but the chase takes five days.
- **The Pneumatic Owl Affair:** the briefing warns of the first witness, but nobody lies.
- **Ranks 13 to 20:** their wrong turns could be livelier. They are correct, so this can wait.

## How it was done

- Every clue and route was read, the answers were worked out from the clues, and then entered in the real game in a browser: the 21 stories and the first four of the new ones. All were solved without a wrong turn. The fifth new one was only read.
- It ran on a copy of the game, so the play counts of the site did not change.
- **What this cannot say:** how hard a story is, because some thieves were known from the case files before. Endings after a loss were read, not played. No player was asked, and one reader's taste is not a measurement.
