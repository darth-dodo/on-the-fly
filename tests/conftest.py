"""Most tests are about the way in which nod builds the puzzle, so they get it whatever players get.
`test_engine.py` switches to the table itself."""

import os

os.environ["PUZZLE_ENGINE"] = "nod"
