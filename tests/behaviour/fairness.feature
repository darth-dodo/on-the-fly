Feature: Only fair cases can be played
  nod never judges its own work. Our rules and an AI from another company do.

  Scenario: A case that stays unfair is thrown away
    Given nod names the thief in every briefing
    And the second AI finds that wrong routes fit the clues as well
    When a player orders a case
    Then the case fails, because it is unfair
    And nod was asked twice to repair it
    And each time nod was told what was wrong: the briefing and the routes
    And nobody can play the case

  Scenario: A case that the second AI could not test is never published
    Given the second AI does not answer
    When a player orders a case
    Then the case fails, because something went wrong
    And nobody can play the case
