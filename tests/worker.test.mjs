// The Worker on onthefly.cc passes everything on to the Sprite.
import assert from "node:assert/strict";
import test from "node:test";
import worker from "../cloudflare/worker.mjs";

test("path, query, method, headers and body reach the Sprite unchanged", async (t) => {
  let sent;
  let options;
  t.mock.method(globalThis, "fetch", async (request, init) => { sent = request; options = init; return new Response("from the Sprite", { status: 201 }); });
  const answer = await worker.fetch(new Request("https://onthefly.cc/api/new?a=1&b=%20", {
    method: "POST", headers: { "X-New-Case": "1" }, body: '{"place":"Lisbon"}',
  }));
  assert.equal(sent.url, "https://on-the-fly-canvf.sprites.app/api/new?a=1&b=%20");
  assert.equal(sent.method, "POST");
  assert.deepEqual(options, { cache: "no-store" }); // the Sprite decides what a browser keeps
  assert.equal(sent.headers.get("X-New-Case"), "1");
  assert.equal(await sent.text(), '{"place":"Lisbon"}');
  assert.deepEqual([answer.status, await answer.text()], [201, "from the Sprite"]);
});

const through = async (t, env, headers = {}) => {
  let sent;
  t.mock.method(globalThis, "fetch", async (request) => { sent = request; return new Response(); });
  await worker.fetch(new Request("https://onthefly.cc/", { headers }), env);
  return [sent.headers.get("X-Visitor-Address"), sent.headers.get("X-Worker-Secret")];
};
const FORGED = { "x-visitor-address": "198.51.100.1", "X-WORKER-SECRET": "a guess", "CF-Connecting-IP": "203.0.113.7" };

test("the Sprite hears the visitor's address and the secret, whatever the visitor sent under these names", async (t) => {
  assert.deepEqual(await through(t, { WORKER_SECRET: "the secret" }, FORGED), ["203.0.113.7", "the secret"]);
  assert.deepEqual(await through(t, { WORKER_SECRET: "the secret" }), ["", "the secret"]);
});

test("without its secret the Worker passes no address on, and nothing a visitor sent under these names", async (t) => {
  assert.deepEqual(await through(t, {}, FORGED), [null, null]);
});

test("a path can never lead to another server", async (t) => {
  let sent;
  t.mock.method(globalThis, "fetch", async (request) => { sent = request; return new Response(); });
  await worker.fetch(new Request("https://onthefly.cc//example.com/x"));
  assert.equal(new URL(sent.url).host, "on-the-fly-canvf.sprites.app");
});

test("a visit without encryption is sent to the safe address", async () => {
  const answer = await worker.fetch(new Request("http://onthefly.cc/story?case=1"));
  assert.deepEqual([answer.status, answer.headers.get("Location")], [301, "https://onthefly.cc/story?case=1"]);
});

const browser = { Accept: "text/html,application/xhtml+xml,*/*;q=0.8" };
const ask = (path, headers = browser, method = "GET") => worker.fetch(new Request("https://onthefly.cc" + path, { method, headers }));
const sprite = (t, answer) => t.mock.method(globalThis, "fetch", async () => answer());
const lost = () => { throw new TypeError("connection lost"); };

test("without an answer from the Sprite, a browser gets our own page", async (t) => {
  t.mock.method(console, "error", () => {});
  for (const [answer, status] of [[lost, 502], ...[502, 503, 504, 520, 522, 524, 530].map((code) => [() => new Response("theirs", { status: code }), code])]) {
    sprite(t, answer);
    const page = await ask("/lisbon");
    assert.equal(page.status, status);
    assert.equal(page.headers.get("Cache-Control"), "no-store");
    assert.equal(page.headers.get("Content-Type"), "text/html; charset=utf-8");
    const html = await page.text();
    assert.match(html, /<a class="cta" href="">Try again<\/a>/);
    assert.match(html, /href="\/"/);
    assert.doesNotMatch(html, /connection lost|theirs|<script|\bsrc=|url\(|@import/); // no details, and nothing to load
    const head = await ask("/lisbon", browser, "HEAD");
    assert.deepEqual([head.status, await head.text()], [status, ""]);
  }
});

test("every other answer is the Sprite's own, also when it is an error", async (t) => {
  for (const status of [200, 301, 404, 429, 500]) {
    const theirs = new Response("theirs", { status });
    sprite(t, () => theirs);
    assert.equal(await ask("/lisbon"), theirs); // the same object, so a stream stays one
    assert.equal(theirs.bodyUsed, false);
  }
});

test("scripts, pictures and the API never get the page", async (t) => {
  for (const [path, headers, method] of [["/api/new", browser, "POST"], ["/api/job", browser], ["/assets/share.jpg", browser], ["/game.js", { Accept: "*/*" }]]) {
    const theirs = new Response("theirs", { status: 503 });
    sprite(t, () => theirs);
    assert.equal(await ask(path, headers, method), theirs);
    sprite(t, lost);
    await assert.rejects(ask(path, headers, method), /connection lost/); // as before
  }
});
