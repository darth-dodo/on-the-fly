# Spec Delta

## Purpose

How an order becomes a case: the queue and its limits, restarts, repairs, and what never counts as fair. It describes today's server and must hold for the new one.

## ADDED Requirements

### Requirement: Three cases at a time, the rest wait in order

The server SHALL write at most three cases at once, keep at most ten waiting, and accept at most 30 orders a day, counted in UTC.

#### Scenario: The fourth order
- **WHEN** three cases are being written and another order arrives
- **THEN** it waits, and its state says how many are ahead

#### Scenario: The queue is full
- **WHEN** three are being written and ten are waiting
- **THEN** the next order gets 409, and nothing is saved

#### Scenario: Two clicks for the last place
- **WHEN** many orders arrive at the same moment for one free place
- **THEN** exactly one is accepted

#### Scenario: The limit of the day survives a restart
- **WHEN** 30 orders were accepted today and the server restarts
- **THEN** the next order gets 429 with the time when orders are possible again

### Requirement: No order that cannot be paid

The server SHALL refuse an order when the AI credit cannot pay for a case. When nobody can tell, it SHALL accept it.

#### Scenario: Out of credit
- **WHEN** OpenRouter reports less than one case costs
- **THEN** the order gets 503 and says so, and finished cases stay playable

#### Scenario: The credit cannot be read
- **WHEN** OpenRouter does not answer the question about the credit
- **THEN** the order is accepted

#### Scenario: The credit runs out while a case waits
- **WHEN** a waiting case gets its turn and the credit is gone
- **THEN** it fails with that reason, and nod gets no message

### Requirement: A restart loses no case

Every change of the queue SHALL be saved at once. After a restart, also one from the old to the new server or back, running and waiting cases SHALL go on in their order with the same choices and the same plan.

#### Scenario: Restart while nod writes
- **WHEN** the server restarts while nod works on a case
- **THEN** nod does not get the order again, and the finished draft is picked up

#### Scenario: Restart while pictures are made
- **WHEN** the server restarts after a draft has passed every check
- **THEN** the draft is not judged again, and the case is finished

#### Scenario: A damaged entry
- **WHEN** one entry of the saved queue cannot be read
- **THEN** the server starts and all other cases go on

#### Scenario: Older and newer versions
- **WHEN** a version goes back to the one before it
- **THEN** that one reads the queue, the cases and the records the newer one saved

### Requirement: Only one server works on the queue

A second server on the same folder SHALL answer pages, and SHALL never take up or change the saved queue. A server that follows another SHALL wait up to 10 seconds for it to let go of the queue. A server that cannot take its port SHALL end without touching the queue.

#### Scenario: A second copy
- **WHEN** a second server starts on the same folder while a case waits
- **THEN** nod gets the order once, and the saved queue is unchanged by the second

#### Scenario: The next server starts before the last one is gone
- **WHEN** a new server starts while the old one still waits for a viewer to leave
- **THEN** the new one takes up the queue, and no case is lost

#### Scenario: The port is taken
- **WHEN** a server starts and its port is in use
- **THEN** it ends with an error, and nod gets no message

### Requirement: An unsolved case never counts as fair

A case SHALL be saved only after our rules and the solver have both judged its last version. If the solver gives no usable answer, the case SHALL not pass.

#### Scenario: The solver is down
- **WHEN** a draft passes our rules and the solver cannot be reached, twice
- **THEN** the case fails with an error, no case is saved, and nod is not asked to repair anything

#### Scenario: A useless answer
- **WHEN** the solver answers twice without quoting the facts on the screen, and nothing else is wrong
- **THEN** the case fails with an error and is not saved

#### Scenario: Our rules fail while the solver is down
- **WHEN** a draft breaks one of our rules and the solver cannot be reached
- **THEN** the broken rule goes into the repair

#### Scenario: Any shape may arrive
- **WHEN** nod saves a draft with missing or wrong fields
- **THEN** it becomes a problem for nod to repair, and the server does not crash

### Requirement: Two repairs, the small one first

A draft SHALL get at most two repairs. When only the words of place clues are wrong, a small AI call SHALL rewrite just those, and a role only if a word of it clashes with the options. Everything else goes back to nod. If the case is still wrong after a small call, nod makes the next repair, unless all that is left could be let through anyway.

#### Scenario: One bad clue
- **WHEN** the solver objects to one place clue and nothing else is wrong
- **THEN** one small call rewrites that clue, everything else stays as it was, and the whole case is judged again

#### Scenario: One rewritten clue breaks a rule
- **WHEN** a small call answers with good clues and one that breaks one of our rules
- **THEN** a second question asks only for that one, and the good ones stay

#### Scenario: A bad small repair
- **WHEN** something still breaks a rule after the second question
- **THEN** the small repair is dropped, nod makes that repair from its own file, and it counts as one repair

#### Scenario: No words can save a leg
- **WHEN** the small call says that no words can save a leg
- **THEN** there is no second question, and nod is told that this leg needs another wrong route or other facts

#### Scenario: The small repair was not enough
- **WHEN** the solver still objects to a fitting route after one small call
- **THEN** nod makes the second repair and is told the new words

#### Scenario: Only a small thing is left
- **WHEN** after one small call all that is wrong is wrong routes that fit no clue
- **THEN** the second repair is a small call too

#### Scenario: Still unfair
- **WHEN** a case is unfair after two repairs, and no earlier draft can be let through
- **THEN** it is thrown away, and its state says so

#### Scenario: The one exception
- **WHEN** after the last repair all that is wrong is wrong routes that fit no clue, on any number of legs
- **THEN** the case is saved, and the records say that it was let through

#### Scenario: A repair makes it worse
- **WHEN** an earlier draft had only wrong routes that fit no clue, and the last one has other problems or the repair fails
- **THEN** the earlier draft is saved, and the records say that it was let through

### Requirement: A failure around the case never costs the case

Failures of pictures, records and the live lines SHALL never stop a case.

#### Scenario: No pictures
- **WHEN** making the pictures fails
- **THEN** the case is saved and playable without them

#### Scenario: The records cannot be written
- **WHEN** the database of the records is broken
- **THEN** the case is still written and finished
