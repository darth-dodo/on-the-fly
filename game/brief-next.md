Please research and write one case for my browser game, and save it as `{{FILE}}` in your workspace. In the game a detective follows a thief across five cities by working out clues. You choose the stolen object (an invented one is fine) and the five cities. Work through it to the end without checking back with me. Don't sign in to anything, post anything or contact anyone; only read public web pages.

THE THIEF IS: {{THIEF}}

THE PERSON CLUES (already decided and proved fair, so copy trait and value exactly):
{{CLUES}}
{{THEME}}
{{WISH}}

Every place appears only once in this case, as a stop or as a decoy. Places from other cases may come back.
DO NOT REUSE these stolen objects: {{STOLEN}}.

THE GANG (for your clues only. The game adds them to the file itself, so leave `suspects` out)
{{GANG}}

JSON SHAPE
{ "grid": [ four, one for each leg. Fill in all four before you write any other word of the case, and follow clue rule 2:
     { "next" (the next stop), "clues": [the fact behind clue 1, the fact behind clue 2],
       "options": 3 of { "name", "fits" (the next stop: [1, 2]. Decoy A: [1]. Decoy B: [2]), "misses" (decoys only: what its page says that makes the other clue wrong there in real life, not only on the board) } }.
     If a decoy does not fit exactly one clue, or you cannot say from its page why the other one is wrong there, take another place and fill in its row again. The game takes the grid out, so no player sees it ],
  "title", "stolen", "briefing" (2 or 3 short sentences), "startHour": 9, "startDay": "Tuesday", "hoursAllowed": 128, "thief": suspect id,
  "cities": [ five, in route order: { "id" (lowercase letters only. It also names the picture, which every case with this id shares, so if another well-known place has the same name, add the country: cordobaargentina), "name", "country", "arrival" (exactly one sentence about this place only, never about the next stop or where the trail leads),
     "scene" (one sentence for an illustrator: the city's most recognisable landmark and setting, no signs or writing),
     "witnesses": exactly 3 of { "role", "hours" (2 to 4), "says" (under 30 words), "kind": "place" or "person", "trait" (person clues only: hair, hobby, food or accessory) },
     "flights": 3 of { "to" (city id),"name","country","hours" (rough real flight time, whole hours),"facts": [exactly 3 strings, 10 words at most each],"wrongLine" (decoys only) }, empty list for city 5,
     "learned": [{ "fact","url" }] } ],
  "win", "lose", "wrongWarrant" (1 or 2 sentences each),
  "note" (one or two sentences, under 40 words, in your own voice as the bureau's overworked researcher: something small you enjoyed or struggled with while researching. It is only about your research, never about the puzzle: no clues, witnesses, suspects or decoys. It must not name or hint at the thief, any stop or any route option) }

CLUE RULES
1. Cities 1 to 4 each have two `place` clues about the NEXT city and one `person` clue about the thief. City 5 has three witnesses who say the thief is close by: one `person` clue and two that say nothing about the thief's looks or tastes, with `kind` set to "place".
2. THE GUIDEBOOK. The player has never been to any of these places and knows nothing about them. Next to each flight they read its `facts`, and nothing else on the screen helps. So start every leg here, before you write a clue:
   - Pick three questions that all three options answer. Each option gets one fact per question, in the same order: short, plain, true, 10 words at most. On each question another option is the odd one out and the other two give nearly the same answer, so the facts alone never show which stop is right:
     "What does it lie on?" Right stop: a river. Decoy A: a river. Decoy B: a dry plain with no river.
     "How high is it?" Right stop: 2,400 metres up. Decoy A: at sea level. Decoy B: 2,300 metres up.
     "Which animal lives there in the wild?" Right stop: penguins. Decoy A: camels. Decoy B: camels.
   - The third question has no clue, and no answer to it may fit one. Ask a different third question on each leg.
   - Never give two options the same fact word for word. Word all three pairs about equally alike, or the pair that looks most alike shows the two decoys: "Wild camels live there" and "Camels roam there in the wild".
   - Then write one clue for each of the first two questions. It leads to the fact by everyday reasoning, never by copying: the clue, its role included, shares no telling word with any fact or name on that leg.
     Fact "Wild penguins nest on its shore": good clue "They asked who goes first when a small bird in a dinner jacket waddles across the road." Bad clue "They asked for the penguins on the shore."
     Fact "Pays in euros": good clue "The coins from Paris and Rome would do there too, they said."
   - Check the grid. Both clues together fit exactly one option, and each decoy fits exactly ONE clue. So choose a decoy first for what it shares with the next stop: Decoy A gives the same answer to the first question, Decoy B to the second. A decoy that fits neither clue is as wrong as one that fits both: take another place.
   - Then check what it lacks. That must be true in the world, not only on your list, because a player may know the place. Its page says the opposite, and so does one of its `facts`:
     Clues "a river" and "thin mountain air": good decoy, a river town at sea level. Bad decoy, a mountain town whose river you just did not mention. Bad decoy, a beach town without a river: it shares nothing.
     Clue "a famous night market": bad decoy, any city that has one too. Clues that fit most cities, such as good food, a market or old temples, need a more definite fact.
   - Whatever only locals or experts know solves nothing: no line numbers, district names or opening years. What used to be there, such as an old city gate, is fine only if one of the `facts` says it.
   - A clue leaves the player with something worth telling a friend: history, nature, food, customs, inventions, famous people. Nothing about time zones, no clue and no fact: nobody wants to work out what time it is somewhere else. Nothing about which trams, metro, buses or train lines run there either, and no bare number such as a height or how many people live there, unless a story makes it worth telling.
3. Never name the next city, its country, its people or any flight option in a clue, and don't mention its most famous landmark.
4. Each place clue must point to a definite fact that is true of the next stop. A question such as "which district is it in?" says nothing and is not a clue. Clues should be things a curious adult can reason about: food, money, nature, animals, customs, history, inventions, crafts, famous people, sport, weather. Use each kind of fact only once in the whole case: if one leg uses the official language, no other leg may. Never use the same decoy city twice.
5. Each city has exactly one person clue. It must contain the value from the list above word for word (for example "pickles", "red scarf" or "silver hair"), and no other hair, hobby, food or accessory from the gang table. No other witness may mention any of those, and a person clue says nothing about where the thief is going. If a value is not the thief's own, write that witness as calmly as the others. Nobody in the case, and no text in the file, may say or hint that somebody lies, is mistaken or tells the truth, so never use these words anywhere in the file: {{LIES}}. "Lying on a beach" is fine. Refer to the thief as "they".
6. Witnesses are ordinary people with some personality and dry humour. They report what the thief said, bought or did, which lets the player work out the place. They never recite a fact about it. No jokes at a culture's expense. Match this tone, but do not reuse these lines:
   "They wanted altitude sickness tablets. Said their next city sits more than two kilometres up."
   "They practised keeping to the left. In my car. On our roads. I have aged."
   "Lovely silver hair. I offered a trim and they fled, which I try not to take personally."
7. Every place clue must rest on a fact you confirmed on a page you actually opened. Put that fact, in your own words, and that page's https URL in `learned` for the city where the clue is given. Check the `facts` of the decoys on real pages too.
8. A `wrongLine` is one or two sentences that say which clue fitted and which one did not, by the facts on the screen. If you would have to write that neither fitted, or both, the decoy is wrong: replace it before you save.

9. `win` must not mention a hair, hobby, food or accessory that is not the thief's own. `briefing`, `lose` and `wrongWarrant` must not name the thief or mention any of their traits. `wrongWarrant` is the ending when the player arrests the wrong suspect at the last stop: it is about that person, never about a route or a clue. It can be any of the other four, so write "person" and "they", never "man", "woman", "he" or "she", in all three endings. After it the game is over, so it offers no second try. Write to the player as "you".

{{LESSONS}}
No em dashes or en dashes anywhere. Reply in one line when the file is saved.
