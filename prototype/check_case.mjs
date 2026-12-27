// Usage: node check_case.mjs [path to case.js]
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const file = process.argv[2] ?? new URL("./case.js", import.meta.url);
const source = fs.readFileSync(file, "utf8");
const context = vm.createContext({});
// Generated cases are JSON and are only parsed, never run.
if (file.toString().endsWith(".json")) context.CASE = JSON.parse(source);
else vm.runInContext(source, context);
// The JSON round trip gives plain objects of this realm, which deepEqual needs.
const C = JSON.parse(JSON.stringify(context.CASE));

const ROUTE = C.cities.map((c) => c.id);
const TRAITS = ["hair", "hobby", "food", "accessory"];
const GANG = {
  ines: ["Ines Quill", "silver", "chess", "pickles", "green gloves"],
  bruno: ["Bruno Vantage", "black", "chess", "pastries", "red scarf"],
  odette: ["Odette Marlow", "red", "opera", "pickles", "green gloves"],
  casper: ["Casper Dray", "silver", "sailing", "chillies", "red scarf"],
  mina: ["Mina Farrow", "black", "opera", "chillies", "round glasses"],
};
// Extra giveaways where the plain name and country check is not enough. Optional per city.
const GIVEAWAYS = {
  budapest: /budapest|\bbuda\b|\bpest\b|hungar|magyar/i,
  istanbul: /istanbul|constantinople|byzanti|turkey|türkiye|turkish/i,
  nairobi: /nairobi|kenya/i,
  kyoto: /kyoto|japan/i,
};

const tests = [];
const test = (name, fn) => tests.push([name, fn]);
const sum = (list) => list.reduce((total, n) => total + n, 0);
const text = (value, where) => assert.ok(typeof value === "string" && value.trim(), `${where}: text missing`);
const sentences = (value) => value.match(/[.!?](\s|$)/g)?.length ?? 0;
const place = (city) => city.witnesses.filter((w) => w.kind === "place");
const person = (city) => city.witnesses.filter((w) => w.kind === "person");
const matching = (clues) => C.suspects.filter((s) => clues.every((w) => s[w.trait] === thief()[w.trait])).map((s) => s.id);
const thief = () => C.suspects.find((s) => s.id === C.thief);

test("fixed values and texts", () => {
  for (const key of ["title", "stolen", "briefing", "win", "lose", "wrongWarrant"]) text(C[key], key);
  assert.deepEqual([C.startHour, C.startDay, C.hoursAllowed], [9, "Tuesday", 128]);
  assert.ok([2, 3].includes(sentences(C.briefing)), "briefing: 2 or 3 sentences");
  for (const key of ["win", "lose", "wrongWarrant"]) assert.ok([1, 2, 3].includes(sentences(C[key])), `${key}: too long`);
});

test("gang matches the contract", () => {
  const actual = Object.fromEntries(C.suspects.map((s) => [s.id, [s.name, ...TRAITS.map((t) => s[t])]]));
  assert.equal(C.suspects.length, 5);
  assert.deepEqual(actual, GANG);
  for (const s of C.suspects) text(s.blurb, `${s.id} blurb`);
});

test("route, arrivals and witnesses", () => {
  assert.ok(thief(), "the thief is not in the gang");
  assert.equal(new Set(ROUTE).size, 5, "five different cities");
  for (const id of ROUTE) assert.match(id, /^[a-z]+$/, `${id}: id is not lowercase letters`);
  for (const c of C.cities) {
    for (const key of ["name", "country", "arrival"]) text(c[key], `${c.id} ${key}`);
    assert.equal(sentences(c.arrival), 1, `${c.id}: arrival is one sentence`);
    assert.equal(c.witnesses.length, 3, `${c.id}: three witnesses`);
    for (const w of c.witnesses) {
      text(w.role, `${c.id} role`);
      text(w.says, `${c.id} ${w.role}`);
      assert.ok(Number.isInteger(w.hours) && w.hours >= 2 && w.hours <= 4, `${c.id} ${w.role}: hours 2 to 4`);
      const words = w.says.trim().split(/\s+/).length;
      assert.ok(words < 30, `${c.id} ${w.role}: ${words} words, limit is 29`);
      assert.ok(["place", "person"].includes(w.kind), `${c.id} ${w.role}: kind`);
      if (w.kind === "person") assert.ok(TRAITS.includes(w.trait), `${c.id} ${w.role}: trait`);
      else assert.equal(w.trait, undefined, `${c.id} ${w.role}: place clue has a trait`);
    }
  }
});

test("no decoy twice, and no text gives the thief away", () => {
  const decoys = C.cities.flatMap((c, i) => c.flights.map((f) => f.to).filter((to) => to !== ROUTE[i + 1]));
  assert.equal(new Set(decoys).size, decoys.length, "a decoy city is used twice");
  const names = thief().name.split(" ").concat(TRAITS.map((t) => thief()[t]));
  for (const key of ["briefing", "lose", "wrongWarrant"])
    for (const name of names) assert.doesNotMatch(C[key], new RegExp(`\\b${name}\\b`, "i"), `${key} mentions the thief: ${name}`);
});

test("clue counts", () => {
  for (const c of C.cities.slice(0, 4)) {
    assert.equal(place(c).length, 2, `${c.id}: two place clues`);
    assert.equal(person(c).length, 1, `${c.id}: one person clue`);
  }
  assert.ok(person(C.cities[4]).length >= 1, "last city: at least one person clue");
});

test("three flights per leg, exactly one correct", () => {
  C.cities.slice(0, 4).forEach((c, i) => {
    assert.equal(c.flights.length, 3, `${c.id}: three flights`);
    assert.equal(new Set(c.flights.map((f) => f.to)).size, 3, `${c.id}: flights differ`);
    assert.equal(c.flights.filter((f) => f.to === ROUTE[i + 1]).length, 1, `${c.id}: one correct flight`);
    for (const f of c.flights) {
      text(f.name, `${c.id} flight name`);
      assert.ok(Number.isInteger(f.hours) && f.hours > 0, `${c.id} to ${f.to}: hours`);
      if (f.to === ROUTE[i + 1]) {
        assert.equal(f.name, C.cities[i + 1].name, `${c.id}: flight name matches the city`);
        assert.equal(f.wrongLine, undefined, `${c.id}: correct flight has a wrongLine`);
      } else {
        assert.ok(!ROUTE.includes(f.to), `${c.id}: decoy ${f.to} is on the route`);
        text(f.wrongLine, `${c.id} to ${f.to} wrongLine`);
      }
    }
  });
  assert.deepEqual(C.cities[4].flights, []);
});

test("no quote names the next city, its country or a flight option", () => {
  C.cities.slice(0, 4).forEach((c, i) => {
    const next = C.cities[i + 1];
    for (const w of c.witnesses) {
      if (GIVEAWAYS[next.id]) assert.doesNotMatch(w.says, GIVEAWAYS[next.id], `${c.id} ${w.role}: gives away the next stop`);
      for (const name of [next.name, next.country, ...c.flights.map((f) => f.name)])
        assert.ok(!w.says.toLowerCase().includes(name.toLowerCase()), `${c.id} ${w.role}: names ${name}`);
    }
  });
});

test("person clues agree with the gang table", () => {
  for (const c of C.cities) for (const w of person(c)) {
    const said = w.says.toLowerCase();
    assert.ok(said.includes(thief()[w.trait].replace("chillies", "chilli")), `${c.id} ${w.role}: does not mention ${thief()[w.trait]}`);
    for (const s of C.suspects) for (const t of TRAITS)
      // Drop the true trait first: "red scarf" is not a mention of red hair.
      if (s[t] !== thief()[t]) assert.ok(!new RegExp(`\\b${s[t]}\\b`).test(said.replaceAll(thief()[w.trait], "")), `${c.id} ${w.role}: mentions ${s[t]}`);
    assert.doesNotMatch(said, /\b(he|she|him|her|his|hers|man|woman|lady|gentleman)\b/, `${c.id} ${w.role}: gender is not a contract clue`);
  }
});

test("person clues leave one suspect together, never alone", () => {
  const clues = C.cities.slice(0, 4).flatMap(person);
  assert.deepEqual(matching(clues), [C.thief]);
  for (const w of clues) assert.ok(matching([w]).length > 1, `${w.role}: settles the case alone`);
});

test("time balance, every witness asked", () => {
  const { flawless, decoys } = balance();
  const worstTwo = sum(decoys.slice(-2));
  const cheapestFour = sum(decoys.slice(0, 4));
  assert.ok(flawless < C.hoursAllowed, `flawless run uses ${flawless}`);
  assert.ok(flawless + worstTwo < C.hoursAllowed, `two longest wrong flights: ${flawless + worstTwo}`);
  assert.ok(flawless + cheapestFour >= C.hoursAllowed, `four shortest wrong flights: ${flawless + cheapestFour}`);
});

test("https source for every city with place clues about the next city", () => {
  for (const c of C.cities) {
    assert.ok(Array.isArray(c.learned), `${c.id}: learned missing`);
    for (const l of c.learned) {
      text(l.fact, `${c.id} fact`);
      assert.equal(new URL(l.url).protocol, "https:", `${c.id}: ${l.url}`);
    }
  }
  for (const c of C.cities.slice(0, 4)) assert.ok(c.learned.length >= 1, `${c.id}: no source`);
});

test("no em or en dashes", () => assert.doesNotMatch(source, /[\u2013\u2014]|\\u201[34]/i));

function balance() {
  const route = C.cities.slice(0, 4).map((c, i) => c.flights.find((f) => f.to === ROUTE[i + 1]).hours);
  const asking = C.cities.flatMap((c) => c.witnesses.map((w) => w.hours));
  const decoys = C.cities.flatMap((c, i) => c.flights.filter((f) => f.to !== ROUTE[i + 1]).map((f) => f.hours));
  return { flawless: sum(route) + sum(asking), decoys: decoys.sort((a, b) => a - b) };
}

let failed = 0;
for (const [name, fn] of tests) {
  try { fn(); console.log(`ok    ${name}`); }
  catch (error) { failed++; console.log(`FAIL  ${name}: ${error.message.split("\n")[0]}`); }
}
if (!failed) {
  const { flawless, decoys } = balance();
  console.log(`hours of ${C.hoursAllowed}: flawless ${flawless}, two longest wrong ${flawless + sum(decoys.slice(-2))}, four shortest wrong ${flawless + sum(decoys.slice(0, 4))}`);
}
console.log(failed ? `${failed} of ${tests.length} failed` : `all ${tests.length} passed`);
process.exitCode = failed ? 1 : 0;
