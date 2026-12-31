"""Cuts the three faces out of each suspect's sheet, six poses each out of Flynn's and Vesper's,
and the home screen icon. The frown of each is a picture of its own.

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
VESPER = {
    "envelope": 40,
    "hush": 352,
    "watch": 646,
    "cord": 985,
    "laugh": 1306,
    "wave": 1640,
}  # the same for Vesper, whose poses are 300 wide
HOME_ICON = (361, 42, 511, 192)  # the face of the front pose on Flynn's sheet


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
    flynn.crop(HOME_ICON).resize((180, 180), Image.Resampling.LANCZOS).save(
        FOLDER.parent / "game/assets/home-icon.jpg", quality=92
    )
    vesper = Image.open(FOLDER / "vesper.jpg").convert("RGB")
    for pose, left in VESPER.items():
        vesper.crop((left, 846, left + 300, 1296)).save(
            FOLDER.parent / f"game/assets/vesper-{pose}.jpg", quality=82
        )
    for name, size in {"flynn": (288, 450), "vesper": (300, 450)}.items():  # drawn later, by itself
        frown = Image.open(FOLDER / f"{name}-frown.jpg").convert("RGB")
        frown.resize(size, Image.Resampling.LANCZOS).save(
            FOLDER.parent / f"game/assets/{name}-frown.jpg", quality=82
        )
    for path in sorted(FOLDER.glob("*.jpg")):
        if not path.stem.startswith(("flynn", "vesper")):
            to = FOLDER.parent / "game/assets" / f"faces-{path.stem}.jpg"
            strip(Image.open(path).convert("RGB")).save(to, quality=82)
