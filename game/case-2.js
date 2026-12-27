// Researched and written by nod. Flight hours rebalanced afterwards so the right flight does not stand out.
globalThis.CASE = {
  "title": "The Case of the Silent Nightingale",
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
          "says": "They asked what all their euros would fetch in pesos, then checked my sums twice. Trusting sort.",
          "kind": "place"
        },
        {
          "role": "pharmacist",
          "hours": 3,
          "says": "They wanted altitude sickness tablets. Said their next city sits more than two kilometres up.",
          "kind": "place"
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
          "hours": 20,
          "wrongLine": "Havana fits the pesos, but it sits low by the sea, nowhere near two kilometres up."
        },
        {
          "to": "mexicocity",
          "name": "Mexico City",
          "hours": 11
        },
        {
          "to": "addisababa",
          "name": "Addis Ababa",
          "hours": 24,
          "wrongLine": "Addis Ababa fits the height, but it spends birr, not pesos."
        }
      ],
      "learned": [
        {
          "fact": "Mexico City lies at about 2,240 metres above sea level.",
          "url": "https://en.wikipedia.org/wiki/Mexico_City"
        },
        {
          "fact": "Mexico's currency is the Mexican peso.",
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
          "role": "language tutor",
          "hours": 3,
          "says": "They booked a crash course in French. Wanted to order lunch there without pointing.",
          "kind": "place"
        },
        {
          "role": "shoe repairer",
          "hours": 3,
          "says": "They asked for sturdy soles. Planned to walk the old city walls, which still ring the old town.",
          "kind": "place"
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
          "hours": 12,
          "wrongLine": "Montreal fits the French, but its old city walls were torn down in the early 1800s."
        },
        {
          "to": "cartagena",
          "name": "Cartagena",
          "hours": 16,
          "wrongLine": "Cartagena fits the city walls, but people there speak Spanish, not French."
        },
        {
          "to": "quebeccity",
          "name": "Quebec City",
          "hours": 7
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
          "says": "They asked what their savings came to in dirhams. I had to look it up, which I resent.",
          "kind": "place"
        },
        {
          "role": "paint shop clerk",
          "hours": 3,
          "says": "They wanted a coat to vanish against old red walls. Their next stop is nicknamed after that reddish colour.",
          "kind": "place"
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
          "hours": 11
        },
        {
          "to": "dubai",
          "name": "Dubai",
          "hours": 24,
          "wrongLine": "Dubai fits the dirhams, but its old quarter is sandy beige mud and coral stone, not red."
        },
        {
          "to": "toulouse",
          "name": "Toulouse",
          "hours": 18,
          "wrongLine": "Toulouse fits the reddish walls, being the Pink City of red-orange brick, but it spends euros, not dirhams."
        }
      ],
      "learned": [
        {
          "fact": "Marrakech is nicknamed the Red City, after its red sandstone buildings.",
          "url": "https://en.wikipedia.org/wiki/Marrakesh"
        },
        {
          "fact": "Morocco's currency is the dirham.",
          "url": "https://en.wikipedia.org/wiki/Moroccan_dirham"
        },
        {
          "fact": "The United Arab Emirates, including Dubai, also uses a dirham.",
          "url": "https://en.wikipedia.org/wiki/United_Arab_Emirates_dirham"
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
          "kind": "place"
        },
        {
          "role": "swimwear seller",
          "hours": 3,
          "says": "They bought trunks and said they would be smelling the Mediterranean by supper. Optimists buy the best trunks.",
          "kind": "place"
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
          "wrongLine": "Athens fits the Mediterranean, but traffic there keeps to the right."
        },
        {
          "to": "edinburgh",
          "name": "Edinburgh",
          "hours": 12,
          "wrongLine": "Edinburgh fits driving on the left, but it looks onto the Firth of Forth, not the Mediterranean."
        },
        {
          "to": "valletta",
          "name": "Valletta",
          "hours": 7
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
