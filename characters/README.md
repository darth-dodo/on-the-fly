# Characters

Flynn, Vesper and the 22 suspects as character sheets, for videos, posts and new pictures. The site shows only the three faces of each suspect, `game/assets/faces-<id>.jpg`. After a change to a sheet, cut the pictures again and look at them. The same command cuts six poses of Flynn, `game/assets/flynn-<pose>.jpg`, for its page, its notes in a first chase and the phone, the icon for the home screen, `game/assets/home-icon.jpg`, and six poses of Vesper, `game/assets/vesper-<pose>.jpg`:

```sh
uv run --with pillow --with numpy python characters/faces.py
python3 game/make_art.py --webp   # the smaller copies that the game shows
```

## Draw a new picture

Always start from the sheet. Words alone give a different face every time.

```sh
python3 characters/draw.py waving.png "Flynn waves goodbye to a red train at sunset" flynn
python3 characters/draw.py chase.png "Omkar runs past Flynn in a station hall" flynn omkar
```

One picture costs about one US cent and counts towards the $5 cap in `game/make_art.py`. Every checkout counts for itself, so draw in one place, and one picture at a time. Look at the result next to the sheet before you use it.

## Rules

- Colours: navy, brick red, mustard, cream and muted teal, from `docs/DESIGN.md`. Only the gloves are bright green, and only Flynn's coat and hat are black.
- Hair and accessory are clues in the game. Never change them, and change `game/cast.py` first if you must.
- No words, logos or flags in a picture, and nobody who resembles a real person.
- Never show a suspect as the thief of a case that people can still play.

## Flynn

<img src="flynn.jpg" width="640" alt="Flynn from the front, the side and the back, and in six poses">

- **Who:** the detective of the game, an android and our own character. Always "Flynn", and "it", because it is an android. nod is the AI agent that writes the cases. n8n makes it, so we thank it by name and do not draw it.
- **Talks:** confident, sharp and dry. More in [DESIGN.md](../docs/DESIGN.md#the-idea).
- **Looks:** a kind, lean mustard face with warm brown eyes, one eyebrow a little raised and an easy smile. Short dark hair that shows under the hat.
- **Always wears:** a black fedora with a brick red band, a black trench coat with grey lapels and the collar up, a mustard belt buckle, a cream shirt, a thin brick red tie, dark trousers and brick red shoes.
- **Almost human:** only a fine seam in front of one ear and a line around the neck show that it is an android. Keep them in every picture. It never wears what a suspect is known by: a scarf, a bow tie, round glasses or green gloves.
- **Poses:** typing, thinking, reading, on the phone, tired, waving. Frowning, when Vesper is faster, is a picture of its own, `flynn-frown.jpg`.
- **The drawing:** made with Muse, like the suspects. The mouth of the thinking and the reading pose was added by hand, because the model left it out. A new sheet has 1952 x 1296 pixels. After a change, set where each pose begins in `faces.py` and cut the poses.

## Vesper

<img src="vesper.jpg" width="640" alt="Vesper from the front, the side and the back, and in six poses">

- **Who:** the buyer in Vesper mode, and Flynn's rival. An android of our own, too. Glamorous, amused and always a step ahead, but never cruel, and no vampire. Write "Vesper" instead of a pronoun.
- **Looks:** a smooth cream face, dark navy eyes, one eyebrow raised and half a smile, brick red lips and nails. A navy bob with one cream streak on Vesper's own left.
- **Always wears:** a navy coat with a tall collar, mustard lining and a belt, a mustard star with four points, navy trousers and brick red shoes. No hat, and never what a suspect is known by. A red hat with a red coat would look like somebody else's character.
- **Almost human:** a fine seam in front of one ear and a line around the neck, as with Flynn.
- **Poses:** with an envelope, a finger on the lips (a warned witness), with a pocket watch (an earlier meeting), with a cut telephone cord (no call), laughing (caught), waving goodbye (got away). Frowning, when somebody beats a move, is a picture of its own, `vesper-frown.jpg`.
- **The drawing:** made with Muse from the first portrait, `game/assets/vesper.jpg`. The sheet is put together from two drawings: the cord and the goodbye come from the first. The eyes with the watch and the cord were painted over by hand, because the model drew two pupils in one eye. In every picture the upper lid ends in one slim line, painted by hand: a tuft of lashes there, in the same navy as the pupil, looks like a second pupil when the picture is small. Keep it that way in a new picture. The poses are cut by `faces.py`.

## The suspects

Every sheet shows the front, the side, the back and three faces: smiling, surprised and annoyed. Look at each pupil up close: one of Wilma's was ragged and is painted over by hand. `prompts.json` has the exact words behind each sheet.

### Ines Quill

<img src="ines.jpg" width="640" alt="Ines Quill from the front, the side and the back, with three faces">

Plans nine moves ahead and never leaves a fingerprint.

- **Sheet:** `ines`
- **Home:** anywhere in the world
- **Hair:** silver
- **Always wears:** green gloves
- **Likes:** chess and pickles

### Bruno Vantage

<img src="bruno.jpg" width="640" alt="Bruno Vantage from the front, the side and the back, with three faces">

Charming, patient, and usually covered in crumbs.

- **Sheet:** `bruno`
- **Home:** anywhere in the world
- **Hair:** black
- **Always wears:** red scarf
- **Likes:** chess and pastries

### Odette Marlow

<img src="odette.jpg" width="640" alt="Odette Marlow from the front, the side and the back, with three faces">

Hums the overture on the way in and the finale on the way out.

- **Sheet:** `odette`
- **Home:** anywhere in the world
- **Hair:** red
- **Always wears:** green gloves
- **Likes:** opera and pickles

### Casper Dray

<img src="casper.jpg" width="640" alt="Casper Dray from the front, the side and the back, with three faces">

Knows every harbour and owes money in most of them.

- **Sheet:** `casper`
- **Home:** anywhere in the world
- **Hair:** silver
- **Always wears:** red scarf
- **Likes:** sailing and chillies

### Mina Farrow

<img src="mina.jpg" width="640" alt="Mina Farrow from the front, the side and the back, with three faces">

Reads the small print, then steals the document.

- **Sheet:** `mina`
- **Home:** anywhere in the world
- **Hair:** black
- **Always wears:** round glasses
- **Likes:** opera and chillies

### Perin Ghadiali

<img src="perin.jpg" width="640" alt="Perin Ghadiali from the front, the side and the back, with three faces">

Repairs clocks and is late for everything.

- **Sheet:** `perin`
- **Home:** Mumbai
- **Hair:** silver
- **Always wears:** round glasses
- **Likes:** sailing and pastries

### Omkar Velankar

<img src="omkar.jpg" width="640" alt="Omkar Velankar from the front, the side and the back, with three faces">

Once returned a stolen sofa because the stairs were hard work.

- **Sheet:** `omkar`
- **Home:** Mumbai
- **Hair:** black
- **Always wears:** bow tie
- **Likes:** opera and pastries

### Lourdes Rebello

<img src="lourdes.jpg" width="640" alt="Lourdes Rebello from the front, the side and the back, with three faces">

Apologises beautifully and has never once meant it.

- **Sheet:** `lourdes`
- **Home:** Mumbai
- **Hair:** red
- **Always wears:** bow tie
- **Likes:** sailing and popcorn

### Haroon Attarwala

<img src="haroon.jpg" width="640" alt="Haroon Attarwala from the front, the side and the back, with three faces">

Can name any hotel by the smell of its lobby.

- **Sheet:** `haroon`
- **Home:** Mumbai
- **Hair:** silver
- **Always wears:** red scarf
- **Likes:** opera and pastries

### Meenal Karkera

<img src="meenal.jpg" width="640" alt="Meenal Karkera from the front, the side and the back, with three faces">

Reads the terms and conditions for fun, then finds the gap in them.

- **Sheet:** `meenal`
- **Home:** Mumbai
- **Hair:** black
- **Always wears:** red scarf
- **Likes:** knitting and popcorn

### Wilma Kranich

<img src="wilma.jpg" width="640" alt="Wilma Kranich from the front, the side and the back, with three faces">

Has retired four times, twice from the same job.

- **Sheet:** `wilma`
- **Home:** Berlin
- **Hair:** silver
- **Always wears:** bow tie
- **Likes:** chess and chillies

### Deniz Taskiran

<img src="deniz.jpg" width="640" alt="Deniz Taskiran from the front, the side and the back, with three faces">

Borrows a pen and gives back a better one.

- **Sheet:** `deniz`
- **Home:** Berlin
- **Hair:** black
- **Always wears:** green gloves
- **Likes:** sailing and popcorn

### Linh Paschke

<img src="linh.jpg" width="640" alt="Linh Paschke from the front, the side and the back, with three faces">

Answers every question with a slightly better question.

- **Sheet:** `linh`
- **Home:** Berlin
- **Hair:** blond
- **Always wears:** bow tie
- **Likes:** sailing and pastries

### Kojo Reinke

<img src="kojo.jpg" width="640" alt="Kojo Reinke from the front, the side and the back, with three faces">

Drops a stitch only when telling the truth.

- **Sheet:** `kojo`
- **Home:** Berlin
- **Hair:** black
- **Always wears:** round glasses
- **Likes:** knitting and pastries

### Jagoda Wilk

<img src="jagoda.jpg" width="640" alt="Jagoda Wilk from the front, the side and the back, with three faces">

Laughs at every joke one second before it ends.

- **Sheet:** `jagoda`
- **Home:** Berlin
- **Hair:** red
- **Always wears:** green gloves
- **Likes:** knitting and chillies

### Ifeoma Duru

<img src="ifeoma.jpg" width="640" alt="Ifeoma Duru from the front, the side and the back, with three faces">

Never raises a voice, only an eyebrow.

- **Sheet:** `ifeoma`
- **Home:** anywhere in the world
- **Hair:** blond
- **Always wears:** bow tie
- **Likes:** knitting and pickles

### Evaristo Luz

<img src="evaristo.jpg" width="640" alt="Evaristo Luz from the front, the side and the back, with three faces">

Has given the same farewell speech in nine cities.

- **Sheet:** `evaristo`
- **Home:** anywhere in the world
- **Hair:** silver
- **Always wears:** bow tie
- **Likes:** knitting and popcorn

### Nabil Fanous

<img src="nabil.jpg" width="640" alt="Nabil Fanous from the front, the side and the back, with three faces">

Always has an alibi, and often a spare.

- **Sheet:** `nabil`
- **Home:** anywhere in the world
- **Hair:** blond
- **Always wears:** round glasses
- **Likes:** chess and popcorn

### Fenella Moss

<img src="fenella.jpg" width="640" alt="Fenella Moss from the front, the side and the back, with three faces">

Brings a cake to every meeting and leaves with the minutes.

- **Sheet:** `fenella`
- **Home:** anywhere in the world
- **Hair:** blond
- **Always wears:** round glasses
- **Likes:** opera and pickles

### Anton Kask

<img src="anton.jpg" width="640" alt="Anton Kask from the front, the side and the back, with three faces">

Speaks six languages and says nothing in all of them.

- **Sheet:** `anton`
- **Home:** anywhere in the world
- **Hair:** red
- **Always wears:** round glasses
- **Likes:** opera and popcorn

### Bhavesh Kapasi

<img src="bhavesh.jpg" width="640" alt="Bhavesh Kapasi from the front, the side and the back, with three faces">

Offers you a discount on your own umbrella.

- **Sheet:** `bhavesh`
- **Home:** Mumbai
- **Hair:** blond
- **Always wears:** red scarf
- **Likes:** chess and pickles

### Revathi Natarajan

<img src="revathi.jpg" width="640" alt="Revathi Natarajan from the front, the side and the back, with three faces">

Always leaves before the applause, and never by the door.

- **Sheet:** `revathi`
- **Home:** Mumbai
- **Hair:** black
- **Always wears:** green gloves
- **Likes:** opera and popcorn
