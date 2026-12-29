Feature: A restart in the middle
  Every new version restarts the server. Nobody may lose a case because of that.

  Scenario: A case that nod is writing survives a restart
    Given nod takes a long time for each case
    And a player has ordered a case
    And nod has begun to write it
    When the server stops
    And nod finishes writing
    And the server starts again
    Then the case is finished after a while
    And the player can play it
    And nod was asked to write it only once

  Scenario: Waiting cases keep their place after a restart
    Given nod takes a long time for each case
    And 5 players have ordered a case
    When the server stops
    And the server starts again
    Then 3 cases are being written and 2 are waiting
    And the 4th player is next in line
    And the 5th player has 1 case ahead of theirs
    When nod finishes one of the three cases
    Then the 4th player's case is written next

  Scenario: A new version does not wait for viewers
    Given nod takes a long time for each case
    And a player has ordered a case
    When 1 person watches nod at work
    And the server is asked to stop
    Then the server is gone within 5 seconds
    When nod finishes writing
    And the server starts again
    Then the case is finished after a while
    And nod was asked to write it only once

  Scenario: A restart gives a visitor no new orders
    Given the computer has a folder that is only in memory
    And the server knows visitors apart
    When one visitor orders 3 cases
    And the server stops
    And the server starts again
    And one visitor orders 3 cases
    Then only 5 orders are accepted

  Scenario: One damaged order costs no other player their case
    Given nod takes a long time for each case
    And 5 players have ordered a case
    When the server stops
    And the first order in the saved queue is damaged
    And the server starts again
    Then 3 cases are being written and 1 is waiting
