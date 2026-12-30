"""Draw a new picture of our characters, with their sheets as the model, so they stay the same.

python3 characters/draw.py waving.png "Flynn waves goodbye to a red train at sunset" flynn
python3 characters/draw.py chase.png "Omkar runs past Flynn in a station hall" flynn omkar
One picture costs about one US cent and counts towards the cap in game/make_art.py.
"""

import base64
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "game"))
import make_art  # noqa: E402

RULES = (
    "Each reference picture is the sheet of one character. Draw one new scene, not a sheet, with each of them once. "
    "Keep face, hair, skin, body, clothes and accessory exactly as on the sheet. The characters are, in this order: "
)


def draw(target, scene, names):
    sheets = [HERE / f"{name}.jpg" for name in names]
    if missing := [sheet.stem for sheet in sheets if not sheet.exists()]:
        sys.exit(f"No sheet for: {', '.join(missing)}")
    if (
        target.suffix != ".png" or not target.parent.is_dir()
    ):  # checked first, because the next step costs money
        sys.exit(f"{target} must be a .png in a folder that exists")
    if target.exists():
        sys.exit(f"{target} exists already")
    make_art.PROMPTS["scene"] = f"{make_art.STYLE}{RULES}{', '.join(names)}. Scene: {scene}"
    pictures = [
        "data:image/jpeg;base64," + base64.b64encode(sheet.read_bytes()).decode()
        for sheet in sheets
    ]
    make_art.TMP.mkdir(exist_ok=True)
    raw = make_art.generate(
        "scene",
        make_art.api_key(),
        resolution="2K",
        output_format="png",
        input_references=[
            {"type": "image_url", "image_url": {"url": picture}} for picture in pictures
        ],
    )
    shutil.move(raw, target)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    draw(Path(sys.argv[1]), sys.argv[2], sys.argv[3:])
