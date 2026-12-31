"""How often one visitor may ask. Counted in memory only, under a code that stands for the address.
The orders of the day are in the computer's shared memory, which a restart of the game does not clear.

The Worker at onthefly.cc sends each visitor's address, and a secret that proves it was the Worker.
Everybody who comes another way counts as one visitor, because anyone can invent an address.
Without the secret all visitors would look like one, so then nothing is limited.
"""

import contextlib
import hashlib
import hmac
import ipaddress
import json
import math
import os
import secrets
import threading
import time
from pathlib import Path


def secret_in(file):
    """The secret without the line break an editor adds: with it nobody would be known, and nothing would say so."""
    return (os.environ.get("WORKER_SECRET") or (file.read_text() if file.is_file() else "")).strip()


# Beside the folder of the game, /home/sprite/worker-secret on the Sprite, where a deploy never touches it.
SECRET = secret_in(Path(__file__).resolve().parents[2] / "worker-secret")
ADDRESS_HEADER = "X-Visitor-Address"
SECRET_HEADER = "X-Worker-Secret"  # noqa: S105, the name of the header
# In the same place. Read at each order, so a new pass ends the old one at once.
PASS = Path(__file__).resolve().parents[2] / "order-pass"
PASS_HEADER = "X-Order-Pass"  # noqa: S105, a name too
DAY = 24 * 60 * 60
LIMITS = {
    "order": (5, DAY),
    "play": (60, 60),
    "api": (120, 60),
    "page": (600, 60),
}  # times, seconds. A whole game takes 67 pages and 1 call
MOST_VISITORS = 10_000  # for each kind, a few megabytes together
# Named after the folder of the game, so a second copy, like the one a deploy tries first, has its own.
ORDERS = Path("/dev/shm") / f"orders{str(Path(__file__).resolve().parent).replace('/', '-')}"  # noqa: S108  # nosec B108

clock = time.time
lock = threading.Lock()
windows: dict[str, tuple[int, dict[bytes, int]]] = {}  # kind to its window and the counts in it
key = b""


def address_in(headers):
    """Who asks: an address, "" for everybody who did not come through the Worker, None without limits."""
    if not SECRET:
        return None
    if not hmac.compare_digest(headers.get(SECRET_HEADER, "").encode(), SECRET.encode()):
        return ""
    try:
        address = ipaddress.ip_address(headers.get(ADDRESS_HEADER, ""))
        if isinstance(address, ipaddress.IPv4Address):
            return str(address)
        # One home gets at least a /64 and can use any address in it.
        return str(address.ipv4_mapped or ipaddress.ip_network((int(address), 64), strict=False))
    except ValueError:
        return ""


def who_orders(headers):
    """Like address_in, but None, so without a limit, for a browser with the pass of the owner."""
    try:
        password = PASS.read_bytes().strip()
    except OSError:  # nobody has a pass
        password = b""
    if password and hmac.compare_digest(headers.get(PASS_HEADER, "").encode(), password):
        return None
    return address_in(headers)


def only_in_memory(folder, mounts=Path("/proc/mounts")):
    """The privacy page promises that the codes never reach a disk, and a folder of this name could be on one."""
    try:
        lines = [line.split() for line in mounts.read_text().splitlines()]
    except OSError:  # not Linux
        return False
    return [kind for _, place, kind, *_ in lines if place == str(folder)][-1:] == ["tmpfs"]


def keep_orders():
    """For the next version of the game. If it fails, the orders still count until a restart."""
    window, seen = windows["order"]
    counts = {visitor.hex(): count for visitor, count in seen.items()}
    part = ORDERS.with_name(ORDERS.name + ".part")
    try:
        if not only_in_memory(ORDERS.parent):
            raise OSError("no folder that is only in memory")
        part.unlink(missing_ok=True)
        with os.fdopen(os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
            json.dump({"window": window, "key": key.hex(), "counts": counts}, file)
        part.replace(ORDERS)
    except OSError as error:
        print("order counts not kept:", repr(error), flush=True)


def kept_orders(window):
    """The key and the counts of this day, new ones if there are none. Those of another day are removed."""
    try:
        kept = json.loads(ORDERS.read_text())
        if kept["window"] == window:
            old_key = bytes.fromhex(kept["key"])
            counts = {bytes.fromhex(code): int(count) for code, count in kept["counts"].items()}
            if len(old_key) == 32:
                return old_key, counts
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        pass  # none yet, or damaged
    with contextlib.suppress(OSError):
        ORDERS.unlink(missing_ok=True)
    return secrets.token_bytes(32), {}


def take(kind, address):
    """Counts one request. Returns None, or when the limit is reached, the seconds until it opens again."""
    global key
    if address is None:
        return None
    with lock:
        now = clock()
        for name, (_, length) in LIMITS.items():
            window = int(now // length)  # days begin at midnight UTC
            if name not in windows or windows[name][0] != window:
                windows[name] = window, {}
                if name == "order":
                    key, counts = kept_orders(window)
                    windows[name] = window, counts
        most, length = LIMITS[kind]
        seen = windows[kind][1]
        visitor = hmac.digest(key, address.encode(), hashlib.sha256)
        if seen.get(visitor, 0) >= most:
            return math.ceil(length - now % length)
        if visitor not in seen and len(seen) >= MOST_VISITORS:
            del seen[next(iter(seen))]  # the oldest, so a flood of addresses locks nobody out
        seen[visitor] = seen.get(visitor, 0) + 1
        if kind == "order":
            keep_orders()
        return None
