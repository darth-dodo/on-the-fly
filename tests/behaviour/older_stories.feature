Feature: Older stories

  Scenario: Every published story stays as it was written
    Given all stories of the repo are on the site
    Then each story comes back word for word
    And the list holds all of them, oldest first
    And the page of each story shows its title
    And each picture of their stops is handed out
