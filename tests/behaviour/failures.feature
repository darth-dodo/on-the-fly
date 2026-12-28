Feature: When something fails
  A failure costs one case at most, and the player is told why.

  Scenario: Nobody can order when the money for the AI is used up
    Given the credit for the AI is almost used up
    When a player orders a case
    Then the order is refused, because there is no credit left
    And nothing is being written

  Scenario: When nod cannot be reached, the older cases can still be played
    Given there is a private case and a public case
    And nod cannot be reached
    When a player orders a case
    Then the case fails, because something went wrong
    But both older cases can be played

  Scenario: A case without its pictures can still be played
    Given a fair case is waiting for its pictures
    And the painter does not answer
    When the server starts
    Then the case is finished after a while
    And the painter was asked
    And the player can play it
