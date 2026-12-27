"""Prints what On the Fly has really cost. Reads only, never writes a case.

Run: python3 cost_check.py [attempts passed]   (cases paid for this month that are not in the live log)
"""

import json
import re
import subprocess
import sys
from datetime import UTC, datetime

SPRITE = "on-the-fly"
# https://docs.fly.io/sprites/sprites-2/overview, checked 27 December 2026
CPU_HOUR, GB_HOUR, HOT_GIB_HOUR, WRITES_1000 = 0.0385, 0.021875, 0.000683, 0.005


def fly(*args):
    done = subprocess.run(
        ["fly", "sprites", *args], capture_output=True, text=True, timeout=60, check=False
    )
    if done.returncode:
        sys.exit(f"fly sprites {args[0]} failed: {done.stderr.strip()[-400:]}")
    return done.stdout


def on_sprite(command):
    return fly("exec", "-s", SPRITE, "--", "sh", "-c", command)


env = json.loads(on_sprite("sprite-env services get http"))["service"]["process"]["env"]
key = json.loads(on_sprite(f"curl -s -m 10 {env['OPENROUTER_BASE_URL']}/key"))["data"]
credit = json.loads(on_sprite(f"curl -s -m 10 {env['OPENROUTER_BASE_URL']}/credits"))["data"]
left = credit["total_credits"] - credit["total_usage"]
pictures = float(on_sprite("cat /home/sprite/on-the-fly/prototype/.art/spend.json"))
events = json.loads(on_sprite("sprite-env services logs http --lines 5000"))["events"]
now = datetime.now(UTC)
month = now.strftime("%Y-%m-01T00:00:00Z")
used = json.loads(fly("usage", "-s", SPRITE, "--start", month, "--json"))["usage"][0]
limit = json.loads(fly("spend-limit", "-s", SPRITE, "--json"))["spend_limit"]

lines = [
    e["data"].strip()
    for e in events
    if datetime.fromtimestamp(e["at_ms"] / 1000, UTC).strftime("%Y-%m") == now.strftime("%Y-%m")
]
started = sum(
    bool(re.search(r"Z nod is researching|\+00:00 (\w{1,8} )?research$", line)) for line in lines
)
passed = sum(bool(re.search(r"\+00:00 (\w{1,8} )?done ", line)) for line in lines)

more_started, more_passed = (int(n) for n in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 0)
ai = key["usage_monthly"]
server = (
    used["cpu_time_sec"] / 3600 * CPU_HOUR
    + used["reserved_memory_byte_sec"] / 1e9 / 3600 * GB_HOUR
    + used["hot_storage_byte_sec"] / 2**30 / 3600 * HOT_GIB_HOUR
    + used["storage_write_requests"] / 1000 * WRITES_1000
)


def cap(name, spent, limit, note=""):
    share = f"{100 * spent / limit:3.0f}% of ${limit:.2f}" if limit else "no limit"
    print(f"{name:<26}${spent:6.2f}  {share}  {note}")


print(f"On the Fly, {now:%B %Y} so far (UTC)\n")
cap("OpenRouter key, measured", ai, key["limit"], f"today ${key['usage_daily']:.2f}")
print(f"{'OpenRouter credit left':<26}${left:6.2f}  whole account")
cap("Pictures, all time", pictures, 5)
cap("Fly server, estimated", server, (limit["amount_cents"] or 0) / 100)
print(f"\nAttempts  {started} in the live log + {more_started} you added")
print(f"Passed    {passed} in the live log + {more_passed} you added")
started, passed = started + more_started, passed + more_passed
if started:
    print(f"Pass rate                  {100 * passed / started:.0f}%")
    print(f"AI cost per attempt        ${ai / started:.2f}")
    print(f"Credit still covers        about {max(0, left) / (ai / started):.0f} attempts")
print(f"AI cost per playable case  {f'${ai / passed:.2f}' if passed else 'none has passed yet'}")
