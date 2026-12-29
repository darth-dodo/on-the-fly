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

  Scenario: The owner hears about a case that failed, but not which case it was
    Given the owner has switched on Sentry
    And nod cannot be reached
    When a player orders a case
    Then the case fails, because something went wrong
    And Sentry is told the cause, the version and the stage
    But neither the address of the case nor the folders of the server

  Scenario: A Sentry that never answers holds up neither a case nor a page
    Given the owner has switched on Sentry
    And Sentry takes calls but never answers
    And nod cannot be reached
    When a player orders a case
    Then the case fails, because something went wrong
    And the front page is there at once

  Scenario: A case without its pictures can still be played
    Given a fair case is waiting for its pictures
    And the painter does not answer
    When the server starts
    Then the case is finished after a while
    And the painter was asked
    And the player can play it

  Scenario: An AI service that never answers holds up no page
    Given the AI service takes calls but never answers
    When 50 browsers ask whether there is credit left
    Then the front page is there at once

  Scenario: Connections that never ask for anything hold up no page
    When 200 connections are opened that never ask for anything
    Then the front page is there at once
