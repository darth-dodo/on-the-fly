"""Where things are, and which services and models the game uses."""

import os
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
CASES = HERE / "cases"
NOD = os.environ.get("NOD_URL", "http://localhost:4310")
NOD_DATA = Path(os.environ.get("NOD_DATA_ROOT", HERE.parent.parent / "nod/.local"))
OPENROUTER = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
SOLVER = os.environ.get("SOLVER_MODEL", "openai/gpt-6-luna")
REPAIRER = os.environ.get("REPAIR_MODEL", "anthropic/claude-sonnet-5.6")

# Who builds the route and its clues: "table" for our code with the places in atlas.json, or "nod". The variable takes it back
# without a new version.
ENGINE = os.environ.get("PUZZLE_ENGINE", "table")


# Written by scripts/deploy.sh.
COMMIT = (HERE / "commit.txt").read_text().strip() if (HERE / "commit.txt").exists() else None
