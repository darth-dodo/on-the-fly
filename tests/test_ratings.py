"""The ratings of the public stories, and the script of the rate-and-merge skill that puts a story at its place."""

import importlib.util
import json
import re
import shutil
from datetime import date, timedelta
from itertools import pairwise
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "rate_story", ROOT / ".claude/skills/rate-and-merge/rate.py"
)
assert spec
assert spec.loader
rate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rate)

NEW = "11111111-2222-3333-4444-555555555555"
JEWELS = "Jewels and paintings"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A copy of the four files the script reads and writes, with one new story that stands on no shelf."""
    for name in (rate.SCORES, rate.GAME, rate.PAGES):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    shutil.copytree(ROOT / "game/cases", tmp_path / "game/cases")
    for name in ("case.js", "case-2.js"):
        shutil.copy(ROOT / "game" / name, tmp_path / "game" / name)
    case = {"id": NEW, "title": "The New One", "cities": [{"id": "oslo", "name": "Oslo"}]}
    (tmp_path / f"game/cases/{NEW}.json").write_text(json.dumps(case))
    monkeypatch.setattr(rate, "ROOT", tmp_path)
    return tmp_path


def run(repo, *scores, shelf=JEWELS, write=True, day=date(2027, 1, 1)):
    rate.place(repo / f"game/cases/{NEW}.json", scores, shelf, write, day)


def shelves():
    return {name: [one for one, _ in stories] for name, _, stories in rate.read_shelves()}


def front():
    """What counts for the limit: a special edition that ranks below it keeps its shelf and does not."""
    best = rate.ranking(rate.read_shelves(), rate.read_scores())[: rate.FRONT]
    named = [one for name, ids in shelves().items() if name != rate.MORE for one in ids]
    return [one for one in named if one in best or not rate.first_stop(one)[2]]


def test_every_public_story_in_the_repo_has_a_rating():
    """A story without one: run the skill rate-and-merge."""
    scores = json.loads((ROOT / rate.SCORES).read_text())
    files = {file.stem for file in (ROOT / "game/cases").glob("*.json")}
    assert files | {"london", "lisbon"} <= set(scores)
    for one in scores.values():
        assert all(one[part] in range(1, 6) for part in rate.PARTS)


def test_the_front_is_never_longer_than_its_limit():
    assert len(front()) <= rate.FRONT


def test_reading_and_writing_changes_nothing():
    text = (ROOT / rate.GAME).read_text()
    assert rate.with_shelves(text, rate.read_shelves()) == text
    assert rate.with_daily(text, rate.read_daily()) == text


def test_a_good_story_joins_and_the_lowest_one_moves_down(repo, capsys):
    before = shelves()
    lowest = rate.ranking(rate.read_shelves(), rate.read_scores())[rate.FRONT - 1]
    run(repo, 5, 5, 4, 4)
    now = shelves()
    assert len(front()) == rate.FRONT
    assert NEW in now[JEWELS]
    assert lowest in now[rate.MORE]
    assert lowest not in front()
    # Nothing else moved
    for name, ids in before.items():
        assert [i for i in now[name] if i not in (NEW, lowest)] == [i for i in ids if i != lowest]
    assert "moves down" in capsys.readouterr().out


def test_on_its_shelf_it_stands_behind_the_stories_that_are_as_good(repo):
    run(repo, 5, 5, 4, 4)
    scores, ids = rate.read_scores(), shelves()[JEWELS]
    at = ids.index(NEW)
    assert all(rate.total(scores[one]) >= 4.5 for one in ids[:at])
    assert all(rate.total(scores[one]) < 4.5 for one in ids[at + 1 :])


def test_a_weak_story_goes_to_explore_more_and_the_front_stays(repo):
    before = front()
    run(repo, 3, 4, 3, 3, shelf=None)
    assert front() == before
    assert NEW in shelves()[rate.MORE]


def test_a_tie_for_the_last_place_goes_to_the_story_that_is_there(repo):
    scores = rate.read_scores()
    last = scores[rate.ranking(rate.read_shelves(), scores)[rate.FRONT - 1]]
    before = front()
    run(repo, *(last[part] for part in rate.PARTS), shelf=None)
    assert front() == before


def test_the_days_up_to_tomorrow_stay_and_no_two_neighbours_share_a_shelf(repo):
    day = date(2027, 1, 12)
    before = rate.read_daily()
    run(repo, 5, 5, 5, 5, shelf="One day in Mumbai", day=day)
    daily = [one for one, _ in rate.read_daily()]
    fixed = (day - rate.FIRST_DAY).days + 2
    assert daily[:fixed] == [one for one, _ in before][:fixed]
    assert sorted(daily) == sorted([*(one for one, _ in before), NEW])
    where = {one: name for name, ids in shelves().items() for one in ids}
    assert all(where[a] != where[b] for a, b in pairwise([*daily, daily[0]]))


def test_the_preview_of_a_shelf_follows_its_first_story(repo):
    run(repo, 5, 5, 5, 5)
    assert shelves()[JEWELS][0] == NEW
    text = (repo / rate.PAGES).read_text()
    entry = text[text.index('"/jewels-and-paintings"') :]
    assert re.search(r'"oslo",\n\s+"Oslo",\n', entry[: entry.index("),")])


def test_the_special_edition_keeps_leading_its_shelf(repo):
    first = shelves()["Nowhere on Earth"][0]
    run(repo, 5, 5, 5, 5, shelf="Nowhere on Earth")
    assert shelves()["Nowhere on Earth"][:2] == [first, NEW]


def test_a_special_edition_below_the_limit_keeps_its_shelf_and_nothing_else_does(repo):
    scores, [bell, *_] = rate.read_scores(), shelves()["Nowhere on Earth"]
    assert rate.ranking(rate.read_shelves(), scores).index(bell) >= rate.FRONT
    run(repo, 5, 5, 5, 5)  # one more above it
    assert bell in shelves()["Nowhere on Earth"]
    weak = repo / f"game/cases/{bell}.json"
    rate.place(weak, (1, 1, 1, 1), None, True, date(2027, 1, 1))  # rated again, still there
    assert bell in shelves()["Nowhere on Earth"]
    assert len(front()) == rate.FRONT

    case = json.loads((repo / f"game/cases/{NEW}.json").read_text())
    (repo / f"game/cases/{NEW}.json").write_text(json.dumps({**case, "edition": "special"}))
    for name in (rate.GAME, rate.SCORES):
        (repo / name).write_text((ROOT / name).read_text())
    run(repo, 1, 1, 1, 1)  # a special edition that never stood in front does not get in
    assert NEW in shelves()[rate.MORE]


def test_without_write_no_file_changes(repo, capsys):
    files = [repo / name for name in (rate.SCORES, rate.GAME, rate.PAGES)]
    before = [file.read_text() for file in files]
    run(repo, 5, 5, 5, 5, write=False)
    assert [file.read_text() for file in files] == before
    said = capsys.readouterr().out
    assert "Nothing was changed" in said
    assert NEW not in said  # the id of a private case is its key


@pytest.mark.usefixtures("repo")
def test_a_private_story_is_ranked_but_never_written(tmp_path):
    other = tmp_path / "elsewhere.json"
    other.write_text(json.dumps({"id": "secret", "title": "S", "cities": [{"id": "a"}]}))
    rate.place(other, (5, 5, 5, 5), JEWELS, False, date(2027, 1, 1))
    with pytest.raises(SystemExit, match="not in game/cases") as stop:
        rate.place(other, (5, 5, 5, 5), JEWELS, True, date(2027, 1, 1))
    assert "secret" not in str(stop.value)


@pytest.mark.parametrize("shelf", [None, "No such shelf", rate.MORE])
def test_a_story_in_the_front_needs_a_real_shelf(repo, shelf):
    with pytest.raises(SystemExit, match="--shelf"):
        run(repo, 5, 5, 5, 5, shelf=shelf)


def test_a_story_that_is_rated_again_moves_and_names_who_could_come_up(repo, capsys):
    run(repo, 5, 5, 5, 5)
    days = rate.read_daily()
    run(repo, 1, 1, 1, 1, shelf=None, day=date(2027, 1, 1) + timedelta(days=1))
    assert NEW in shelves()[rate.MORE]
    assert len(front()) == rate.FRONT - 1
    assert len(rate.read_daily()) == len(days)
    assert "has room" in capsys.readouterr().out


def test_the_scale_has_three_rated_stories_and_hides_their_ratings(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["rate.py", "--scale"])
    rate.main()
    said = capsys.readouterr().out.splitlines()
    assert len(said) == 3
    for line in said:
        assert (ROOT / line.rsplit(", ", 1)[1]).is_file()
        assert line.split(":")[0] in rate.read_scores()


def test_a_strict_reader_is_moved_to_the_scale_of_the_others():
    def rated(*numbers):
        return dict(zip(rate.PARTS, numbers, strict=True))

    scores = {"a": rated(5, 5, 4, 5), "b": rated(4, 5, 4, 4), "c": rated(3, 4, 3, 3)}
    yours = {"a": [4, 5, 3, 3], "b": [3, 5, 3, 2], "c": [2, 4, 3, 1]}
    assert rate.on_scale((4, 5, 3, 2), yours, scores) == (5, 5, 4, 4)
    assert rate.on_scale((5, 1, 5, 5), {one: list(scores[one].values()) for one in scores}, scores) == (5, 1, 5, 5)  # fmt: skip
    assert rate.on_scale((5, 5, 5, 5), yours, scores) == (5, 5, 5, 5)  # never above 5


def test_a_new_story_is_not_placed_without_the_comparison(repo):
    file = repo / f"game/cases/{NEW}.json"
    with pytest.raises(SystemExit, match="--scale"):
        rate.compared(file, [5, 5, 5, 5], {})
    with pytest.raises(SystemExit, match="--scale"):
        rate.compared(
            file, [5, 5, 5, 5], {"london": [5] * 4, "lisbon": [5] * 4, "unknown": [5] * 4}
        )


def test_a_story_that_comes_up_keeps_its_rating_without_a_comparison(repo):
    scores = rate.read_scores()
    one = next(one for one in scores if one not in rate.BUILT_IN)
    given = [scores[one][part] for part in rate.PARTS]
    assert rate.compared(repo / f"game/cases/{one}.json", given, {}) == given
