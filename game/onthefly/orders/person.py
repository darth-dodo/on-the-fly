"""Whether a person sends an order, and not a script. Cloudflare's Turnstile asks the browser, and we ask Cloudflare.

Off without its two keys: then every order passes, as before.
"""

import os

from onthefly.shared import journal, outside, settings

# Beside the folder of the game, /home/sprite/turnstile on the Sprite, where a deploy never touches it.
FILE = settings.HERE.parent.parent / "turnstile"
VERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
HEADER = "X-Person"  # not in the body, because an answer of Turnstile can be longer than a whole order may be
HOST = "onthefly.cc"  # the only site whose visitors may order with our key
LONGEST = 2048  # characters, says Cloudflare


def keys_in(file):
    """The site key, which the page shows to everybody, and the secret: two lines. Nothing unless both are there."""
    words = (os.environ.get("TURNSTILE") or (file.read_text() if file.is_file() else "")).split()
    if len(words) == 2:
        return words[0], words[1]
    if words:
        journal.log("The check for persons is off, because its file needs two lines")
    return None


KEYS = keys_in(FILE)


def site_key():
    return KEYS[0] if KEYS else None


def sent_it(answer):
    """Asks Cloudflare about what the browser sent. Without a clear yes it is a no, or a script only had to wait."""
    if not KEYS:
        return True
    if not answer or len(answer) > LONGEST:
        return False
    try:
        said, _ = outside.call(VERIFY, {"secret": KEYS[1], "response": answer}, timeout=5)
        ours = said.get("action") == "order" and said.get("hostname") == HOST
        return said["success"] is True and ours
    except Exception as error:
        journal.log("check for persons:", repr(error))
        return False
