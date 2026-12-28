Feature: Private and hidden cases
  An ordered case belongs to the player who ordered it. The owner of the site can take any case off it.

  Scenario: A private case can be played by whoever has its address, but is not on the list
    Given there is a private case and a public case
    Then both cases can be played
    But only the public case is on the list

  Scenario: A hidden case looks like one that never existed
    Given there is a private case and a public case
    And the owner has hidden the public case
    Then the list of cases is empty
    And the hidden case gets the same answers as a case that never existed
