# postcard-gallery Specification

## Purpose

The postcards a player earned stay with them, and the ones they have not earned give no route away.

## Requirements

### Requirement: One gallery for all mysteries

The site SHALL show at `/postcards` a row for each mystery with a finished chase, and below them one shelf, "Still to collect", with the other mysteries of "All mysteries", each with the postcard of its first place for everyone.

#### Scenario: A first visit
- **WHEN** a visitor who has never played opens the gallery
- **THEN** the shelf shows for each mystery the postcard of its first place and its title, which is a link to play it

#### Scenario: A link from when they were called posters
- **WHEN** somebody opens `/posters`
- **THEN** the gallery opens at `/postcards`

### Requirement: The gallery folds and can be searched

Each row and the shelf SHALL fold, and the gallery SHALL have a search, a place menu and, once a row is complete, the button "Some missing". None of it is saved or sent.

#### Scenario: A search for a place
- **WHEN** a player types a place they have reached
- **THEN** only the postcards with that name stay, also from groups they had closed

#### Scenario: A search for a place that was not reached
- **WHEN** a player types a place of a mystery that they have not reached
- **THEN** the page does not show that mystery

#### Scenario: Some missing
- **WHEN** a player presses "Some missing"
- **THEN** the rows with all their postcards are hidden

### Requirement: Postcards are earned by playing

The gallery SHALL show the postcards of the places reached, and Flynn's line, once a chase has ended in this browser, whatever the ending was.

#### Scenario: Given up at the third stop
- **WHEN** a player gives up at the third stop and opens the gallery
- **THEN** that mystery shows three postcards and Flynn's line, and says "2 missing" with a link to play it

#### Scenario: A shorter chase later
- **WHEN** a player who has all five postcards of a mystery plays it again and gives up at the first stop
- **THEN** all five stay

#### Scenario: Solved before the gallery existed
- **WHEN** the browser has a rank for a mystery and nothing saved about its postcards
- **THEN** the gallery shows all five

#### Scenario: Leaving a chase
- **WHEN** a player closes the page in the middle of a chase
- **THEN** that chase adds no postcard

### Requirement: The gallery gives nothing away

The gallery SHALL NOT name or picture a place that this browser has not reached, except the first of each mystery, and SHALL NOT name a thief.

#### Scenario: Missing postcards
- **WHEN** a mystery has postcards that were not earned
- **THEN** only their number is shown, and no text, picture, file name or description on the page tells a place

### Requirement: A postcard can be taken home from the gallery

The gallery SHALL offer to download or share each postcard it shows, as the same file the ending gives.

#### Scenario: One postcard
- **WHEN** a player opens a postcard in the gallery and chooses "Download" or "Share"
- **THEN** they get the same postcard as on the ending

#### Scenario: A picture that cannot be loaded
- **WHEN** the picture of a postcard is missing
- **THEN** that postcard is left out and the rest of the gallery works

### Requirement: The gallery stays in the browser

The game SHALL keep the reached places only in this browser, SHALL send nothing about them, and SHALL say so on the privacy page.

#### Scenario: Storage is blocked
- **WHEN** the browser does not let the page save anything
- **THEN** the gallery shows what was reached since the page was opened, and nothing fails

#### Scenario: Offline
- **WHEN** the game runs from the downloaded file
- **THEN** the gallery works with the mysteries in that file

### Requirement: The gallery is reached between chases

The game SHALL link to the gallery from "All mysteries" and from the ending, and SHALL NOT link to it during a chase.

#### Scenario: After an ending
- **WHEN** an ending shows "Your postcards"
- **THEN** a link below them leads to the gallery
