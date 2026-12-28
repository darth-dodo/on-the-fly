Feature: Watching nod at work

  Scenario: A player follows nod live without seeing the address of somebody else's case
    Given nod is thinking about the file of another player's case
    When a player orders a case
    And the player watches nod at work
    Then the player reads that nod is reading a page on "example.org"
    And the player reads that nod is comparing it with "a case file"
    But the address of the other case is not shown

  Scenario: Nobody can watch a case that is not being written
    Given there is a private case and a public case
    Then there is nothing to watch for either of them

  Scenario: The live view ends with the case
    Given nod takes a long time for each case
    And a player has ordered a case
    When 1 person watches nod at work
    And nod finishes writing
    Then the live view ends

  Scenario: Many viewers never hold up a page, and there is an end to them
    Given nod takes a long time for each case
    And a player has ordered a case
    When 50 people watch nod at work
    Then the front page is there at once
    But the next person cannot watch
    When one of the viewers leaves
    Then the next person can watch after a while
