"""The owner's own browsers, each with the Chief's badge. Their orders do not count towards the five a day of a connection.

python3 devices.py                 lists them, and the links that wait
python3 devices.py add <name>      prints a link that adds one browser: once, and within 15 minutes
python3 devices.py remove <name>   ends that device at once, and a link that waits for it

The browser makes up its own secret and sends it with the code of the link. Only hashes are kept here, so
neither this file nor a used link lets anybody in. A new link for a name replaces its device when it is used.
"""

import contextlib
import fcntl
import hashlib
import json
import os
import re
import secrets
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

# Beside the folder of the game, like the Worker's secret, where a deploy never touches it.
FILE = Path(__file__).resolve().parents[2] / "order-devices.json"
OPEN_FOR = 15 * 60  # seconds
SITE = "https://onthefly.cc"

clock = time.time


def code_of(secret):
    """Enough without a salt, because both kinds of secret are random and long."""
    return hashlib.sha256(secret.encode()).hexdigest()


def everything():
    """The devices by name, and the links by their hash."""
    try:
        kept = json.loads(FILE.read_text())
        if isinstance(kept["devices"], dict) and isinstance(kept["links"], dict):
            return kept
    except FileNotFoundError:
        return {"devices": {}, "links": {}}
    except (ValueError, TypeError, KeyError):
        pass
    raise ValueError(f"{FILE.name} is damaged")


@contextlib.contextmanager
def changing():
    """One change at a time, also between the server and the command. A failed one leaves the file as it was."""
    private = {"flags": os.O_CREAT | os.O_WRONLY | os.O_TRUNC, "mode": 0o600}
    lock = os.open(FILE.with_suffix(".lock"), **private)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        kept = everything()
        before = json.dumps(kept)
        kept["links"] = {
            code: link for code, link in kept["links"].items() if clock() < link["until"]
        }
        yield kept
        if json.dumps(kept) == before:
            return
        part = FILE.with_suffix(".part")
        with os.fdopen(os.open(part, **private), "w") as file:
            json.dump(kept, file)
        part.replace(FILE)
    finally:
        os.close(lock)


def known(secret):
    if not secret:
        return False
    try:
        return code_of(secret) in [one["secret"] for one in everything()["devices"].values()]
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
    ) as error:  # an order still works, with the limit
        print("devices not readable:", repr(error), flush=True)
        return False


def link_for(name):
    """The code for a link. An older link for this name ends."""
    code = secrets.token_urlsafe(32)
    with changing() as kept:
        kept["links"] = {one: link for one, link in kept["links"].items() if link["name"] != name}
        kept["links"][code_of(code)] = {"name": name, "until": clock() + OPEN_FOR}
    return code


def add(code, secret):
    """Whether the browser with this secret is a device now."""
    if not isinstance(code, str) or not re.fullmatch(r"[\w-]{43}", code, re.ASCII):
        return False
    if not isinstance(secret, str) or not re.fullmatch(r"[0-9a-f]{64}", secret):
        return False
    with changing() as kept:
        link = kept["links"].pop(code_of(code), None)
        mine = code_of(secret)
        if not link:  # its first answer may have been lost
            pair = mine, code_of(code)
            return pair in [(one["secret"], one["link"]) for one in kept["devices"].values()]
        others = {name: one for name, one in kept["devices"].items() if one["secret"] != mine}
        since = f"{datetime.fromtimestamp(clock(), UTC):%F}"
        kept["devices"] = {
            **others,
            link["name"]: {"secret": mine, "link": code_of(code), "since": since},
        }
        return True


def remove(name):
    with changing() as kept:
        waiting = [code for code, link in kept["links"].items() if link["name"] == name]
        for code in waiting:
            del kept["links"][code]
        return bool(kept["devices"].pop(name, None) or waiting)


def main(words):
    match words:
        case []:
            kept = everything()
            for name, one in kept["devices"].items():
                print(f"{name}: added on {one['since']}")
            waiting = [link for link in kept["links"].values() if clock() < link["until"]]
            for link in waiting:
                print(f"{link['name']}: a link waits to be opened")
            if not kept["devices"] and not waiting:
                print("No devices.")
        case ["add", name] if re.fullmatch(r"[\w -]{1,30}", name):
            print(f"{SITE}/story#device={link_for(name)}")
            print("Open it on that device within 15 minutes. It works once.")
        case ["remove", name]:
            if not remove(name):
                sys.exit("There is no device with this name. Nothing was changed.")
            print("Removed. It has the limit of five again.")
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
