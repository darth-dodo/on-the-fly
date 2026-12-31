"""The character sheets in characters/ and the game must describe the same people."""

import base64
import io
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "characters"))
import draw
from cast import CAST

FOLDER = Path(draw.__file__).parent


@pytest.mark.parametrize("one", CAST, ids=lambda one: one["id"])
def test_every_suspect_has_a_sheet_and_a_profile_that_match_the_game(one):
    assert (FOLDER / f"{one['id']}.jpg").exists()
    assert one["id"] in json.loads((FOLDER / "prompts.json").read_text())
    profile = (FOLDER / "README.md").read_text().split(f"### {one['name']}\n")[1].split("\n### ")[0]
    lines = profile.splitlines()
    assert one["blurb"] in lines
    assert f"- **Home:** {one['home'].title() or 'anywhere in the world'}" in lines
    assert f"- **Hair:** {one['hair']}" in lines
    assert f"- **Always wears:** {one['accessory']}" in lines
    assert f"- **Likes:** {one['hobby']} and {one['food']}" in lines


@pytest.mark.parametrize("one", CAST, ids=lambda one: one["id"])
def test_the_site_has_the_faces_of_every_suspect(one):
    faces = FOLDER.parent / f"game/assets/faces-{one['id']}.jpg"
    assert 20_000 < faces.stat().st_size < 150_000


def test_every_page_has_the_same_icon_and_the_home_screen_has_one_too():
    root = FOLDER.parent
    pages = ("game/index.html", "game/story.html", "game/error.html", "cloudflare/page.mjs")
    icons = {re.search(r'<link rel="icon" [^>]*>', (root / page).read_text())[0] for page in pages}
    assert len(icons) == 1
    for page in pages[:2]:
        assert (
            '<link rel="apple-touch-icon" href="/assets/home-icon.jpg">'
            in (root / page).read_text()
        )
    assert (root / "game/assets/home-icon.jpg").stat().st_size < 30_000


def test_a_new_picture_is_drawn_from_the_sheets(tmp_path, monkeypatch):
    """Nothing is paid for: the picture service is a stand-in."""
    sent = {}

    def service(request, **_):
        sent.update(json.loads(request.data))
        picture = base64.b64encode(b"picture").decode()
        return io.BytesIO(
            json.dumps({"data": [{"b64_json": picture}], "usage": {"cost": 0.01}}).encode()
        )

    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.setattr(draw.make_art, "PROMPTS", {})
    monkeypatch.setattr(draw.make_art, "TMP", tmp_path)
    monkeypatch.setattr(draw.make_art, "LEDGER", tmp_path / "spend.json")
    monkeypatch.setattr(draw.make_art.urllib.request, "urlopen", service)
    draw.draw(tmp_path / "new.png", "Flynn meets Omkar", ["flynn", "omkar"])
    assert (tmp_path / "new.png").read_bytes() == b"picture"
    sheets = [one["image_url"]["url"].split(",")[1] for one in sent["input_references"]]
    assert [base64.b64decode(one) for one in sheets] == [
        (FOLDER / f"{name}.jpg").read_bytes() for name in ("flynn", "omkar")
    ]
    assert "in this order: flynn, omkar. Scene: Flynn meets Omkar" in sent["prompt"]


def test_an_unknown_character_or_an_existing_picture_costs_nothing(tmp_path):
    with pytest.raises(SystemExit, match="No sheet for: moriarty"):
        draw.draw(tmp_path / "new.png", "a scene", ["flynn", "moriarty"])
    (tmp_path / "old.png").touch()
    with pytest.raises(SystemExit, match="exists already"):
        draw.draw(tmp_path / "old.png", "a scene", ["flynn"])
    for wrong in ("missing/new.png", "new.jpg"):
        with pytest.raises(SystemExit, match="must be a"):
            draw.draw(tmp_path / wrong, "a scene", ["flynn"])
