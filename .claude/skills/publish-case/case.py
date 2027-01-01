"""Collects one private case for a check, and publishes it. Names cases by title, because the id is the key.

python3 case.py                      lists the private cases
python3 case.py "<title>" <folder>   saves the case, its sources and its pictures, and prints what to check
python3 case.py --publish <folder>   puts exactly the case checked in that folder on the site
python3 case.py --undo <folder>      takes it back

For a trial: --file <case.json> <folder> --site <address of a local game>
"""

import argparse
import html
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LIVE = "https://on-the-fly-canvf.sprites.app"
sys.path.insert(0, str(ROOT / "game"))
import check_case  # noqa: E402

ALL = """
import json, pathlib
for f in sorted(pathlib.Path("/home/sprite/on-the-fly/game/cases").glob("*.json")):
    if not f.name.startswith("draft-"):
        c = json.loads(f.read_text())
        if "order" in c:
            print(json.dumps(c))
"""


def on_sprite(*command, text=None):
    try:
        done = run_there(command, text)
    except subprocess.TimeoutExpired:
        # "from None", because the error itself names the command, and with it the id
        raise SystemExit(
            "The Sprite did not answer in a minute. Look before you try again."
        ) from None
    if done.returncode:
        # The command may hold the id, which is the key of a private case.
        said = (done.stderr or done.stdout).strip()[-400:]
        for word in command:
            said = said.replace(word, "...")
        sys.exit(f"The Sprite said: {said}")
    return done.stdout


def run_there(command, text):
    return subprocess.run(
        [
            "fly",
            "sprites",
            "exec",
            "-s",
            "on-the-fly",
            *(["--stdin"] if text else []),
            "--",
            *command,
        ],
        input=text,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def ordered():
    lines = on_sprite("python3", "-", text=ALL).splitlines()
    return [json.loads(line) for line in lines if line.startswith("{")]


def named(title):
    found = [c for c in ordered() if c["title"].casefold() == title.casefold()]
    if len(found) != 1:
        sys.exit(f"{len(found)} cases have this title")
    return found[0]


def get(address):
    request = urllib.request.Request(address, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=20) as reply:
        return reply.read()


def plain(page):
    page = re.sub(r"(?s)<(script|style)\b.*?</\1>|<sup\b.*?</sup>", " ", page)
    page = re.sub(r"</(p|li|td|th|h\d|div)>", ". ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", page)))


def closest(fact, text):
    """The two sentences that share the most words with the fact. Numbers count three times."""
    words = {w for w in re.findall(r"\w+", fact.casefold()) if len(w) > 3 or w.isdigit()}
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if 20 < len(s) < 600]

    def shared(sentence):
        both = words & set(re.findall(r"\w+", sentence.casefold()))
        return sum(3 if w.isdigit() else 1 for w in both)

    return sorted(sentences, key=shared, reverse=True)[:2]


def collect(c, folder, site):
    if folder.resolve().is_relative_to(ROOT):
        sys.exit("Take a folder outside the repo: the case file holds the key.")
    stops = []
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "case.json").write_text(json.dumps({**c, "site": site}))
    print(f"# {c['title']}\ntwist: {c.get('twist')}, thief: {c['thief']}")
    stops += [f"rule: {one}" for one in check_case.failures(c)]
    for key in ("briefing", "win", "lose", "wrongWarrant", "note", "quip"):
        print(f"{key}: {c.get(key)}")
    if c.get("cover"):
        start = c["cities"][0]
        print(
            f"picture: city-{c['cover']}={c['stolen']}. Behind it: {start['name']}, {start['country']}"
        )
        try:
            (folder / "cover.jpg").write_bytes(get(f"{site}/assets/city-{c['cover']}.jpg"))
        except OSError as error:
            stops.append(f"no cover: {error}")
    pages = {}
    for n, city in enumerate(c["cities"], 1):
        print(f"\n## {n}. {city['name']}, {city['country']}\n{city['arrival']}")
        print(
            f"picture: city-{city['id']}={city['name']}, {city['country']}. {city.get('scene') or ''}"
        )
        for w in city["witnesses"]:
            lie = f", LIES: {w['lie']}" if w.get("lie") else ""
            print(f"- {w['role']} ({w['kind']}{lie}): {w['says']}")
        for flight in city["flights"]:
            right = flight.get("wrongLine") or "the right one"
            facts = "; ".join(flight.get("facts") or [flight.get("hint") or "no facts"])
            print(f"- route to {flight['name']} ({facts}): {right}")
        for fact in city["learned"]:
            url = fact["url"]
            if url not in pages:
                try:
                    pages[url] = plain(get(url).decode("utf-8", "replace"))
                except OSError as error:
                    pages[url] = ""
                    stops.append(f"source does not open: {url} {error}")
                (folder / f"source-{len(pages)}.txt").write_text(f"{url}\n{pages[url]}")
            print(f"  FACT {fact['fact']}\n    {url}")
            for sentence in closest(fact["fact"], pages[url]):
                print(f"    > {sentence}")
    inputs = []
    for n, city in enumerate(c["cities"], 1):
        file = folder / f"picture-{n}.jpg"
        try:
            file.write_bytes(get(f"{site}/assets/city-{city['id']}.jpg"))
            inputs += ["-i", str(file)]
        except OSError as error:
            stops.append(f"no picture for {city['name']}: {error}")
    count = len(inputs) // 2
    if count == len(c["cities"]):  # with a gap the order would mislead
        sizes = "".join(f"[{i}]scale=600:400[p{i}];" for i in range(count))
        row = "".join(f"[p{i}]" for i in range(count))
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", f"{sizes}{row}hstack={count}",
             str(folder / "pictures.jpg")],
            check=True,
        )  # fmt: skip
    print("\nSTOPS:", *stops or ["none found by the script"], sep="\n- ")
    sys.exit(bool(stops))


def publish(folder, undo):
    checked = json.loads((folder / "case.json").read_text())
    c = next((one for one in ordered() if one["id"] == checked["id"]), None)
    if not c or any(c[key] != checked[key] for key in ("title", "cities", "suspects", "thief")):
        sys.exit("This is not the case that was checked. Collect it again.")
    option = ["--undo"] if undo else []
    on_sprite("python3", "/home/sprite/on-the-fly/game/publish.py", *option, c["id"])
    public = any(one.get("id") == c["id"] for one in json.loads(get(f"{LIVE}/api/cases")))
    if public == undo:
        sys.exit("The public list did not change")
    print(c["title"], "is private again" if undo else "is public now")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("title", nargs="?")
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--file", action="store_true")
    parser.add_argument("--site", default=LIVE)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--undo", action="store_true")
    args = parser.parse_args()
    if args.publish or args.undo:
        if not args.title or args.folder or args.publish == args.undo:
            sys.exit(__doc__)
        publish(Path(args.title), args.undo)
    elif args.title and args.folder:
        c = json.loads(Path(args.title).read_text()) if args.file else named(args.title)
        collect(c, args.folder, args.site)
    elif args.title:
        sys.exit(__doc__)
    else:
        for c in ordered():
            if c["order"].get("who") == "link":
                print(f"{c['title']}, from {c['cities'][0]['name']}, twist: {c.get('twist')}")


if __name__ == "__main__":
    main()
