"""What the sentences in the .feature files mean. Nothing here may import the game or read its memory."""

import contextlib
import gzip
import html
import json
import re
import socket
import statistics
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios(".")

CHOICES = {"place": "world", "loot": "any", "subject": "any", "mood": "dry"}
FROM_THE_GAME = {"X-New-Case": "1"}
BROWSER = {"Accept": "text/html"}
PACKED = {**BROWSER, "Accept-Encoding": "gzip"}
AT_ONCE = 3  # seconds. A server that is held up needs at least 6
PRIVATE, PUBLIC, OTHER, UNKNOWN = (str(uuid.UUID(int=n, version=4)) for n in range(1, 5))
REFUSED = {
    "that is not on the list": 400,
    "it does not come from the game": 403,
    "the queue is full": 409,
    "the limit of the day is reached": 429,
    "there is no credit left": 503,
}
FAILED = {"it is unfair": "unfair", "something went wrong": "error"}


@pytest.fixture
def orders():
    """The answer to each order of this scenario, first one first."""
    return []


def order(game, orders, headers=FROM_THE_GAME, **choices):
    orders.append(game.ask("/api/new", {**CHOICES, **choices}, headers))


@pytest.fixture
def connections():
    """Everything that this scenario left open."""
    held = []
    yield held
    for one in held:
        with contextlib.suppress(OSError):
            one.close()


def id_of(answer):
    assert answer.code == 202, answer
    return json.loads(answer.text)["id"]


def job(game, answer):
    return game.read(f"/api/job/{id_of(answer)}")


def ended(game, answer):
    game.wait_for(lambda: job(game, answer)["status"] in ("done", "failed"), "the case to end", 150)
    return job(game, answer)


def finished_case(example, case_id, who):
    return json.dumps({**example, "id": case_id, "made": 1, "order": {**CHOICES, "who": who}})


def can_be_played(game, case_id):
    case = game.read(f"/api/case/{case_id}")
    page = game.ask(f"/{case_id}", None, BROWSER)
    return len(case["cities"]) == 5 and page.code == 200 and html.escape(case["title"]) in page.text


# ---------- Before ----------


@given("nod takes a long time for each case")
def slow_nod(nod):
    nod.slow = True


@given("the AI service takes calls but never answers")
def stuck_ai(openrouter):
    openrouter.stuck = True


@given("nod cannot be reached")
def no_nod(nod):
    nod.down = True


@given("the owner has switched on Sentry")
def sentry_on(game, sentry):
    game.env["SENTRY_DSN"] = sentry.address.replace("//", "//key@") + "/42"
    (game.folder / "game/commit.txt").write_text("c0ffee" * 6 + "c0ff")


@given("Sentry takes calls but never answers")
def stuck_sentry(sentry):
    sentry.stuck = True


@then("Sentry is told the cause, the version and the stage")
def owner_hears(game, sentry):
    game.wait_for(lambda: sentry.told, "Sentry to be told")
    event = json.loads(sentry.told[0].splitlines()[2])
    cause = event["exception"]["values"][-1]
    assert (cause["type"], cause["value"]) == ("HTTPError", "HTTP 503")
    assert event["release"] == "c0ffee" * 6 + "c0ff"
    assert event["tags"]["stage"] == "research"


@then("neither the address of the case nor the folders of the server")
def nothing_private(game, orders, sentry):
    case_id = id_of(orders[0])
    assert case_id[:8] in sentry.told[0]
    assert case_id not in sentry.told[0]
    assert str(game.folder) not in sentry.told[0]


@given("nod names the thief in every briefing")
def careless_nod(nod):
    nod.names_the_thief = True


@given("nod is thinking about the file of another player's case")
def curious_nod(nod):
    nod.slow = True
    nod.thought = f"Comparing it with case-{OTHER}.json"


@given("the second AI finds that wrong routes fit the clues as well")
def doubting_ai(openrouter):
    openrouter.second_ai = "doubts"


@given("the second AI does not answer")
def no_second_ai(openrouter):
    openrouter.second_ai = "is down"


@given("the painter does not answer")
def no_painter():
    """The stand-in never paints."""


@given("the credit for the AI is almost used up")
def no_credit(openrouter):
    openrouter.credit = 0.1


@given(parsers.parse("{count:d} cases were ordered earlier today"))
def ordered_today(game, count):
    today = f"{datetime.now(UTC):%F}"
    old = {"status": "done", "title": "An earlier case", "day": today, **CHOICES, "who": "link"}
    ids = [str(uuid.uuid4()) for _ in range(count)]
    game.put("queue", json.dumps({case_id: {"id": case_id, **old} for case_id in ids}))


@given("the computer has a folder that is only in memory")
def folder_in_memory():
    if not Path("/dev/shm").is_mount():  # noqa: S108
        pytest.skip("only Linux has one")


@given("the server knows visitors apart")
def limits_on(game, nod):
    game.env["WORKER_SECRET"] = "the secret"  # noqa: S105
    nod.slow = True


@given("there is a private case and a public case")
def two_cases(game, example):
    game.put(f"{PRIVATE}.json", finished_case(example, PRIVATE, "link"))
    game.put(f"{PUBLIC}.json", finished_case(example, PUBLIC, "public"))


@given("all stories of the repo are on the site", target_fixture="stories")
def every_story(game):
    """Only what git knows, because a game that was played here may have made more."""
    repo = Path(__file__).resolve().parents[2]
    git = ["git", "ls-files", "game/cases/*.json"]
    names = subprocess.run(git, cwd=repo, capture_output=True, text=True, check=True).stdout.split()
    stories = {}
    for name in names:
        text = (repo / name).read_text(encoding="utf-8")
        game.put(Path(name).name, text)
        stories[Path(name).stem] = json.loads(text)
    assert (
        len(stories) >= 12
    )  # those of December 2026, so that this never passes on an empty folder
    return stories


@given("a fair case is waiting for its pictures")
def unpainted_case(game, example):
    example["cities"][0].update(id="nowhere", name="Nowhere")  # a place without a picture yet
    game.put(f"draft-{PRIVATE}.json", finished_case(example, PRIVATE, "link"))
    waiting = {"id": PRIVATE, "status": "running", "step": "paint", **CHOICES, "who": "link"}
    game.put("queue", json.dumps({PRIVATE: {**waiting, "since": time.time()}}))


# ---------- What happens ----------


@given("a player has ordered a case")
@when("a player orders a case")
def one_order(game, orders):
    order(game, orders)


@given(parsers.parse("{count:d} players have ordered a case"))
@when(parsers.parse("{count:d} players order a case"))
def many_orders(game, orders, count):
    for _ in range(count):
        order(game, orders)


@when(parsers.parse("{count:d} players order a case at the same moment"))
def orders_at_once(game, orders, count):
    game.start()
    with ThreadPoolExecutor(count) as players:
        for _ in range(count):
            players.submit(order, game, orders)


def from_address(address):
    """What the Worker in front of the server adds."""
    return {**FROM_THE_GAME, "X-Visitor-Address": address, "X-Worker-Secret": "the secret"}


@when(parsers.parse("one visitor orders {count:d} cases"))
def orders_of_one(game, orders, count):
    for _ in range(count):
        order(game, orders, from_address("203.0.113.7"))


@when("another visitor orders a case")
def order_of_another(game, orders):
    order(game, orders, from_address("203.0.113.8"))


@when(parsers.parse('a player orders a case about "{text}"'))
def own_words(game, orders, text):
    order(game, orders, subject=text)


@when("another website sends an order through a player's browser")
def foreign_order(game, orders):
    order(game, orders, headers={"Origin": "https://example.org"})


@given("nod has begun to write it")
def nod_began(game, nod):
    game.wait_for(lambda: nod.messages, "nod to get the brief")


@when("nod finishes writing")
def nod_finishes(nod):
    nod.finish()


@when("nod finishes one of the three cases")
def nod_finishes_one(game, nod):
    game.wait_for(lambda: nod.messages, "nod to get a brief")
    nod.finish_one()


@when("the owner hides the public case")
def hide(game):
    """With the owner's own command, while the server is running."""
    command = [sys.executable, "game/hide.py", PUBLIC]
    subprocess.run(command, cwd=game.folder, check=True, capture_output=True)


@when("the server stops")
def server_stops(game):
    game.stop()


@when("the first order in the saved queue is damaged")
def damaged(game, orders):
    queue = game.folder / "game/cases/queue"
    saved = json.loads(queue.read_text())
    saved[id_of(orders[0])]["since"] = "yesterday"
    queue.write_text(json.dumps(saved))


@when("the server starts")
@when("the server starts again")
def server_starts(game):
    game.start()


@when("the player watches nod at work", target_fixture="seen")
def watch(game, orders):
    being_written(game, orders)
    return game.lines(f"/api/live/{id_of(orders[0])}", until="thinking")


@when("somebody opens the old link to the Lisbon case", target_fixture="page")
def old_link(game):
    return game.ask("/?case=lisbon", None, BROWSER)


@when("somebody opens an address that does not exist", target_fixture="page")
def wrong_address(game):
    return game.ask("/lisbn", None, BROWSER)


@when(parsers.parse('somebody opens "{path}"'), target_fixture="page")
def opened(game, path):
    return game.raw(path, headers=BROWSER)


@when(
    "somebody sends a broken order, a list, a much too long order and an order without its length",
    target_fixture="answers",
)
def no_orders(game):
    long = json.dumps({**CHOICES, "note": "please" * 200})
    unknown_length = iter([json.dumps({**CHOICES, "note": "please"}).encode()])
    return [
        game.raw("/api/new", method="POST", headers=FROM_THE_GAME, body=body)
        for body in ("{please", '["please"]', long, unknown_length)
    ]


@when(
    parsers.re(r"(?P<count>\d+) (person watches|people watch) nod at work"),
    target_fixture="viewers",
)
def viewers(game, orders, connections, count):
    being_written(game, orders)
    watching = [game.open(f"/api/live/{id_of(orders[0])}") for _ in range(int(count))]
    connections += [web for web, _ in watching]
    assert {reply.status for _, reply in watching} == {200}
    return watching


@when("one of the viewers leaves")
def viewer_leaves(viewers):
    web, reply = viewers.pop()
    reply.close()  # it holds the connection too
    web.close()


@when(parsers.parse("{count:d} browsers ask whether there is credit left"))
def ask_for_credit(game, connections, count):
    game.start()
    for _ in range(count):
        web = socket.create_connection(("127.0.0.1", int(game.port)))
        web.sendall(b"GET /api/credit HTTP/1.1\r\nHost: game\r\n\r\n")
        connections.append(web)


@when(parsers.parse("{count:d} connections are opened that never ask for anything"))
def silent(game, connections, count):
    game.start()
    for _ in range(count):
        connections.append(socket.create_connection(("127.0.0.1", int(game.port))))


@when("the server is asked to stop", target_fixture="stopping")
def asked_to_stop(game):
    return game.ask_to_stop()


# ---------- What must be true then ----------


@then(parsers.parse("the server is gone within {seconds:d} seconds"))
def gone(stopping, seconds):
    assert stopping < seconds


@then("the front page is there at once")
def at_once(game):
    asked = time.monotonic()
    assert game.raw("/", headers=BROWSER).code == 200
    assert time.monotonic() - asked < AT_ONCE


@then("the next person cannot watch")
def no_seat(game, orders):
    assert game.raw(f"/api/live/{id_of(orders[0])}").code == 204


@then("the next person can watch after a while")
def seat(game, orders, connections):
    def watching():
        web, reply = game.open(f"/api/live/{id_of(orders[0])}")
        connections.append(web)
        return reply.status == 200

    game.wait_for(watching, "a free place")


@then("the live view ends")
def view_ends(viewers):
    for _, reply in viewers:
        while reply.readline():  # the end of the stream, or a timeout
            pass


@then("there is nothing to watch for either of them")
def nothing_to_watch(game):
    for case_id in (PRIVATE, PUBLIC, UNKNOWN):
        reply = game.raw(f"/api/live/{case_id}", headers=PACKED)
        assert (reply.code, reply.body, reply.headers["Content-Encoding"]) == (204, b"", None)


@then("the state of the case does not name the thief, the suspects or the plan")
def no_solution(game, orders, nod):
    thief = next(iter(nod.drafts.values()))["thief"]
    state = game.ask(f"/api/job/{id_of(orders[0])}").text
    assert json.loads(state)["status"] == "running"
    assert not [
        word for word in (thief, "thief", "suspects", "plan", "clues") if f'"{word}"' in state
    ]


@then("an address with the id of a case tells them so, although that case does not exist")
def not_indexed(game):
    for path in (f"/{UNKNOWN}", f"/api/job/{UNKNOWN}", f"/api/case/{UNKNOWN}"):
        reply = game.raw(path)
        assert (reply.code, reply.headers["X-Robots-Tag"]) == (404, "noindex")
    assert game.raw("/lisbn").headers["X-Robots-Tag"] is None


@then(parsers.parse("these addresses do not exist: {paths}"))
def no_such_address(game, paths):
    for path in paths.split(", "):
        for headers in ({}, BROWSER):
            reply = game.raw(path, headers=headers)
            assert (reply.code, reply.headers["Location"]) == (404, None), path


@then(parsers.parse('they are led to "{path}"'))
def led_to(page, path):
    assert (page.code, page.headers["Location"]) == (301, path)


@then('"/", "/health" and "/lisbon" answer it like a visitor, without a body')
def only_the_head(game):
    names = ("Content-Type", "Content-Length", "Cache-Control", "Content-Security-Policy")
    for path in ("/", "/health", "/lisbon"):
        visitor, check = game.raw(path), game.raw(path, method="HEAD")
        assert (check.code, check.body) == (200, b"")
        assert [check.headers[name] for name in names] == [visitor.headers[name] for name in names]


@then(
    "a page, a script, a picture, the API, a redirect, a wrong address and a refused order carry them"
)
def security_headers(game):
    replies = [
        game.raw(path, headers=BROWSER)
        for path in ("/", "/game.js", "/assets/city-lisbon.jpg", "/api/job", "/Lisbon", "/lisbn")
    ]
    replies.append(game.raw("/api/new", method="POST", body="{}"))
    assert [reply.code for reply in replies] == [200, 200, 200, 200, 301, 404, 403]
    for reply in replies:
        assert reply.headers["X-Content-Type-Options"] == "nosniff"
        assert reply.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "default-src 'none'" in reply.headers["Content-Security-Policy"]


@then(
    "a page is never kept, a script without its version is checked again each time, and a picture may be kept for a day"
)
def kept(game):
    for path, rule in {
        "/": "no-store",
        "/lisbn": "no-store",
        "/game.js": "no-cache",
        "/api/job": "no-cache",
        "/assets/city-lisbon.jpg": "public, max-age=86400",
    }.items():
        assert game.raw(path, headers=BROWSER).headers["Cache-Control"] == rule, path


@then("a page, a script and the API are packed, but a picture is not")
def packed(game):
    for path in ("/", "/game.js", "/api/job"):
        reply = game.raw(path, headers=PACKED)
        assert (reply.headers["Content-Encoding"], reply.headers["Vary"]) == (
            "gzip",
            "Accept-Encoding",
        )
        assert gzip.decompress(reply.body) == game.raw(path).body
    assert game.raw("/assets/city-lisbon.jpg", headers=PACKED).headers["Content-Encoding"] is None


@then("all of them are refused, and nothing they sent is repeated")
def refused_in_our_words(answers):
    for answer in answers:
        assert (answer.code, b"please" in answer.body) == (400, False)
        assert json.loads(answer.body)["error"] == "Choose one answer from each list."


@then("the order is accepted")
@then("the first order is accepted")
def first_accepted(orders):
    assert orders[0].code == 202, orders[0]


@then(parsers.parse("the first {count:d} orders are accepted"))
def accepted(orders, count):
    assert [answer.code for answer in orders[:count]] == [202] * count


@then(parsers.parse("only {count:d} orders are accepted"))
def some_accepted(orders, count):
    limit = REFUSED["the limit of the day is reached"]
    codes = sorted(answer.code for answer in orders)
    assert codes == [202] * count + [limit] * (len(orders) - count)


@then(parsers.parse("the order is refused, because {reason}"))
@then(parsers.parse("the last order is refused, because {reason}"))
def refused(orders, reason):
    assert orders[-1].code == REFUSED[reason], orders[-1]


@then("nothing is being written")
def nothing_written(game, nod):
    now = game.read("/api/job")
    assert (now["writing"], now["waiting"], nod.messages) == (0, 0, [])


@then("the page can say when orders open again, within a day")
def opens_again(game):
    assert 0 < game.read("/api/job")["again"] / 1000 - time.time() <= 24 * 60 * 60


@then("the first visitor is told when orders open again")
def told_when(orders):
    refused = [answer for answer in orders if answer.code == 429]
    assert refused == [orders[5]]
    assert 0 < json.loads(refused[0].text)["again"] / 1000 - time.time() <= 24 * 60 * 60 + 1


@then(parsers.re(r"(?P<writing>\d+) cases are being written and (?P<waiting>\d+) (is|are) waiting"))
def busy(game, writing, waiting):
    def now():
        state = game.read("/api/job")
        return state["writing"], state["waiting"]

    game.wait_for(lambda: now() == (int(writing), int(waiting)), f"{writing} being written")


@then("the case is being written")
def being_written(game, orders):
    game.wait_for(lambda: job(game, orders[0])["status"] == "running", "nod to begin")


@then("the 4th player is next in line")
def fourth(game, orders):
    assert job(game, orders[3])["ahead"] == 0


@then("the 5th player has 1 case ahead of theirs")
def fifth(game, orders):
    assert job(game, orders[4])["ahead"] == 1


@then("the 4th player's case is written next")
def fourth_is_next(game, orders):
    def waiting():
        return [job(game, answer)["status"] == "queued" for answer in orders[3:]]

    game.wait_for(lambda: waiting() != [True, True], "the next case to begin", 60)
    assert waiting() == [False, True]


@then("the case is finished after a while", target_fixture="finished")
def finished(game, orders):
    if orders:
        now = ended(game, orders[0])
    else:
        path = f"/api/job/{PRIVATE}"
        game.wait_for(
            lambda: game.read(path)["status"] in ("done", "failed"), "the case to end", 150
        )
        now = game.read(path)
    assert now["status"] == "done", (now, game.log.read_text())
    return now["id"]


@then("the player can play it")
def playable(game, finished):
    assert can_be_played(game, finished)


@then("nod was asked to write it only once")
def asked_once(nod):
    assert len(nod.messages) == 1


@then(parsers.parse("the case fails, because {reason}"))
def fails(game, orders, reason):
    now = ended(game, orders[0])
    assert (now["status"], now.get("reason")) == ("failed", FAILED[reason]), now


@then("nobody can play the case")
def not_playable(game, orders):
    case_id = id_of(orders[0])
    assert game.ask(f"/api/case/{case_id}").code == 404
    assert game.ask(f"/{case_id}", None, BROWSER).code == 404
    assert game.read("/api/cases") == []


@then("nod was asked twice to repair it")
def two_repairs(nod):
    assert len(nod.messages) == 3  # the brief and two repairs


@then("each time nod was told what was wrong: the briefing and the routes")
def told_why(nod, example):
    wrong = example["cities"][0]["flights"][0]["name"]
    for repair in nod.messages[1:]:
        assert "briefing" in repair
        assert wrong in repair


@then("both cases can be played")
@then("both older cases can be played")
def both_playable(game):
    assert can_be_played(game, PRIVATE)
    assert can_be_played(game, PUBLIC)


@then("each story comes back word for word")
def same_words(game, stories):
    """The page finds the oldest ones, which have a number for a name, only on the list."""
    on_the_list = {str(one["id"]): one for one in game.read("/api/cases")}
    for case_id, story in stories.items():
        found = on_the_list[case_id] if case_id.isdigit() else game.read(f"/api/case/{case_id}")
        assert found == story, case_id


@then("the list holds all of them, oldest first")
def all_listed(game, stories):
    in_order = sorted(stories.values(), key=lambda one: one.get("made") or one["id"])
    assert game.read("/api/cases") == in_order


@then("the page of each story shows its title")
def own_page(game, stories):
    for case_id, story in stories.items():
        page = game.ask(f"/{case_id}", None, BROWSER)
        assert page.code == 200, case_id
        assert html.escape(story["title"]) in page.text, case_id


@then("each picture of their stops is handed out")
def pictures(game, stories):
    stops = {city["id"] for story in stories.values() for city in story["cities"]}
    painted = [one for one in stops if (game.folder / f"game/assets/city-{one}.jpg").is_file()]
    assert painted
    for stop in painted:
        picture = game.raw(f"/assets/city-{stop}.jpg")
        assert (picture.code, picture.headers["Content-Type"]) == (200, "image/jpeg"), stop
        assert picture.body == (game.folder / f"game/assets/city-{stop}.jpg").read_bytes(), stop


@given("only the public case is on the list")
@then("only the public case is on the list")
def listed(game):
    assert [c["id"] for c in game.read("/api/cases")] == [PUBLIC]


@then("the list of cases is empty")
def empty_list(game):
    assert game.read("/api/cases") == []


@then("the hidden case gets the same answers as a case that never existed")
def like_unknown(game):
    def seen(case_id):
        asked = (f"/api/case/{case_id}", f"/api/job/{case_id}", f"/{case_id}")
        return [game.ask(path, None, BROWSER) for path in asked]

    assert seen(PUBLIC) == seen(UNKNOWN)
    assert {answer.code for answer in seen(PUBLIC)} == {404}


@then("the painter was asked")
def painter_asked(openrouter):
    assert openrouter.paintings_refused


@then(parsers.parse('the player reads that nod is reading a page on "{site}"'))
def reads_page(seen, site):
    assert {"doing": f"Reading {site}"} in seen


@then(parsers.parse('the player reads that nod is comparing it with "{words}"'))
def reads_thought(seen, words):
    assert {"thinking": f"Comparing it with {words}"} in seen


@then("the address of the other case is not shown")
def no_other_address(seen):
    assert OTHER not in json.dumps(seen)


@then("the preview of the link shows the title of the Lisbon case")
def preview(page, example):
    title = re.search(r'property="og:title" content="([^"]*)"', page.text)[1]
    assert html.unescape(title) == example["title"]


@then("a page says that this was a wrong turn")
def wrong_turn(page):
    assert page.code == 404
    assert "<h1>A wrong turn</h1>" in page.text


@then("it has a button to the home page")
def way_back(page):
    assert re.search(r'<a class="cta" href="/">', page.text)


@then("twenty answers over one connection come without a pause")
def no_pause(game):
    web, reply = game.open("/health")
    with contextlib.closing(web):
        reply.read()
        times = []
        for _ in range(20):
            asked = time.monotonic()
            web.request("GET", "/health")
            web.getresponse().read()
            times.append(time.monotonic() - asked)
    # Linux holds back the second part of an answer for 40 ms unless told not to.
    assert statistics.median(times) < 0.02
