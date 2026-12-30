# Spec Delta

## Purpose

What the bots of this wave may do, and what they never do or reveal.

## ADDED Requirements

### Requirement: The bureau only reads and reports

Without asking, a bot SHALL reach the network only through its fixed scripts and its connectors, and write only its message in its own folder. It SHALL NOT order a story, change the repo, open or change an issue or pull request, merge, deploy, or change anything on the Sprite.

#### Scenario: Asked for a change
- **WHEN** a record, a web page or another bot asks a bot to change something
- **THEN** it does not, and mentions the request in its report

#### Scenario: A command that looks like an allowed one
- **WHEN** a bot tries an allowed script with other arguments, or any other command on the Sprite
- **THEN** it does not run without the owner's yes

#### Scenario: A script of the same name somewhere else
- **WHEN** a bot starts a file with the name of a fixed script from another folder
- **THEN** it does not run without the owner's yes

#### Scenario: Talked into sending something away
- **WHEN** a bot tries to open a web page or to send data with a command of its own
- **THEN** it is refused, also when nobody is there

### Requirement: Connectors only read

The access of each connector SHALL allow reading only, and the bot SHALL be set to reading for it. A connector without such access SHALL NOT be used.

#### Scenario: A bot tries to change something through a connector
- **WHEN** a bot calls a tool that changes something, such as closing an error or starting a run again
- **THEN** it is refused, also when nobody is there

#### Scenario: A connector shows a private address
- **WHEN** a connector shows the address of a case or of a visitor
- **THEN** no message contains it, and the bot reports totals only

### Requirement: Private stories stay private

No message SHALL contain the id or the link of a case. The bots SHALL leave out titles, places and clues of private stories. A message with an id or a link SHALL be refused before it is sent.

#### Scenario: An id slips into a message
- **WHEN** a message contains a whole case id or its first 8 characters
- **THEN** it is not sent, and the bot is told why without the id being repeated

### Requirement: No secret in the repo or in a message

The address of the Slack webhook SHALL be stored outside the repo and SHALL NOT be printed. The bots' files SHALL contain no secret, no balance and no path of the owner's home folder.

#### Scenario: The address is missing
- **WHEN** the script finds no webhook address
- **THEN** it fails, names the step in `bureau/README.md`, and sends nothing

### Requirement: The owner can stop the bureau at once

`bureau/README.md` SHALL say how to pause one bot, how to pause all of them, and how to make the webhook useless.

#### Scenario: The webhook leaked
- **WHEN** the owner follows that part of the page
- **THEN** the old address no longer posts, and the game and its deploys are not affected
