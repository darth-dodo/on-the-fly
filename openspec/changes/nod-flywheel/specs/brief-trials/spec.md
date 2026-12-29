# Spec Delta

## Purpose

How two versions of nod's brief are compared on real orders, and how such a trial ends without harm to players.

## ADDED Requirements

### Requirement: Orders take turns between two briefs

While a trial runs, a new order SHALL get the brief that had fewer orders in this trial, and the current brief when both had the same number. The order SHALL keep its brief until it is finished.

#### Scenario: A trial starts
- **WHEN** a second brief is live and two orders come in
- **THEN** the first gets the current brief and the second gets the new one

#### Scenario: No trial
- **WHEN** there is no second brief
- **THEN** every order gets the current one

#### Scenario: A restart
- **WHEN** the server restarts while an order with the new brief is being written
- **THEN** the order goes on with the new brief, and its record still names it

#### Scenario: The small repair
- **WHEN** a draft written with the new brief needs a small repair
- **THEN** the repair gets its rules from the new brief too

#### Scenario: Another brief before nod got the first
- **WHEN** a deploy changes the new brief while an order still waits for nod's ear
- **THEN** the order gets the changed brief and counts for no trial that it was not part of

### Requirement: A trial never stops or softens a case

The rules, the solver and the repairs SHALL be the same for both briefs. If the records cannot be read, orders SHALL get the current brief.

#### Scenario: An unfair draft with the new brief
- **WHEN** a draft written with the new brief is still unfair after the last repair
- **THEN** it is thrown away like any other

#### Scenario: Broken records
- **WHEN** the records cannot be read while a trial runs
- **THEN** the order gets the current brief and is written

### Requirement: A bad trial ends itself

As soon as at most 2 of the first 8 finished orders with the new brief can still pass, every later order SHALL get the current brief. Orders that ended for lack of money or through an outage SHALL NOT count.

#### Scenario: Two of eight
- **WHEN** the sixth of the first 8 finished orders with the new brief has failed
- **THEN** the next order gets the current brief, and the records say that the trial ended early

#### Scenario: nod itself fails
- **WHEN** orders with the new brief end without a file, with one that cannot be read, or after 15 minutes
- **THEN** each counts as failed

#### Scenario: An outage
- **WHEN** three orders with the new brief end because a service is down
- **THEN** they do not count towards the eight

### Requirement: The records give the verdict

`records.py` SHALL show for a trial: the orders, readable first drafts and passes of each brief, and their places. For all problems together and for each kind it SHALL show both averages and `keep`, `drop`, no clear difference, or how many first drafts are missing. Only the number named in the log before the trial decides.

#### Scenario: Clearly better
- **WHEN** each brief has 20 readable first drafts, the number is lower by more than twice the standard error, and the passes are at most 2 behind
- **THEN** the verdict is `keep`

#### Scenario: No clear difference
- **WHEN** each brief has 20 readable first drafts and the number is about the same
- **THEN** it says that there is no clear difference: `drop`, unless the change only took something out

#### Scenario: Better drafts, fewer stories
- **WHEN** the number is clearly lower and the new brief passed 5 fewer orders of 20
- **THEN** the verdict is `drop`

#### Scenario: Too early
- **WHEN** the new brief has 12 readable first drafts
- **THEN** there is no verdict, and it says that 8 are missing

### Requirement: A deploy ends a trial

A deploy without a second brief SHALL remove the one on the server, although a deploy deletes nothing else there. An order that still has it goes on, and its small repair SHALL use the current brief.

#### Scenario: The file is gone
- **WHEN** a version without the second brief goes live
- **THEN** every new order gets the current brief

#### Scenario: Going back
- **WHEN** that version is taken back
- **THEN** the trial goes on

### Requirement: Throughput is shown for each brief

`records.py` SHALL show for each version of the brief the stories for every 10 orders, the minutes for each order, and nod's cost for each story, with failed orders included.

#### Scenario: Failed orders cost too
- **WHEN** 4 orders cost 30 cents each and 2 of them passed
- **THEN** it shows 5 stories for every 10 orders and 60 cents for each story
