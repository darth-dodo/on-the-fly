"""Calls to other services, and to the Sprite this runs on."""

import json
import shutil
import subprocess
import urllib.error
import urllib.request

from onthefly.shared import journal


def call(url, body=None, headers=None, timeout=30):
    """Sends JSON, or a plain GET without a body. Returns the parsed reply and its headers."""
    request = urllib.request.Request(
        url,
        None if body is None else json.dumps(body).encode(),
        {**({} if body is None else {"Content-Type": "application/json"}), **(headers or {})},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
        return (json.loads(raw) if raw else None), response.headers


def keep_awake(*args):
    # A Sprite sleeps when nobody is connected. Elsewhere this command does not exist, and nothing happens.
    if shutil.which("sprite-env"):
        try:
            subprocess.run(
                ["sprite-env", "keep-awake", *args], check=True, capture_output=True, timeout=30
            )
        except (OSError, subprocess.SubprocessError) as error:  # never worth a paid case
            journal.log("keep awake:", repr(error))
