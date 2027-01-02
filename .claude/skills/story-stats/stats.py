"""Shows how the stories are played and which private ones were made. Reads only, and asks no AI.

python3 stats.py                    asks the Sprite, by sending it this file, then prints the numbers and opens them as a page
python3 stats.py --all              the same, with our own orders and everything from before the launch
python3 stats.py <cases> [<day>]    the half that runs there: prints the numbers of a folder of cases as JSON, since that day

Never gives away the title, an id or the stops of a private story: an id opens it, and a title could tell who ordered it.
The place somebody chose, such as Berlin, is shown.
"""

import json
import sqlite3
import subprocess
import sys
import tempfile
import webbrowser
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

LIVE = "/home/sprite/on-the-fly/game/cases"
LAUNCH = "2027-01-02"  # UTC. What came before was mostly us, trying things out
ENDINGS = {
    "won": "won",
    "wrongWarrant": "wrong arrest",
    "timeout": "out of time",
    "gaveUp": "given up",
}
MORE = {
    **{f"stop{n}": f"reached stop {n}" for n in range(2, 6)},
    **{f"rank{n}": f"rank {n}" for n in range(1, 4)},
    "buyer": "caught the buyer too",
    "liar": "named the liar",
    "honest": "blamed an honest witness",
    "unsure": "could not tell who lied",
    "vesper": "in Vesper mode",
    "vesperCaught": "caught Vesper",
}


def played(count):
    if not count:
        return "not played yet"
    ended = [f"{count[word]} {name}" for word, name in ENDINGS.items() if count[word]]
    open_ = count["started"] - sum(count[word] for word in ENDINGS)
    if open_ > 0:
        ended.append(f"{open_} without an ending")
    more = [f"{count[word]} {name}" for word, name in MORE.items() if count[word]]
    return f"{count['started']} started: {', '.join(ended)}" + (
        f" ({', '.join(more)})" if more else ""
    )


def hidden(cases):
    if not (cases / "cases.db").is_file():
        return set()
    db = sqlite3.connect(f"file:{cases / 'cases.db'}?mode=ro", uri=True, timeout=10)
    found = {row[0] for row in db.execute("SELECT id FROM hidden")}
    db.close()
    return found


def collect(cases, launch=""):
    """Everything the text and the page need, without any id. It runs on the Sprite, so only this leaves it.

    With the day of the launch, only what players did since then, and one line about the rest."""
    sys.path.append(str(cases.parent))
    import records  # noqa: PLC0415 - lies next to the cases

    db = sqlite3.connect(f"file:{cases / 'attempts.db'}?mode=ro", uri=True, timeout=10)
    plays: dict[str, Counter] = {}
    for case_id, what, times in db.execute(
        "SELECT case_id, what, SUM(times) FROM plays WHERE day >= ? GROUP BY case_id, what",
        (launch,),
    ):
        plays.setdefault(case_id, Counter())[what] = times
    (since,) = db.execute("SELECT MIN(day) FROM plays").fetchone()
    (earlier,) = db.execute(
        "SELECT COALESCE(SUM(times), 0) FROM plays WHERE what = 'started' AND day < ?", (launch,)
    ).fetchone()
    openings = {}
    # The server adds this table with the first record it writes after the update that brought it.
    if db.execute("SELECT 1 FROM sqlite_master WHERE name = 'moments'").fetchone():
        for case_id, first, last in db.execute(
            "SELECT case_id, MIN(at), MAX(at) FROM moments WHERE what = 'opened' AND at >= ? "
            "GROUP BY case_id",
            (launch,),
        ):
            openings[case_id] = {"first": first, "last": last}
    db.row_factory = sqlite3.Row
    orders = {
        row["id"]: dict(row)
        for row in db.execute(
            # With *, because the server adds players with the first record after the update that brought it.
            "SELECT COALESCE(result, 'not finished') outcome, attempts.*, "
            "ROUND((JULIANDAY(ended) - JULIANDAY(started)) * 1440) minutes, "
            "(SELECT SUM(cost) FROM calls WHERE attempt = id) cost, "
            "(SELECT COALESCE(MAX(draft), 0) FROM problems WHERE attempt = id AND problem NOT LIKE 'stopped%') drafts "
            "FROM attempts ORDER BY started, rowid"
        )
    }
    found = {
        (row[0], records.kind(row[1]))
        for row in db.execute(
            "SELECT attempt, problem FROM problems WHERE problem NOT LIKE 'stopped%'"
        )
    }
    warnings = records.warnings(db)
    db.close()

    taken_off = hidden(cases)
    public, private, created = dict(records.BUILT_IN), {}, {}
    for file in cases.glob("*.json"):
        if not file.name.startswith("draft-"):
            c = json.loads(file.read_text())
            order = c.get("order", {})
            # The first cases used their time as id. Only the minute leaves the Sprite, never the id.
            if made := c.get("made") or (file.stem.isdecimal() and int(file.stem)):
                created[file.stem] = f"{datetime.fromtimestamp(made / 1000, UTC):%Y-%m-%d %H:%M}"
            if order.get("who") == "link":
                private[file.stem] = order
            else:
                public[file.stem] = c["title"]

    def by_players(order):
        return order.get("started", "") >= launch and not (launch and order.get("ours"))

    def from_us(case_id):
        order = orders.get(case_id, {})
        if order.get("ours"):
            return " (our own order)"
        return "" if by_players(order) else " (ordered before the launch)"

    def told(case_id):
        return {
            "hidden": case_id in taken_off,
            "plays": plays.get(case_id, {}),
            "created": created.get(case_id),
            **openings.get(case_id, {"first": None, "last": None}),
        }

    chosen = ("place", "loot", "subject", "mood", "players")
    counted = {one: order for one, order in orders.items() if by_players(order)}
    shown = [one for one in private if one in counted or one in plays or not launch]
    return {
        "launch": launch,
        "before": {
            "plays": earlier,
            "orders": sum(order["started"] < launch for order in orders.values()),
        },
        "ours": sum(bool(o.get("ours")) and o["started"] >= launch for o in orders.values()),
        "since": since,
        "openings_since": min((one["first"] for one in openings.values()), default=None),
        "public": sorted(
            ({"title": title, **told(one)} for one, title in public.items()),
            key=lambda story: -story["plays"].get("started", 0),
        ),
        "private": [
            {
                "chosen": ", ".join(private[one].get(key) or "any" for key in chosen)
                + from_us(one),
                **{
                    key: orders.get(one, {}).get(key)
                    for key in ("started", "minutes", "cost", "drafts")
                },
                **told(one),
            }
            for one in sorted(shown, key=lambda one: orders.get(one, {}).get("started", ""))
        ],
        "orders": [
            {
                "chosen": ", ".join(order.get(key) or "any" for key in chosen),
                "result": order["outcome"],
                **{key: order[key] for key in ("started", "minutes", "cost", "drafts")},
                "gone": order["result"] == "done" and one not in {*public, *private},
            }
            for one, order in counted.items()
        ],
        "problems": Counter(kind for _, kind in found).most_common(),
        "warnings": sorted(warnings.items(), key=lambda one: -one[1]["warned"]),
        "lost": sum(
            (count for one, count in plays.items() if one not in {*public, *private}), Counter()
        ),
    }


def moments(story):
    made = f"created {story['created']} UTC" if story["created"] else "created: not known"
    if not story["first"]:
        return f"{made}, no opening counted"
    return f"{made}, first opened {story['first']} UTC, last opened {story['last']} UTC"


def text(data):
    def hint(story):
        return " (hidden)" if story["hidden"] else ""

    yield f"Plays are counted since {data['since'] or 'now: nobody has played yet'}. Stops, ranks, buyer and liar only since 28 December 2026, 11:26 Berlin."
    if data["launch"]:
        before = data["before"]
        yield (
            f"Only players, since the launch on {data['launch']} (UTC). Left out: {before['plays']} chases and "
            f"{before['orders']} orders from before, and {data['ours']} orders of our own since. --all shows them."
        )
    since = data["openings_since"]
    yield f"Openings are counted since {since} UTC." if since else "Openings are not counted yet."
    yield "\nPublic stories"
    for story in data["public"]:
        yield f"  {story['title']}{hint(story)}: {played(Counter(story['plays']))}"
        yield f"      {moments(story)}"

    private = data["private"]
    total = sum((Counter(story["plays"]) for story in private), Counter())
    kept = "ordered or played since" if data["launch"] else "saved"
    yield f"\nPrivate stories: {len(private)} {kept}, {played(total)}"
    for story in private:
        started, minutes, cost, drafts = (
            story[key] for key in ("started", "minutes", "cost", "drafts")
        )
        yield f"  {f'{started} UTC' if started else 'before the records'}  {story['chosen']}{hint(story)}"
        made = [
            f"{minutes:.0f} minutes" if minutes is not None else "",
            f"${cost:.2f} for nod" if cost else "",
            f"unfair drafts: {drafts}" if drafts else "",
        ]
        yield "      " + "; ".join([*filter(None, made), played(Counter(story["plays"]))])
        yield f"      {moments(story)}"

    orders = data["orders"]
    yield f"\nOrders since the {'launch' if data['launch'] else 'records began'}: {len(orders)}"
    for result, number in Counter(order["result"] for order in orders).most_common():
        yield f"  {number} {result}"
    if gone := sum(order["gone"] for order in orders):
        yield f"  {gone} finished stories were deleted since"
    if data["lost"]:
        yield f"  Plays of deleted stories: {played(Counter(data['lost']))}"
    if data["warnings"]:
        yield "\nOf all orders, ours and older ones too: first drafts that had a problem although nod was warned, and without a warning"
        for name, n in data["warnings"]:
            yield f"  {n['again']} of {n['warned']}, {n['anyway']} of {n['unwarned']}: {name}"


def page(data, body=None):
    """base.html holds the look and the helpers. The cost-check skill puts its own body under it."""
    # A "<" in a title could end the script the data lies in.
    safe = json.dumps(data).replace("<", "\\u003c")
    here = Path(__file__).parent  # not a default value above: on the Sprite this file has no name
    base = (here / "base.html").read_text()
    return base.replace('"DATA"', safe) + (body or here / "page.html").read_text()


def show(name, html):
    file = Path(tempfile.mkdtemp(prefix=f"{name}-")) / f"{name}.html"
    file.write_text(html)
    webbrowser.open(file.as_uri())
    print(f"\nOpened {file}")


def ask_the_sprite(script=None, *more):
    done = subprocess.run(
        [
            "fly",
            "sprites",
            "exec",
            "-s",
            "on-the-fly",
            "--stdin",
            "--",
            "python3",
            "-",
            LIVE,
            *more,
        ],
        input=(script or Path(__file__)).read_text(),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if done.returncode:
        sys.exit(f"The Sprite said: {(done.stderr or done.stdout).strip()[-400:]}")
    return json.loads(done.stdout)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "--all":
        try:
            print(json.dumps(collect(Path(sys.argv[1]), *sys.argv[2:3])))
        except Exception as error:  # its text can hold the name of a file, which is the id
            sys.exit(f"The records could not be read: {type(error).__name__}")
    else:
        numbers = ask_the_sprite(None, *([] if "--all" in sys.argv else [LAUNCH]))
        print("\n".join(text(numbers)))
        show("story-stats", page(numbers))
