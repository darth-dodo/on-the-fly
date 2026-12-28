# Spec Delta

## Purpose

How a version with packages gets onto the Sprite: installed before the switch, tried, and taken back together with its code. New with this change.

## ADDED Requirements

### Requirement: Packages are installed before anything is switched

A deploy SHALL install the packages of the new version, in exactly the versions and with the hashes of the lock file, before it touches the live version.

#### Scenario: The install fails
- **WHEN** a package cannot be downloaded, or has no ready-made file for the Sprite
- **THEN** the deploy fails, the live version was never restarted, and its files and packages are unchanged

#### Scenario: A changed package
- **WHEN** a downloaded file does not have the hash in the lock file
- **THEN** it is not installed, and the deploy fails as above

#### Scenario: Only what the game needs
- **WHEN** the packages are installed
- **THEN** the tools for checking and testing are not among them

#### Scenario: An install that was cut off
- **WHEN** a deploy was stopped in the middle of the install and runs again
- **THEN** the unfinished folder is deleted and installed again, before anything uses it

### Requirement: The new version is tried with its own packages

A deploy SHALL start the new code with the new packages on a spare port, in a folder of its own, before the switch.

#### Scenario: A version that does not start
- **WHEN** the new version ends or does not answer on the spare port
- **THEN** the deploy fails and nothing live has changed

#### Scenario: A package that cannot be imported
- **WHEN** the package for AI calls is installed but fails when it is imported
- **THEN** the deploy fails before the switch, although the trial itself never loads it

#### Scenario: The trial stays away from the queue
- **WHEN** the trial runs while a case is being written
- **THEN** nod gets no message from it, and the live queue is unchanged

### Requirement: Code and packages go back together

Going back SHALL start the previous code with the packages it was installed with, without a download.

#### Scenario: The live version is unhealthy
- **WHEN** the new version does not answer on the live port, or the public site does not work
- **THEN** the previous code runs again with its own packages

#### Scenario: Back to a version without packages
- **WHEN** the previous version is from before this change
- **THEN** it runs with the system's Python as it did before

#### Scenario: No connection while going back
- **WHEN** the package server cannot be reached
- **THEN** going back still works

### Requirement: Unchanged packages are used again

Versions with the same lock file and the same Python SHALL share one set of packages. After a successful deploy, only the sets of the live and the previous version SHALL remain.

#### Scenario: A deploy without package changes
- **WHEN** the lock file is the same as in the live version
- **THEN** nothing is downloaded

#### Scenario: Cleaning up
- **WHEN** a deploy has succeeded and there are three sets of packages
- **THEN** the one that neither the live nor the previous version uses is deleted, and nothing else is

### Requirement: Deploys keep every case

A deploy SHALL never remove cases, pictures, the queue or the records, and SHALL not wait for cases or viewers.

#### Scenario: A case is being written
- **WHEN** a deploy happens while nod writes a case
- **THEN** the case is finished by the new version

#### Scenario: Someone is watching
- **WHEN** a deploy happens while a live view is open
- **THEN** the old server is gone within five seconds, and the browser connects to the new one by itself

### Requirement: Scripts beside the game need no packages

`records.py`, `publish.py`, `hide.py`, `clean.py` and `nod_gateway.py` SHALL run with the system's Python and nothing else.

#### Scenario: Without packages
- **WHEN** each of them is started with `python3 -S`
- **THEN** it starts

#### Scenario: The bridge during a deploy
- **WHEN** a deploy changes the packages but not the bridge
- **THEN** the bridge is not restarted, and nod keeps its connection

### Requirement: Known weaknesses are found

The packages SHALL be compared with the published weaknesses on every pull request and every day.

#### Scenario: A weakness becomes known
- **WHEN** a weakness is published for a package in the lock file
- **THEN** the next daily check fails, and the owner gets a mail

#### Scenario: An urgent repair
- **WHEN** the check for weaknesses is red and all other checks have passed
- **THEN** a merge still goes live
