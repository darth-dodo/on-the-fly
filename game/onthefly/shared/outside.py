"""Calls to other services, and to the Sprite this runs on."""

import json
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import quote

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


class Shown(HTMLParser):
    """The text that a person sees on a page, without the numbers of its footnotes."""

    HIDDEN = ("script", "style", "sup")
    APART = ("p", "div", "td", "th", "li", "br", "tr", "h1", "h2", "h3", "h4")

    def __init__(self):
        super().__init__()
        self.hidden, self.text = 0, []

    def handle_starttag(self, tag, _attrs):
        self.hidden += tag in self.HIDDEN
        if tag in self.APART:
            self.text.append(" ")

    def handle_endtag(self, tag):
        self.hidden -= tag in self.HIDDEN and self.hidden > 0
        if tag in self.APART:
            self.text.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)


def is_wikipedia(url):
    return isinstance(url, str) and re.fullmatch(r"https://en\.wikipedia\.org/wiki/[^\s?#]+", url)


def wikipedia(url):
    """The text of a page of the English Wikipedia, or None.

    nod chooses the address, so nothing else is ever opened: no other site, and nothing inside our own network."""
    if not is_wikipedia(url):
        return None
    request = urllib.request.Request(
        quote(url, safe=":/%()',!*;@&=+$~"), headers={"User-Agent": "fact-checker/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if not is_wikipedia(response.url):
                return None
            raw = response.read(8_000_000)
    except (OSError, ValueError) as error:
        journal.log("page:", repr(error))
        return None
    page = Shown()
    page.feed(raw.decode("utf-8", "replace"))
    return " ".join("".join(page.text).split())
