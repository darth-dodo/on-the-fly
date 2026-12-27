"""The character sheets in characters/ and the game must describe the same people."""

import json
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
    for value in (one["hair"], one["accessory"], one["hobby"], one["food"], one["blurb"]):
        assert value in profile


def test_a_new_picture_is_drawn_from_the_sheets(tmp_path, monkeypatch):
    """Nothing is paid for: the call to the picture service is a stand-in."""
    sent = {}

    def generate(name, _key, **more):
        sent.update(more, prompt=draw.make_art.PROMPTS[name])
        (tmp_path / "raw").write_bytes(b"picture")
        return tmp_path / "raw"

    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.setattr(draw.make_art, "PROMPTS", {})
    monkeypatch.setattr(draw.make_art, "TMP", tmp_path)
    monkeypatch.setattr(draw.make_art, "generate", generate)
    draw.draw(tmp_path / "new.png", "nod meets Omkar", ["nod", "omkar"])
    assert (tmp_path / "new.png").read_bytes() == b"picture"
    assert len(sent["input_references"]) == 2
    assert "in this order: nod, omkar. Scene: nod meets Omkar" in sent["prompt"]


def test_an_unknown_character_or_an_existing_picture_costs_nothing(tmp_path):
    with pytest.raises(SystemExit, match="No sheet for: moriarty"):
        draw.draw(tmp_path / "new.png", "a scene", ["nod", "moriarty"])
    (tmp_path / "old.png").touch()
    with pytest.raises(SystemExit, match="exists already"):
        draw.draw(tmp_path / "old.png", "a scene", ["nod"])
