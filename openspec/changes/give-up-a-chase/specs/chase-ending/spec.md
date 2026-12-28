# Spec Delta

## Purpose

How a chase ends, what the player takes home from it, and what stays secret so that the case can be played again.

## ADDED Requirements

### Requirement: A chase can be given up at every stop

The game SHALL offer to give up the chase at every stop, the first and the last included, and SHALL ask once before it ends the chase.

#### Scenario: Giving up
- **WHEN** a player chooses "Give up the chase" and confirms it
- **THEN** the chase ends with an ending of its own, and no hours are added

#### Scenario: A wrong tap
- **WHEN** a player chooses "Give up the chase" and then "Keep chasing", or presses Escape
- **THEN** the chase goes on with the same stop, notes, warrant and time, and the focus is back on the button

#### Scenario: By keyboard and with a screen reader
- **WHEN** the question opens
- **THEN** the focus moves to it, its safe answer comes first, and its text says that the thief gets away and the posters stay

### Requirement: Giving up shows what was earned

The ending SHALL show the posters of the places the player reached, their route, and the facts of the legs they solved.

#### Scenario: At the third stop
- **WHEN** a player gives up at the third stop
- **THEN** there are three posters to download or share, the route so far, and the facts behind the clues of the first two stops

#### Scenario: At the first stop
- **WHEN** a player gives up at the first stop
- **THEN** there is one poster, and the ending says how facts are unlocked

### Requirement: Giving up keeps the case playable

The ending SHALL NOT name the thief, the liar, the next stop or any later stop, and SHALL NOT give or change a rank.

#### Scenario: Nothing is given away
- **WHEN** a player gives up
- **THEN** no text, picture, poster or shared message on the ending names the thief, says who lied, or names a stop that was not reached

#### Scenario: A rank from before
- **WHEN** a player with a best rank for the case gives up
- **THEN** the best rank stays as it was

#### Scenario: Going on from there
- **WHEN** the ending is shown
- **THEN** "Play again" comes first, as after the other lost chases, and the next case can be chosen

### Requirement: A given up chase is counted as an ending

The game SHALL count it once in the totals for the case and day, with nothing about the player, and SHALL work without a connection.

#### Scenario: In the totals
- **WHEN** a chase is given up
- **THEN** the total "gaveUp" of that case and day goes up by one, and won, wrong arrest and out of time do not

#### Scenario: Offline
- **WHEN** a chase is given up offline or in the downloaded file
- **THEN** the same ending and posters appear, and nothing is sent

#### Scenario: In the story stats
- **WHEN** the owner opens the story stats
- **THEN** given up chases are shown apart from those without an ending
