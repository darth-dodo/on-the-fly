globalThis.CASE = {
  "title": "The Heavy Luggage Affair",
  "quip": "I translated my deadline into three scripts. It says Tuesday in all of them.",
  "stolen": "The Rosetta Stone",
  "briefing": "The Rosetta Stone has vanished from the British Museum, and one of five known thieves has it. Follow the trail, work out who it is, and make the arrest by Sunday at 17:00. Every question and every flight costs hours.",
  "startHour": 9,
  "startDay": "Tuesday",
  "hoursAllowed": 128,
  "thief": "ines",
  "suspects": [
    {
      "id": "ines",
      "name": "Ines Quill",
      "hair": "silver",
      "hobby": "chess",
      "food": "pickles",
      "accessory": "green gloves",
      "blurb": "Plans nine moves ahead and never leaves a fingerprint."
    },
    {
      "id": "bruno",
      "name": "Bruno Vantage",
      "hair": "black",
      "hobby": "chess",
      "food": "pastries",
      "accessory": "red scarf",
      "blurb": "Charming, patient, and usually covered in crumbs."
    },
    {
      "id": "odette",
      "name": "Odette Marlow",
      "hair": "red",
      "hobby": "opera",
      "food": "pickles",
      "accessory": "green gloves",
      "blurb": "Hums the overture on the way in and the finale on the way out."
    },
    {
      "id": "casper",
      "name": "Casper Dray",
      "hair": "silver",
      "hobby": "sailing",
      "food": "chillies",
      "accessory": "red scarf",
      "blurb": "Knows every harbour and owes money in most of them."
    },
    {
      "id": "mina",
      "name": "Mina Farrow",
      "hair": "black",
      "hobby": "opera",
      "food": "chillies",
      "accessory": "round glasses",
      "blurb": "Reads the small print, then steals the document."
    }
  ],
  "cities": [
    {
      "id": "london",
      "name": "London",
      "country": "United Kingdom",
      "arrival": "The gallery has one empty plinth, two embarrassed guards and a queue that has not noticed yet.",
      "witnesses": [
        {
          "role": "Museum guide",
          "hours": 2,
          "kind": "place",
          "says": "They asked if I knew towns that face each other across a river. Theirs did, until somebody merged the lot into one city. Imagine the committee meetings.",
          "points": {
            "fact": 0,
            "out": [
              "reykjavik"
            ]
          }
        },
        {
          "role": "Swimwear shop assistant",
          "hours": 3,
          "kind": "place",
          "says": "One swimsuit, one woolly hat. Apparently people there sit outdoors in naturally hot water while it snows. I sold them a bigger towel.",
          "points": {
            "fact": 1,
            "out": [
              "prague"
            ]
          }
        },
        {
          "role": "Cloakroom attendant",
          "hours": 2,
          "kind": "person",
          "trait": "accessory",
          "says": "Handed me a coat but kept the green gloves on. Even to sign the form. Lovely manners, dreadful handwriting."
        }
      ],
      "flights": [
        {
          "to": "reykjavik",
          "name": "Reykjavik",
          "hours": 16,
          "facts": [
            "Founded by one Viking settler beside a bay",
            "Geothermal heat warms its open-air pools",
            "Prices are in kronur, a word for crowns"
          ],
          "wrongLine": "Plenty of hot water, and nobody has seen your thief in it. This city was never a set of towns facing each other across a river."
        },
        {
          "to": "budapest",
          "name": "Budapest",
          "hours": 7,
          "facts": [
            "Separate towns on both banks, united in 1873",
            "Thermal springs feed its open-air baths",
            "Prices are in forint, a word from Florence"
          ]
        },
        {
          "to": "prague",
          "name": "Prague",
          "hours": 10,
          "facts": [
            "Separate towns on both banks, united in 1784",
            "Known for beer, spires and a medieval clock",
            "Prices are in koruna, a word for crown"
          ],
          "wrongLine": "Old towns on both banks, joined into one: so far, so good. But there are no hot springs to sit in here, and no thief either."
        }
      ],
      "learned": [
        {
          "fact": "Budapest became one city in 1873, when Buda and Obuda on the west bank of the Danube were joined with Pest on the east bank.",
          "url": "https://en.wikipedia.org/wiki/Budapest"
        },
        {
          "fact": "Budapest has natural hot springs, and some of its baths keep outdoor thermal pools open through the winter.",
          "url": "https://dailynewshungary.com/these-are-the-budapest-baths-where-you-can-relax-in-outdoor-thermal-pools-even-in-wintertime/"
        }
      ]
    },
    {
      "id": "budapest",
      "name": "Budapest",
      "country": "Hungary",
      "arrival": "Steam drifts off the baths, and a very heavy suitcase has left grooves in the hotel carpet.",
      "witnesses": [
        {
          "role": "Antique map dealer",
          "hours": 3,
          "kind": "place",
          "says": "I looked up their next stop in my grandfather's school atlas. Same dot, completely different word beside it. He would have insisted the atlas was right.",
          "points": {
            "fact": 0,
            "out": [
              "baku"
            ]
          }
        },
        {
          "role": "Deli owner",
          "hours": 2,
          "kind": "person",
          "trait": "food",
          "says": "Bought a whole jar of pickles, then came back for the jar behind it. I respect that. I did not ask questions."
        },
        {
          "role": "Crockery seller",
          "hours": 3,
          "kind": "place",
          "says": "They practised drinking something scalding with no handle to hold. Said it was for their next hosts, and that refusing a second one would be rude.",
          "points": {
            "fact": 1,
            "out": [
              "oslo"
            ]
          }
        }
      ],
      "flights": [
        {
          "to": "istanbul",
          "name": "Istanbul",
          "hours": 5,
          "facts": [
            "Long known abroad as Constantinople",
            "Tea is poured into small pear-shaped glasses",
            "Motor vehicles are its country's top export"
          ]
        },
        {
          "to": "baku",
          "name": "Baku",
          "hours": 20,
          "facts": [
            "Has carried the same Persian name for centuries",
            "Tea is poured into small pear-shaped glasses",
            "Oil and gas are its country's top exports"
          ],
          "wrongLine": "The tea arrives in a pear-shaped glass, too hot to hold, exactly as described. But old atlases already call this city Baku, and the trail is cold."
        },
        {
          "to": "oslo",
          "name": "Oslo",
          "hours": 18,
          "facts": [
            "Renamed in 1925. Before that, Kristiania",
            "Mugs of coffee, at any hour, are the habit",
            "Oil and gas are its country's top exports"
          ],
          "wrongLine": "An old atlas would say Kristiania, so that fits. But the hot drink here is coffee, it comes in a mug with a handle, and nobody has seen your thief."
        }
      ],
      "learned": [
        {
          "fact": "Istanbul was long known abroad as Constantinople. From 1930 Turkey asked other countries to use the Turkish name.",
          "url": "https://en.wikipedia.org/wiki/Names_of_Istanbul"
        },
        {
          "fact": "Tea in Türkiye and Azerbaijan is served hot in pear-shaped vessels, often glass. UNESCO lists the two countries' tea culture together.",
          "url": "https://ich.unesco.org/en/RL/01685"
        }
      ]
    },
    {
      "id": "istanbul",
      "name": "Istanbul",
      "country": "Türkiye",
      "arrival": "The ferries are running, the gulls are shouting, and somebody has just tipped a porter very generously.",
      "witnesses": [
        {
          "role": "Retired train driver",
          "hours": 2,
          "kind": "place",
          "says": "My sort of city, where they are going. First there was a hut for the people who built the line, and nothing else. Everybody else came later, by train.",
          "points": {
            "fact": 0,
            "out": [
              "kigali"
            ]
          }
        },
        {
          "role": "Cafe regular",
          "hours": 3,
          "kind": "person",
          "trait": "hobby",
          "says": "Beat me at chess in eleven moves, then apologised. The apology was the worst part."
        },
        {
          "role": "Alarm clock repairer",
          "hours": 2,
          "kind": "place",
          "says": "They said sunrise there barely shifts all year, so one alarm setting does. Still took a jumper. High ground, cool evenings.",
          "points": {
            "fact": 1,
            "out": [
              "novosibirsk"
            ]
          }
        }
      ],
      "flights": [
        {
          "to": "novosibirsk",
          "name": "Novosibirsk",
          "hours": 16,
          "facts": [
            "Began as a camp for railway bridge workers",
            "Far north, with very short days in December",
            "Home to under two million people"
          ],
          "wrongLine": "A true railway town, born beside a bridge site in 1893. But this far north the sunrise moves by hours over the year, and your thief is elsewhere."
        },
        {
          "to": "kigali",
          "name": "Kigali",
          "hours": 22,
          "facts": [
            "Began as an official's home on a hill",
            "Close to the equator, about 1,500 metres up",
            "Home to fewer than two million people"
          ],
          "wrongLine": "High ground, steady sunrises, cool evenings: all correct. But this city began as an official's hilltop headquarters, not a railway stop."
        },
        {
          "to": "nairobi",
          "name": "Nairobi",
          "hours": 7,
          "facts": [
            "Began as a supply depot for railway workers",
            "Close to the equator, about 1,800 metres up",
            "Home to over four million people"
          ]
        }
      ],
      "learned": [
        {
          "fact": "Nairobi was founded in 1898 as a depot for the railway being built inland from the coast, and the line reached it in 1899.",
          "url": "https://en.wikipedia.org/wiki/Nairobi"
        },
        {
          "fact": "Nairobi is just south of the equator, so its sunrise times vary little over the year. All through June 2026 the sun was due up between 06:29 and 06:34.",
          "url": "https://www.timeanddate.com/sun/kenya/nairobi?month=6"
        },
        {
          "fact": "Nairobi stands about 1,795 metres above sea level, which keeps its evenings cool.",
          "url": "https://en.wikipedia.org/wiki/Nairobi"
        }
      ]
    },
    {
      "id": "nairobi",
      "name": "Nairobi",
      "country": "Kenya",
      "arrival": "The evening is cooler than you packed for, and the airport scales are still recovering from one passenger's bag.",
      "witnesses": [
        {
          "role": "History teacher",
          "hours": 3,
          "kind": "place",
          "says": "They are off to a former capital. The court packed up in the 1860s and the title never came back. I gave them homework.",
          "points": {
            "fact": 0,
            "out": [
              "copenhagen"
            ]
          }
        },
        {
          "role": "Currency exchange clerk",
          "hours": 2,
          "kind": "place",
          "says": "They asked for small change and got coins with a hole through the middle. They held one up and winked at me through it. Unprofessional.",
          "points": {
            "fact": 1,
            "out": [
              "turin"
            ]
          }
        },
        {
          "role": "Hotel barber",
          "hours": 3,
          "kind": "person",
          "trait": "hair",
          "says": "Silver hair, and proud of it. I offered to colour it and was looked at as if I had suggested arson."
        }
      ],
      "flights": [
        {
          "to": "copenhagen",
          "name": "Copenhagen",
          "hours": 18,
          "facts": [
            "Seat of Denmark's parliament and queen or king today",
            "Some krone pieces are ring-shaped",
            "Hosted the Eurovision Song Contest in 2014"
          ],
          "wrongLine": "There is a hole in your change, just as promised. But this city is still very much a capital, and the thief is not in it."
        },
        {
          "to": "kyoto",
          "name": "Kyoto",
          "hours": 13,
          "facts": [
            "Emperors lived here for a thousand years, until 1869",
            "The 5 and 50 yen pieces are ring-shaped",
            "Hosted a world congress of museums in 2019"
          ]
        },
        {
          "to": "turin",
          "name": "Turin",
          "hours": 22,
          "facts": [
            "Italy's king and parliament sat here until 1865",
            "Pays in euros, which are solid discs",
            "Hosted the Eurovision Song Contest in 2022"
          ],
          "wrongLine": "It lost the title of capital in 1865, so the history fits. But the change here is in euros, and not one coin has a hole in it."
        }
      ],
      "learned": [
        {
          "fact": "Kyoto was Japan's imperial capital for more than a thousand years, until the court moved to Tokyo in 1869.",
          "url": "https://en.wikipedia.org/wiki/Kyoto"
        },
        {
          "fact": "Two Japanese coins, the 5 yen and the 50 yen, have a hole in the centre.",
          "url": "https://en.wikipedia.org/wiki/50_yen_coin"
        }
      ]
    },
    {
      "id": "kyoto",
      "name": "Kyoto",
      "country": "Japan",
      "arrival": "The lanes are quiet, the lanterns are lit, and something very heavy has been wheeled this way recently.",
      "witnesses": [
        {
          "role": "Taxi driver",
          "hours": 2,
          "kind": "place",
          "says": "One passenger, one enormous case. My suspension has not forgiven either of them. I dropped them two streets from here."
        },
        {
          "role": "Innkeeper",
          "hours": 3,
          "kind": "person",
          "trait": "hobby",
          "says": "The guest upstairs is playing chess against themselves and losing politely. They have paid until tonight, so I would hurry."
        },
        {
          "role": "Night porter",
          "hours": 2,
          "kind": "place",
          "says": "Somebody asked me which floor could hold the weight of a small car. I said the ground one. They are still down there."
        }
      ],
      "flights": [],
      "learned": []
    }
  ],
  "win": "Ines Quill puts down a pickle, looks at the warrant and tips over the king. The Rosetta Stone goes home, with excess baggage to pay.",
  "lose": "Sunday, 17:00. The trail has gone cold, and somewhere a thief is using the Rosetta Stone as a coffee table.",
  "wrongWarrant": "The name on the warrant is not the name of the person in front of you. By the time the paperwork is sorted out, the real thief has gone."
};
