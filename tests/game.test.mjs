import { test } from "node:test";
import assert from "node:assert";
import { readdirSync, readFileSync } from "node:fs";
import vm from "node:vm";

const context = vm.createContext({});
vm.runInContext(readFileSync(new URL("../game/game.js", import.meta.url), "utf8"), context);
const G = context.Game;

// A small case of its own, so these tests do not depend on case.js.
const witnesses = [2, 3, 4].map((hours, i) => ({ role: "Witness " + i, hours, says: "Clue " + i }));
const learned = (id) => [{ fact: "Fact " + id, url: "https://example.org/" + id }];
const C = {
  startHour: 9, startDay: "Tuesday", hoursAllowed: 128, thief: "x",
  suspects: [{ id: "x", name: "X" }, { id: "y", name: "Y" }],
  cities: [
    { id: "a", name: "A", witnesses, learned: learned("a"), flights: [
      { to: "n", name: "N", hours: 20, wrongLine: "No." }, { to: "b", name: "B", hours: 10 }, { to: "m", name: "M", hours: 30, wrongLine: "No." }] },
    { id: "b", name: "B", witnesses, learned: learned("b"), flights: [{ to: "c", name: "C", hours: 10 }] },
    { id: "c", name: "C", witnesses, learned: learned("c"), flights: [] },
  ],
};
const start = () => G.newGame(C);
const atEnd = () => G.fly(C, G.fly(C, start(), "b"), "c");

test("the right flight advances and spends its hours", () => {
  const s = G.fly(C, start(), "b");
  assert.equal(s.city, 1);
  assert.equal(s.hours, 10);
  assert.equal(s.trail.map((t) => t.name).join(), "A,B");
});

test("a decoy costs its hours, stays put and is then disabled", () => {
  const s = G.fly(C, start(), "n");
  assert.equal(s.city, 0);
  assert.equal(s.hours, 20);
  assert.equal(s.trail[1].wrong, true);
  assert.equal(G.wasTried(C, s, "n"), true);
  assert.equal(G.fly(C, s, "n"), s);
  assert.equal(G.fly(C, s, "b").city, 1);
});

const stored = (c, s) => JSON.parse(JSON.stringify(G.keep(c, s))); // as the browser gives it back

test("a kept chase goes on exactly as it was", () => {
  const s = G.setWarrant(C, G.ask(C, G.fly(C, G.fly(C, start(), "n"), "b"), 1), "y");
  assert.equal(JSON.stringify(G.resume(C, stored(C, s))), JSON.stringify(s));
});

test("a kept chase is only for its own case, and only while the story is the same", () => {
  const kept = stored(C, start());
  assert.ok(G.resume({ ...C, win: "A better ending" }, kept)); // no part of the chase
  assert.equal(G.resume({ ...C, id: "other" }, kept), null);
  assert.equal(G.resume({ ...C, thief: "y" }, kept), null);
  assert.equal(G.resume({ ...C, cities: C.cities.with(2, { ...C.cities[2], name: "D" }) }, kept), null);
});

test("a chase that is over, or damaged, is not offered again", () => {
  assert.equal(G.resume(C, stored(C, G.giveUp(start()))), null);
  for (const odd of [null, 5, "x", [], {}, { ...stored(C, start()), state: null }]) assert.equal(G.resume(C, odd), null);
});

test("a chase kept by an older version gets what is new since then", () => {
  const kept = stored(C, start());
  delete kept.state.call;
  assert.equal(G.resume(C, kept).call, null);
});

test("the board shows one way times, so a decoy's return trip does not give it away", () => {
  const [decoy, right] = C.cities[0].flights;
  assert.equal(G.oneWayHours(C, start(), decoy), 10);
  assert.equal(G.oneWayHours(C, start(), right), 10);
});

test("all routes of a leg show their facts in one order, which changes from leg to leg", () => {
  const routes = (ids) => ids.map((to) => ({ to, name: to.toUpperCase(), facts: ["1" + to, "2" + to, "3" + to] }));
  const c = { cities: ["rome", "oslo", "lima", "cairo"].map((id) => ({ id, flights: routes(["x", "z", "y"]) })) };
  const before = JSON.stringify(c);
  const orders = c.cities.map((_, city) => {
    const shown = G.board(c, { city });
    assert.equal(shown.map((route) => route.name).join(), "X,Y,Z"); // nod puts the right one first
    const lines = shown.map((route) => route.facts.map((fact) => fact[0]).join(""));
    assert.equal(new Set(lines).size, 1);
    assert.equal([...lines[0]].sort().join(""), "123");
    assert.equal(JSON.stringify(G.board(c, { city })), JSON.stringify(shown));
    return lines[0];
  });
  assert.equal(new Set(orders.map((order) => order.indexOf("3"))).size, 3);
  assert.equal(JSON.stringify(c), before);
});

test("older cases with two facts, or none, keep what they have", () => {
  for (const city of ["a", "b", "c"]) {
    const [none, two] = G.board({ cities: [{ id: city, flights: [{ name: "B", facts: ["1", "2"] }, { name: "A" }] }] }, { city: 0 });
    assert.equal(none.facts, undefined);
    assert.equal([...two.facts].sort().join(), "1,2");
  }
});

test("a search needs every word, and ignores capitals, accents and spaces around it", () => {
  const card = "The Velvet Metronome Five days around the world, from Kraków";
  for (const typed of ["", "  ", "krakow", "KRAKÓW ", "metronome the", "Krako\u0301w", "metro"]) assert.ok(G.finds(card, typed), typed);
  for (const typed of ["krakow lima", "x", "velvetmetronome"]) assert.ok(!G.finds(card, typed), typed);
  assert.ok(G.finds("Łódź, Tromsø, Diyarbakır", "lodz tromso diyarbakir"));
  assert.ok(G.finds("The Fool's Lantern", "fool’s") && G.finds("The Fool’s Lantern", "fool's"));
});

test("a flight not on the board does nothing", () => {
  const s = start();
  assert.equal(G.fly(C, s, "c"), s);
});

test("a witness can be asked only once, and per city", () => {
  const s = G.ask(C, start(), 1);
  assert.equal(s.hours, 3);
  assert.equal(s.notes.length, 1);
  assert.equal(s.notes[0].says, "Clue 1");
  assert.equal(G.ask(C, s, 1), s);
  assert.equal(G.ask(C, G.fly(C, s, "b"), 1).notes.length, 2);
});

test("right, wrong and missing warrants", () => {
  const s = atEnd();
  assert.equal(G.arrest(C, s), s);
  assert.equal(G.arrest(C, G.setWarrant(C, s, "x")).status, "won");
  assert.equal(G.arrest(C, G.setWarrant(C, s, "y")).status, "wrongWarrant");
  const changed = G.setWarrant(C, G.setWarrant(C, s, "y"), "x");
  assert.equal(changed.hours, s.hours);
  assert.equal(G.arrest(C, changed).status, "won");
});

test("no arrest before the last city", () => {
  const s = G.setWarrant(C, start(), "x");
  assert.equal(G.canArrest(C, s), false);
  assert.equal(G.arrest(C, s), s);
});

test("asking a witness can run out the clock, exactly at the deadline", () => {
  const s = G.ask(C, { ...start(), hours: 126 }, 0);
  assert.equal(s.status, "timeout");
  assert.equal(s.hours, 128);
  assert.equal(G.ask(C, { ...start(), hours: 125 }, 0).status, "playing");
});

test("a flight that crosses the deadline loses, even the right one", () => {
  const s = G.fly(C, { ...start(), hours: 120 }, "b");
  assert.equal(s.status, "timeout");
  assert.equal(s.city, 0);
  assert.equal(G.hoursLeft(C, s), 0);
  assert.equal(G.fly(C, s, "b"), s);
  assert.equal(G.ask(C, s, 0), s);
});

test("the last 12 hours before the buyer are urgent, then it calms down", () => {
  const c = { ...C, hoursAllowed: 400 };
  const urgent = (before) => G.isUrgent(c, { ...G.newGame(c), hours: G.meeting(c) - before });
  assert.deepEqual([13, 12, 0, -1].map(urgent), [false, true, true, false]);
});

test("the last 24 hours are urgent", () => {
  assert.equal(G.isUrgent(C, { ...start(), hours: 103 }), false);
  assert.equal(G.isUrgent(C, { ...start(), hours: 104 }), true);
});

test("it is night from 19:00 to 05:59", () => {
  const at = (hour) => G.isNight(C, hour - C.startHour);
  assert.deepEqual([18, 19, 24, 29, 30].map(at), [false, true, true, true, false]);
  assert.equal(G.isNight({ ...C, unitMinutes: 5 }, 12), false);
});

test("clock text", () => {
  assert.equal(G.clockText(C, 0), "Tuesday 09:00");
  assert.equal(G.clockText(C, 15), "Wednesday 00:00");
  assert.equal(G.clockText(C, 128), "Sunday 17:00");
});

test("a chase can be given up at every stop, late or not, and it costs nothing", () => {
  const middle = G.setWarrant(C, G.ask(C, G.fly(C, start(), "n"), 0), "x");
  for (const s of [start(), middle, { ...atEnd(), hours: 127 }]) {
    const quit = G.giveUp(s);
    assert.deepEqual(quit, { ...s, status: "gaveUp" });
    assert.equal(G.rank(C, quit), 0);
    assert.equal(G.fly(C, quit, "b"), quit);
    assert.equal(G.ask(C, quit, 1), quit);
    assert.equal(G.arrest(C, quit), quit);
  }
  for (const status of ["won", "wrongWarrant", "timeout"]) assert.equal(G.giveUp({ ...start(), status }).status, status);
});

test("only facts from solved legs are shown", () => {
  assert.equal(G.earnedFacts(C, start()).length, 0);
  assert.equal(G.earnedFacts(C, G.fly(C, start(), "b")).length, 1);
  assert.equal(G.earnedFacts(C, atEnd()).length, 3);
});

test("only the stops the player reached get a postcard", () => {
  const ids = (c, s) => G.reached(c, s).map((city) => city.id).join();
  assert.equal(ids(C, G.fly(C, start(), "n")), "a"); // a wrong turn is no stop
  assert.equal(ids(C, G.fly(C, start(), "b")), "a,b");
  assert.equal(ids(C, atEnd()), "a,b,c");
  const short = { ...C, hoursAllowed: 5 };
  assert.equal(ids(short, G.fly(short, G.newGame(short), "b")), "a"); // out of time on the way to b
});

test("a place name fills the postcard on one line or two, and always fits", () => {
  const measure = (line) => line.length * 70; // the width at 100 px
  const fit = (name) => G.lettering(name, 1000, measure);
  assert.deepEqual({ ...fit("Lima"), lines: fit("Lima").lines.join("/") }, { lines: "Lima", spacing: 0.96, size: 326 });
  assert.deepEqual([fit("\u00c5re").size, fit("\u00c5re").spacing], [250, 1.2]); // room for the ring
  assert.equal(fit("Bandstand Promenade").lines.join("/"), "Bandstand/Promenade");
  assert.equal(fit("Park am Gleisdreieck").lines.join("/"), "Park am/Gleisdreieck");
  for (const name of ["Llanfairpwllgwyngyllgogerychwyrndrobwll", "Santa Cruz de la Sierra de los Altos", "Lima"]) {
    const { lines, size } = fit(name);
    assert.equal(lines.join(" "), name);
    for (const line of lines) assert.ok(measure(line) * size / 100 <= 1000.001, name);
  }
});

test("a chase inside one city counts in minutes", () => {
  const local = { ...C, unitMinutes: 5 };
  assert.equal(G.clockText(local, 128), "Tuesday 19:40");
  assert.equal(G.spanText(local, 5), "25 min");
  assert.equal(G.spanText(local, 12), "1 h");
  assert.equal(G.spanText(local, 13), "1 h 5 min");
  assert.equal(G.clockText(C, 20), "Wednesday 05:00");
  assert.equal(G.spanText(C, 1), "1 hour");
});

test("the player can accuse only a witness who told them about the thief", () => {
  const says = (role, more) => ({ role, says: role, hours: 1, kind: "person", ...more });
  const c = { ...C, twist: "liar", cities: C.cities.map((city, i) => ({ ...city, witnesses: [
    says("guide", { kind: "place" }), says("baker" + i, i === 1 && { lie: "black" })] })) };
  const last = c.cities.length - 1;
  const at = (...asked) => ({ ...G.newGame(c), city: last, asked });
  const [honest, liar] = [c.cities[0].id + ":1", c.cities[1].id + ":1"];
  const all = at(c.cities[0].id + ":0", honest, liar);

  assert.deepEqual([...G.heard(c, all)].map((w) => [w.key, w.role, w.city]),
    [[honest, "baker0", c.cities[0].name], [liar, "baker1", c.cities[1].name]]);
  assert.equal(G.accuse(c, all, liar).accused, liar);
  for (const wrong of [null, "x:1", c.cities[0].id + ":0", c.cities[last].id + ":1"]) assert.equal(G.accuse(c, all, wrong).accused, null);
  assert.equal(G.accuse(c, { ...all, status: "timeout" }, liar).accused, null);

  const verdict = (s, key) => G.liarVerdict(c, G.accuse(c, s, key));
  assert.equal(verdict(all, liar), "You caught the liar.");
  assert.equal(verdict(all, honest), "You accused an honest witness.");
  assert.equal(verdict(all, null), "You could not tell who lied.");
  assert.equal(verdict(at(honest), honest), "You accused an honest witness. You never questioned the liar.");
  assert.equal(verdict(at(), null), "You never questioned the liar.");
});

test("a rank needs a solved case, then the buyer, then no wrong turn and the liar", () => {
  const witness = (more) => ({ role: "r", says: "s", hours: 1, kind: "person", ...more });
  const c = { ...C, cities: C.cities.map((city, i) => ({ ...city, witnesses: [witness(), witness(i === 0 && { lie: "black" })] })) };
  const every = c.cities.flatMap((city) => [city.id + ":0", city.id + ":1"]);
  const won = (more) => ({ ...G.newGame(c), status: "won", asked: every.slice(1), ...more });
  const name = (one, s) => G.RANKS[G.rank(one, s)];
  assert.equal(name(c, won({ hours: G.meeting(c) })), "Chief inspector");
  assert.equal(name(c, won({ hours: G.meeting(c) + 1 })), "Detective");
  assert.equal(name(c, won({ tried: ["a:x"] })), "Sharp detective");
  assert.equal(name(c, won()), "Chief inspector");
  const liar = { ...c, twist: "liar" };
  assert.equal(name(liar, won()), "Sharp detective");
  assert.equal(name(liar, won({ accused: every[2] })), "Sharp detective");
  assert.equal(name(liar, won({ accused: every[1] })), "Chief inspector");
  const tried = ["a:x"];
  assert.match(G.rankHint(liar, won()), /^To become chief inspector, beat the buyer again and catch the liar\.$/);
  assert.match(G.rankHint(liar, won({ tried })), /inspector, beat the buyer again, take no wrong turn and catch the liar\.$/);
  assert.match(G.rankHint(liar, won({ tried, accused: every[1] })), /inspector, beat the buyer again and take no wrong turn\.$/);
  assert.match(G.rankHint(c, won({ tried })), /inspector, beat the buyer again and take no wrong turn\.$/);
  for (const status of ["playing", "wrongWarrant", "timeout", "gaveUp"]) assert.equal(G.rank(c, won({ status })), 0);
});

const builtIn = ["case.js", "case-2.js"].map((file) => {
  const page = vm.createContext({});
  vm.runInContext(readFileSync(new URL("../game/" + file, import.meta.url), "utf8"), page);
  return page.CASE;
});
const made = readdirSync(new URL("../game/cases/", import.meta.url)).filter((name) => /^[^.].*\.json$/.test(name) && !name.startsWith("draft-"));
const everyCase = [...builtIn,
  ...made.map((name) => JSON.parse(readFileSync(new URL("../game/cases/" + name, import.meta.url), "utf8")))];
assert.equal(everyCase.length, made.length + 2);
for (const c of everyCase) {
  test("the buyer can be beaten, but not after asking everyone useful: " + c.title, () => {
    const play = (clues) => c.cities.reduce((s, city, i) => {
      let left = i < c.cities.length - 1 ? clues : 0; // at the last stop they only gossip
      city.witnesses.forEach((w, j) => { if (w.kind === "person" || left-- > 0) s = G.ask(c, s, j); });
      return i < c.cities.length - 1 ? G.fly(c, s, c.cities[i + 1].id) : s;
    }, G.newGame(c));
    assert.equal(G.isLate(c, play(1)), false);
    assert.equal(G.isLate(c, play(2)), true);
    assert.equal(G.canArrest(c, play(2)), true); // late, and still in the game
  });

  test("the guide after a loss explains both wrong routes of each solved leg, and names no later stop and not the thief: " + c.title, () => {
    const { name } = c.suspects.find((one) => one.id === c.thief);
    c.cities.forEach((_, city) => {
      const legs = G.solvedLegs(c, { city });
      assert.equal(legs.length, city);
      for (const leg of legs) assert.deepEqual([leg.clues.length, leg.wrong.length], [2, 2]);
      const shown = JSON.stringify(legs.map((leg) => [leg.from, leg.to, leg.clues.map((w) => w.says), leg.wrong.map((f) => [f.name, f.wrongLine])])).toLowerCase();
      for (const secret of [name, ...c.cities.slice(city + 1).map((one) => one.name)]) assert.ok(!shown.includes(secret.toLowerCase()), secret);
    });
  });

  test("the call to the bureau points at a line of facts that rules out a wrong route, never the right one: " + c.title, () => {
    let stops = 0;
    c.cities.forEach((city, i) => {
      const pointing = city.witnesses.filter((w) => w.points);
      stops += pointing.length > 0;
      for (const w of pointing) {
        assert.equal(w.kind, "place");
        const wrong = city.flights.map((f) => f.to).filter((to) => to !== c.cities[i + 1].id);
        assert.ok(w.points.out.length && w.points.out.every((to) => wrong.includes(to)));
        const asked = G.ask(c, { ...G.newGame(c), city: i }, city.witnesses.indexOf(w));
        const { role, line } = G.tipHere(c, G.phone(c, asked));
        assert.equal(role, w.role);
        for (const shown of G.board(c, asked)) assert.equal(shown.facts[line], city.flights.find((f) => f.to === shown.to).facts[w.points.fact]);
      }
    });
    assert.ok(stops >= 2);
  });

  test("the facts of the solved legs name no later stop and not the thief: " + c.title, () => {
    const { name } = c.suspects.find((one) => one.id === c.thief);
    c.cities.forEach((_, city) => {
      const shown = JSON.stringify([G.earnedFacts(c, { city }), c.note ?? ""]).toLowerCase();
      for (const secret of [name, ...c.cities.slice(city + 1).map((one) => one.name)]) assert.ok(!shown.includes(secret.toLowerCase()), secret);
    });
  });
}

test("the ending explains who lied, and keeps the thief secret after a wrong arrest", () => {
  const suspects = [{ id: "x", name: "X", hair: "silver" }, { id: "y", name: "Y", hair: "black" }];
  const lie = { role: "barber", trait: "hair", lie: "black" };
  const liar = { ...C, suspects, twist: "liar", cities: [C.cities[0], { ...C.cities[1], witnesses: [witnesses[0], lie] }] };
  const won = G.liarText(liar, "won");
  assert.match(won, /Barber, B\..*hair says black.*X's file says silver.*only X fits/);
  const wrong = G.liarText(liar, "wrongWarrant");
  assert.match(wrong, /Barber, B\./);
  assert.doesNotMatch(wrong, /X|silver/);
  for (const status of ["timeout", "gaveUp"]) assert.equal(G.liarText(liar, status), "");
  assert.equal(G.liarText(C, "won"), "");
});

test("after a wrong arrest only the player's own true clues speak against the arrested", () => {
  const suspects = [{ id: "x", hair: "silver", food: "pickles" }, { id: "y", hair: "black", food: "pickles" }];
  const says = (trait, more) => ({ role: trait, hours: 2, says: trait, kind: "person", trait, ...more });
  const c = { ...C, suspects, cities: [{ ...C.cities[0], witnesses: [says("hair"), says("food"), says("hair", { lie: "red" })] }] };
  const named = (asked, warrant = "y") => G.against(c, { asked, warrant }).map((w) => w.city + " " + w.file).join();
  assert.equal(named(["a:0", "a:1", "a:2"]), "A black hair"); // the food fits, and the lie is no proof
  assert.equal(named(["a:1", "a:2"]), "");
  assert.equal(named(["a:0"], "x"), "");
});

test("the bureau helps once, with a clue the player has heard, and only while its fact rules out an open route", () => {
  const points = (fact, ...out) => ({ kind: "place", points: { fact, out } });
  const first = { ...C.cities[0], witnesses: [{ ...witnesses[0], ...points(0, "n") }, { ...witnesses[1], ...points(1, "m") }, witnesses[2]] };
  const c = { ...C, cities: [first, ...C.cities.slice(1)] };
  const after = (...steps) => steps.reduce((now, step) => typeof step === "number" ? G.ask(c, now, step) : G.fly(c, now, step), G.newGame(c));
  assert.equal(G.helpable(c, after()), -1); // no clue yet
  assert.equal(G.helpable(c, after(2)), -1); // a clue without a fact
  assert.equal(G.helpable(c, after(1)), 1);
  assert.equal(G.helpable(c, after(0, 1, "n")), 1); // the first clue has nothing left to rule out
  assert.equal(G.helpable(c, after(0, "n")), -1);
  assert.equal(G.phone(c, after()).hours, 0);

  const before = after(0, 1);
  const s = G.phone(c, before);
  assert.equal(s.hours, before.hours + G.CALL);
  assert.equal(before.call, null);
  assert.equal(G.tipHere(c, s).role, "Witness 0");
  assert.equal(G.phone(c, s), s); // one call in each chase
  assert.equal(G.tipHere(c, G.fly(c, s, "b")), null); // and it is about one stop
  assert.equal(G.phone(c, G.giveUp(before)).call, null);

  const short = { ...c, hoursAllowed: before.hours + 1 };
  const over = G.phone(short, before);
  assert.deepEqual([over.status, over.call.hours, G.timeSpent(short, over).call, G.timeSpent(short, over).cut], ["timeout", 1, 1, 0]);
  const spent = G.timeSpent(c, G.fly(c, G.fly(c, s, "n"), "b"));
  assert.deepEqual([spent.questions, spent.call, spent.wrong, spent.right, spent.cut], [5, 2, 20, 10, 0]);
});

test("the time of a lost chase adds up, also when the deadline cuts off a trip or a question", () => {
  const spent = (c, ...steps) => {
    const s = steps.reduce((now, step) => typeof step === "number" ? G.ask(c, now, step) : G.fly(c, now, step), G.newGame(c));
    const { questions, wrong, right, cut } = G.timeSpent(c, s);
    assert.equal(questions + wrong + right + cut, s.hours);
    return [questions, wrong, right, cut].join();
  };
  assert.equal(spent(C, 0, "n", "b", 1), "5,20,10,0");
  assert.equal(spent({ ...C, hoursAllowed: 35 }, 0, "n", "b", "c"), "2,20,10,3");
  assert.equal(spent({ ...C, hoursAllowed: 11 }, "b", 2), "1,0,10,0");
  assert.equal(spent({ ...C, hoursAllowed: 15 }, "n"), "0,0,0,15"); // never says that it was the wrong way
});

test("the postcards kept for a case are never more than it has, and broken data counts as none", () => {
  for (const [kept, places] of [[undefined, 0], [1, 1], [2, 2], [3, 3], [9, 3], [0, 0], [-1, 0], [1.5, 0], ["2", 0], [null, 0], [{}, 0], [NaN, 0]]) {
    assert.equal(G.placesReached(C, kept, false), places);
    assert.equal(G.placesReached(C, kept, true), 3); // solved, so all of them
  }
});

const story = (id, more) => ({ id, cities: [{ id: "a" }], ...more });

test("no mystery stands on two shelves, and a case without a story leaves no gap", () => {
  const ids = G.SHELVES.flatMap(([, , on]) => [...on]);
  assert.equal(new Set(ids).size, ids.length);
  const [first, last] = [ids[0], ids.at(-1)].map((id) => story(id));
  assert.equal(G.shelve([last, first]).map((shelf) => shelf.name).join(), "Start here,Explore more mysteries");
});

test("every mystery is on the page once, and the ones on no shelf come last, newest first", () => {
  const files = readdirSync(new URL("../game/cases", import.meta.url)).filter((name) => name.endsWith(".json"));
  const cases = files.map((name) => story(name.slice(0, -5)));
  const shelves = G.shelve([...cases, story("old", { made: 1 }), story("new", { made: 2 })]);
  const shown = shelves.flatMap((shelf) => shelf.cases.map((one) => one.id));
  assert.equal(shown.length, files.length + 2);
  assert.equal(new Set(shown).size, shown.length);
  assert.equal(shown.slice(-2).join(), "new,old");
  assert.equal(shelves.at(-1).name, "Fresh from nod");
});

const days = (n) => G.FIRST_DAY + n;

test("every mystery on a shelf has a day, and two days in a row never share a shelf", () => {
  const shelfOf = (id) => G.SHELVES.findIndex(([, , ids]) => ids.includes(id));
  assert.deepEqual([...G.DAILY].sort(), G.SHELVES.flatMap(([, , ids]) => [...ids]).sort());
  G.DAILY.forEach((id, i) => assert.notEqual(shelfOf(id), shelfOf(G.DAILY[(i + 1) % G.DAILY.length]), id));
});

test("a day has one mystery, whatever the order of the cases, and after the last the list starts again", () => {
  const cases = [...G.DAILY].map((id) => story(id));
  const on = (all, n) => G.dailyCase(all, days(n)).id;
  assert.equal(on(cases, 0), G.DAILY[0]);
  assert.equal(on([...cases].reverse(), 5), G.DAILY[5]);
  assert.equal(on(cases, G.DAILY.length), G.DAILY[0]);
  assert.equal(on(cases, -1), G.DAILY.at(-1)); // a clock that is behind
  assert.equal(on(cases.filter((one) => one.id !== G.DAILY[5]), 5), G.DAILY[6]); // taken off the site
  assert.equal(on([...cases, story("new")], 3), G.DAILY[3]);
  assert.equal(G.dailyCase([], days(0)), undefined);
});

test("a new day comes at the player's own midnight", () => {
  assert.equal(G.dayOf(new Date(2027, 0, 1, 23, 59)), days(0));
  assert.equal(G.dayOf(new Date(2027, 0, 2, 0, 0)), days(1));
});

test("the result of the day has one mark for each stop, and names no place and nobody", () => {
  const marks = (s) => [...G.dailyResult(C, s, days(0)).marks].join();
  const won = G.arrest(C, G.setWarrant(C, atEnd(), "x"));
  assert.equal(marks(won), "right,right,right");
  assert.equal(marks({ ...won, hours: C.hoursAllowed - 1 }), "right,right,detour"); // the buyer is gone
  assert.equal(marks(G.arrest(C, G.setWarrant(C, atEnd(), "y"))), "right,right,wrong");
  const detour = G.fly(C, G.fly(C, start(), "n"), "b");
  assert.equal(marks(G.giveUp(detour)), "detour,never,never");
  const text = G.dailyText({ ...C, title: "A title" }, G.dailyResult(C, G.giveUp(detour), days(0)));
  assert.equal(text, "Daily mystery, 1 January 2027\nA title\n\u{1F7E8}\u2B1B\u2B1B\nThe thief got away, 1 stop with a wrong turn. Can you beat it?");
});

test("the first finished chase of a day counts, and days in a row are only solved ones", () => {
  const won = G.arrest(C, G.setWarrant(C, atEnd(), "x"));
  const lost = G.giveUp(start());
  const one = G.dailyResult(C, won, days(0));
  assert.equal(one.streak, 1);
  assert.equal(G.dailyResult(C, lost, days(0), one), one);
  assert.equal(G.dailyResult(C, won, days(-1), one), one); // yesterday's, finished late
  const two = G.dailyResult(C, won, days(1), one);
  assert.equal(two.streak, 2);
  assert.match(G.dailyWords(two), / 2 days in a row\.$/);
  assert.equal(G.dailyResult(C, won, days(3), two).streak, 1);
  assert.equal(G.dailyResult(C, lost, days(2), two).streak, 0);
});

test("the next case follows the shelf, goes on with the next one, and skips what is solved", () => {
  const [first, second] = G.SHELVES.filter(([, , on]) => on.length > 2).map(([, , on]) => [...on].map((id) => story(id)));
  const cases = [...second, ...first]; // the server's order does not matter
  const after = (one, solved = []) => G.nextCase(cases, one, (other) => solved.includes(other));
  assert.equal(after(first[0]), first[1]);
  assert.equal(after(first[0], [first[1]]), first[2]);
  assert.equal(after(first.at(-1)), second[0]);
  assert.equal(after(second.at(-1)), first[0]); // from the start again
  assert.equal(after(story("private")), first[0]);
  assert.equal(after(first[0], cases), undefined);
});

test("a familiar case is the next unsolved one along the shelves with that suspect", () => {
  const [first, second] = G.SHELVES.filter(([, , on]) => on.length > 2).map(([, , on]) => [...on].map((id) => story(id, { suspects: [{ id: "x" }] })));
  first[2].suspects = second[1].suspects = [{ id: "y" }, { id: "x" }];
  const cases = [...second, ...first];
  const after = (one, id, solved = []) => G.familiarCase(cases, one, (other) => solved.includes(other), id);
  assert.equal(after(first[0], "y"), first[2]);
  assert.equal(after(first[0], "y", [first[2]]), second[1]);
  assert.equal(after(second[1], "y"), first[2]); // from the start again, and never the case itself
  assert.equal(after(story("private"), "y"), first[2]);
  assert.equal(after(first[0], "z"), undefined);
});

test("a familiar case gives no thief away: another thief in any public story changes nothing", () => {
  const read = (thief) => everyCase.map((one) => ({ ...one, thief: thief(one) }));
  const suggested = (cases) => cases.flatMap((one) => one.suspects.map(({ id }) => {
    const next = G.familiarCase(cases, one, () => false, id);
    assert.ok(!next || next.suspects.some((other) => other.id === id));
    return next?.title;
  }));
  const real = suggested(read((one) => one.thief));
  assert.ok(real.some(Boolean));
  for (const i of [0, 1, 2, 3, 4]) assert.deepEqual(suggested(read((one) => one.suspects[i].id)), real);
});

// Vesper mode, on a case with four stops, so that Vesper has two moves.
const V = (() => {
  const points = { fact: 0, out: ["n"] };
  const people = [
    { role: "Baker", kind: "place", hours: 3, says: "", points }, { role: "Nurse", kind: "place", hours: 2, says: "", points },
    { role: "Clerk", kind: "person", trait: "hair", hours: 2, says: "" }];
  const city = (id, to) => ({ id, name: id, witnesses: people, learned: [], flights: to ? [{ to: "n", name: "N", hours: 20 }, { to, name: to, hours: 10 }] : [] });
  return { ...C, cities: [city("a", "b"), city("b", "c"), city("c", "d"), city("d")] };
})();
const askAll = (s) => [0, 1, 2].reduce((now, index) => G.ask(V, now, index), s);
const moveAt = (s) => G.vesperHere(s)?.kind;

test("Vesper makes no move in an ordinary chase, nor at the first and the last stop", () => {
  assert.equal(G.fly(V, G.newGame(V), "b").vesper, null);
  let s = G.newGame(V, true);
  assert.equal(moveAt(s), undefined);
  for (const to of ["b", "c", "d"]) s = G.fly(V, s, to);
  assert.equal(moveAt(s), undefined);
  assert.equal(s.vesper.length, 2);
});

test("Vesper answers how the last stop was played", () => {
  const s = G.newGame(V, true);
  assert.equal(moveAt(G.fly(V, G.ask(V, s, 0), "b")), "rush"); // skipped someone
  assert.equal(moveAt(G.fly(V, askAll(s), "b")), "hush");
  const big = { ...V, cities: V.cities.map((city) => ({ ...city, witnesses: city.witnesses.map((w) => ({ ...w, hours: w.hours * 6 })) })) };
  const lost = G.fly(big, G.fly(big, G.newGame(big, true), "n"), "b"); // slow witnesses leave time after a wrong turn
  assert.equal(moveAt(lost), "cut");
  assert.equal(G.helpable(big, G.ask(big, lost, 0)), -1);
});

test("a rush brings the meeting forward, and the right route at once wins a part back", () => {
  const rushed = G.fly(V, G.newGame(V, true), "b");
  assert.equal(G.meeting(V, rushed), G.meeting(V) - G.GRIP);
  const won = G.fly(V, askAll(rushed), "c"); // asked all, so the next move is no rush
  assert.equal(G.meeting(V, won), G.meeting(V) - G.GRIP + G.WON_BACK);
});

test("a warned witness takes longer, is never one who saw the thief, and counts in where the time went", () => {
  const s = G.fly(V, askAll(G.newGame(V, true)), "b");
  assert.equal(G.vesperHere(s).witness, 1);
  assert.equal(G.askHours(V, s, 1), 2 + G.GRIP);
  assert.equal(G.askHours(V, s, 0), 3);
  const asked = G.ask(V, s, 1);
  assert.equal(asked.hours - s.hours, 2 + G.GRIP);
  assert.equal(G.timeSpent(V, asked).questions, 7 + 2 + G.GRIP);
});

test("once Vesper is gone there are no more moves, and Vesper does not come back", () => {
  let s = ["n", "b", "n", "c"].reduce((now, to) => G.fly(V, now, to), G.newGame(V, true));
  assert.equal(G.isLate(V, s), true);
  assert.equal(s.vesper.length, 1);
  s = G.fly(V, s, "d");
  assert.equal(G.isLate(V, s), true);
});

// Every way to play without a wrong turn, asking everyone who saw the thief: with one who knows the way at each stop
// Vesper can always be caught, and with all of them never.
test("in every case of the repo Vesper can be caught, and no move makes the player late", () => {
  const files = readdirSync(new URL("../game/cases/", import.meta.url)).filter((name) => name.endsWith(".json"));
  for (const c of files.map((name) => JSON.parse(readFileSync(new URL("../game/cases/" + name, import.meta.url), "utf8")))) {
    const play = (s, choices) => {
      const people = c.cities[s.city].witnesses;
      const all = people.map((_, index) => index), saw = all.filter((index) => people[index].kind === "person"), way = all.filter((index) => !saw.includes(index));
      if (G.canArrest(c, s)) return assert.equal(G.isLate(c, saw.reduce((now, index) => G.ask(c, now, index), s)), choices === "all", c.title);
      for (const some of choices === "all" ? [way] : way.map((index) => [index])) {
        const before = [...saw, ...some].reduce((now, index) => G.ask(c, now, index), s);
        const after = G.fly(c, before, c.cities[s.city + 1].id);
        if (G.isLate(c, after)) assert.ok(after.hours > G.meeting(c, before), c.title); // the trip, not the move
        play(after, choices);
      }
    };
    play(G.newGame(c, true), "one");
    play(G.newGame(c, true), "all");
  }
});
