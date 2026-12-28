# Spec Delta

## Purpose

What anyone outside sees of the server: pages, API, headers, the live view, and that slow work never holds up a page. It describes today's server and must hold for the new one.

## ADDED Requirements

### Requirement: Pages and files have fixed addresses

The server SHALL answer `/`, `/how`, `/mysteries`, `/story` and the address of every playable case with a page, and SHALL hand out only its own public files.

#### Scenario: The address of a case
- **WHEN** someone opens the address of a playable case
- **THEN** the answer is 200 with the game's page, and its preview shows the title and first city of that case and nothing later

#### Scenario: A file that is not public
- **WHEN** someone asks for `/server.py` or `/cases/queue`
- **THEN** the answer is 404, the same as for a file that does not exist

#### Scenario: A wrong address in a browser
- **WHEN** a browser opens an address that does not exist
- **THEN** the answer is 404 with a page that leads back to the game

#### Scenario: A wrong address in a script
- **WHEN** a script asks for an unknown address, or anyone asks for one under `/api/`
- **THEN** the answer is 404 with a short JSON error

#### Scenario: No pages about the API
- **WHEN** someone asks for `/docs` or `/openapi.json`
- **THEN** the answer is 404

#### Scenario: Only asking for the head
- **WHEN** an uptime check sends `HEAD` to a page, a file or `/health`
- **THEN** it gets the status and headers of a `GET`, and no body

### Requirement: Old and mistyped addresses lead to the page

The server SHALL lead slashes at the end and capital letters to the right address with a 301, only if that page exists, and never to another website.

#### Scenario: A capital letter
- **WHEN** someone opens `/Lisbon?x=1`
- **THEN** the answer is 301 to `/lisbon?x=1`, without a host in the address

#### Scenario: An address that looks like another website
- **WHEN** someone opens `//example.com/`
- **THEN** the answer is 404 and leads nowhere

#### Scenario: An old link
- **WHEN** someone opens `/?case=lisbon`
- **THEN** the answer is 200 with the page and the preview of that case

#### Scenario: A disguised address
- **WHEN** someone opens `/%6cisbon`
- **THEN** the answer is 404, so that each case has one address

### Requirement: Browsers never mix two versions

Pages SHALL be sent with `Cache-Control: no-store` and name their scripts with the version. Scripts and API answers SHALL be sent with `no-cache`, and pictures may be kept for a day.

#### Scenario: A page
- **WHEN** a page is sent, also an error page
- **THEN** it says `no-store`, and each of its scripts carries the live version

#### Scenario: A picture
- **WHEN** a picture is sent
- **THEN** it says `public, max-age=86400`

### Requirement: Every answer carries the security headers

Every answer, errors and the live view included, SHALL carry the content policy, `nosniff` and the referrer policy. Every address that contains a case id SHALL tell search engines to stay away, whether or not the case exists.

#### Scenario: An error
- **WHEN** a request ends in an error inside the server
- **THEN** the answer is 500 with all these headers and without any detail of the error

#### Scenario: An id that does not exist
- **WHEN** someone asks for `/api/job/` with an unknown id
- **THEN** the answer is 404 and carries `X-Robots-Tag: noindex`, like that of a real one

### Requirement: Text is compressed for those who ask

Text answers SHALL be compressed with gzip when the request accepts it and SHALL say `Vary: Accept-Encoding`. Pictures, empty answers and the live view SHALL never be compressed.

#### Scenario: A script
- **WHEN** a browser that accepts gzip loads `/game.js`
- **THEN** the answer is compressed, and unpacked it is the same file

#### Scenario: An empty answer
- **WHEN** a browser that accepts gzip gets a 204
- **THEN** the body is empty and no compression is named

### Requirement: Private and hidden cases stay out of sight

The case list SHALL contain only public cases that are not hidden. A private case SHALL open only by its id. A hidden case SHALL answer like one that never existed.

#### Scenario: The list
- **WHEN** someone asks for `/api/cases` while there are public, private and hidden cases
- **THEN** only the public ones are in it

#### Scenario: A hidden case
- **WHEN** someone who knows its id asks for a hidden case
- **THEN** the answer is the same 404 as for an unknown id

#### Scenario: The solution of a case in the making
- **WHEN** someone asks for the state of a case that is being written
- **THEN** the answer holds no plan, thief or suspects

### Requirement: Only the game's own page can order or count

`POST /api/new` and `POST /api/play` SHALL need the header `X-New-Case: 1`, a body of at most 1,000 bytes, and values from the fixed lists.

#### Scenario: Another website
- **WHEN** a request comes without the header, whatever its body
- **THEN** the answer is 403, and nothing is ordered or counted

#### Scenario: A body that is too long, broken or of an unknown length
- **WHEN** the body has 1,001 bytes, is no JSON, or comes without its length
- **THEN** the answer is 400 in our own words, without repeating the input, and nothing is ordered or counted

#### Scenario: A value that is not on the list
- **WHEN** an order names a mood that does not exist
- **THEN** the answer is 400 and nod gets no message

#### Scenario: A good order
- **WHEN** an order with a value from each list arrives and there is room
- **THEN** the answer is 202 with the id of the new case

### Requirement: Whoever has the id can watch the case being written

`GET /api/live/<id>` SHALL stream what nod does and thinks on that case, from the first line on, as server-sent events that nothing in between may keep or change.

#### Scenario: Watching
- **WHEN** someone opens the live view of a case that is being written
- **THEN** all earlier lines arrive at once, new ones within two seconds, and a sign of life at least every 15 seconds

#### Scenario: The end
- **WHEN** the case is finished or has failed
- **THEN** the stream ends

#### Scenario: Nothing to watch
- **WHEN** the case is unknown, waiting or finished, or 50 people are watching already
- **THEN** the answer is 204, and browsers stop asking

#### Scenario: Someone leaves
- **WHEN** 50 people are watching and one of them closes the page or loses the connection
- **THEN** the place is free again within 30 seconds, and the next person can watch

#### Scenario: Nothing about other cases
- **WHEN** nod mentions a file of another case
- **THEN** its name and id do not appear in the stream

### Requirement: Slow work never holds up a page

A slow or stuck AI call, viewers of the live view and silent connections SHALL never keep a page from being sent.

#### Scenario: Many viewers
- **WHEN** 50 people watch cases being written
- **THEN** the front page answers within one second

#### Scenario: OpenRouter does not answer
- **WHEN** OpenRouter accepts connections but never answers, three cases wait for it, and 50 browsers ask for `/api/credit`
- **THEN** the front page and `/health` answer within one second

#### Scenario: Silent connections
- **WHEN** 200 connections are open that never send a request
- **THEN** the front page answers within one second
