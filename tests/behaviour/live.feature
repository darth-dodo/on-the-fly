Feature: Watching nod at work

  Scenario: A player follows nod live without seeing the address of somebody else's case
    Given nod is thinking about the file of another player's case
    When a player orders a case
    And the player watches nod at work
    Then the player reads that nod is reading a page on "example.org"
    And the player reads that nod is comparing it with "a case file"
    But the address of the other case is not shown
