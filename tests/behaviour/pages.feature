Feature: Pages and links

  Scenario: The preview of an old link names its case
    When somebody opens the old link to the Lisbon case
    Then the preview of the link shows the title of the Lisbon case

  Scenario: A wrong address leads back to the game
    When somebody opens an address that does not exist
    Then a page says that this was a wrong turn
    And it has a button to the home page
