# City chase: contract for the first case

Historical: this describes the first case only. For what is true today, see `docs/PRODUCT.md` and `docs/ARCHITECTURE.md`.

Throwaway prototype. One question: is chasing a thief city to city with clues fun?
Everything is static and must work by opening `index.html` from disk (file://), with no build, no server and no network.
"City Chase" is a working title. Everything is original: no Carmen Sandiego names, characters, artwork, phrases or music.
No em dashes or en dashes in any text or comment.

## Who owns which file

| File | Owner |
|---|---|
| `assets/*.jpg`, `make_art.py` | art |
| `case.js`, `check_case.mjs`, `sources.md` | case |
| `index.html`, `game.js`, `game.test.mjs` | game |

Touch only your own files. No git commands, no package installs.

## The case (fixed)

The Rosetta Stone has been stolen from the British Museum.
Route, in order: `london`, `budapest`, `istanbul`, `nairobi`, `kyoto`. The arrest happens in `kyoto`.
The thief is `ines`.

## The gang (fixed, five adults, all invented)

| id | name | hair | hobby | food | accessory |
|---|---|---|---|---|---|
| `ines` | Ines Quill | silver | chess | pickles | green gloves |
| `bruno` | Bruno Vantage | black | chess | pastries | red scarf |
| `odette` | Odette Marlow | red | opera | pickles | green gloves |
| `casper` | Casper Dray | silver | sailing | chillies | red scarf |
| `mina` | Mina Farrow | black | opera | chillies | round glasses |

## Art

Flat screen-print travel poster look: bold shapes, limited palette (ink navy, brick red, mustard, cream, teal), light paper grain.
No text, letters, logos or watermarks in any image.

- `assets/city-<id>.jpg` for the five route cities, landscape 3:2, about 1200 px wide, a recognisable real place, calm lower third
- `assets/city-wrong.jpg`: a generic airport arrivals hall, same size
- `assets/thief-<id>.jpg` for the five gang members, square, about 600 px, head and shoulders, showing hair and accessory
- Each file under 350 KB.

## Case data: `case.js`

A classic script that sets one global, also loadable in Node through `vm`:

    globalThis.CASE = {
      title, stolen, briefing,            // briefing: 2 or 3 short sentences
      startHour: 9, startDay: "Tuesday",
      hoursAllowed: 128,                  // deadline is Sunday 17:00
      thief: "ines",
      suspects: [{ id, name, hair, hobby, food, accessory, blurb }],
      cities: [{                          // in route order, five of them
        id, name, country,
        arrival,                          // one sentence shown on arrival
        witnesses: [{                     // exactly three
          role,                           // "Hotel clerk"
          hours,                          // 2 to 4
          says,                           // the quote, under 30 words
          kind: "place" | "person",
          trait                           // person clues only: "hair" | "hobby" | "food" | "accessory"
        }],
        flights: [{ to, name, hours, facts, wrongLine? }],  // three options, exactly one is the next route city;
                                          // facts: exactly 3 short ones, shown on the board in a mixed order. Older cases have 2, none, or a hint;
                                          // decoys have wrongLine and hours covers out and back; last city has []
                                          // new cases also have a country here, checked in a chase on one continent
        learned: [{ fact, url }]          // what the place clues relied on, shown after the case
      }],
      win, lose, wrongWarrant             // one or two sentences each
    }

- Cities 1 to 4 have two `place` clues about the NEXT city and one `person` clue about the thief. City 5 has three witnesses who say the thief is close by; at least one is a `person` clue.
- Taken together, the two place clues fit exactly one of the three flight options, and each decoy fits one of them. The `facts` alone must show it: the player has never been there. Either clue alone should help without naming the city or country.
- The person clues in cities 1 to 4 together leave exactly one suspect. No single one does.
- Clues never contradict the gang table.

## Rules of play

1. The clock starts Tuesday 09:00 and ends Sunday 17:00. Asking a witness and flying use hours. Each witness can be asked once.
2. A decoy flight spends its hours, shows `city-wrong.jpg` with `wrongLine`, and returns to the same city. That option is then disabled.
3. The warrant (one suspect) can be chosen or changed at any time, free.
4. In the last city an arrest button appears. Correct warrant: win. Wrong warrant: `wrongWarrant`, and the thief escapes. No warrant: the player is asked to choose one first.
5. At 128 hours used without an arrest, the player loses.
6. A notebook always shows the clues heard so far.
7. The end screen shows the route, time left, the `learned` facts with source links, and Play again.
