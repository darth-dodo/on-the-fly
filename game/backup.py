"""Keeps a copy of the stories players ordered in a private bucket at Cloudflare, one for each of the last 30 days.

python3 backup.py                         makes the copy of today, reads it back, and deletes what is older than 30 days
python3 backup.py --try                   brings the newest copy back into a folder that is then deleted, and checks it
python3 backup.py --afresh                makes the copy of today and deletes every other one, so a deleted story is gone
python3 backup.py --restore <day> <folder>  brings a day such as 2027-01-31 back into a new folder, for an emergency

Reads three lines: the address of the bucket, the id of its key and the secret. They are never saved here.
What it prints is public, because GitHub shows it to everybody. So it prints numbers, and never an id, a title or a place.

In the bucket: days/<day>.tar.gz has the stories, the queue and both databases. days/<day>.json names the pictures
of that day. pictures/ has each picture once, because there are many and they do not change.
"""

import hashlib
import hmac
import io
import json
import re
import sqlite3
import sys
import tarfile
import time
import urllib.error
import urllib.request
from contextlib import closing
from datetime import UTC, datetime, timedelta
from html import unescape
from http.client import HTTPException
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote, urlsplit

HERE = Path(__file__).resolve().parent
KEEP = 30  # days. The privacy page names this number
TRIES = 3
PAUSE = 5  # seconds
DATABASES = ("cases.db", "attempts.db")
DAY = re.compile(r"days/(\d{4}-\d\d-\d\d)\.(?:tar\.gz|json)", re.ASCII)
PICTURE = re.compile(r"(?:city|card)-[a-z]+\.(?:jpg|webp)")
ADDRESS = re.compile(r"https://[\w.-]+\.r2\.cloudflarestorage\.com/[a-z0-9-]+", re.ASCII)


class Problem(Exception):
    """Something to tell the owner. Its words are ours, so they can be printed."""


class Bucket:
    """The few requests we need of Amazon's S3, which Cloudflare's R2 understands too."""

    def __init__(self, address, key, secret):
        self.address, self.key, self.secret = address, key, secret

    def ask(self, method, name="", body=b"", **query):
        for left in reversed(range(TRIES)):
            try:
                with urllib.request.urlopen(
                    self.signed(method, name, body, query), timeout=60
                ) as answer:
                    return answer.read()
            except urllib.error.HTTPError as error:
                error.close()
                if (error.code < 500 and error.code != 429) or not left:
                    raise Problem(f"The bucket answers {error.code} to {method}") from None
            except (OSError, HTTPException) as error:
                if not left:
                    raise Problem(f"The bucket cannot be reached: {type(error).__name__}") from None
            time.sleep(PAUSE)

    def signed(self, method, name, body, query):
        """https://docs.aws.amazon.com/AmazonS3/latest/API/sig-v4-header-based-auth.html"""
        url = urlsplit(f"{self.address}/{quote(name)}" if name else self.address)
        asked = "&".join(f"{k}={quote(v, safe='')}" for k, v in sorted(query.items()))
        now = f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}"
        digest = hashlib.sha256(body).hexdigest()
        headers = {"host": url.netloc, "x-amz-content-sha256": digest, "x-amz-date": now}
        names = ";".join(headers)
        lines = [f"{k}:{v}" for k, v in headers.items()]
        request = "\n".join([method, url.path, asked, *lines, "", names, digest])
        scope = f"{now[:8]}/auto/s3/aws4_request"
        text = f"AWS4-HMAC-SHA256\n{now}\n{scope}\n{hashlib.sha256(request.encode()).hexdigest()}"
        key = f"AWS4{self.secret}".encode()
        for part in (*scope.split("/"), text):
            key = hmac.digest(key, part.encode(), "sha256")
        headers["authorization"] = (
            f"AWS4-HMAC-SHA256 Credential={self.key}/{scope}, SignedHeaders={names}, Signature={key.hex()}"
        )
        address = f"{url.scheme}://{url.netloc}{url.path}{'?' + asked if asked else ''}"
        return urllib.request.Request(address, body or None, headers, method=method)

    def sizes(self):
        """Every file in the bucket with its size. A page of the list has up to 1000. All names are ours and need no decoding."""
        found: dict[str, int] = {}
        more: dict[str, str] = {}
        while True:
            page = self.ask("GET", **{"list-type": "2", **more}).decode()
            for one in re.findall(r"<Contents>(.*?)</Contents>", page, re.S):
                name, size = re.search(r"<Key>(.*?)</Key>", one), re.search(r"<Size>(\d+)<", one)
                if not name or not size:
                    raise Problem("The bucket sent a list that cannot be read")
                found[name[1]] = int(size[1])
            token = re.search(r"<NextContinuationToken>(.*?)</NextContinuationToken>", page)
            if not token:
                return found
            more = {"continuation-token": unescape(token[1])}


def days_in(names):
    return sorted({day[1] for name in names if (day := DAY.fullmatch(name))})


def complete(names):
    """The days that can come back. The archive is sent last, so one without it was cut off."""
    return [
        day for day in days_in(names) if {f"days/{day}.json", f"days/{day}.tar.gz"} <= set(names)
    ]


def note_of(bucket, day):
    return json.loads(bucket.ask("GET", f"days/{day}.json"))


def in_repo(game, name):
    """The last deploy left the repo in incoming/."""
    return (game.parents[1] / "incoming/game" / name).is_file()


def own_pictures(game):
    """Those that came with ordered stories."""
    return {
        file.name: file
        for file in sorted((game / "assets").iterdir())
        if PICTURE.fullmatch(file.name) and not in_repo(game, f"assets/{file.name}")
    }


def packed(cases):
    """The stories, drafts too, the queue and the databases as one file, and the names of the stories."""
    packet = io.BytesIO()
    stories = sorted(cases.glob("*.json"))
    with TemporaryDirectory() as folder, tarfile.open(fileobj=packet, mode="w:gz") as tar:
        for file in (*stories, cases / "queue"):
            if file.is_file():
                tar.add(file, file.name)
        for name in DATABASES:
            if not (cases / name).is_file():
                continue
            # SQLite makes the copy, because a plain one could catch the file in the middle of a change.
            # And this kind of copy leaves out what was deleted, which a database file can hold for long.
            live = f"{(cases / name).resolve().as_uri()}?mode=ro"
            with closing(sqlite3.connect(live, uri=True)) as db:
                db.execute("VACUUM INTO ?", (str(Path(folder) / name),))
            tar.add(Path(folder) / name, name)
    return packet.getvalue(), [file.name for file in stories]


def back_up(bucket, game, today, afresh=False):
    there = bucket.sizes()
    packet, stories = packed(game / "cases")
    ordered = sum(not in_repo(game, f"cases/{name}") for name in stories)
    before = [day for day in complete(there) if day != today]
    # After a loss on the server, 30 empty copies would push out the last good one.
    if not afresh and before and ordered < note_of(bucket, before[-1])["ordered"] / 2:
        raise Problem(
            "More than half of the ordered stories are gone since the last copy. Nothing was changed. "
            "If they were deleted on purpose, start afresh"
        )
    pictures = own_pictures(game)
    sizes = {name: file.stat().st_size for name, file in pictures.items()}
    new = [name for name, size in sizes.items() if there.get(f"pictures/{name}") != size]
    for name in new:
        bucket.ask("PUT", f"pictures/{name}", pictures[name].read_bytes())
    note = json.dumps({"stories": len(stories), "ordered": ordered, "pictures": sizes}).encode()
    bucket.ask("PUT", f"days/{today}.json", note)
    bucket.ask("PUT", f"days/{today}.tar.gz", packet)
    if bucket.ask("GET", f"days/{today}.tar.gz") != packet or note_of(bucket, today) != json.loads(
        note
    ):
        raise Problem("The copy came back different. Nothing old was deleted")
    print(
        f"Saved {len(stories)} stories, {ordered} of them only here, and {len(sizes)} pictures, {len(new)} of them new"
    )
    clean_up(bucket, today, afresh)


def clean_up(bucket, today, afresh):
    """Old days go first, then every picture that none of the days left still needs."""
    there = bucket.sizes()
    oldest = f"{datetime.fromisoformat(today) - timedelta(days=KEEP - 1):%Y-%m-%d}"
    old = [day for day in days_in(there) if (day != today if afresh else day < oldest)]
    kept = [day for day in days_in(there) if day not in old and f"days/{day}.json" in there]
    needed = {f"pictures/{name}" for day in kept for name in note_of(bucket, day)["pictures"]}
    unused = [name for name in there if name.startswith("pictures/") and name not in needed]
    for name in [name for day in old for name in (f"days/{day}.tar.gz", f"days/{day}.json")]:
        bucket.ask("DELETE", name)
    for name in unused:
        bucket.ask("DELETE", name)
    size = sum(there[name] for name in {*there} - {*unused} if name.startswith("pictures/"))
    size += sum(there.get(f"days/{day}{end}", 0) for day in kept for end in (".json", ".tar.gz"))
    print(
        f"Deleted {len(old)} old days and {len(unused)} pictures. The bucket has {len(kept)} days and {size / 1e6:.0f} MB"
    )


def restore(bucket, day, folder):
    """Into cases/ and assets/ in an empty folder, never over the live game. Everything is opened once, so it is known to work."""
    if day not in complete(bucket.sizes()):
        raise Problem("There is no complete copy of this day")
    cases, assets = folder / "cases", folder / "assets"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise Problem("The folder is not empty. Nothing was changed")
    assets.mkdir()
    with tarfile.open(fileobj=io.BytesIO(bucket.ask("GET", f"days/{day}.tar.gz"))) as tar:
        tar.extractall(cases, filter="data")
    note, stories, damaged = note_of(bucket, day), list(cases.glob("*.json")), 0
    for file in (*stories, cases / "queue"):
        try:
            json.loads(file.read_text(encoding="utf-8")) if file.is_file() else None
        except ValueError:
            damaged += 1
    for name in DATABASES:
        if (cases / name).is_file():
            with closing(sqlite3.connect(cases / name)) as db:
                damaged += db.execute("PRAGMA integrity_check").fetchone() != ("ok",)
    for name, size in note["pictures"].items():
        if not PICTURE.fullmatch(name):
            raise Problem("The copy names a picture that is none of ours")
        picture = bucket.ask("GET", f"pictures/{name}")
        (assets / name).write_bytes(picture)
        damaged += len(picture) != size
    print(f"Brought back {len(stories)} stories and {len(note['pictures'])} pictures of {day}")
    if damaged or len(stories) != note["stories"]:
        raise Problem(f"The copy is not whole: {damaged} damaged files")


def try_restore(bucket):
    days = complete(bucket.sizes())
    if not days:
        raise Problem("There is no copy yet")
    with TemporaryDirectory() as folder:
        restore(bucket, days[-1], Path(folder))
    print("All of them open. The folder is deleted again")


def main(args, lines, game=HERE, allowed=ADDRESS):
    keys = [line.strip() for line in lines]
    if len(keys) != 3 or not all(keys):
        raise Problem(
            "The address, the id of the key and the secret must come in, one on each line"
        )
    if not allowed.fullmatch(keys[0]):
        raise Problem(
            "The address must look like https://<account>.r2.cloudflarestorage.com/<bucket>"
        )
    bucket, today = Bucket(*keys), f"{datetime.now(UTC):%Y-%m-%d}"
    match args:
        case []:
            back_up(bucket, game, today)
        case ["--afresh"]:
            back_up(bucket, game, today, afresh=True)
        case ["--try"]:
            try_restore(bucket)
        case ["--restore", day, folder]:
            restore(bucket, day, Path(folder))
        case _:
            raise Problem("No such option. The top of backup.py lists them")


if __name__ == "__main__":
    try:
        main(sys.argv[1:], sys.stdin.read().splitlines())
    except Problem as problem:
        sys.exit(f"THE BACKUP FAILED: {problem}")
    except (
        Exception
    ) as error:  # only its kind: the text can name a file, and with it the key of a private case
        sys.exit(f"THE BACKUP FAILED: {type(error).__name__}")
