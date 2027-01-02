"""nod fills in a table of places. Code opens the page of each answer and keeps only what the page says. Every page here is invented."""

import io
import json
import urllib.error

import pytest
import tables as trial
from onthefly.fairness import choosing
from onthefly.shared import outside
from onthefly.writing import tables, talk

WIKI = "https://en.wikipedia.org/wiki/"
PAGES = {
    WIKI
    + "Riverton": "Riverton is the capital of Norland. It lies 1,200 m (3,937 ft) above the sea. "
    "Its population was 319,045 in 2021. Trams run since 1901. Coordinates 40°38'N 22°56'E.",
    WIKI
    + "Norland": "Norland pays with the euro. Traffic drives on the left. Its national day is 21 July. "
    "It is a landlocked country and a constitutional monarchy.",
    tables.QUESTIONS["trams"]["list"]: "Trams: Riverton, Bergen.",
    tables.QUESTIONS["metro"]["list"]: "Underground trains: Lowford.",
}


def answer(value, quote="", page="Riverton"):
    return {"is": value, "quote": quote, "url": WIKI + page}


def checked(question, said, name="Riverton", pages=PAGES):
    """What is kept of one answer, and why not if nothing is."""
    table, refused = tables.checked(
        [{"name": name, "country": "Norland", "answers": {question: said}}], pages.get
    )
    (place,) = table["places"]
    return place["answers"].get(question), [why for _, _, why in refused]


@pytest.mark.parametrize(
    ("question", "said", "fact"),
    [
        ("height", answer(1200, "It lies 1,200 m (3,937 ft) above the sea"), "Lies 1,200 metres above the sea"),
        ("size", answer(319045, "population was 319,045"), "About 320,000 people live there"),
        ("north", answer(40.6, "Coordinates 40°38'N"), "Lies 41 degrees north"),
        ("trams", answer("yes", "Trams run since 1901."), "Trams run through its streets"),
        ("capital", answer("yes", "the capital of Norland"), "The capital of its country"),
        ("money", answer("euros", "pays with the euro", "Norland"), "Pays in euros"),
        ("side", answer("left", "drives on the left", "Norland"), "Traffic drives on the left"),
        ("party", answer("July", "national day is 21 July", "Norland"), "National day is in July"),
        ("coast", answer("no", "It is a landlocked country", "Norland"), "Its country has no coast"),
        ("crown", answer("yes", "a constitutional monarchy", "Norland"), "In a country with a king or queen"),
    ],
)  # fmt: skip
def test_an_answer_that_its_page_proves_is_kept_and_code_writes_the_fact(question, said, fact):
    kept, refused = checked(question, said)
    assert refused == []
    assert (kept["fact"], kept["url"]) == (fact, said["url"])


@pytest.mark.parametrize(
    ("question", "said", "why"),
    [
        ("trams", answer("yes", "Trams run every minute."), "quote is not on the page"),
        ("trams", answer("yes", ""), "no quote"),
        ("trams", answer("yes", "the capital of Norland"), "quote does not say so"),
        (
            "height",
            answer(3937, "1,200 m (3,937 ft) above the sea"),
            "quote does not say so",
        ),  # feet
        ("height", answer("high", "above the sea"), "not a usable answer"),
        ("height", answer(True, "above the sea"), "not a usable answer"),
        ("size", answer(519045, "population was 319,045"), "quote does not say so"),
        ("north", answer(-40.6, "Coordinates 40°38'N"), "quote does not say so"),
        ("money", answer("pounds", "pays with the euro", "Norland"), "quote does not say so"),
        ("side", answer("middle", "drives on the left", "Norland"), "not a usable answer"),
        ("capital", answer("no", "the capital of Norland"), "no list can show"),
        ("trams", answer("yes", "Trams run since 1901.", "Nowhere"), "page could not be opened"),
        ("trams", "yes", "not a usable answer"),
        ("moon", answer("yes", "Trams run since 1901."), "no such question"),
    ],
)
def test_an_answer_that_its_page_does_not_prove_is_not_known(question, said, why):
    kept, (reason,) = checked(question, said)
    assert kept is None
    assert why in reason


def test_a_page_about_another_place_proves_nothing():
    kept, (reason,) = checked("trams", answer("yes", "Trams run since 1901."), name="Lowford")
    assert kept is None
    assert "does not mention" in reason


def test_no_is_proved_by_a_full_list_that_leaves_the_place_out():
    """No page says that a city has no trams."""
    kept, refused = checked("metro", {"is": "no"})
    assert (kept["fact"], kept["url"], refused) == (
        "Has no underground trains",
        tables.QUESTIONS["metro"]["list"],
        [],
    )
    kept, (reason,) = checked("trams", {"is": "no"})
    assert kept is None
    assert "is on the list" in reason


def test_a_list_that_cannot_be_opened_proves_nothing():
    kept, (reason,) = checked("metro", {"is": "no"}, pages={})
    assert kept is None
    assert "could not be opened" in reason


@pytest.mark.parametrize(
    "said",
    [None, {}, [], {"places": "x"}, {"places": [7, {"name": "A"}, {"name": 3, "country": "B", "answers": {}}]}],
)  # fmt: skip
def test_a_table_of_any_shape_can_arrive(said):
    table, _ = tables.checked(tables.places_in(said), PAGES.get)
    assert table["places"] == []
    assert choosing.choose(table, 1) is None


def test_a_place_that_comes_twice_counts_once():
    place = {"name": "Riverton", "country": "Norland", "answers": {}}
    assert tables.places_in({"places": [place, place]}) == [place]


def test_every_question_can_be_used_by_the_code_that_chooses():
    for question, rule in tables.QUESTIONS.items():
        assert rule.get("one") or {"same", "apart"} <= rule.keys(), question


def test_nod_gets_every_question_and_the_file():
    text = tables.brief("table-1.json", "Everything lies in Europe.")
    assert "table-1.json" in text
    assert "Everything lies in Europe." in text
    assert all(f"`{question}`" in text for question in tables.QUESTIONS)
    assert "delegate" not in text
    assert "delegate" in tables.brief("table-1.json", "", helpers=True)
    assert not {"\u2013", "\u2014"} & set(text)


def test_nod_is_told_which_answers_are_missing():
    text = tables.ask_again("table-1.json", [("Riverton", "trams")])
    assert "Riverton: Do trams run?" in text
    assert "table-1.json" in text


def test_a_table_with_large_holes_still_leads_to_a_question():
    """No single answer completes a leg here, so `missing` finds nothing."""
    places = [{"name": n, "country": "Norland", "answers": {}} for n in ("A", "B", "C")]
    table = {"questions": tables.QUESTIONS, "places": places}
    assert choosing.missing(table) == []
    asked = tables.gaps(table)
    assert len(asked) == 30
    assert ("A", "trams") in asked
    assert ("A", "capital") not in asked


# Opening pages


class Page(io.BytesIO):
    def __init__(self, text, url):
        super().__init__(text.encode())
        self.url = url


def opened(monkeypatch, html, url=WIKI + "Riverton", lands_on=None):
    asked = []

    def urlopen(request, **_):
        asked.append(request)
        return Page(html, lands_on or url)

    monkeypatch.setattr(outside.urllib.request, "urlopen", urlopen)
    return outside.wikipedia(url), asked


def test_a_page_is_read_as_a_person_sees_it(monkeypatch):
    html = (
        "<html><style>.x{}</style><script>var trams = 1</script><p>Its <b>population</b> was"
        "&nbsp;319,045<sup>[1]</sup> in 2021.</p><p>Trams run.</p></html>"
    )
    text, (request,) = opened(monkeypatch, html)
    assert text == "Its population was 319,045 in 2021. Trams run."
    # Wikipedia learns nothing about us.
    assert "fly" not in request.get_header("User-agent").lower()


@pytest.mark.parametrize(
    "url",
    [
        "http://en.wikipedia.org/wiki/Riverton",
        "https://en.wikipedia.org.evil.example/wiki/Riverton",
        "https://user@en.wikipedia.org/wiki/Riverton",
        "https://en.wikipedia.org:8080/wiki/Riverton",
        "https://169.254.169.254/wiki/x",
        "https://en.wikipedia.org/w/api.php?action=query",
        "file:///etc/passwd",
        "nonsense",
        7,
    ],
)
def test_no_other_address_is_ever_opened(monkeypatch, url):
    """nod chooses the address, and nod reads the web."""
    text, asked = opened(monkeypatch, "<p>Hello</p>", url)
    assert (text, asked) == (None, [])


def test_a_page_that_leads_away_from_wikipedia_is_not_read(monkeypatch):
    text, _ = opened(monkeypatch, "<p>Hello</p>", lands_on="https://evil.example/")
    assert text is None


def test_a_page_that_does_not_answer_is_no_page(monkeypatch):
    def urlopen(*_, **__):
        raise urllib.error.URLError("down")

    monkeypatch.setattr(outside.urllib.request, "urlopen", urlopen)
    assert outside.wikipedia(WIKI + "Riverton") is None


# The test of nod, evals/tables.py


# No clue is about these any more, so places.json leaves them out. The trial still asks for them.
RIDES = {
    "trams": "Ghent Lyon Geneva Florence Prague Vienna Basel Innsbruck Rotterdam Porto Gothenburg",
    "metro": "Lyon Prague Thessaloniki Vienna Rotterdam Glasgow",
}


def full_table():
    """The table made by hand, as nod would hand it in, and the pages that prove it."""
    hand = json.loads((trial.common.HERE / "places.json").read_text(encoding="utf-8"))
    places, pages = [], {tables.QUESTIONS[q]["list"]: "" for q in ("trams", "metro")}
    for place in hand["places"]:
        answers = {}
        for q in ("trams", "metro", "capital"):
            if q in RIDES:
                has = place["name"] in RIDES[q].split()
            else:
                has = place["answers"].get(q, {"is": []})["is"] == ["the capital"]
            quote = {"trams": "trams run", "metro": "a metro", "capital": "the capital of"}[q]
            if q != "capital" or has:
                answers[q] = answer("yes", quote, place["name"]) if has else {"is": "no"}
        for q, had, value, quote in (
            ("crown", "a king or queen", "yes", "a monarchy"),
            ("crown", "a president", "no", "a republic"),
            ("coast", "a coast", "yes", "on the coast"),
            ("coast", "no coast", "no", "is landlocked"),
        ):
            if place["answers"][q]["is"] == [had]:
                answers[q] = answer(value, quote, place["name"])
        for q in ("money", "language", "party", "north", "size", "height"):
            if q in place["answers"]:
                value = place["answers"][q]["is"][0]
                quote = {"north": f"{value}°N", "height": f"{value} m"}.get(q, str(value))
                answers[q] = answer(value, quote, place["name"])
        pages[WIKI + place["name"]] = f"{place['name']}, {place['country']}: " + " / ".join(
            a["quote"] for a in answers.values() if "quote" in a
        )
        places.append({"name": place["name"], "country": place["country"], "answers": answers})
    return {"places": places}, pages


@pytest.fixture
def nod(monkeypatch):
    """Pretends to be nod, Wikipedia and the account. Each message costs 20 cents."""
    said, pages = full_table()
    state: dict = {"answers": [said], "asked": [], "used": 5.0}

    def ask(_session, message, _file):
        state["asked"].append(message)
        state["used"] += 0.2
        answers = state["answers"]
        reply = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(talk, "ask_nod", ask)
    monkeypatch.setattr(talk, "nod_login", dict)
    monkeypatch.setattr(outside, "wikipedia", pages.get)
    monkeypatch.setattr(trial, "used", lambda: state["used"])
    return state


def test_a_table_that_holds_four_legs_is_asked_for_once(nod):
    (row,) = trial.run_all(trial.EXAMPLES[:1], 1.0)["examples"]
    assert row["result"] == "four legs"
    assert (row["places"], row["asked again"], row["refused"]) == (16, False, [])
    assert row["cost"] == pytest.approx(0.2)
    assert len(nod["asked"]) == 1


def test_nod_is_asked_once_more_for_what_is_missing(nod):
    full = nod["answers"][0]
    gone = ("money", "size", "north", "party", "height")
    short = {
        "places": [
            p | {"answers": {q: a for q, a in p["answers"].items() if q not in gone}}
            for p in full["places"]
        ]
    }
    nod["answers"] = [short, full]
    (row,) = trial.run_all(trial.EXAMPLES[:1], 1.0)["examples"]
    assert (row["result"], row["asked again"]) == ("four legs", True)
    assert len(nod["asked"]) == 2
    nod["answers"] = [short]
    (row,) = trial.run_all(trial.EXAMPLES[:1], 1.0)["examples"]
    assert row["result"] == "too few"


def test_a_nod_that_fails_is_no_verdict_about_tables(nod):
    nod["answers"] = [talk.TooSlow("nod took more than 15 minutes.")]
    (row,) = trial.run_all(trial.EXAMPLES[:1], 1.0)["examples"]
    assert row["result"] == "no result"
    assert "15 minutes" in row["problem"]


@pytest.mark.usefixtures("nod")
def test_no_table_is_started_once_the_limit_is_reached():
    report = trial.run_all(trial.EXAMPLES[:4], 0.3)
    assert [row["result"] for row in report["examples"]] == ["four legs"] * 2 + ["not run"] * 2
    assert "$0.40" in trial.summary(report)


def test_half_of_the_tables_use_helpers():
    helpers = [example["helpers"] for example in trial.EXAMPLES]
    assert helpers == [False, True] * (len(helpers) // 2)
    assert trial.EXAMPLES[0]["place"] == trial.EXAMPLES[1]["place"]


def test_it_calls_nobody_without_a_limit(nod, capsys):
    trial.main([])
    assert "Nothing was run" in capsys.readouterr().out
    assert nod["asked"] == []


def test_nothing_is_spent_when_wikipedia_cannot_be_opened(nod, monkeypatch):
    """Otherwise every answer would be refused, and nod paid for nothing."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "x")
    monkeypatch.setattr(outside, "wikipedia", lambda _url: None)
    with pytest.raises(SystemExit):
        trial.main(["--limit", "1"])
    assert nod["asked"] == []
