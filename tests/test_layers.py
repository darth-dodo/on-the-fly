"""Which part of the game may use which, and what must work without any packages."""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

GAME = Path(__file__).parent.parent / "game"
CODE = GAME / "onthefly"
# Each may use itself and what stands before it. So the rules of a fair case never depend on the queue or the web.
LAYERS = ["shared", "orders", "catalogue", "fairness", "writing", "desk", "web"]
ALONE = ["records", "publish", "hide", "clean", "nod_gateway", "check_case", "devices"]


def used_by(file):
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            parts = node.module.split(".")
            if parts[0] == "onthefly":
                yield from parts[1:2] or [name.name for name in node.names]
        elif isinstance(node, ast.Import):
            assert not any(name.name.startswith("onthefly") for name in node.names), file


@pytest.mark.parametrize("layer", LAYERS)
def test_a_domain_uses_only_the_ones_before_it(layer):
    files = [*(CODE / layer).glob("*.py")] or [CODE / f"{layer}.py"]
    allowed = {*LAYERS[: LAYERS.index(layer) + 1]}
    assert {name for file in files for name in used_by(file)} <= allowed


def test_every_domain_has_a_place_in_the_order():
    found = {file.stem for file in CODE.iterdir() if file.stem not in ("__init__", "__pycache__")}
    assert found == set(LAYERS)


def test_no_file_hides_a_module_of_python():
    """A game/queue.py would break Python's own thread pool, also in the version we go back to: deploys delete nothing."""
    files = [*GAME.glob("*.py"), *(GAME.parent / "scripts").glob("*.py")]
    assert not {file.stem for file in files} & set(sys.stdlib_module_names)


@pytest.mark.parametrize("name", ALONE)
def test_the_scripts_on_the_sprite_need_no_packages(name):
    paths = [str(GAME), str(GAME.parent / "scripts")]
    code = f"import sys; sys.path += {paths}; import {name}"
    env = {"CONNECTOR_URL": "http://127.0.0.1:9", "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run([sys.executable, "-S", "-c", code], check=True, env=env)
