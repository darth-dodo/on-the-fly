# suspect-pages Specification

## Purpose

Players can meet the people of the game outside a case, without learning who did it.

## Requirements

### Requirement: Every suspect can be met

The site SHALL list all suspects by name at `/suspects`, and SHALL give each a page of its own with their portrait, three expressions, hair, hobby, food, accessory, home and one line about them.

#### Scenario: Looking around
- **WHEN** a visitor opens `/suspects`
- **THEN** all 20 suspects are there with portrait and name, and each leads to their page

#### Scenario: A shared link
- **WHEN** somebody opens or shares `/ines`
- **THEN** the page of Ines Quill opens directly, and the link preview shows that name and portrait

#### Scenario: A traveller without a home city
- **WHEN** a suspect has no home city in the cast
- **THEN** the page says that they are at home anywhere in the world

### Requirement: A suspect leads to mysteries

The page of a suspect SHALL list, by title, the mysteries of "All mysteries" in which they are one of the five suspects.

#### Scenario: Choosing the next case
- **WHEN** a visitor chooses a mystery on the page of a suspect
- **THEN** the briefing of that mystery opens

#### Scenario: In no public mystery
- **WHEN** a suspect is in none of these mysteries
- **THEN** the page says so and links to ordering a case, without promising that this suspect will be in it

#### Scenario: A private case
- **WHEN** a suspect is in a private case that this browser does not list
- **THEN** nothing on the page or in the answer of the server shows that the case exists

### Requirement: The pages never give away a thief

The suspect pages SHALL NOT say or hint who the thief of any mystery is or how often somebody was one, also not after this browser has solved it.

#### Scenario: Another thief
- **WHEN** the thief of a mystery is swapped for another of its five suspects
- **THEN** the list and the pages of all five stay exactly the same

#### Scenario: After solving
- **WHEN** a player has solved a mystery and opens the page of its thief
- **THEN** the page may show that the mystery is solved, on the pages of all five alike, and not who did it

### Requirement: The pages work for everyone

The suspect pages SHALL assume nobody's gender, and SHALL work by keyboard, with a screen reader, without sideways scrolling at 390 px, and in light and dark.

#### Scenario: With a screen reader
- **WHEN** a screen reader reads the page of a suspect
- **THEN** the name is the heading, the traits are read with their labels, and the pictures are described without a gender

### Requirement: A chase is not interrupted

The game SHALL NOT link to the suspect pages between the start of a chase and its ending.

#### Scenario: At a stop
- **WHEN** a player is at a stop or in the suspect files
- **THEN** no link there leaves the chase for a suspect page

#### Scenario: Offline
- **WHEN** the game runs from the downloaded file
- **THEN** the list and the pages open without the expressions, and nothing is asked of a server
