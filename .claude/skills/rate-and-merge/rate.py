"""Finds the rank of a story among the public ones, and puts it at its place. Names stories by title.

python3 rate.py            shows the ranking, and which story on the site or in the repo has no rating
python3 rate.py --scale    names three rated stories to score too, without their ratings
python3 rate.py <case.json> <fun> <fairness> <place> <polish> --yours <id>=4,5,4,3 [--shelf "<name>"]
                           says where it would stand, and changes nothing. --yours comes three times,
                           once for each story of --scale
The same with --write      changes the ratings, the shelves, the days of the daily mystery and the
                           link previews
"""

import argparse
import json
import re
import sys
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCORES = ".claude/skills/rate-and-merge/ratings.json"
GAME = "game/game.js"
PAGES = "game/onthefly/web/pages.py"
LIVE = "https://onthefly.cc/api/cases"
PARTS = ("fun", "fairness", "place", "polish")
FRONT = 35
MORE = "Explore more mysteries"
FIRST_DAY = date(2027, 1, 1)  # as in game.js
BUILT_IN = ("london", "lisbon")
SCALE = (
    5,
    20,
    34,
)  # the ranks of the stories a reader scores too: a strong, a middling and a weak one
ONE_STORY = re.compile(r'"([^"]+)",(?: // (.*))?')


def total(score):
    return sum(score[part] for part in PARTS) / len(PARTS)


def read_scores():
    return json.loads((ROOT / SCORES).read_text(encoding="utf-8"))


def block(text, name):
    start = text.index(f"  const {name} = [\n") + len(f"  const {name} = [\n")
    return start, text.index("\n  ];", start) + 1


def read_shelves():
    """[name, line, [(id, title), ...]] for each shelf, in the order of the page."""
    text = (ROOT / GAME).read_text(encoding="utf-8")
    start, end = block(text, "SHELVES")
    found = re.findall(
        r'    \["([^"]+)", "([^"]+)", \[\n(.*?)    \]\],\n', text[start:end], re.DOTALL
    )
    return [[name, line, ONE_STORY.findall(ids)] for name, line, ids in found]


def read_daily():
    text = (ROOT / GAME).read_text(encoding="utf-8")
    start, end = block(text, "DAILY")
    return ONE_STORY.findall(text[start:end])


def lines_of(stories, indent):
    """One line for each story with its title. Built-in ones need no title, and neighbours share a line."""
    text = ""
    for one, title in stories:
        if not title and text.endswith('",\n'):
            text = text[:-1] + f' "{one}",\n'
        else:
            text += f'{indent}"{one}",' + (f" // {title}" if title else "") + "\n"
    return text


def with_shelves(text, shelves):
    start, end = block(text, "SHELVES")
    new = "".join(
        f'    ["{name}", "{line}", [\n{lines_of(stories, " " * 6)}    ]],\n'
        for name, line, stories in shelves
    )
    return text[:start] + new + text[end:]


def with_daily(text, daily):
    start, end = block(text, "DAILY")
    return text[:start] + "".join(lines_of([one], " " * 4) for one in daily) + text[end:]


def ranking(shelves, scores, new=None):
    """The ids, best first: by total, then by fun. At a tie the story that stands higher on the page wins."""
    ids = [one for _, _, stories in shelves for one, _ in stories if one != new]
    ids += [new] if new else []
    return sorted(ids, key=lambda one: (-total(scores[one]), -scores[one]["fun"]))


def scale_stories(shelves, scores):
    order = ranking(shelves, scores)
    return sorted(order[rank - 1] for rank in SCALE)  # by id, so the order tells nothing


def on_scale(given, yours, scores):
    """Moves each score by how far this reader is from the ratings of the same three stories. Without this a
    strict reader sends a good story down: in the first trial the same story got 4.75 and 3.5."""
    moved = []
    for n, part in enumerate(PARTS):
        off = sum(scores[one][part] - own[n] for one, own in yours.items()) / len(yours)
        moved.append(min(5, max(1, int(given[n] + off + 0.5))))
    return tuple(moved)


def insert(stories, story, scores):
    """Behind the last one that is at least as good, so the order that was picked by hand stays."""
    good = total(scores[story[0]])
    at = max((n for n, (one, _) in enumerate(stories, 1) if total(scores[one]) >= good), default=0)
    if not at and stories and first_stop(stories[0][0])[2]:
        at = 1  # a special edition leads its shelf
    stories.insert(at, story)


def first_stop(case_id):
    """Where a case starts: the id and the name of the place, and whether it is a special edition."""
    if case_id in BUILT_IN:
        text = (ROOT / "game" / ("case.js", "case-2.js")[BUILT_IN.index(case_id)]).read_text(
            encoding="utf-8"
        )
        c = json.loads(text[text.index("{") : text.rindex("}") + 1])
    else:
        c = json.loads((ROOT / f"game/cases/{case_id}.json").read_text(encoding="utf-8"))
    return c["cities"][0]["id"], c["cities"][0].get("name"), "edition" in c


def clashes(daily, where):
    """The places in the list whose story shares a shelf with the next one. After the last comes the first."""
    return [n for n, (one, _) in enumerate(daily) if where[one] == where[daily[n - 1][0]]]


def spread(daily, where, today):
    """Swaps days until no two in a row share a shelf. Yesterday, today and tomorrow stay, and in the first
    round also everything before: somebody is playing them, or the deploy may take until then."""
    past = (today - FIRST_DAY).days
    size = len(daily)
    fixed = {(past + n) % size for n in (-1, 0, 1)}
    if past < size:
        fixed |= set(range(past + 2))
    free = [n for n in range(size) if n not in fixed]
    daily = list(daily)
    while bad := len(clashes(daily, where)):
        best = None
        for i in free:
            for j in free:
                if i < j:
                    daily[i], daily[j] = daily[j], daily[i]
                    left = len(clashes(daily, where))
                    daily[i], daily[j] = daily[j], daily[i]
                    if left < bad and (best is None or (-left, i) > best[0]):
                        best = (-left, i), i, j
        if not best:
            sys.exit(
                "No order of the coming days keeps two of one shelf apart. Put DAILY right by hand."
            )
        _, i, j = best
        daily[i], daily[j] = daily[j], daily[i]
    return daily


def with_previews(text, shelves):
    """The preview of a shelf shows where its first story starts. A test compares the two."""
    for name, _, stories in shelves:
        if not stories:
            continue
        place, called, _ = first_stop(stories[0][0])
        url = "/" + name.lower().replace(" ", "-")
        entry = re.compile(rf'("{re.escape(url)}": \(\n.*?\n.*?\n)[^\n]*\n[^\n]*\n')
        new = "".join(
            f"        {json.dumps(one, ensure_ascii=False)},\n" for one in (place, called)
        )
        text = entry.sub(lambda found, new=new: found[1] + new, text)
    return text


def place(file, given, shelf, write, today):
    c = json.loads(file.read_text(encoding="utf-8"))
    new, title = str(c["id"]), c["title"]
    if write and not (ROOT / f"game/cases/{new}.json").is_file():
        sys.exit("This story is not in game/cases. Only a public one goes into the repo.")
    shelves, scores, daily = read_shelves(), read_scores(), read_daily()
    scores[new] = {"title": title, **dict(zip(PARTS, given, strict=True)), "rated": str(today)}
    order = ranking(shelves, scores, new)
    rank = order.index(new) + 1
    names = [name for name, _, _ in shelves if name != MORE]
    print(f"{title}: {total(scores[new]):g} out of 5, rank {rank} of {len(order)}")
    if rank <= FRONT and shelf not in names:
        sys.exit(f"It is among the {FRONT}. Say on which shelf, with --shelf: {', '.join(names)}")

    if rank > FRONT:  # a special edition stays where it stood, anything else goes below
        stood = next((name for name, _, stories in shelves if new in dict(stories)), MORE)
        shelf = stood if "edition" in c else MORE
    for one in shelves:
        one[2] = [story for story in one[2] if story[0] != new]
    stands = {name: stories for name, _, stories in shelves}
    insert(stands[shelf], (new, title), scores)
    print(f'It stands on "{shelf}".')
    for name in names:
        below = [story for story in stands[name] if order.index(story[0]) >= FRONT]
        for story in [story for story in below if not first_stop(story[0])[2]]:
            stands[name].remove(story)
            insert(stands[MORE], story, scores)
            print(f'{scores[story[0]]["title"]} moves down from "{name}" to "{MORE}".')
            if not stands[name]:
                print(f'"{name}" is empty now.')
    if sum(order.index(one) < FRONT for name in names for one, _ in stands[name]) < FRONT:
        up = next(one for one in order if one in dict(stands[MORE]))
        print(f"The front has room. The best one below is {scores[up]['title']}.")

    where = {one: name for name, stories in stands.items() for one, _ in stories}
    if new not in dict(daily):
        daily.append((new, title))
    daily = spread(daily, where, today)
    if not write:
        print("Nothing was changed. --write does it.")
        return
    text = (ROOT / GAME).read_text(encoding="utf-8")
    pages = with_previews((ROOT / PAGES).read_text(encoding="utf-8"), shelves)
    (ROOT / GAME).write_text(with_daily(with_shelves(text, shelves), daily), encoding="utf-8")
    (ROOT / PAGES).write_text(pages, encoding="utf-8")
    rows = (f"  {json.dumps(one)}: {json.dumps(scores[one], ensure_ascii=False)}" for one in order)
    (ROOT / SCORES).write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")
    print("Changed: the ratings, game.js and pages.py.")


def show():
    shelves, scores = read_shelves(), read_scores()
    where = {one: name for name, _, stories in shelves for one, _ in stories}
    rated = [one for one in where if one in scores]
    for n, one in enumerate(
        sorted(rated, key=lambda one: (-total(scores[one]), -scores[one]["fun"])), 1
    ):
        parts = " ".join(str(scores[one][part]) for part in PARTS)
        print(f"{n:3} {total(scores[one]):<4g} ({parts}) {scores[one]['title']}, {where[one]}")
    cases = [
        json.loads(file.read_text(encoding="utf-8"))
        for file in (ROOT / "game/cases").glob("*.json")
    ]
    try:
        request = urllib.request.Request(LIVE, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=20) as reply:
            cases += json.loads(reply.read())
    except OSError as error:
        print(f"The live list did not answer, so only the repo counts: {error}")
    missing = {c["title"] for c in cases if c.get("id") and str(c["id"]) not in scores}
    print("\nPublic without a rating:", *sorted(missing) or ["none"], sep="\n- ")


def own_scores(text):
    one, _, numbers = text.partition("=")
    parts = [int(part) for part in numbers.split(",") if part in "12345" and part]
    if len(parts) != len(PARTS):
        raise argparse.ArgumentTypeError(f"{text}: it has to look like lisbon=4,5,4,3")
    return one, parts


def compared(file, given, yours):
    """The scores on the scale of the others. A story that keeps its rating needs no comparison."""
    scores = read_scores()
    new = str(json.loads(file.read_text(encoding="utf-8"))["id"])
    if new in scores and [scores[new][part] for part in PARTS] == list(given):
        return given
    if len(yours) < len(SCALE) or new in yours or not set(yours) <= set(scores):
        sys.exit("Score the three stories of --scale too, and give each with --yours.")
    for one in yours:
        rated = " ".join(str(scores[one][part]) for part in PARTS)
        print(f"{scores[one]['title']}: rated {rated}, yours {' '.join(map(str, yours[one]))}")
    moved = on_scale(given, yours, scores)
    print(
        f"Yours {' '.join(map(str, given))}, on the scale of the others {' '.join(map(str, moved))}"
    )
    return moved


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("scores", nargs="*", type=int, choices=range(1, 6), metavar="score")
    parser.add_argument("--scale", action="store_true")
    parser.add_argument("--yours", action="append", default=[], type=own_scores)
    parser.add_argument("--shelf")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.scale:
        scores = read_scores()
        for one in scale_stories(read_shelves(), scores):
            name = (
                ("case.js", "case-2.js")[BUILT_IN.index(one)]
                if one in BUILT_IN
                else f"cases/{one}.json"
            )
            print(f"{one}: {scores[one]['title']}, game/{name}")
    elif not args.file:
        show()
    elif len(args.scores) != len(PARTS):
        parser.error(f"give {len(PARTS)} scores from 1 to 5: {', '.join(PARTS)}")
    else:
        scores = compared(args.file, args.scores, dict(args.yours))
        place(args.file, scores, args.shelf, args.write, datetime.now(UTC).date())


if __name__ == "__main__":
    main()
