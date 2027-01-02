"""Our code builds the route and nod writes the story around it. Every answer of an AI here is written by hand."""

import json
import re
import runpy
from itertools import count
from types import SimpleNamespace

import make_art
import orders
import pytest
from check_case import TIME_ZONE, failures, legs, place
from onthefly.fairness import atlas, choosing
from onthefly.orders import book, menu
from onthefly.shared import ai, journal, settings
from onthefly.writing import briefing, checks, engine, pipeline, planning, talk

ORDER = {"place": "europe", "loot": "any", "subject": "any", "mood": "dry", "players": "any"}
REGIONS = [name for name in menu.PLACES if atlas.covers(name)]


def story(plan, c, **changed):
    """What nod saves when everything goes well."""
    return {
        "title": "The Quiet Kettle",
        "stolen": "The Quiet Kettle of Plum Row",
        "briefing": "A kettle that never whistles is gone. Find out where it went.",
        "stops": [
            {
                "name": city["name"],
                "arrival": "You arrive, and the pigeons take no notice.",
                "scene": "The old square.",
                "fact": f"Something true, number {n}.",
                "url": f"https://example.org/{n}",
                "person": {"role": "Barber", "says": f"I noticed the {words}."},
            }
            for n, (city, words) in enumerate(
                zip(c["cities"], re.findall(r"says `(.+?)`", planning.plan_text(plan)), strict=True)
            )
        ],
        "last": [
            {"role": "Porter", "says": "They went round the corner."},
            {"role": "Cook", "says": "They are close by."},
        ],
        "win": "The kettle is found.",
        "lose": "The kettle is gone for good.",
        "wrongWarrant": "That person only wanted soup.",
        "note": "I read a whole page about kettles.",
    } | changed


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    """Far fewer tries for good flight hours. These tests are not about them."""
    monkeypatch.setattr(engine.flight_hours, "TRIES", 20_000)


@pytest.fixture
def models(monkeypatch):
    """The writer of clues, the solver and the small calls. The solver knows which routes each clue was written for."""
    said = SimpleNamespace(meant={}, asked=[], doubts=[], story=None, numbers=count())

    def clue(prompt):
        task = json.loads(prompt[prompt.index('{"witness stands in"') :].split("\n")[0])
        n = next(said.numbers)
        words = "Hummed " + " ".join("".join("bdfgklmz"[int(d)] + "u" for d in f"{n:03o}"))
        said.meant[words] = task["the fact of the next stop"] | task["the clue must also fit"]
        # By chance, three tries in a row once gave both witnesses the same job, and a test failed about once in 120 runs.
        taken = task["role of the other witness"]
        return {"role": "Plumber" if taken == "Florist" else "Florist", "says": words}

    def solver(prompt):
        puzzle = json.loads(next(line for line in prompt.split("\n") if line.startswith("[{")))
        answers = []
        for leg in puzzle:
            fits = {
                name: [
                    None if says in said.doubts else said.meant[says].get(name)
                    for says in leg["clues"]
                ]
                for name in leg["options"]
            }
            answers.append({"fits": fits, "outside": [None, None], "givesAway": False})
        return answers

    def chat(_model, _effort, prompt, task="other", **_more):
        said.asked.append((task, prompt))
        if task in ("wrong turns", "quip", "diary", "real theft"):
            raise TimeoutError
        answer = {"clue": clue, "solver": solver, "story": lambda _: said.story}[task](prompt)
        return json.dumps(answer), 0.01

    said.chat = chat
    monkeypatch.setattr(ai, "chat", chat)
    monkeypatch.setattr(settings, "ENGINE", "table")
    monkeypatch.setattr(journal, "record", lambda *_: None)
    monkeypatch.setattr(book, "change", lambda *_, **__: None)
    monkeypatch.setattr(journal.writing, "case", "a-case", raising=False)
    return said


@pytest.fixture
def plan():
    return planning.new_plan([], "europe")


def tasks(models):
    return [task for task, _ in models.asked]


@pytest.mark.parametrize("region", REGIONS)
def test_every_region_gives_a_route_that_breaks_no_rule(region):
    table = atlas.some(region, seed=1)
    puzzle = choosing.choose(table, seed=1)
    c = engine.blank(table, puzzle, planning.new_plan([], region))
    assert not checks.broken_rules(c, menu.PLACES[region])


CITIES = ["berlin", "mumbai"]
TABLES = {name: atlas.whole(name) for name in ("world", "deep-space", *CITIES)}


def test_no_place_has_a_fact_about_time_zones():
    """Code builds clues from these facts, and a sum teaches nobody anything about a place."""
    facts = [a["fact"] for t in TABLES.values() for p in t["places"] for a in p["answers"].values()]
    assert facts
    assert [fact for fact in facts if TIME_ZONE.search(fact)] == []


def test_no_two_places_share_a_picture():
    ids = [engine.id_of(p) for table in TABLES.values() for p in table["places"]]
    assert len(set(ids)) == len(ids)


@pytest.mark.parametrize("region", ["inner-planets", "outer-planets", "deep-space"])
def test_each_part_of_space_has_postcards_under_the_names_of_its_places(region):
    places = {
        f"city-{engine.id_of(one)}" for one in atlas.whole(region)["places"] if region in one["in"]
    }
    painted = places & set(make_art.PROMPTS)
    assert painted
    for name in painted:
        for file in (name, name.replace("city-", "card-")):
            assert (make_art.OUT / f"{file}.jpg").is_file()
            assert (make_art.OUT / f"{file}.webp").is_file()


@pytest.mark.parametrize("region", ["inner-planets", "outer-planets", "deep-space"])
def test_a_case_in_space_is_about_strange_things_and_not_about_craters(region):
    """Two of five stops were craters, and about half of the clues were measurements (2 January 2027)."""
    stops, clues = [], []
    for seed in range(6):
        table = atlas.some(region, seed=seed)
        puzzle = choosing.choose(table, seed=seed)
        kinds = {
            p["name"]: p["answers"].get("kind", {"is": []})["is"] for p in atlas.region(region)
        }
        shown = [
            puzzle.start,
            *(name for leg in puzzle.legs for name in (leg.stop, *leg.routes)),
        ]
        assert sum("crater" in kinds[name] for name in shown) <= 1
        stops += [leg.stop for leg in puzzle.legs]
        clues += [table["questions"][c.question] for leg in puzzle.legs for c in leg.clues]
    strange = {p["name"] for p in atlas.region(region) if p.get("strange")}
    assert sum(name in strange for name in stops) >= len(stops) / 4
    assert sum(bool(question.get("plain")) for question in clues) <= len(clues) / 2


def test_a_crater_that_has_to_stay_is_the_only_one():
    table = atlas.some("inner-planets", keep=("Gale Crater",), seed=1)
    craters = [
        p["name"] for p in table["places"] if "crater" in p["answers"].get("kind", {"is": []})["is"]
    ]
    assert craters == ["Gale Crater"]


@pytest.mark.parametrize("table", TABLES.values(), ids=TABLES)
def test_the_table_has_an_answer_and_a_source_for_each_fact(table):
    questions = table["questions"]
    for p in table["places"]:
        for question, answer in p["answers"].items():
            assert question in questions
            assert answer["is"]
            assert answer["fact"]
            assert len(answer["fact"].split()) <= 10, answer["fact"]
            assert answer["url"].startswith("https://en.wikipedia.org/wiki/")


def test_the_table_only_names_countries_that_can_be_ordered():
    for region in [name for name in REGIONS if "countries" in menu.PLACES[name]]:
        assert {p["country"] for p in atlas.region(region)} <= {*menu.PLACES[region]["countries"]}


def test_a_finished_case_passes_every_rule_and_the_solver(models, plan):
    route = engine.route_for(ORDER, [], plan)
    saved = json.loads(json.dumps(route))  # as after a restart
    c, problems = engine.finished(story(plan, route["case"]), saved, ORDER, "brief", [])
    assert not problems
    assert not failures(c)
    assert c["title"] == "The Quiet Kettle"
    # Two sources for the clues, and one more fact by nod
    assert [len(city["learned"]) for city in c["cities"]] == [3, 3, 3, 3, 0]
    assert "story" not in tasks(models)


@pytest.mark.usefixtures("models")
def test_a_place_that_was_in_the_latest_stories_rests(plan):
    first = engine.route_for(ORDER, [], plan)["case"]
    second = engine.route_for(ORDER, [first], plan)["case"]
    assert not engine.used_places([first]) & engine.used_places([second])


@pytest.mark.usefixtures("models")
@pytest.mark.parametrize("place", ["world", "europe"])
def test_a_chase_begins_in_the_city_that_was_ordered_and_never_comes_back(plan, place):
    order = {**ORDER, "place": place, "start": "Lisbon"}
    first = engine.route_for(order, [], plan)["case"]
    again = engine.route_for(order, [first], plan)[
        "case"
    ]  # also right after another chase from there
    for c in (first, again):
        assert c["cities"][0]["name"] == "Lisbon"
        assert not any(
            f["name"] == "Lisbon" for city in c["cities"] for f in city.get("flights", [])
        )


@pytest.mark.usefixtures("models")
def test_nod_gets_the_real_theft_that_we_confirmed(plan):
    theft = {
        "text": "In 1871 somebody stole a spoon.",
        "url": "https://en.wikipedia.org/wiki/Spoon",
    }
    route = engine.route_for(ORDER, [], plan)
    for brief in (
        lambda **real: engine.write_brief("f", {**ORDER, **real}, [], plan, route["case"]),
        lambda **real: briefing.write_brief("f", {**ORDER, **real}, [], plan),
    ):
        assert "real theft" not in brief()
        assert "real theft" not in brief(real={})
        assert theft["text"] in brief(real=theft)


def test_nod_hears_which_city_was_ordered_when_it_builds_the_route(plan):
    brief = briefing.write_brief("f", {**ORDER, "start": "Lisbon"}, [], plan)
    assert "begins in Lisbon, Portugal" in brief


@pytest.mark.usefixtures("models")
def test_ten_stories_around_one_sea_begin_in_ten_places(plan):
    """With chance alone, a small region soon began in the same place again, and had the same cover."""
    known = []
    for _ in range(10):
        known.append(engine.route_for({**ORDER, "place": "mediterranean"}, known, plan)["case"])
    assert len(set(planning.starts(known))) == 10


def test_only_a_clue_that_the_solver_doubts_is_written_again(models, plan):
    route = engine.route_for(ORDER, [], plan)
    before = [[w["says"] for w in place(city)] for city, _ in legs(route["case"])]
    models.doubts.append(before[2][0])
    models.asked.clear()
    c, problems = engine.finished(story(plan, route["case"]), route, ORDER, "brief", [])
    after = [[w["says"] for w in place(city)] for city, _ in legs(c)]
    assert not problems
    assert [a == b for a, b in zip(after, before, strict=True)] == [True, True, False, True]
    assert "story" not in tasks(models)


@pytest.mark.usefixtures("models")
def test_a_leg_that_stays_wrong_after_new_words_gets_another_route(plan, monkeypatch):
    """Once the same idea for a clue was refused in five looks, and the story was lost (1 January 2027)."""
    route = engine.route_for(ORDER, [], plan)

    def asked(c):
        return [(f["name"], f["facts"]) for f in c["cities"][2]["flights"]]

    first, seen = asked(route["case"]), []

    def verdict(c, _theme):
        seen.append(asked(c) == first)
        return [checks.Problem("No.", [place(c["cities"][2])[0]])] if seen[-1] else []

    monkeypatch.setattr(engine.checks, "verdict", verdict)
    c, problems = engine.finished(story(plan, route["case"]), route, ORDER, "brief", [])
    assert not problems
    assert seen == [True, True, False]  # new words first, then other routes to the same stop
    assert [city["name"] for city in c["cities"]] == [
        city["name"] for city in route["case"]["cities"]
    ]


@pytest.mark.usefixtures("models")
def test_a_leg_that_nobody_can_word_gets_another_route(plan, monkeypatch):
    def asked(city):  # another leg may go to the same places, with other questions about them
        return [(f["name"], f["facts"]) for f in city["flights"]]

    given_up = []

    def write_leg(c, n, used):
        if not given_up:
            given_up.append(asked(c["cities"][n]))
            return None, []
        return real(c, n, used)

    real = engine.one_clue.write_leg
    monkeypatch.setattr(engine.one_clue, "write_leg", write_leg)
    c = engine.route_for(ORDER, [], plan)["case"]
    assert given_up[0] not in [asked(city) for city, _ in legs(c)]
    assert not failures(c)


def test_a_mistake_in_the_story_costs_one_small_call_and_no_clue(models, plan):
    route = engine.route_for(ORDER, [], plan)
    good = story(plan, route["case"])
    models.story = good
    models.asked.clear()
    bad = {**good, "wrongWarrant": "That man only wanted soup.", "last": "nobody"}
    c, problems = engine.finished(bad, route, ORDER, "brief", [])
    assert not problems
    assert c["wrongWarrant"] == good["wrongWarrant"]
    assert tasks(models).count("story") == 1
    assert "clue" not in tasks(models)


@pytest.mark.parametrize("draft", [None, [], {"stops": [1, None], "last": {}}, {"title": 5}])
def test_a_story_that_nod_never_wrote_is_written_by_a_small_call(models, plan, draft):
    route = engine.route_for(ORDER, [], plan)
    models.story = story(plan, route["case"])
    _, problems = engine.finished(draft, route, ORDER, "brief", [])
    assert not problems


def test_a_story_that_stays_wrong_is_not_let_through(models, plan):
    route = engine.route_for(ORDER, [], plan)
    models.story = story(plan, route["case"], briefing="Short.")
    _, problems = engine.finished(models.story, route, ORDER, "brief", [])
    assert not checks.forgivable(problems)


@pytest.mark.usefixtures("models")
def test_the_brief_has_no_open_slot_and_keeps_the_routes_to_itself(plan):
    c = engine.route_for(ORDER, [], plan)["case"]
    brief = engine.write_brief("case-1.json", ORDER, [], plan, c)
    assert "{{" not in brief
    assert all(city["name"] in brief for city in c["cities"])
    clues = [w["says"] for city, _ in legs(c) for w in place(city)]
    assert not any(clue in brief for clue in clues)


def errand(plan):
    return pipeline.Errand("a-case", ORDER, {}, "f", [], plan, sent=False)


def job(monkeypatch, plan, **more):
    monkeypatch.setitem(book.jobs, "a-case", {"plan": plan, **ORDER, "status": "running", **more})


@pytest.mark.usefixtures("models")
def test_nod_builds_the_route_itself_when_the_table_gives_none(plan, monkeypatch):
    job(monkeypatch, plan)
    monkeypatch.setattr(choosing, "choose", lambda *_, **__: None)
    monkeypatch.setattr(pipeline, "by_nod", lambda *_: "the old way")
    assert pipeline.by_table(errand(plan)) == "the old way"


def test_nod_stopping_without_a_file_loses_nothing(models, plan, monkeypatch):
    job(monkeypatch, plan)

    def ask_nod(*_):
        raise talk.NotSaved("f")

    def answer(prompt_c):
        models.story = story(plan, prompt_c)

    real = engine.route_for

    def route_for(*args):
        route = real(*args)
        answer(route["case"])
        return route

    monkeypatch.setattr(engine, "route_for", route_for)
    monkeypatch.setattr(talk, "ask_nod", ask_nod)
    _, problems = pipeline.by_table(errand(plan))
    assert not problems


def test_the_route_of_a_job_is_never_shown(monkeypatch, plan):
    job(monkeypatch, plan, route={"case": "secret"}, since=0, step="research")
    assert "route" not in book.job_of("a-case")


def test_players_get_the_table_unless_it_is_switched_off(monkeypatch):
    monkeypatch.delenv("PUZZLE_ENGINE")
    assert runpy.run_path(settings.__file__)["ENGINE"] == "table"
    monkeypatch.setattr(settings, "ENGINE", "nod")
    assert not engine.runs(ORDER)
    monkeypatch.setattr(settings, "ENGINE", "table")
    assert engine.runs(ORDER)
    assert engine.runs({**ORDER, "place": "berlin"})
    assert not engine.runs({**ORDER, "place": "space"})


def test_the_eval_takes_an_order_all_the_way(models, monkeypatch, tmp_path):
    """`evals/orders.py` writes a story as the game does. Only nod, the AI and the money are invented."""

    def ask_nod(_session, brief, _file, _sent=False):
        plan, route = (book.jobs[journal.writing.case][key] for key in ("plan", "route"))
        assert "THE FIVE STOPS" in brief
        return story(plan, route["case"])

    monkeypatch.undo()
    monkeypatch.setattr(ai, "chat", models.chat)
    monkeypatch.setattr(ai, "out_of_credit", lambda *_, **__: False)
    monkeypatch.setattr(talk, "nod_login", dict)
    monkeypatch.setattr(talk, "ask_nod", ask_nod)
    monkeypatch.setattr(pipeline.live_view, "follow_nod", lambda *_: None)
    monkeypatch.setattr(pipeline.pictures, "paint", None)
    monkeypatch.setattr(settings, "ENGINE", "table")
    monkeypatch.setattr(settings, "CASES", tmp_path)
    monkeypatch.setattr(book, "jobs", {})
    monkeypatch.setattr(orders, "used", lambda: 0.0)
    monkeypatch.setattr(orders.time, "sleep", lambda _: None)
    report = orders.run_all(orders.EXAMPLES[:1], 9, tmp_path)
    assert "1 of 1 orders became a story" in orders.summary(report)
    [file] = [f for f in tmp_path.glob("*.json") if not f.name.startswith("draft-")]
    assert not failures(json.loads(file.read_text()))
    assert not next(iter(book.jobs.values())).get("route")


def test_the_eval_can_order_each_part_of_space(monkeypatch, capsys):
    monkeypatch.setattr(settings, "ENGINE", "table")
    assert [one["order"]["place"] for one in orders.SPACE] == [*menu.HIDDEN[1:]]
    for one in orders.SPACE:
        assert engine.runs(menu.Order(**one["order"]).model_dump())
    orders.main(["--space"])  # without a limit it only says the price
    assert "3 examples" in capsys.readouterr().out


def test_the_eval_can_order_the_chases_inside_a_city(monkeypatch, capsys):
    monkeypatch.setattr(settings, "ENGINE", "table")
    assert sorted(one["order"]["place"] for one in orders.CITIES) == [
        *CITIES[:1] * 10,
        *CITIES[1:] * 10,
    ]
    for one in orders.CITIES:
        assert engine.runs(menu.Order(**one["order"]).model_dump())
    orders.main(["--cities"])
    assert "20 examples" in capsys.readouterr().out


def test_the_eval_starts_no_story_that_could_break_the_limit(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "CASES", tmp_path)
    monkeypatch.setattr(pipeline.pictures, "paint", None)
    monkeypatch.setattr(orders, "used", lambda: 0.0)
    monkeypatch.setattr(orders.time, "sleep", lambda _: None)
    report = orders.run_all(orders.EXAMPLES[:3], 0.5, tmp_path)
    assert [row["result"] for row in report["examples"]] == ["not run"] * 3


def test_the_eval_stops_a_running_story_at_the_limit(monkeypatch, tmp_path):
    spent, asked = [0.0], []
    monkeypatch.setattr(settings, "CASES", tmp_path)
    monkeypatch.setattr(pipeline.pictures, "paint", None)
    monkeypatch.setattr(orders, "used", lambda: spent[0])
    monkeypatch.setattr(orders.time, "sleep", lambda _: None)
    monkeypatch.setattr(ai, "chat", lambda *_, **__: asked.append("chat"))
    monkeypatch.setattr(talk, "ask_nod", lambda *_, **__: asked.append("nod"))
    chat, ask_nod = ai.chat, talk.ask_nod

    def story_that_never_ends(example):
        ai.chat("model", "low", "one")
        spent[0] = 1.0
        for call in (ai.chat, talk.ask_nod):
            with pytest.raises(RuntimeError, match=r"limit of \$1\.00"):
                call("model", "low", "two")
        return {**example, "result": "error"}

    monkeypatch.setattr(orders, "story", story_that_never_ends)
    report = orders.run_all(orders.EXAMPLES[:1], 1, tmp_path)
    assert [row["result"] for row in report["examples"]] == ["error"]
    assert asked == ["chat"]
    assert (ai.chat, talk.ask_nod) == (chat, ask_nod)


def test_a_witness_of_nod_never_has_the_job_of_one_of_ours(models, plan):
    route = engine.route_for(ORDER, [], plan)
    draft = story(plan, route["case"])
    models.story = story(plan, route["case"])
    draft["stops"][1]["person"]["role"] = (
        "A " + place(route["case"]["cities"][1])[0]["role"].lower()
    )
    models.asked.clear()
    c, problems = engine.finished(draft, json.loads(json.dumps(route)), ORDER, "The task.", [])
    assert not problems
    assert tasks(models).count("story") == 1
    assert not [w for city in c["cities"] for w in city["witnesses"] if "Second" in w["role"]]


def test_a_second_witness_is_named_without_an_article():
    pair = [{"role": "A patient dance teacher"}, {"role": "a patient dance teacher"}]
    checks.tell_apart(pair)
    assert [w["role"] for w in pair] == ["A patient dance teacher", "Second patient dance teacher"]


@pytest.mark.usefixtures("models")
def test_no_answer_from_the_ai_ends_the_route_at_once(plan, monkeypatch):
    asked = []
    monkeypatch.setattr(engine, "worded", lambda _c, n, _known: asked.append(n))
    with pytest.raises(engine.NoRoute):
        engine.route_for(ORDER, [], plan)
    assert sorted(asked) == [0, 1, 2, 3]


@pytest.mark.usefixtures("models")
def test_a_leg_without_another_route_starts_a_fresh_one_before_nod_is_asked(plan, monkeypatch):
    tried, real = [], engine.words_for

    def stuck(route, *rest, fails=1, **more):
        tried.append(route.puzzle)
        if len(tried) <= fails:
            raise engine.NoRoute("leg 2 has no other route")
        return real(route, *rest, **more)

    monkeypatch.setattr(engine, "words_for", stuck)
    assert engine.route_for(ORDER, [], plan)
    assert len(tried) == 2
    assert tried[0] != tried[1]
    tried.clear()
    monkeypatch.setattr(engine, "words_for", lambda *a, **k: stuck(*a, fails=99, **k))
    with pytest.raises(engine.NoRoute):
        engine.route_for(ORDER, [], plan)
    assert len(tried) == engine.ROUTES


@pytest.mark.parametrize("city", CITIES)
def test_no_clue_inside_a_city_asks_when_something_was_built(city):
    """A clue about a year needs an event of that time, and not everybody knows one."""
    legs_of_it = choosing.every_leg(atlas.some(city, seed=1))
    assert legs_of_it
    assert "built" not in {clue.question for leg in legs_of_it for clue in leg.clues}


def test_a_title_of_another_story_is_put_right(models, plan):
    route = engine.route_for(ORDER, [], plan)
    models.story = story(plan, route["case"], title="The Loud Kettle")
    old = {"title": "The quiet kettle", "stolen": "Soup", "cities": []}
    c, problems = engine.finished(story(plan, route["case"]), route_json(route), ORDER, "", [old])
    assert not problems
    assert c["title"] == "The Loud Kettle"


@pytest.mark.parametrize(
    ("title", "stolen", "wrong"),
    [
        ("The Case of the Tin Whistle", "The Amber Drop Pendant of Plum Row", True),
        ("The Case of the Salt Recipe", "The Honey Recipe of Plum Row", True),  # only the kind fits
        ("The Case of the Tin Whistle", "The Amber Drop, a pendant like a tin whistle", True),
        ("The Humming Kettle", "The Quiet Kettle of Plum Row", False),
        ("The Lantern-Lark Affair", "The Lantern Larks, an invented painting", False),
        ("The Case of the Missing Recipe", "The Honey Recipe of Plum Row", False),
        ("The Quiet Kettle", "", False),  # another rule says that it is missing
    ],
)
def test_a_title_names_what_is_stolen(title, stolen, wrong):
    assert bool(engine.mistitled({"title": title, "stolen": stolen})) == wrong


def test_a_title_about_another_object_is_put_right(models, plan):
    route = engine.route_for(ORDER, [], plan)
    models.story = story(plan, route["case"])
    draft = story(plan, route["case"], title="The Loud Trumpet")
    c, problems = engine.finished(draft, route_json(route), ORDER, "", [])
    assert not problems
    assert c["title"] == "The Quiet Kettle"
    assert tasks(models).count("story") == 1


def test_a_clue_never_calls_the_thief_he_or_she(models, plan, monkeypatch):
    lines = iter(["She bought earplugs."] * 2)
    chat = models.chat

    def first_wrong(*args, task="other", **more):
        text, cost = chat(*args, task=task, **more)
        if task == "clue" and (line := next(lines, None)):
            text = json.dumps(json.loads(text) | {"says": line})
        return text, cost

    monkeypatch.setattr(ai, "chat", first_wrong)
    c = engine.route_for(ORDER, [], plan)["case"]
    assert not [w for city, _ in legs(c) for w in place(city) if "She" in w["says"]]


def test_the_numbers_in_the_table_are_possible():
    """Once a year, a density and the code of a district were read as the number of people."""
    for entry in atlas.whole()["places"]:
        people = entry["answers"].get("size", {"is": [10**5]})["is"][0]
        assert 5_000 <= people <= 40_000_000, entry["name"]


def test_shop_signs_follow_the_city_where_a_country_has_several_scripts():
    signs = {
        p["name"]: p["answers"].get("script", {}).get("is") for p in atlas.whole("world")["places"]
    }
    assert signs["Kolkata"] == ["Bengali"]
    assert signs["Kochi"] == ["Malayalam"]
    assert signs["Jaipur"] == signs["Varanasi"] == ["Devanagari"]
    # Two scripts stand side by side there, so nothing is said about them
    assert signs["Leh"] is signs["Bandar Seri Begawan"] is None


@pytest.mark.parametrize("region", ["inner-planets", "outer-planets", "deep-space"])
def test_a_chase_in_space_says_so_to_everyone_who_writes_for_it(models, region):
    order = {**ORDER, "place": region, "mood": "space"}
    plan = planning.new_plan([], region)
    route = engine.route_for(order, [], plan)
    brief = engine.write_brief("f", order, [], plan, route["case"])
    c, problems = engine.finished(story(plan, route["case"]), route_json(route), order, brief, [])
    assert not problems
    assert c["space"]
    assert c["words"]["pick"].startswith("Pick the right place")
    assert {city["country"] for city in c["cities"]} <= {*menu.PLACES[region]["countries"]}
    assert menu.LIFE in brief
    clues = [prompt for task, prompt in models.asked if task == "clue"]
    assert clues
    assert all(menu.LIFE in prompt for prompt in clues)
    [turns] = [prompt for task, prompt in models.asked if task == "wrong turns"]
    assert "wrong place in space" in turns


def test_a_story_in_space_that_reads_like_a_town_gets_one_chance_to_change(models):
    order = {**ORDER, "place": "inner-planets", "mood": "space"}
    plan = planning.new_plan([], order["place"])
    route = engine.route_for(order, [], plan)
    cities = route["case"]["cities"]
    for city, country in zip(cities, ("Mars", "Venus", "Mars", "Venus", "The Moon"), strict=True):
        city["country"] = country
    draft = story(plan, route["case"])
    assert not engine.grounded(route["case"], draft)
    draft["briefing"] = "Something is gone. The trail runs from Mars to the Moon."
    draft["stops"][1]["arrival"] = "You step off the tram beside the ducks."
    town, briefing = engine.grounded(route["case"], draft)
    assert "'tram'" in town
    assert "The Moon" in briefing
    models.story = draft  # the second try is no better, and the story still comes out
    _, problems = engine.finished(draft, route_json(route), order, "The task.", [])
    assert not problems
    assert tasks(models).count("story") == 1
    on_earth = {key: value for key, value in route["case"].items() if key != "space"}
    assert not engine.grounded(on_earth, draft)


def test_a_chase_on_earth_never_hears_of_space(models, plan):
    c = engine.route_for(ORDER, [], plan)["case"]
    assert "space" not in c
    assert menu.LIFE not in engine.write_brief("f", ORDER, [], plan, c)
    assert not [prompt for _, prompt in models.asked if menu.LIFE in prompt]


def route_json(route):
    return json.loads(json.dumps(route))


def test_a_chase_around_the_mediterranean_stays_near_that_sea():
    """France and Egypt touch it, and Paris and Aswan do not."""
    near = {entry["name"] for entry in atlas.region("mediterranean")}
    assert {"Marseille", "Alexandria", "Tunis", "Athens"} <= near
    assert not near & {"Paris", "Strasbourg", "Bilbao", "Aswan", "Casablanca"}


@pytest.mark.parametrize("city", CITIES)
def test_a_chase_inside_a_city_says_so_to_everyone_who_writes_for_it(models, city):
    order, theme = {**ORDER, "place": city}, menu.PLACES[city]
    plan = planning.new_plan([], city)
    route = engine.route_for(order, [], plan)
    brief = engine.write_brief("f", order, [], plan, route["case"])
    c, problems = engine.finished(story(plan, route["case"]), route_json(route), order, brief, [])
    assert not problems
    assert {one["country"] for one in c["cities"]} == {city.title()}
    assert (c["unitMinutes"], c["setting"]) == (5, theme["set"]["setting"])
    assert theme["storyteller"] in brief
    clues = [prompt for task, prompt in models.asked if task == "clue"]
    assert clues
    assert all(c["setting"] in prompt and "never flies" in prompt for prompt in clues)
    [turns] = [prompt for task, prompt in models.asked if task == "wrong turns"]
    assert "crossed the city" in turns
    assert "flown" not in turns


def test_the_opening_never_names_a_later_stop():
    c = {"cities": [{"name": "Juhu"}, {"name": "Dadar"}], "stolen": "A bell", "briefing": "Hm."}
    assert not engine.named_early({**c, "title": "The Juhu Bell"})  # the chase begins there
    [problem] = engine.named_early({**c, "title": "The Dadar Bell"})
    assert problem.startswith("title: it names Dadar")


def test_an_opening_that_hints_at_a_later_stop_of_a_city_is_changed_once():
    c = {"cities": [{"name": "Juhu"}, {"name": "Eros Cinema"}]}
    draft = {
        "title": "The Cinema Bell",
        "stolen": "The Plum Bell",
        "briefing": "People look for it.",
    }
    [hint] = engine.hinted(c, draft, "mumbai")
    assert hint.startswith("title: cinema hints")
    assert not engine.hinted(c, {**draft, "title": "The Plum Bell"}, "mumbai")
    assert not engine.hinted(c, draft, "asia")
    assert not engine.hinted(c, None, "mumbai")


@pytest.mark.parametrize("city", CITIES)
def test_trips_inside_a_city_last_longer_when_the_way_is_longer(city):
    places = [p for p in atlas.whole(city)["places"] if "at" in p]
    steps = {engine.far(places[0], other, in_a_city=True) for other in places[1:]}
    assert min(steps) == 5  # what the rules for a fair clock take, in steps of five minutes
    assert 8 < max(steps) <= 13


@pytest.mark.parametrize("city", CITIES)
def test_places_inside_a_city_rest_for_two_stories_of_that_city(city):
    def told(name, setting):
        return {"cities": [{"name": name, "flights": []}]} | (
            {"setting": setting} if setting else {}
        )

    here = menu.PLACES[city]["set"]["setting"]
    known = [told("A", here), told("B", here), told("C", here), *[told("D", None)] * 9]
    assert engine.used_places(known, city) == {"B", "C"}
    assert engine.used_places(known) == {"D"}


@pytest.mark.usefixtures("models")
def test_a_city_story_still_comes_when_nothing_works_without_the_resting_places(monkeypatch):
    """Code picks among 85 places. Once the places of two stories rest, those left are nearly the same in each try."""
    tired = []
    some, choose = atlas.some, choosing.choose

    def noted(place, resting=(), *rest):
        tired.append(set(resting))
        return some(place, resting, *rest)

    monkeypatch.setattr(atlas, "some", noted)
    monkeypatch.setattr(choosing, "choose", lambda *a, **k: None if tired[-1] else choose(*a, **k))
    monkeypatch.setattr(engine, "used_places", lambda *_: {"Juhu"})
    plan = planning.new_plan([], "mumbai")
    assert engine.route_for({**ORDER, "place": "mumbai"}, [], plan)
    assert tired == [{"Juhu"}] * 3 + [set()]


@pytest.mark.usefixtures("models")
@pytest.mark.parametrize("city", CITIES)
def test_a_livelier_line_may_name_the_city_of_the_chase(monkeypatch, city):
    plan = planning.new_plan([], city)
    c = engine.route_for({**ORDER, "place": city}, [], plan)["case"]
    line = f"{city.title()} is large, and this is another corner of it."
    lines = json.dumps({f"{i}.{n}": line for i in range(1, 5) for n in (1, 2)})
    monkeypatch.setattr(ai, "chat", lambda *_, **__: (lines, 0))
    engine.wrong_lines(c)
    assert [f["wrongLine"] for leg, _ in legs(c) for f in leg["flights"] if "wrongLine" in f] == [
        line
    ] * 8


@pytest.mark.parametrize("city", CITIES)
def test_the_table_of_a_city_keeps_to_its_rules(city):
    table = atlas.whole(city)
    assert table["countries"] == 1
    assert {(p["country"], *p["in"]) for p in table["places"]} == {(city.title(), city)}
    assert len({p["name"] for p in table["places"]}) == len(table["places"])
    for p in table["places"]:
        for question, answer in p["answers"].items():
            rule = table["questions"][question]
            # A number is compared, anything else has to be a word that another place can share
            assert all(isinstance(v, int | float) == ("same" in rule) for v in answer["is"]), p[
                "name"
            ]


@pytest.mark.parametrize("city", CITIES)
def test_most_samples_of_a_city_give_a_fair_route(city):
    tables = [atlas.some(city, seed=n) for n in range(6)]
    assert sum(bool(choosing.choose(table, seed=1)) for table in tables) >= 4
