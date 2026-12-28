"""What the sentences in the .feature files mean. Nothing here may import the game or read its memory."""

import html
import json
import re
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios(".")

CHOICES = {"place": "world", "loot": "any", "subject": "any", "mood": "dry"}
FROM_THE_GAME = {"X-New-Case": "1"}
BROWSER = {"Accept": "text/html"}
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


@given("nod cannot be reached")
def no_nod(nod):
    nod.down = True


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


@given("the server knows visitors apart")
def limits_on(game, nod):
    game.env["WORKER_SECRET"] = "the secret"  # noqa: S105
    nod.slow = True


@given("there is a private case and a public case")
def two_cases(game, example):
    game.put(f"{PRIVATE}.json", finished_case(example, PRIVATE, "link"))
    game.put(f"{PUBLIC}.json", finished_case(example, PUBLIC, "public"))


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


# ---------- What must be true then ----------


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


@then(parsers.parse("{writing:d} cases are being written and {waiting:d} are waiting"))
def busy(game, writing, waiting):
    def now():
        state = game.read("/api/job")
        return state["writing"], state["waiting"]

    game.wait_for(lambda: now() == (writing, waiting), f"{writing} being written")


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
