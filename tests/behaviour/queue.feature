Feature: The queue
  Every case costs money, so only a few are written at a time and there is a limit for each day.

  Scenario: Three cases are written at a time and the others wait their turn
    Given nod takes a long time for each case
    When 5 players order a case
    Then 3 cases are being written and 2 are waiting
    And the 4th player is next in line
    And the 5th player has 1 case ahead of theirs

  Scenario: The queue has an end
    Given nod takes a long time for each case
    When 14 players order a case
    Then the first 13 orders are accepted
    And the last order is refused, because the queue is full

  Scenario: Only 100 cases can be ordered in a day
    Given 99 cases were ordered earlier today
    When 2 players order a case
    Then the first order is accepted
    And the last order is refused, because the limit of the day is reached
    And the page can say when orders open again, within a day

  Scenario: Orders at the same moment cannot pass the limit of the day
    Given 95 cases were ordered earlier today
    When 10 players order a case at the same moment
    Then only 5 orders are accepted

  Scenario: One visitor cannot use up the orders of the day
    Given the server knows visitors apart
    When one visitor orders 6 cases
    And another visitor orders a case
    Then only 6 orders are accepted
    And the first visitor is told when orders open again
