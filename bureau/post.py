"""Sends message.txt from the folder it is run in to the private Slack channel. Maigret and Marple run this.

python3 /path/to/bureau/post.py

It refuses a message that could give a private case away. The address of the channel is a secret in the Mac's
keychain, and nothing here ever prints it.
"""

import http.client
import json
import re
import subprocess
import sys
from pathlib import Path

from deploys import confirm
from shared import CASE_ID

LONGEST, LINES = 1500, 10
HOST = "hooks.slack.com"
KEYCHAIN = "detective-bureau-slack"
# The pages of our site that say nothing about one case. Everything else behind its address could be a case.
PAGES = {"", "how", "privacy", "whats-new", "suspects", "postcards", "mysteries", "story", "health"}
LINK = re.compile(r"(?:onthefly\.cc|sprites\.app)\.?(?::\d+)?(/[^\s>|)\]]*)?", re.IGNORECASE)


def wrong_with(message):
    """Why it may not be sent, without repeating what was found."""
    if not message:
        return "message.txt is empty"
    if len(message) > LONGEST:
        return f"It has {len(message)} characters, and {LONGEST} are allowed"
    if len([line for line in message.splitlines() if line.strip()]) > LINES:
        return f"It has more than {LINES} lines"
    if any((path or "").strip("/.,;:!?*_`\"'") not in PAGES for path in LINK.findall(message)):
        return "It has a link that could lead to a case"
    if CASE_ID.search(message):
        return "It has 8 characters that could be the start of a case's id. Write commits with 7"
    return None


def address():
    """The path of the webhook, without the host."""
    try:
        found = subprocess.run(
            ["security", "find-generic-password", "-s", KEYCHAIN, "-w"],
            capture_output=True, text=True, timeout=30, check=True,
        ).stdout.strip()  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        found = ""
    path = found.removeprefix(f"https://{HOST}")
    return path if re.fullmatch(r"/services/[\w/]+", path) else None


def send(path, message):
    # Slack reads <...> as a link or a call to everybody
    text = message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    slack = http.client.HTTPSConnection(HOST, timeout=30)
    try:
        body = json.dumps({"text": text, "unfurl_links": False, "unfurl_media": False})
        slack.request("POST", path, body.encode(), {"Content-Type": "application/json"})
        return slack.getresponse().status
    finally:
        slack.close()


def main(folder):
    file = folder / "message.txt"
    if file.is_symlink() or not file.is_file():  # a link could lead to any file on this computer
        return "There is no message.txt in this folder. Nothing was sent"
    try:
        message = file.read_text(encoding="utf-8").strip()
    except ValueError:
        return "message.txt is not plain text. Nothing was sent"
    if problem := wrong_with(message):
        return f"{problem}. Nothing was sent"
    if not (path := address()):
        return "The address of the Slack channel is missing. Nothing was sent. See 'The Slack channel' in bureau/README.md"
    try:
        status = send(path, message)
    except Exception as error:  # its words could hold the address
        return f"Slack could not be reached ({type(error).__name__})"
    if status != 200:
        return (
            f"Slack refused the message with {status}. See 'The Slack channel' in bureau/README.md"
        )
    file.unlink()  # so that no message goes twice
    confirm(message)
    return None


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit("This script takes no arguments")
    if problem := main(Path.cwd()):
        sys.exit(problem)
    print("Sent")
