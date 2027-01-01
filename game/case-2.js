// Researched and written by nod. Flight hours rebalanced afterwards so the right flight does not stand out.
globalThis.CASE = {
  "title": "The Case of the Silent Nightingale",
  "quip": "The brass nightingale and I share a desk. It asked for my autograph.",
  "stolen": "The Clockmaker's Brass Nightingale",
  "briefing": "A brass nightingale that sings only at dawn has vanished from a clockmaker's collection in Lisbon. Follow the thief across five cities and name them before your time runs out.",
  "startHour": 9,
  "startDay": "Tuesday",
  "hoursAllowed": 128,
  "thief": "casper",
  "suspects": [
    {
      "id": "ines",
      "name": "Ines Quill",
      "hair": "silver",
      "hobby": "chess",
      "food": "pickles",
      "accessory": "green gloves",
      "blurb": "Plays for a draw and never leaves a jar of pickles unfinished."
    },
    {
      "id": "bruno",
      "name": "Bruno Vantage",
      "hair": "black",
      "hobby": "chess",
      "food": "pastries",
      "accessory": "red scarf",
      "blurb": "Thinks six moves ahead, usually about where the next pastry is."
    },
    {
      "id": "odette",
      "name": "Odette Marlow",
      "hair": "red",
      "hobby": "opera",
      "food": "pickles",
      "accessory": "green gloves",
      "blurb": "Makes an entrance even when leaving in a hurry."
    },
    {
      "id": "casper",
      "name": "Casper Dray",
      "hair": "silver",
      "hobby": "sailing",
      "food": "chillies",
      "accessory": "red scarf",
      "blurb": "Calm in a squall and calmer still with something fiery for lunch."
    },
    {
      "id": "mina",
      "name": "Mina Farrow",
      "hair": "black",
      "hobby": "opera",
      "food": "chillies",
      "accessory": "round glasses",
      "blurb": "Hums the overture while reading the small print."
    }
  ],
  "cities": [
    {
      "id": "lisbon",
      "name": "Lisbon",
      "country": "Portugal",
      "arrival": "Lisbon greets you with steep streets, rattling trams and a clockmaker's widow pointing at an empty velvet box.",
      "witnesses": [
        {
          "role": "money changer",
          "hours": 3,
          "says": "They warned me that price tags there look American, until you ask what you are paying in. Then they checked my sums twice. Trusting sort.",
          "kind": "place",
          "points": {
            "fact": 0,
            "out": [
              "addisababa"
            ]
          }
        },
        {
          "role": "pharmacist",
          "hours": 3,
          "says": "They wanted altitude sickness tablets. Said their next city sits more than two kilometres up.",
          "kind": "place",
          "points": {
            "fact": 1,
            "out": [
              "havana"
            ]
          }
        },
        {
          "role": "barber",
          "hours": 2,
          "says": "Lovely silver hair. I offered a trim and they fled, which I try not to take personally.",
          "kind": "person",
          "trait": "hair"
        }
      ],
      "flights": [
        {
          "to": "havana",
          "name": "Havana",
          "hours": 22,
          "facts": [
            "Pays in pesos, written with a $",
            "Barely above the sea, on a warm bay",
            "Known for taxis that are decades old"
          ],
          "wrongLine": "Havana fits the price tags with a dollar sign, but it sits low by the sea, nowhere near two kilometres up."
        },
        {
          "to": "mexicocity",
          "name": "Mexico City",
          "hours": 12,
          "facts": [
            "Pays in pesos, written with a $",
            "About 2,240 metres above the sea",
            "Known for taxis painted pink and white"
          ]
        },
        {
          "to": "addisababa",
          "name": "Addis Ababa",
          "hours": 20,
          "facts": [
            "Pays in birr, short form Br",
            "About 2,350 metres above the sea",
            "Known for taxis that are decades old"
          ],
          "wrongLine": "Addis Ababa fits the height, but its price tags are in birr, and nobody would take them for American ones."
        }
      ],
      "learned": [
        {
          "fact": "Mexico City lies at about 2,240 metres above sea level.",
          "url": "https://en.wikipedia.org/wiki/Mexico_City"
        },
        {
          "fact": "Mexico's currency is the Mexican peso. Its sign is the same $ that dollars use.",
          "url": "https://en.wikipedia.org/wiki/Mexican_peso"
        },
        {
          "fact": "Havana has a listed elevation of only about 59 metres.",
          "url": "https://en.wikipedia.org/wiki/Havana"
        },
        {
          "fact": "Cuba also uses a peso.",
          "url": "https://en.wikipedia.org/wiki/Cuban_peso"
        },
        {
          "fact": "Addis Ababa is at about 2,355 metres.",
          "url": "https://en.wikipedia.org/wiki/Addis_Ababa"
        },
        {
          "fact": "Ethiopia's currency is the birr.",
          "url": "https://en.wikipedia.org/wiki/Ethiopian_birr"
        }
      ]
    },
    {
      "id": "mexicocity",
      "name": "Mexico City",
      "country": "Mexico",
      "arrival": "Mexico City meets you with thin air, thick traffic and a corn vendor who has clearly seen something.",
      "witnesses": [
        {
          "role": "evening class teacher",
          "hours": 3,
          "says": "They wanted to learn only bonjour, merci and how to order lunch there without pointing. I managed two out of three.",
          "kind": "place",
          "points": {
            "fact": 0,
            "out": [
              "cartagena"
            ]
          }
        },
        {
          "role": "shoe repairer",
          "hours": 3,
          "says": "They asked for sturdy soles. Planned to walk the old city walls, which still ring the old town.",
          "kind": "place",
          "points": {
            "fact": 1,
            "out": [
              "montreal"
            ]
          }
        },
        {
          "role": "salsa stall owner",
          "hours": 3,
          "says": "They asked for my hottest chillies, ate them, and asked if I had any real ones.",
          "kind": "person",
          "trait": "food"
        }
      ],
      "flights": [
        {
          "to": "montreal",
          "name": "Montreal",
          "hours": 14,
          "facts": [
            "French is the everyday language",
            "Pulled down its ramparts some 200 years ago",
            "Its port is busy with container ships"
          ],
          "wrongLine": "Montreal fits the French, but its old city walls were torn down in the early 1800s."
        },
        {
          "to": "cartagena",
          "name": "Cartagena",
          "hours": 12,
          "facts": [
            "Spanish is the everyday language",
            "Stone ramparts still enclose the historic centre",
            "Its port is busy with container ships"
          ],
          "wrongLine": "Cartagena fits the city walls, but people there speak Spanish, and bonjour gets you no lunch."
        },
        {
          "to": "quebeccity",
          "name": "Quebec City",
          "hours": 9,
          "facts": [
            "French is the everyday language",
            "Stone ramparts still enclose the historic centre",
            "Its port is busy with grain, iron and fuel"
          ]
        }
      ],
      "learned": [
        {
          "fact": "About nine in ten Quebec City residents had French as their sole mother tongue in 2021.",
          "url": "https://en.wikipedia.org/wiki/Quebec_City"
        },
        {
          "fact": "Quebec City's ramparts still surround the old town.",
          "url": "https://en.wikipedia.org/wiki/Ramparts_of_Quebec_City"
        },
        {
          "fact": "Montreal's fortification walls were torn down between 1804 and 1817.",
          "url": "https://en.wikipedia.org/wiki/Ramparts_of_Montreal"
        },
        {
          "fact": "French is Montreal's official language.",
          "url": "https://en.wikipedia.org/wiki/Montreal"
        },
        {
          "fact": "Cartagena's historic centre is surrounded by defensive walls.",
          "url": "https://en.wikipedia.org/wiki/Cartagena,_Colombia"
        },
        {
          "fact": "Spanish is the official language of Colombia.",
          "url": "https://en.wikipedia.org/wiki/Colombia"
        }
      ]
    },
    {
      "id": "quebeccity",
      "name": "Quebec City",
      "country": "Canada",
      "arrival": "Quebec City welcomes you with crunchy snow, steep stairs and a doorman wearing three scarves and no expression.",
      "witnesses": [
        {
          "role": "bank teller",
          "hours": 3,
          "says": "They took out a pile of small notes and practised looking hurt at my first offer. For bargaining, they said. I do not set the exchange rate.",
          "kind": "place",
          "points": {
            "fact": 0,
            "out": [
              "toulouse"
            ]
          }
        },
        {
          "role": "paint shop clerk",
          "hours": 3,
          "says": "They wanted a coat to vanish against old red walls. Their next stop is nicknamed after that reddish colour.",
          "kind": "place",
          "points": {
            "fact": 1,
            "out": [
              "dubai"
            ]
          }
        },
        {
          "role": "tailor",
          "hours": 3,
          "says": "Red scarf, worn with great confidence. I suggested a warmer one and got a look.",
          "kind": "person",
          "trait": "accessory"
        }
      ],
      "flights": [
        {
          "to": "marrakech",
          "name": "Marrakech",
          "hours": 11,
          "facts": [
            "Traders fill the covered lanes of its souks",
            "Called the Ochre City, after its sandstone",
            "Electric buses serve part of the city"
          ]
        },
        {
          "to": "dubai",
          "name": "Dubai",
          "hours": 24,
          "facts": [
            "Spice and gold traders fill its souks",
            "Houses in its oldest quarter are beige",
            "Driverless metro trains run across the city"
          ],
          "wrongLine": "Dubai fits the bargaining in the souks, but its old quarter is sandy beige mud and coral stone, not red."
        },
        {
          "to": "toulouse",
          "name": "Toulouse",
          "hours": 16,
          "facts": [
            "Builds airliners in huge factories",
            "Called the Pink City, after its terracotta brick",
            "Driverless metro trains cross the city"
          ],
          "wrongLine": "Toulouse fits the reddish walls, being the Pink City of red-orange brick, but it builds airliners, and nobody haggles over those at a stall."
        }
      ],
      "learned": [
        {
          "fact": "Marrakech is nicknamed the Red City, after its red sandstone buildings.",
          "url": "https://en.wikipedia.org/wiki/Marrakesh"
        },
        {
          "fact": "The old town of Marrakech holds the largest traditional market in Morocco, with many covered souks.",
          "url": "https://en.wikipedia.org/wiki/Marrakesh"
        },
        {
          "fact": "Dubai has old souks on both sides of its creek, for gold, spices and cloth.",
          "url": "https://en.wikipedia.org/wiki/Dubai"
        },
        {
          "fact": "Traditional houses in Dubai's old Al Fahidi quarter are beige, built of mud and coral stone.",
          "url": "https://www.khaleejtimes.com/uae/al-fahidi-neighbourhood-the-old-hollywood-of-dubai"
        },
        {
          "fact": "Toulouse is called the Pink City for its red-orange brick.",
          "url": "https://en.wikipedia.org/wiki/Toulouse"
        }
      ]
    },
    {
      "id": "marrakech",
      "name": "Marrakech",
      "country": "Morocco",
      "arrival": "Marrakech hands you a glass of mint tea before you have even found your hat.",
      "witnesses": [
        {
          "role": "driving instructor",
          "hours": 3,
          "says": "They practised keeping to the left. In my car. On our roads. I have aged.",
          "kind": "place",
          "points": {
            "fact": 0,
            "out": [
              "athens"
            ]
          }
        },
        {
          "role": "swimwear seller",
          "hours": 3,
          "says": "They bought trunks and said the water there would be like a bath. Optimists buy the best trunks.",
          "kind": "place",
          "points": {
            "fact": 1,
            "out": [
              "edinburgh"
            ]
          }
        },
        {
          "role": "hat seller",
          "hours": 2,
          "says": "Their hair shone like a new silver coin. I sold them nothing, because they liked showing it off.",
          "kind": "person",
          "trait": "hair"
        }
      ],
      "flights": [
        {
          "to": "athens",
          "name": "Athens",
          "hours": 12,
          "facts": [
            "Steering wheels sit as in most of Europe",
            "A short ride from warm Aegean beaches",
            "An old fortress on a rocky hill overlooks the centre"
          ],
          "wrongLine": "Athens fits the warm swim, but traffic there keeps to the right."
        },
        {
          "to": "edinburgh",
          "name": "Edinburgh",
          "hours": 20,
          "facts": [
            "Steering wheels sit on the right side",
            "Its beach looks out on a chilly northern firth",
            "An old fortress on a rocky hill overlooks the centre"
          ],
          "wrongLine": "Edinburgh fits driving on the left, but its water is the Firth of Forth, and nobody ever called that a bath."
        },
        {
          "to": "valletta",
          "name": "Valletta",
          "hours": 5,
          "facts": [
            "Steering wheels sit on the right side",
            "A harbour in the warm Mediterranean",
            "A great church dome on the skyline overlooks the centre"
          ]
        }
      ],
      "learned": [
        {
          "fact": "Malta, whose capital is Valletta, drives on the left.",
          "url": "https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic"
        },
        {
          "fact": "Malta is an island country in the central Mediterranean, and Valletta is its capital.",
          "url": "https://en.wikipedia.org/wiki/Malta"
        },
        {
          "fact": "Athens is a coastal urban area in the Mediterranean.",
          "url": "https://en.wikipedia.org/wiki/Athens"
        },
        {
          "fact": "Motorists in Greece drive on the right.",
          "url": "https://www.rac.co.uk/drive/travel/country/greece/"
        },
        {
          "fact": "The United Kingdom, including Edinburgh, drives on the left.",
          "url": "https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic"
        },
        {
          "fact": "Edinburgh is bounded to the north by the Firth of Forth.",
          "url": "https://en.wikipedia.org/wiki/Edinburgh"
        }
      ]
    },
    {
      "id": "valletta",
      "name": "Valletta",
      "country": "Malta",
      "arrival": "Valletta glows honey gold as church bells ring and a cat on the quay looks at you as if you are late.",
      "witnesses": [
        {
          "role": "cafe owner",
          "hours": 3,
          "says": "You just missed them. They tipped chilli flakes on my cake and called it improved.",
          "kind": "person",
          "trait": "food"
        },
        {
          "role": "boat painter",
          "hours": 3,
          "says": "They're still nearby. Their coffee on that bench is warm, which is more than mine ever is.",
          "kind": "place"
        },
        {
          "role": "night porter",
          "hours": 3,
          "says": "Someone two doors down is snoring beside a ticking locked case. Whoever they are, they aren't worried.",
          "kind": "place"
        }
      ],
      "flights": [],
      "learned": []
    }
  ],
  "win": "The warrant sticks, and Casper Dray hands over the nightingale with a sailor's shrug. It sings at dawn, right on schedule.",
  "lose": "The trail goes cold and the thief sails off with the nightingale. Somewhere, very early, someone else is being woken by it.",
  "wrongWarrant": "You have arrested the wrong person, who would like that noted. The real thief waves politely from a departing boat."
};
