"""Cuts the three faces out of each suspect's sheet, and three poses out of nod's, for the pages on the site.

Usage: uv run --with pillow --with numpy python characters/faces.py
"""

from pathlib import Path

import numpy as np
from PIL import Image

FOLDER = Path(__file__).parent
SIZE = 400  # of one face
POSES = {"wave": 1624, "read": 718, "think": 436}  # where each begins on nod's sheet, from the left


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
    nod = Image.open(FOLDER / "nod.jpg").convert("RGB")
    for pose, left in POSES.items():
        nod.crop((left, 800, left + 288, 1250)).save(
            FOLDER.parent / f"game/assets/nod-{pose}.jpg", quality=82
        )
    for path in sorted(FOLDER.glob("*.jpg")):
        if "nod" not in path.stem:
            to = FOLDER.parent / "game/assets" / f"faces-{path.stem}.jpg"
            strip(Image.open(path).convert("RGB")).save(to, quality=82)
