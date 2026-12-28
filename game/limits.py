"""How often one visitor may ask. Counted in memory only, under a code that stands for the address.

The Worker at onthefly.cc sends each visitor's address, and a secret that proves it was the Worker.
Everybody who comes another way counts as one visitor, because anyone can invent an address.
Without the secret all visitors would look like one, so then nothing is limited.
"""

import hashlib
import hmac
import ipaddress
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
DAY = 24 * 60 * 60
LIMITS = {
    "order": (5, DAY),
    "play": (60, 60),
    "api": (600, 60),
    "page": (3000, 60),
}  # times, seconds. Roomy, because a whole school can share one address
MOST_VISITORS = 10_000  # for each kind, a few megabytes together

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
                    key = secrets.token_bytes(32)
        most, length = LIMITS[kind]
        seen = windows[kind][1]
        visitor = hmac.digest(key, address.encode(), hashlib.sha256)
        if seen.get(visitor, 0) >= most:
            return math.ceil(length - now % length)
        if visitor not in seen and len(seen) >= MOST_VISITORS:
            del seen[next(iter(seen))]  # the oldest, so a flood of addresses locks nobody out
        seen[visitor] = seen.get(visitor, 0) + 1
        return None
