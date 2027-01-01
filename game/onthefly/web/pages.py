"""The pages, their words and the headers they are sent with."""

import base64
import hashlib
import html
import json
import re

from cast import CAST
from check_case import load

from onthefly.orders import person
from onthefly.shared import settings

TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".jpg": "image/jpeg",
    ".mp3": "audio/mpeg",
    ".webp": "image/webp",
    ".txt": "text/plain; charset=utf-8",
    ".woff2": "font/woff2",
}

# The shelves of "All mysteries" with a page of their own: name, line, and the first stop of the first story, whose
# picture stands in link previews. They come from SHELVES in game.js, and a test compares the two.
SHELVES = {
    "/start-here": (
        "Start here",
        "Three good first chases around the world. Every witness tells the truth.",
        "london",
        "London",
    ),
    "/inspired-by-real-thefts": (
        "Inspired by real thefts",
        "Each began with a theft that really happened, over 100 years ago. Win to read the true story.",
        "sydney",
        "Sydney",
    ),
    "/one-day-in-mumbai": (
        "One day in Mumbai",
        "One city, five stops, and a thief who knows the trains.",
        "dadar",
        "Dadar",
    ),
    "/odd-things-to-steal": (
        "Odd things to steal",
        "A sextant, a soup, a spindle, a tortoise and an astrolabe. The buyers have questions too.",
        "ghent",
        "Ghent",
    ),
    "/one-day-in-berlin": (
        "One day in Berlin",
        "One city, five stops. Bring a ticket.",
        "kollwitzplatz",
        "Kollwitzplatz",
    ),
    "/the-missing-orchestra": (
        "The missing orchestra",
        "Two instruments, three oceans. Nobody has offered to play them.",
        "luanda",
        "Luanda",
    ),
    "/jewels-and-paintings": (
        "Jewels and paintings",
        "The classics. Small, valuable and gone.",
        "auckland",
        "Auckland",
    ),
    "/nowhere-on-earth": (
        "Nowhere on Earth",
        "Real places, real facts, no breathable air.",
        "smallmagellaniccloud",
        "Small Magellanic Cloud",
    ),
    "/explore-more-mysteries": (
        "Explore more mysteries",
        "More chases, for when the others are solved.",
        "kathmandu",
        "Kathmandu",
    ),
}

PAGES = {
    "/": "index.html",
    "/daily": "index.html",
    "/flynn": "index.html",
    "/how": "index.html",
    "/mysteries": "index.html",
    "/postcards": "index.html",
    "/privacy": "index.html",
    "/story": "story.html",
    "/suspects": "index.html",
    "/take-home": "index.html",
    "/tour": "index.html",
    "/vesper": "index.html",
    "/whats-new": "index.html",
    "/why-nod": "index.html",
    **{"/" + one["id"]: "index.html" for one in CAST},
    **dict.fromkeys(SHELVES, "index.html"),
}
# Pages that moved, so that links to the old address still work
MOVED = {"/posters": "/postcards"}
SITE = "https://onthefly.cc"
# Follows the line of a shelf in its preview, for somebody who gets a link and does not know the game
ABOUT = "A detective game with mysteries written by an AI agent."
# Pages of index.html with a title and a description of their own, for search engines and link previews.
OWN_WORDS = {
    "/daily": (
        "The daily mystery",
        "One mystery a day, the same for everyone. Catch the thief, then compare how it went. "
        + ABOUT,
    ),
    "/flynn": (
        "Flynn",
        "Meet Flynn, the detective of On the Fly. Black hat, black trench coat, and an android.",
    ),
    "/postcards": (
        "The postcards",
        "Postcards from every mystery. Finish a chase, and every place you reached leaves you one.",
    ),
    "/suspects": ("The suspects", "Meet the 22 suspects of On the Fly. All of them have an alibi."),
    "/take-home": (
        "The soundtrack",
        "Smoky jazz, noir, thrillers and a 70s Bollywood chase: eleven soundtracks from a detective game, free to keep.",
    ),
    "/tour": (
        "The tour",
        "Flynn shows you around On the Fly, in under two minutes. " + ABOUT,
    ),
    "/vesper": (
        "Vesper",
        "Meet Vesper, the rival of Flynn in On the Fly. Charming, an android, and always a step ahead.",
    ),
    "/whats-new": ("What's new", "What changed in the game with each release, newest first."),
    "/why-nod": (
        "Why nod",
        "What nod, an open source AI agent by n8n, does for the mysteries of On the Fly, and who does the rest.",
    ),
    **{"/" + one["id"]: (one["name"], one["blurb"]) for one in CAST},
    **{url: (name, f"{line} {ABOUT}") for url, (name, line, *_) in SHELVES.items()},
}
# Their pictures in link previews: file, width, height and what it shows. The others have share.jpg.
PICTURES = {
    "/vesper": (
        "vesper.jpg",
        1000,
        664,
        "Vesper, a cream android with a navy bob and a cream streak in the hair, holds up an envelope",
    ),
    "/flynn": (
        "how-write.jpg",
        900,
        604,
        "Flynn, a mustard yellow android in a black hat and trench coat, types at a desk at night",
    ),
    "/why-nod": (
        "why-nod-finish.jpg",
        900,
        604,
        "Abstract art: one broad ribbon in navy, teal, cream and brick runs over mustard",
    ),
    "/take-home": (
        "share-take-home.jpg",
        1200,
        630,
        "A record slides out of a sleeve with Berlin at night on it, next to the words: Take the music home.",
    ),
    "/tour": (
        "share-tour.jpg",
        1200,
        675,
        "The name On the Fly between two rows with the portraits of the 22 suspects",
    ),
    **{
        "/" + one["id"]: (
            f"thief-{one['id']}.jpg",
            600,
            600,
            f"A portrait with {one['hair']} hair and {one['accessory']}",
        )
        for one in CAST
    },
    **{
        url: (f"city-{stop}.jpg", 1200, 806, f"A travel picture of {city}")
        for url, (_, _, stop, city) in SHELVES.items()
    },
}
PUBLIC = re.compile(
    r"(?:index|story)\.html|(?:game|score|settings|story|error|case(?:-2)?)\.js|assets/[a-z-]+\.(?:jpg|webp|mp3|woff2)|(?:robots|llms|sitemap)\.txt"
)
# The words of error.html: heading, text, main button, second link. An empty address loads the same page again.
WRONG_ADDRESS = {
    "title": "A wrong turn",
    "text": "There is no page at this address. The link may have a typing mistake in it, or the case it led to is gone or not finished yet.",
    "go": "/",
    "button": "Go to the home page",
    "other": "/mysteries",
    "link": "See all mysteries",
}
TOO_MANY = {
    "title": "One moment, please",
    "text": "Your connection asked for more in one minute than our small server hands out. Please wait a minute and try again.",
    "go": "",
    "button": "Try again",
    "other": "/",
    "link": "Go to the home page",
}
OUR_FAULT = {
    "title": "Something broke on our side",
    "text": "We could not open this page. Please try again in a moment. If that does not help, start again from the home page.",
    "go": "",
    "button": "Try again",
    "other": "/",
    "link": "Go to the home page",
}


def version():
    """What the address of a script ends with. Empty without a deploy, where a script can change at any time."""
    return f"v={settings.COMMIT[:7]}" if settings.COMMIT else ""


def html_file(name):
    """A page whose scripts carry the version, because a browser may keep an old script for hours.
    index.html also gets the suspects, so their pages need no second answer."""
    page = (settings.HERE / name).read_text(encoding="utf-8")
    page = page.replace('id="people">[]<', f'id="people">{json.dumps(CAST)}<')
    query = f"?{version()}" if version() else ""
    return re.sub(r'(<script src="/?[a-z0-9-]+\.js)"', rf'\1{query}"', page)


def error_page(code):
    page = html_file("error.html")
    texts = WRONG_ADDRESS if code < 500 else OUR_FAULT
    if code == 429:
        texts = TOO_MANY
        page = re.sub(r"<img [^>]*>", "", page)  # it would be refused as well
    for slot, words in texts.items():
        page = page.replace("{{" + slot + "}}", words)
    return page.encode()


def shared(url):
    """index.html, with the preview other sites show for a link to a playable case. Nothing past its first stop."""
    page = html_file("index.html")
    name = url[1:]
    c = next(
        (
            c
            for c in map(load, (settings.HERE / "case.js", settings.HERE / "case-2.js"))
            if c["cities"][0]["id"] == name
        ),
        None,
    )
    if not c:
        c = load(settings.CASES / f"{name}.json")
    first = c["cities"][0]
    tags = {"title": c["title"], "description": c["briefing"], "url": SITE + url}
    pictures = {first["id"]: f"A travel picture of {first['name']}"}
    if c.get("cover"):
        pictures = {c["cover"]: f"{c['stolen']}, in {first['name']}"} | pictures
    for name, alt in pictures.items():
        if (settings.HERE / f"assets/city-{name}.jpg").is_file():
            tags |= {
                "image": f"{SITE}/assets/city-{name}.jpg",
                "image:height": "806",  # as wide as share.jpg
                "image:alt": alt,
            }
            break
    for tag, text in tags.items():
        start = f'<meta property="og:{tag}" content="'
        before, after = page.split(start)
        page = before + start + html.escape(text) + after[after.index('"') :]
    return page.encode()


def own_words(url):
    """index.html with the words of OWN_WORDS, and the picture of PICTURES if it has one."""
    page = html_file("index.html")
    title, description = OWN_WORDS[url]
    tags = {
        r"<title>": f"{title} | On the Fly",
        r'og:title" content="': f"{title} | On the Fly",
        r'description" content="': description,
        r'og:url" content="': SITE + url,
    }
    if url in PICTURES:
        file, width, height, alt = PICTURES[url]
        tags |= {
            r'og:image" content="': f"{SITE}/assets/{file}",
            r'og:image:width" content="': str(width),
            r'og:image:height" content="': str(height),
            r'og:image:alt" content="': alt,
        }
    for tag, words in tags.items():
        page = re.sub(rf'({tag})[^"<]*', rf"\g<1>{words}", page)
    return page.encode()


def policy(also=""):
    """The page may load only its own files, and `also`. Its inline scripts are allowed by their hash."""
    inline = re.findall(
        r"<script>(.*?)</script>", (settings.HERE / "index.html").read_text(encoding="utf-8"), re.S
    )
    hashes = " ".join(
        f"'sha256-{base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()}'"
        for code in inline
    )
    return (
        "default-src 'none'; connect-src 'self'; img-src 'self' data:; media-src https://files.onthefly.cc; font-src 'self'; style-src 'unsafe-inline'; "
        f"script-src 'self' {hashes}{also}; {f'frame-src{also}; ' if also else ''}base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )


HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": policy(),
    # Half a year. Browsers ignore it on a visit without encryption, so a game on your own computer is not affected.
    "Strict-Transport-Security": "max-age=15552000",
}
# Only the page that sends orders, and only while the check for persons is on
WITH_CHECK = {"Content-Security-Policy": policy(" https://challenges.cloudflare.com")}


def headers_of(path):
    return HEADERS | WITH_CHECK if path == "/story" and person.site_key() else HEADERS
