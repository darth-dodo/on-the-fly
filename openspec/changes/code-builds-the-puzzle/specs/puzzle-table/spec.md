# Spec Delta

## Purpose

How the route of a story is chosen from checked answers, so that it is fair before a word is written.

## ADDED Requirements

### Requirement: Code chooses the legs

Code SHALL choose the stops, the wrong routes and the facts behind the clues from a table of answers. Each wrong route SHALL share one clue's answer with the next stop, and SHALL have a different known answer to the other.

#### Scenario: An answer is missing
- **WHEN** the table does not say whether a place has a river
- **THEN** that place is never called wrong because of a river

#### Scenario: No four legs
- **WHEN** the table does not hold four fair legs
- **THEN** nod is told once which answers are missing

#### Scenario: Still no four legs
- **WHEN** nod has been asked once for the missing answers, and four fair legs still do not exist
- **THEN** the story is written without a table, as before this change

### Requirement: Every clue has one given fact

Code SHALL give the writer of a clue exactly one answer of the next stop. A clue SHALL be kept only if it fits the next stop and the wrong route with the same answer, and does not fit the other one.

#### Scenario: One clue fails
- **WHEN** one clue of a leg fails and the other one passes
- **THEN** only the failed one is written again

#### Scenario: Three tries fail
- **WHEN** a clue has failed three times
- **THEN** code chooses another fact or another wrong route from the table

### Requirement: Every answer has a source

An answer SHALL count as known only when a page that code opened contains the quote given for it.

#### Scenario: The quote is not on the page
- **WHEN** the page does not contain the quote
- **THEN** the answer counts as not known

### Requirement: A mistake found by a person becomes a check

A kind of mistake that a person finds in a story SHALL get an issue and, where code can see it, a rule with a test.

#### Scenario: Routes named after airports
- **WHEN** a wrong route is called "Riverton Airport"
- **THEN** the draft is refused
