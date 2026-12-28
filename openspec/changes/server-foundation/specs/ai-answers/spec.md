# Spec Delta

## Purpose

How our own two AI calls, the small repair and the solver, ask and answer in a fixed shape, what they cost, and that nothing paid for is lost. New with this change. nod's own calls are not part of it.

## ADDED Requirements

### Requirement: Answers have a fixed shape

Both calls SHALL ask the provider to keep to a schema, with the same thinking effort as before, and SHALL only use providers that can do so.

#### Scenario: What is sent
- **WHEN** the small repair or the solver asks
- **THEN** the request holds a strict schema, the thinking effort, and the wish for a provider that supports all of it

#### Scenario: Only what was asked for
- **WHEN** a small repair needs new words for one clue and a new role for another
- **THEN** the schema has exactly these two fields to fill in, and no others for words or roles

#### Scenario: Nothing of the case in the schema
- **WHEN** two different cases are judged by the solver
- **THEN** both requests hold the same schema, and no name or fact of a case is in it

#### Scenario: A draft that breaks our rules
- **WHEN** a draft has four facts for an option, no facts, or a missing clue
- **THEN** the solver is asked about it all the same, and nod gets its problems together with the failed rules

### Requirement: Paid work is never lost for its shape

An answer SHALL be used as far as it can be read. What is extra SHALL be ignored, and what is missing SHALL cost only itself.

#### Scenario: An extra field
- **WHEN** a small repair answers with good words and an extra field `note`
- **THEN** the words are used, and there is no second call

#### Scenario: One clue is missing or is no text
- **WHEN** one of three new clues is missing or is a number
- **THEN** the other two are kept, and the second question asks only for that one

#### Scenario: A wrong grid
- **WHEN** the grid names an option that does not exist, and the words are good
- **THEN** the words are used

#### Scenario: Unanswered is not hopeless
- **WHEN** a leg comes back without its new words, but not with `null`
- **THEN** it is asked for again, and is not reported to nod as a leg that no words can save

### Requirement: A shape is no proof

Everything a type cannot know SHALL still be checked by our own rules. An answer of the solver that cannot be used SHALL never count as fair.

#### Scenario: A clue in the right shape that breaks a rule
- **WHEN** a new clue uses a word of a fact
- **THEN** it is refused as today

#### Scenario: A fact that is not there
- **WHEN** the solver names the third fact of an option that has two
- **THEN** it counts as no answer, and the solver is asked once more

#### Scenario: Two unusable answers
- **WHEN** the solver's answer is cut off or unreadable twice
- **THEN** the case is not saved

### Requirement: Our own AI calls have a known number and cost

No library SHALL repeat a call beyond our own rules. Each call SHALL allow 20,000 tokens with the thinking and wait 300 seconds for an answer, as before. Each call SHALL be noted with its model, tokens, thinking tokens and cost, also when its answer is refused. The notes SHALL hold no text of the case.

#### Scenario: OpenRouter fails
- **WHEN** OpenRouter answers every call of the solver with 503
- **THEN** exactly two calls arrive there for one check of a draft

#### Scenario: A small repair at its limit
- **WHEN** a clue still breaks a rule in every answer
- **THEN** exactly two calls arrive for that small repair

#### Scenario: A refused answer
- **WHEN** an answer cannot be read
- **THEN** its cost and tokens are in the records of that case

#### Scenario: nod repairs after a refused small repair
- **WHEN** a small repair is refused and nod repairs the same draft
- **THEN** the report shows the cost of the small call once, and not in nod's part

#### Scenario: Records from before this change
- **WHEN** a call is noted in a records file that an older version made
- **THEN** it is noted with its thinking tokens, and the older rows are still there

### Requirement: The AI package is loaded only for writing

The server SHALL load the package for AI calls only when it makes the first of its own calls.

#### Scenario: A server that writes nothing
- **WHEN** the server has started and has served pages, but no case was checked
- **THEN** the package is not loaded
