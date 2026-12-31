"""Cuts the three faces out of each suspect's sheet, and out of Flynn's its poses and how it looks from three sides, for the pages on the site.

Usage: uv run --with pillow --with numpy python characters/faces.py
"""

from pathlib import Path

import numpy as np
from PIL import Image

FOLDER = Path(__file__).parent
SIZE = 400  # of one face
POSES = {
    "type": 24,
    "tired": 1306,
    "wave": 1639,
    "read": 670,
    "think": 347,
    "phone": 993,
}  # where each begins on Flynn's sheet, from the left
SIDES = (265, 805, 1345)  # where the front, the side and the back begin


def runs(filled, gap):
    """The stretches of filled rows or columns, without specks."""
    at = np.flatnonzero(filled)
    parts = np.split(at, np.flatnonzero(np.diff(at) > gap) + 1)
    return [(part[0], part[-1]) for part in parts if len(part) > 60]


def strip(sheet):
    pixels = np.asarray(sheet).astype(int)
    ground = np.median(pixels[5:40].reshape(-1, 3), axis=0)
    drawn = np.abs(pixels - ground).sum(axis=2) > 70
    left, right = runs(drawn.sum(axis=0) > 3, 12)[-1]  # the faces are the last column
    rows = runs(drawn[:, left : right + 1].sum(axis=1) > 3, 4)
    if len(rows) != 3:
        raise SystemExit(f"Expected three faces, found these rows: {rows}")
    faces = Image.new("RGB", (3 * SIZE, SIZE))
    for number, (top, bottom) in enumerate(rows):
        head = np.flatnonzero(drawn[top : top + 200, left : right + 1].any(axis=0)) + left
        middle = (head[0] + head[-1]) // 2
        side = bottom - top + 4  # some room above, and the flat edge below is cut off
        box = (middle - side // 2, top - 24, middle - side // 2 + side, bottom - 20)
        faces.paste(sheet.crop(box).resize((SIZE, SIZE)), (number * SIZE, 0))
    return faces


if __name__ == "__main__":
    flynn = Image.open(FOLDER / "flynn.jpg").convert("RGB")
    for pose, left in POSES.items():
        flynn.crop((left, 846, left + 288, 1296)).save(
            FOLDER.parent / f"game/assets/flynn-{pose}.jpg", quality=82
        )
    turn = Image.new("RGB", (3 * 340, 770))
    for number, left in enumerate(SIDES):
        turn.paste(flynn.crop((left, 20, left + 340, 790)), (number * 340, 0))
    turn.save(FOLDER.parent / "game/assets/flynn-turn.jpg", quality=82)
    for path in sorted(FOLDER.glob("*.jpg")):
        if "flynn" not in path.stem:
            to = FOLDER.parent / "game/assets" / f"faces-{path.stem}.jpg"
            strip(Image.open(path).convert("RGB")).save(to, quality=82)
