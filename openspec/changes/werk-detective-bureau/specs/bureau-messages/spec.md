# Spec Delta

## Purpose

What the bureau tells the owner, when, and how it behaves when something is missing.

## ADDED Requirements

### Requirement: One briefing each morning

The bureau SHALL send one message to the private Slack channel each day, started at 07:45 by the clock of the Mac. It SHALL have at most ten lines and start with what needs the owner, or say that nothing does.

#### Scenario: Something needs the owner
- **WHEN** nod's trial has a verdict
- **THEN** the first line says so and names the next step

#### Scenario: A quiet day
- **WHEN** no trial has a verdict, every spending cap covers at least 20 more stories, and the site works
- **THEN** the message says that nothing needs the owner, followed by the numbers

#### Scenario: Few orders
- **WHEN** there were fewer than 20 orders in the group a number is about
- **THEN** the message calls it a small sample and draws no conclusion

### Requirement: The briefing covers orders, trial, money and site

The briefing SHALL say how many orders passed and failed since the last one, how the trial of nod's brief stands, the cost per playable story, which spending cap runs out first, whether the site works, and whether the last deploy was fine.

#### Scenario: A source cannot be read
- **WHEN** the records or the costs cannot be read
- **THEN** the message says which part is missing and still gives the rest

#### Scenario: The first briefing
- **WHEN** there are no totals of an earlier report
- **THEN** the message gives the totals of all time and says so

#### Scenario: The site stopped working since the last deploy
- **WHEN** the site does not pass the check of the morning
- **THEN** the first line says so, although no deploy went wrong

### Requirement: A missed briefing comes once

When the Mac was off or Werk was closed at 07:45, the bureau SHALL send one briefing after the next start, however many were missed.

#### Scenario: Back after a weekend
- **WHEN** Werk was closed from Friday evening until Monday at 10:00
- **THEN** one briefing comes on Monday, and it covers the time since the last one

### Requirement: A problem comes with its likely cause

When an alert or a briefing reports a problem, the bureau SHALL look for the cause in its connectors. It SHALL call it a likely cause and name where it comes from, or say that none was found.

#### Scenario: The checks failed
- **WHEN** a deploy did not go live because a step on GitHub failed
- **THEN** the alert names that step and links to the run

#### Scenario: A connector does not answer
- **WHEN** a connector is signed out or does not answer
- **THEN** the message comes anyway, and says where the bureau could not look

#### Scenario: Nothing is wrong
- **WHEN** the check passes and no number stands out
- **THEN** no connector is opened

### Requirement: An alert only when a deploy went wrong

The bureau SHALL look every six hours, and send an alert when the newest version on `main` did not go live or the site does not work after that deploy. It SHALL report one problem once, and once more when it is solved.

#### Scenario: A deploy failed
- **WHEN** the newest commit on `main` is older than the grace period and the live site shows another one
- **THEN** one alert names both commits, with 7 characters each, and points to the skill `deploy-trouble`

#### Scenario: Still broken at the next look
- **WHEN** the same problem is found again
- **THEN** no second alert comes

#### Scenario: Nothing new was merged
- **WHEN** the newest commit is the one that was checked last and worked
- **THEN** no message comes and the site is not opened

#### Scenario: GitHub does not answer
- **WHEN** the newest commit cannot be read
- **THEN** no alert comes, and the next briefing says that the check was not possible
