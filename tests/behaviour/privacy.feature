Feature: Private and hidden cases
  An ordered case belongs to the player who ordered it. The owner of the site can take any case off it.

  Scenario: An ordered case is only for the player who ordered it
    When a player orders a case
    Then the case is finished after a while
    And the player can play it
    But the list of cases is empty

  Scenario: A private case can be played by whoever has its address, but is not on the list
    Given there is a private case and a public case
    Then both cases can be played
    But only the public case is on the list

  Scenario: A hidden case looks like one that never existed
    Given there is a private case and a public case
    And only the public case is on the list
    When the owner hides the public case
    Then the list of cases is empty
    And the hidden case gets the same answers as a case that never existed

  Scenario: Nobody learns the solution from a case in the making
    Given nod takes a long time for each case
    And a player has ordered a case
    And nod has begun to write it
    Then the state of the case does not name the thief, the suspects or the plan

  Scenario: Search engines stay away from the address of a case
    Then an address with the id of a case tells them so, although that case does not exist
