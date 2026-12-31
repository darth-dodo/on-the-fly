Feature: Pages and links

  Scenario: The preview of an old link names its case
    When somebody opens the old link to the Lisbon case
    Then the preview of the link shows the title of the Lisbon case

  Scenario: A wrong address leads back to the game
    When somebody opens an address that does not exist
    Then a page says that this was a wrong turn
    And it has a button to the home page

  Scenario: Only the files of the page itself are handed out
    Then these addresses do not exist: /server.py, /cases/queue, /brief.txt, /docs, /redoc, /openapi.json

  Scenario: Each page has one address
    When somebody opens "/Lisbon/?from=mail"
    Then they are led to "/lisbon?from=mail"
    And these addresses do not exist: /%6cisbon, //example.org/, /lisbn/

  Scenario: An uptime check asks only for the head
    Then "/", "/health" and "/lisbon" answer it like a visitor, without a body

  Scenario: Every answer carries the security headers
    Then a page, a script, a picture, the API, a redirect, a wrong address and a refused order carry them

  Scenario: Browsers never mix two versions
    Then a page is never kept, a script without its version is checked again each time, and a picture may be kept for a day

  Scenario: Text is packed for browsers that can unpack it
    Then a page, a script and the API are packed, but a picture is not

  Scenario: A browser that keeps its connection does not wait for small answers
    Then twenty answers over one connection come without a pause
