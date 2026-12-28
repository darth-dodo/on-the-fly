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
