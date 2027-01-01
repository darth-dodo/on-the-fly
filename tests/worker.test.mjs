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

test("only the Worker's own token reaches the Sprite, and only when it has one", async (t) => {
  let sent;
  t.mock.method(globalThis, "fetch", async (request) => { sent = request; return new Response(); });
  const visit = async (env) => {
    await worker.fetch(new Request("https://onthefly.cc/", { headers: { Authorization: "Bearer a guess" } }), env);
    return sent.headers.get("Authorization");
  };
  assert.equal(await visit({}), null);
  assert.equal(await visit({ SPRITE_TOKEN: "the token" }), "Bearer the token");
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

// Cloudflare's store, as far as the Worker uses it. Like the real one it refuses what must not be stored.
const PAGE = '<p>home</p><script src="case.js?v=aaaaaaa"></script><script src="/game.js?v=aaaaaaa"></script>';
function site(t, { page = PAGE, live = "aaaaaaa" } = {}) {
  const now = { page, live, down: false, asked: [], headers: [], cases: "[1]" };
  const shelf = new Map();
  const store = {
    match: async (url) => shelf.get(url)?.clone(),
    put: async (url, answer) => {
      assert.match(answer.headers.get("Cache-Control"), /^public, s-maxage=43200$/);
      assert.equal(answer.headers.get("Content-Encoding"), null);
      shelf.set(url, answer);
    },
  };
  globalThis.caches = { default: store };
  t.after(() => { delete globalThis.caches; });
  t.mock.method(console, "error", () => {});
  t.mock.timers.enable({ apis: ["Date"], now: 1_000_000 });
  t.mock.method(globalThis, "fetch", async (request) => {
    const { pathname, search } = new URL(request.url);
    now.asked.push(pathname + search);
    now.headers.push(Object.fromEntries(request.headers));
    if (now.down) throw new TypeError("connection lost");
    if (pathname === "/") return new Response(now.page, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Content-Security-Policy": "default-src 'none'" } });
    if (pathname.endsWith(".js")) return new Response("script " + now.live, { headers: { "Cache-Control": search === "?v=" + now.live ? "public, max-age=86400" : "no-cache" } });
    return new Response(now.cases, { status: now.status || 200, headers: { "Cache-Control": "no-cache" } });
  });
  const work = [];
  now.visit = async (path, { env = {}, ...options } = {}) => {
    now.asked.length = now.headers.length = 0;
    const answer = await worker.fetch(new Request("https://onthefly.cc" + path, options), env, { waitUntil: (one) => work.push(one) });
    const waited = [...now.asked]; // what the visitor had to wait for
    await Promise.all(work.splice(0));
    return { text: await answer.text(), kept: answer.headers.has("X-Kept-Seconds"), headers: answer.headers, waited, asked: [...now.asked] };
  };
  now.later = (minutes) => t.mock.timers.tick(minutes * 60_000);
  now.shelf = shelf;
  return now;
}

test("the second visit to the home page asks the Sprite nothing", async (t) => {
  const now = site(t);
  const first = await now.visit("/");
  assert.deepEqual([first.kept, first.text], [false, PAGE]);
  for (const path of ["/", "/case.js?v=aaaaaaa", "/game.js?v=aaaaaaa"]) {
    const next = await now.visit(path);
    assert.deepEqual([next.kept, next.asked], [true, []], path);
  }
  const page = await now.visit("/");
  assert.equal(page.text, PAGE);
  assert.equal(page.headers.get("Cache-Control"), "no-store"); // a browser still never keeps the page
  assert.equal(page.headers.get("Content-Security-Policy"), "default-src 'none'");
  assert.equal(page.headers.get("X-Told"), null);
  assert.equal((await now.visit("/game.js?v=aaaaaaa")).headers.get("Cache-Control"), "public, max-age=86400");
  await now.visit("/api/cases");
  const list = await now.visit("/api/cases");
  assert.deepEqual([list.kept, list.text, list.asked, list.headers.get("Cache-Control")], [true, "[1]", [], "no-cache"]);
});

test("after ten minutes a visitor gets the kept copy at once, and the next one what is new", async (t) => {
  const now = site(t);
  await now.visit("/api/cases");
  now.cases = "[2]"; // a case was published, or taken off the site
  now.later(9);
  assert.equal((await now.visit("/api/cases")).text, "[1]");
  now.later(2);
  const old = await now.visit("/api/cases");
  assert.deepEqual([old.text, old.waited.length <= 1, old.asked], ["[1]", true, ["/api/cases"]]);
  assert.equal((await now.visit("/api/cases")).text, "[2]");
});

test("after a deploy the old page keeps its old scripts, until page and scripts are new together", async (t) => {
  const now = site(t);
  await now.visit("/");
  now.live = "bbbbbbb";
  now.page = PAGE.replaceAll("aaaaaaa", "bbbbbbb");
  now.later(11);
  assert.equal((await now.visit("/")).text, PAGE);
  assert.equal((await now.visit("/game.js?v=aaaaaaa")).text, "script aaaaaaa"); // for whoever still has the old page
  assert.equal((await now.visit("/")).text, now.page);
  assert.equal((await now.visit("/game.js?v=bbbbbbb")).text, "script bbbbbbb");
});

test("in the middle of a deploy nothing is kept", async (t) => {
  const now = site(t, { live: "bbbbbbb" }); // the page still names the version before
  await now.visit("/");
  assert.deepEqual([...now.shelf.keys()].filter((url) => url.endsWith(".cc/")), []);
  assert.equal((await now.visit("/")).kept, false);
});

test("a page whose scripts have no version is not kept", async (t) => {
  const now = site(t, { page: '<script src="game.js"></script>' });
  await now.visit("/");
  assert.equal((await now.visit("/")).kept, false);
});

test("a kept page that lost one of its scripts is not sent", async (t) => {
  const now = site(t);
  await now.visit("/");
  now.shelf.delete("https://onthefly.cc/game.js?v=aaaaaaa");
  assert.equal((await now.visit("/")).kept, false);
  assert.equal((await now.visit("/")).kept, true); // it was put back
});

test("nothing about one case, one order or another page is ever kept", async (t) => {
  const now = site(t);
  const id = "0a1b2c3d-0000-4000-8000-000000000000";
  for (const path of ["/" + id, "/api/case/" + id, "/api/job/" + id, "/api/job", "/?case=" + id, "/api/cases?x=1", "/story", "/lisbon", "/health", "/game.js", "/game.js?v=" + id, `/assets/city-${id}.jpg`]) {
    await now.visit(path);
    assert.deepEqual((await now.visit(path)).asked, [path], path);
  }
  assert.equal(now.shelf.size, 0);
});

test("only a visit is answered from the store, not a post, and nothing when it is switched off", async (t) => {
  const now = site(t);
  await now.visit("/api/cases");
  assert.equal((await now.visit("/api/cases", { method: "POST" })).kept, false);
  assert.equal((await now.visit("/api/cases", { env: { KEEP: "off" } })).kept, false);
  assert.equal((await now.visit("/api/cases")).kept, true);
});

test("an error is not kept, and the last good copy stays", async (t) => {
  const now = site(t);
  now.status = 429;
  await now.visit("/api/cases");
  assert.equal(now.shelf.size, 0);
  now.status = 200;
  await now.visit("/api/cases");
  now.down = true;
  now.later(60);
  assert.equal((await now.visit("/api/cases")).text, "[1]"); // also while the server is away
  assert.equal((await now.visit("/api/cases")).text, "[1]");
});

test("a refresh counts for the visitor who caused it, and takes nothing else of theirs along", async (t) => {
  const now = site(t);
  await now.visit("/");
  now.later(11);
  await now.visit("/", { env: { WORKER_SECRET: "the secret" }, headers: { ...FORGED, Cookie: "a=1", "X-Order-Device": "mine" } });
  assert.equal(now.asked.length, 3);
  for (const headers of now.headers) assert.deepEqual(headers, { "x-visitor-address": "203.0.113.7", "x-worker-secret": "the secret" });
});

test("when the store is broken, the Sprite answers as before", async (t) => {
  const now = site(t);
  globalThis.caches.default.match = async () => { throw new Error("broken"); };
  const answer = await now.visit("/");
  assert.deepEqual([answer.kept, answer.text], [false, PAGE]);
});
