# Spec Delta

## Purpose

What one turn of the loop does, what it may change, who decides, and what it writes down.

## ADDED Requirements

### Requirement: One change at a time

A turn SHALL change one thing in nod's brief or its advice, and name before the trial the one number it should lower and today's value. A new trial SHALL NOT start while another runs.

#### Scenario: A trial is still running
- **WHEN** the skill is started and the running trial has no verdict
- **THEN** it says how many first drafts are missing and changes nothing

#### Scenario: A trial has a verdict
- **WHEN** the running trial has the verdict `drop`
- **THEN** the pull request deletes the second brief and writes the result into the log, before a new change is chosen

### Requirement: The checks are out of reach

A turn SHALL NOT change the rules, the solver, the number of repairs, or what is let through after the last one.

#### Scenario: The rule is the most common problem
- **WHEN** most drafts fail one of our rules
- **THEN** the turn changes how nod is told about it, and leaves the rule alone

### Requirement: Real orders decide

Only a trial on real orders SHALL decide about a change. The brief eval MAY be used to look at an idea, but SHALL NOT turn it down alone, because it did not find the brief of #211 worse. The skill SHALL say the price and ask before it spends anything.

#### Scenario: Not better on single legs
- **WHEN** the new brief has as many problems as the current one in the eval
- **THEN** the log has the numbers, and the change can still go on trial

### Requirement: The owner decides what goes live

A second brief, and a new current one, SHALL reach the site only through a pull request that the owner merges. nod SHALL NOT write or change a brief, and no text of a case SHALL get into one.

#### Scenario: A winner
- **WHEN** a trial has the verdict `keep`
- **THEN** a pull request makes the second brief the current one, shows both groups with their places, and waits for the owner

### Requirement: Nothing tried is forgotten

`docs/experiments.md` SHALL have a row for each change that was tried: date, change, number, before, after, verdict and pull request. It SHALL hold totals only, nothing about a single private case.

#### Scenario: The same idea again
- **WHEN** an idea in the log was dropped
- **THEN** it is not tried again without a new reason, written next to it
