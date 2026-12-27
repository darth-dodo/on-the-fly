import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import vm from "node:vm";
import { balanceHours, handle, judge, problemsWith } from "./server.mjs";

const load = () => {
  const context = vm.createContext({});
  vm.runInContext(readFileSync(new URL("./case-2.js", import.meta.url), "utf8"), context);
  return JSON.parse(JSON.stringify(context.CASE));
};
const sum = (list) => list.reduce((a, b) => a + b, 0);

test("balanced hours keep the time rules and never make the right flight the shortest", () => {
  for (const asking of [2, 3, 4]) {
    const c = load();
    for (const city of c.cities) for (const w of city.witnesses) w.hours = asking;
    for (const city of c.cities) for (const f of city.flights) f.hours = 40; // nonsense in, fair out
    balanceHours(c);
    const legs = c.cities.slice(0, 4).map((city, i) => ({ all: city.flights, next: c.cities[i + 1].id }));
    const right = legs.map((l) => l.all.find((f) => f.to === l.next).hours);
    const wrong = legs.flatMap((l) => l.all.filter((f) => f.to !== l.next).map((f) => f.hours)).sort((a, b) => a - b);
    const used = asking * 15 + sum(right);
    assert.ok(used + wrong[6] + wrong[7] <= 127);
    assert.ok(used + sum(wrong.slice(0, 4)) >= 129);
    legs.forEach((l, i) => assert.ok(l.all.some((f) => f.to !== l.next && f.hours / 2 < right[i])));
  }
});

const answers = (c) => c.cities.slice(0, 4).map((city, i) => ({ givesAway: false,
  fits: Object.fromEntries(city.flights.map((f) => [f.name, f.to === c.cities[i + 1].id ? [true, true] : [true, false]])) }));

test("judge passes a fair case and catches unfair or missing answers", () => {
  const c = load();
  assert.deepEqual(judge(c, answers(c)), []);
  const twoFit = answers(c); twoFit[0].fits.Havana = [true, true];
  assert.equal(judge(c, twoFit).length, 1);
  const noFit = answers(c); noFit[1].fits["Quebec City"] = [true, false];
  assert.equal(judge(c, noFit).length, 1);
  assert.ok(judge(c, null).length >= 4);
});

test("a draft reports failed rules and solver problems together", async (t) => {
  const dir = mkdtempSync(path.join(os.tmpdir(), "case-"));
  t.after(() => rmSync(dir, { recursive: true }));
  const check = (c) => problemsWith(c, path.join(dir, "draft.json"));
  const twoFit = answers(load()); twoFit[0].fits.Havana = [true, true];
  const solver = t.mock.method(globalThis, "fetch", async () => Response.json({ choices: [{ message: { content: JSON.stringify(twoFit) } }] }));
  const untitled = () => ({ ...load(), title: "" });

  const both = await check(untitled());
  assert.equal(both.length, 2);
  assert.match(both[0], /^FAIL .*title/);
  assert.match(both[1], /Havana is a decoy/);

  // Too malformed to solve: one problem, and the solver is not asked.
  assert.equal((await check({ ...load(), cities: [] })).length, 1);
  assert.equal(solver.mock.callCount(), 1);

  // A solver that is down never hides failed rules, and never lets a draft pass.
  solver.mock.mockImplementation(async () => { throw new Error("solver down"); });
  const logged = t.mock.method(console, "error", () => {});
  assert.deepEqual(await check(untitled()), [both[0]]);
  assert.equal(logged.mock.callCount(), 1);
  await assert.rejects(check(load()), /solver down/);
});

test("the server refuses cross-site starts and private files", async () => {
  const server = http.createServer(handle).listen(0, "127.0.0.1");
  await new Promise((r) => server.once("listening", r));
  const at = (p, o) => fetch(`http://127.0.0.1:${server.address().port}${p}`, o).then((r) => r.status);
  assert.equal(await at("/"), 200);
  assert.equal(await at("/api/new", { method: "POST" }), 403);
  for (const p of ["/server.mjs", "/brief.txt", "/cases/attempts.log", "/assets/..%2fserver.mjs", "/.art/spend.json"]) assert.equal(await at(p), 404, p);
  server.close();
});
