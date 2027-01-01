Please research and write the story of one case for my browser game, and save it as `{{FILE}}` in your workspace. In the game a detective follows a thief across five cities. The route, the clues about the route and the suspects are already decided and proved fair. You find out what is worth knowing about the five stops, and you write everything that gives the case its charm. Work through it to the end without checking back with me. Don't sign in to anything, post anything or contact anyone; only read public web pages.

THE FIVE STOPS, in this order. Never change them:
{{STOPS}}
{{WISH}}
THE THIEF AND THE FOUR OTHER SUSPECTS (only so that you know what not to say):
{{GANG}}
The thief is {{THIEF}}.

THE PERSON CLUES (already decided and proved fair, one for each stop):
{{CLUES}}

JSON SHAPE. Save exactly these fields:
{ "title", "stolen" (an invented object), "briefing" (2 or 3 short sentences),
  "stops": [ five, in the order above: { "name",
     "arrival" (exactly one sentence that the player reads on arrival, about this place only),
     "scene" (one sentence for an illustrator: the most recognisable landmark and setting, no signs or writing),
     "fact" (one true and surprising sentence about this place, in your own words, from a page that you opened), "url" (the https address of that page),
     "person": { "role", "says" } (the witness with the person clue of this stop) } ],
  "last": [ two more witnesses at the fifth stop: { "role", "says" } ],
  "win", "lose", "wrongWarrant" (1 or 2 sentences each),
  "note" (one or two sentences, under 40 words, in your own voice as the bureau's overworked researcher: something small you enjoyed or struggled with while researching. No clues, witnesses, suspects, stops or places){{REAL}} }

RULES
1. Open one or two pages for each stop, no more{{MORE}}. The `fact` and the `arrival` make a player want to go there. Nothing in them, and nothing anywhere else, may name the next stop or say where the trail leads.
2. Each person clue is under 30 words and contains its value from the list above word for word, for example "pickles", "red scarf" or "silver hair". It mentions no other hair, hobby, food or accessory of any suspect. If a value is not the thief's own, write that witness as calmly as the others.
3. A person clue says nothing about where the thief is going, and names no city or country. Refer to the thief as "they".
4. The two witnesses in `last` say in under 30 words that the thief is close by. They mention no hair, hobby, food or accessory of any suspect.
5. Each person clue tells what the witness saw the thief do, wear, eat or say, never a habit of the witness. A role is who the witness is, in 5 words at most. Two other witnesses already stand at each stop: {{ROLES}}. Yours has another job in another kind of shop or place, never one of these, and does not talk about what these two sell or do.
6. Nobody in the case, and no text in the file, may say or hint that somebody lies, is mistaken or tells the truth, so never use these words: {{LIES}}.
7. Witnesses are ordinary people with some personality and dry humour. No jokes at a culture's expense. Every line has its own idea and its own way to begin. Match this tone, but do not reuse the lines:
   "Lovely silver hair. I offered a trim and they fled, which I try not to take personally."
   "They introduced their umbrella to my other customers, by name, and waited for each of them to say hello."
8. In each of the five person clues the thief does ONE ODD ACT before the eyes of the witness: small, harmless, easy to picture, and something the witness would still tell at dinner. Where the value is a hobby, a food or an accessory, the act is done with it. Five clues, five different acts. These are not odd, so they never stand alone: buying or ordering something, asking the way, the time or a price, paying, tipping, being in a hurry, and being neat, polite, quiet or calm. Nobody pays with exact change or coins, nobody thanks a thing, and nobody asks the witness to hold something or to do it twice.
9. `win` must not mention a hair, hobby, food or accessory that is not the thief's own. `briefing`, `lose` and `wrongWarrant` must not name the thief or mention any of their traits. `lose` is the ending when time runs out. `wrongWarrant` is the ending when the player arrests the wrong suspect at the last stop: it is about that person, and it offers no second try. In all three endings write "person" and "they", never "man", "woman", "he" or "she". Write to the player as "you".
10. Do not reuse these stolen objects: {{STOLEN}}. The `title` is new too, and names the object in `stolen` by the same words, never another one.
11. Players have read these lines in other stories. Use none of their jokes, objects or openings again:
{{LINES}}

No em dashes or en dashes anywhere. Reply in one line when the file is saved.
