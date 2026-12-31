"""The owner's own browsers: the links that add them, and the file that remembers them."""

import re
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import devices
import pytest

PHONE, LAPTOP = "a" * 64, "b" * 64  # what these browsers made up


@pytest.fixture(autouse=True)
def now(monkeypatch, tmp_path):
    now = SimpleNamespace(time=1_800_000_000)
    monkeypatch.setattr(devices, "FILE", tmp_path / "order-devices.json")
    monkeypatch.setattr(devices, "clock", lambda: now.time)
    return now


def test_a_link_adds_one_browser_once():
    code = devices.link_for("phone")
    assert not devices.known(PHONE)
    assert devices.add(code, PHONE)
    assert not devices.add(code, LAPTOP)
    assert (devices.known(PHONE), devices.known(LAPTOP)) == (True, False)


def test_one_link_opened_in_many_browsers_at_once_adds_one():
    code = devices.link_for("phone")
    with ThreadPoolExecutor(8) as browsers:
        added = list(browsers.map(lambda one: devices.add(code, f"{one:064x}"), range(8)))
    assert added.count(True) == 1


def test_a_link_ends_after_15_minutes(now):
    code, late = devices.link_for("phone"), devices.link_for("laptop")
    now.time += 15 * 60 - 1
    assert devices.add(code, PHONE)
    now.time += 1
    assert not devices.add(late, LAPTOP)
    assert devices.everything()["links"] == {}


@pytest.mark.parametrize("secret", ["", "a" * 63, "A" * 64, "a" * 64 + "\n", None, 7])
def test_a_secret_that_is_too_easy_is_refused_and_the_link_stays(secret):
    code = devices.link_for("phone")
    assert not devices.add(code, secret)
    assert devices.add(code, PHONE)


def test_a_second_try_of_the_same_browser_is_no_failure():
    """Its first answer may have been lost on the way."""
    code = devices.link_for("phone")
    assert devices.add(code, PHONE)
    assert devices.add(code, PHONE)


def test_a_device_hears_when_somebody_else_used_its_new_link():
    devices.add(devices.link_for("phone"), PHONE)
    code = devices.link_for("laptop")
    devices.add(code, LAPTOP)
    assert not devices.add(code, PHONE)
    assert devices.known(PHONE)


@pytest.mark.parametrize("code", ["", "x", "\ud800" * 43, "a" * 43, "é" * 43, None])
def test_an_invented_link_does_not_even_touch_the_file(code):
    devices.link_for("phone")
    before = devices.FILE.stat().st_ino
    assert not devices.add(code, PHONE)
    assert devices.FILE.stat().st_ino == before


def test_the_command_does_not_list_links_that_are_too_old(now, capsys):
    devices.link_for("phone")
    now.time += 15 * 60
    devices.main([])
    assert capsys.readouterr().out == "No devices.\n"


def test_a_new_link_for_a_name_replaces_the_device_only_when_it_is_used():
    devices.add(devices.link_for("phone"), PHONE)
    code = devices.link_for("phone")
    assert devices.known(PHONE)
    devices.add(code, LAPTOP)
    assert (devices.known(PHONE), devices.known(LAPTOP)) == (False, True)


def test_a_second_link_for_a_name_ends_the_first():
    first, second = devices.link_for("phone"), devices.link_for("phone")
    assert not devices.add(first, PHONE)
    assert devices.add(second, PHONE)


def test_a_browser_has_one_name():
    for name in ("phone", "old phone"):
        devices.add(devices.link_for(name), PHONE)
    assert list(devices.everything()["devices"]) == ["old phone"]


def test_removing_ends_the_device_and_a_link_that_waits():
    devices.add(devices.link_for("phone"), PHONE)
    code = devices.link_for("phone")
    assert devices.remove("phone")
    assert not devices.known(PHONE)
    assert not devices.add(code, PHONE)
    assert not devices.remove("phone")


def test_the_file_holds_only_hashes_and_is_for_its_owner():
    devices.add(devices.link_for("phone"), PHONE)
    code = devices.link_for("laptop")
    text = devices.FILE.read_text()
    assert PHONE not in text
    assert code not in text
    assert {file.stat().st_mode & 0o777 for file in devices.FILE.parent.iterdir()} == {0o600}


@pytest.mark.parametrize("damage", ["", "{", "[]", "{}", '{"devices": [], "links": {}}'])
def test_a_damaged_file_knows_nobody_and_is_not_written_over(damage):
    devices.FILE.write_text(damage)
    assert not devices.known(PHONE)
    with pytest.raises(ValueError, match="damaged"):
        devices.link_for("phone")
    assert devices.FILE.read_text() == damage


def test_the_command_adds_lists_and_removes(capsys):
    devices.main(["add", "my phone"])
    code = re.search(r"https://onthefly\.cc/story#device=([\w-]{43})\n", capsys.readouterr().out)[1]
    devices.main([])
    assert "my phone: a link waits" in capsys.readouterr().out
    assert devices.add(code, PHONE)
    devices.main([])
    assert "my phone: added on 2027-01-15" in capsys.readouterr().out
    devices.main(["remove", "my phone"])
    assert not devices.known(PHONE)
    devices.main([])
    assert "No devices" in capsys.readouterr().out


@pytest.mark.parametrize(
    "words",
    [["add"], ["add", ""], ["add", "a\nb"], ["add", "x" * 31], ["remove", "nobody"], ["new", "x"]],
)
def test_the_command_refuses_what_it_does_not_understand(words):
    with pytest.raises(SystemExit) as stop:
        devices.main(words)
    assert stop.value.code not in (0, None)
    assert not devices.everything()["links"]
