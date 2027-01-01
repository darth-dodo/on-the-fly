"""Shows what is stale on the server, and deletes what was shown. Without --delete it writes nothing.

python3 clean.py                         lists the cases, failed drafts, unused pictures, folders of nod's finished tasks
                                         and old trials. Each has a name: case-1a2b3c4d, pictures, tasks, trial-17
python3 clean.py <name>                  shows exactly what would go, and a code for it
python3 clean.py --delete <name> <code>  deletes it for good, unless it is no longer what was shown

Never takes a title, because nod writes titles and nobody should have to put one in a command. Never prints the id
of a private case, because it is the key.
Never writes the queue: the running server has it in memory and would save it over any change. The order of a deleted
case has no use any more, and carry_on in onthefly/desk.py drops it after a restart.
"""

import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import records
from check_case import load
from hide import hidden, mark

HERE = Path(__file__).resolve().parent
NOD_DATA = Path(os.environ.get("NOD_DATA_ROOT", HERE.parent.parent / "nod/.local"))
# nod gets 15 minutes for a draft and two repairs, so a folder without a change for this long is finished.
QUIET = 6 * 60 * 60
PICTURE = re.compile(r"(?:city|card)-([a-z]+)")
UNSURE = "Nobody can tell which pictures are unused while a case is being written or the last deploy is not the live one."


def orders(cases):
    """The server saves every change of its queue at once, and a finished case never goes back to being written."""
    try:
        return json.loads((cases / "queue").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def being_written(cases):
    return {
        case_id for case_id, job in orders(cases).items() if job["status"] in ("queued", "running")
    }


def short(text):
    """Stands for a private id or path without giving it away."""
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def name_of(case_id):
    return f"case-{short(case_id)}"


def one_line(text):
    """nod wrote it, so it must not look like a line of ours."""
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())


def case_files(cases):
    return {file.stem.removeprefix("draft-"): file for file in cases.glob("*.json")}


def places(file):
    """The places whose pictures a case shows, and the name of its cover. A theme's wrong turn has its whole name in the file."""
    text = file.read_text(encoding="utf-8")
    c = load(file)
    return {city["id"] for city in c["cities"]} | {c.get("cover", "")} | set(PICTURE.findall(text))


def unused_pictures(game, without=None):
    """Pictures that no case, no code and nothing in the repo uses, once the case `without` is gone.

    None if nobody can tell. The painter skips a picture that exists, so a case being written may count on any of them.
    The repo is what the last deploy left in incoming/, and the version to go back to is in previous/."""
    live, home = game.parent, game.parents[1]
    repo = home / "incoming/game"
    commits = [
        file.read_text() for file in (game / "commit.txt", repo / "commit.txt") if file.is_file()
    ]
    if being_written(game / "cases") or len(commits) < 2 or commits[0] != commits[1]:
        return None
    used = {place for file in (repo / "assets").iterdir() for place in PICTURE.findall(file.name)}
    for version in (live, home / "previous"):
        for file in (
            file for name in ("game", "scripts", "themes") for file in version.glob(f"{name}/*.*")
        ):
            if file.is_file():
                used |= set(PICTURE.findall(file.read_text(encoding="utf-8", errors="ignore")))
        for file in version.glob("game/case*.js"):
            used |= places(file)
    for case_id, file in case_files(game / "cases").items():
        if case_id != without:
            used |= places(file)
    return [
        file
        for file in sorted((game / "assets").glob("*.jpg"))
        if (name := PICTURE.fullmatch(file.stem)) and name[1] not in used
    ]


def with_drawings(pictures):
    """The WebP copy, and the picture as it arrived, which the painter keeps in .art, next to its ledger, which must stay."""
    more = [
        other
        for file in pictures
        for other in (file.parents[1] / f".art/{file.stem}.raw", file.with_suffix(".webp"))
    ]
    return [*(file for file in more if file.is_file()), *pictures]


def nod_folders(nod):
    """nod's task folders and the case files in them. nod can make links, so none is followed."""
    root = (nod / "workspaces").resolve()
    for folder in sorted(root.glob("*/tasks/*")):
        if folder.is_dir() and folder == folder.resolve():
            yield folder, [file.name for file in folder.rglob("case-*.json")]


def untouched(folder):
    return max(file.lstat().st_mtime for file in (folder, *folder.rglob("*"))) < time.time() - QUIET


def finished_tasks(game, nod):
    """Without a case file nobody can tell what a folder is for, so it stays."""
    busy = being_written(game / "cases")
    return [
        folder
        for folder, names in nod_folders(nod)
        if names and not any(one in name for one in busy for name in names) and untouched(folder)
    ]


def old_trials(game):
    return [
        folder
        for folder in sorted(game.parents[1].glob("trial-*"))
        if re.fullmatch(r"trial-[\w-]+", folder.name, re.ASCII)
        and folder.is_dir()
        and not folder.is_symlink()
        and untouched(folder)
    ]


def size(paths):
    every = {file for path in paths for file in (path, *path.rglob("*"))}
    return f"{sum(file.lstat().st_blocks for file in every) * 512 / 1e6:.1f} MB"


def started(cases):
    """How often each case was played. Read only, because records.py would create a missing database."""
    file = cases / "attempts.db"
    if not file.is_file():
        return {}
    with closing(sqlite3.connect(f"{file.resolve().as_uri()}?mode=ro", uri=True)) as db:
        return dict(
            db.execute(
                "SELECT case_id, SUM(times) FROM plays WHERE what = 'started' GROUP BY case_id"
            )
        )


def describe(game):
    """One line for each case, oldest first."""
    cases = game / "cases"
    gone, plays, busy = hidden(cases), started(cases), being_written(cases)
    lines = {}
    for case_id, file in case_files(cases).items():
        c = load(file)
        made = c.get("made") or int(c["id"])  # the first cases used their time as id
        state = "private" if c.get("order", {}).get("who") == "link" else "public"
        if case_id in gone:
            state = "hidden"
        if file.name.startswith("draft-"):
            state = "being written" if case_id in busy else "failed draft"
        repo = ", also in the repo" if in_repo(game, case_id) else ""
        days = (time.time() - made / 1000) / (24 * 60 * 60)
        title, start = one_line(c["title"]), one_line(c["cities"][0]["name"])
        times = plays.get(case_id, 0)
        line = f"  {name_of(case_id)}  {state:7}  {title}, from {start}, {days:.0f} days old, played {times} times{repo}"
        lines[case_id] = (made, line)
    return [line for _, line in sorted(lines.values())]


def in_repo(game, case_id):
    return (game.parents[1] / f"incoming/game/cases/{case_id}.json").is_file()


def look(game, nod):
    cases = describe(game)
    yield f"Cases: {len(cases)}"
    yield from cases
    pictures = unused_pictures(game)
    if pictures is None:
        yield f"\nPictures: {UNSURE}"
    else:
        yield f"\nPictures nothing uses: {len(pictures)}, {size(with_drawings(pictures))}"
        yield from (f"  {file.stem}" for file in pictures)
    if (nod / "workspaces").is_dir():
        finished, every = finished_tasks(game, nod), len(list(nod_folders(nod)))
        yield f"\nFolders of nod's finished tasks: {len(finished)} of {every}, {size(finished)}"
        yield "  The others changed in the last 6 hours, belong to a case being written or hold no case, so they stay."
    else:
        yield "\nnod's folders were not found. Set NOD_DATA_ROOT"
    trials = old_trials(game)
    yield f"\nOld trials: {len(trials)}"
    yield from (f"  {folder.name}, {size([folder])}" for folder in trials)


def find_case(name, cases):
    found = [case_id for case_id in case_files(cases) if name == name_of(case_id)]
    if len(found) != 1:
        sys.exit("Nothing on the list has this name.")
    if found[0] in being_written(cases):
        sys.exit("nod is still writing this case, so it cannot be deleted.")
    return found[0]


def plan_case(name, game, nod):
    """The id of a case, everything that goes with it, and what to say about it. Its own file is last, so a second run finds it."""
    cases = game / "cases"
    case_id = find_case(name, cases)
    file = case_files(cases)[case_id]
    mine = places(file)
    unused = unused_pictures(game, without=case_id)
    pictures = [one for one in unused or [] if PICTURE.findall(one.stem)[0] in mine]
    folders = [
        folder
        for folder, names in nod_folders(nod)
        if names and all(case_id in name for name in names)
    ]
    halves = [
        half
        for stem in (case_id, f"draft-{case_id}")  # left if a save was cut off
        if (half := cases / f"{stem}.part").is_file()
    ]
    said = [
        f"The case {one_line(load(file)['title'])}: its file, its texts in the records, and:",
        f"  pictures only it uses: {', '.join(one.stem for one in pictures) or 'none'}",
        f"  folders of nod: {len(folders)}",
        "In the records stay its choices, result, cost, plays, when it was opened and started, and the kinds of its problems.",
        "The server's log and nod's own database can still quote it.",
        "The daily backups have it for up to 30 more days. To end that sooner, run the workflow backup.yml with 'Start afresh'.",
    ]
    if orders(cases).get(case_id, {}).get("status") == "done":
        said.append("Its order, with the title, leaves the queue after a restart on another day.")
    if unused is None:
        said.append(f"Its pictures stay for now. {UNSURE}")
    if in_repo(game, case_id):
        said.append(
            f"It is also in the repo, as game/cases/{case_id}.json. A deploy brings that file back, but not onto the site. "
            "A pull request must remove it there."
        )
    return case_id, [*with_drawings(pictures), *folders, *halves, file], said


def plan(name, game, nod):
    trials = {folder.name: folder for folder in old_trials(game)}
    if name == "pictures":
        pictures = unused_pictures(game)
        if pictures is None:
            sys.exit(UNSURE)
        return None, with_drawings(pictures), [file.stem for file in pictures]
    if name == "tasks":
        folders = finished_tasks(game, nod)
        return None, folders, [f"{len(folders)} folders of nod's finished tasks"]
    if name in trials:
        return None, [trials[name]], [f"The folder {name}"]
    return plan_case(name, game, nod)


def remove(path):
    """Never follows a link: rmtree and rm remove a link itself, and nothing above may have become one since the plan."""
    if path.parent != path.parent.resolve():
        raise OSError
    if path.is_symlink() or not path.is_dir():
        return path.unlink(missing_ok=True)
    try:
        shutil.rmtree(path)
    except PermissionError:
        # nod's container writes as another user. As that user and from inside the folder above, this reaches nod's files only.
        owner = f"#{path.stat().st_uid}"
        subprocess.run(
            ["sudo", "-n", "-u", owner, "rm", "-rf", "--", path.name],
            cwd=path.parent,
            check=True,
            stderr=subprocess.DEVNULL,  # it would name files, and with them the key of a private case
        )


def main(args, game, nod):
    if not args:
        return print("\n".join(look(game, nod)))
    delete = args[0] == "--delete"
    if len(args) != (3 if delete else 1) or args[-1].startswith("-"):
        sys.exit(__doc__)
    name = args[1] if delete else args[0]
    case_id, paths, said = plan(name, game, nod)
    code = short("\n".join(map(str, paths)))
    if delete and args[2] != code:
        sys.exit("This is not what was shown. Nothing was changed. Show it again.")
    print("\n".join([*said, f"Together {size(paths)}"]))
    if not delete:
        return print(f"Nothing was changed. To delete exactly this: --delete {name} {code}")
    if case_id:
        # Off the site first. The mark stays, so a deploy cannot bring back a case that is also in the repo.
        mark(game / "cases", case_id, hide=True)
        records.forget(game / "cases", case_id)
    for path in paths:
        remove(path)
    print("Deleted.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:], HERE, NOD_DATA)
    except (OSError, ValueError, LookupError, sqlite3.Error, subprocess.SubprocessError) as error:
        # Only its kind: the text can name a file, and with it the key of a private case.
        sys.exit(
            f"Stopped by {type(error).__name__}. If you were deleting, show it again and delete what is left."
        )
