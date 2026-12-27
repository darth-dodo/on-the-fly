import { test } from "node:test";
import assert from "node:assert";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const code = readFileSync(new URL("../prototype/score.js", import.meta.url), "utf8");

// A page with a clock that only moves when a test says so.
function page({ saved = {}, storage, allowed = true } = {}) {
  const contexts = [], starts = [], timers = new Map();
  let id = 0;
  const param = () => ({ value: 0, setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {}, setTargetAtTime() {} });
  const node = () => ({ gain: param(), frequency: param(), threshold: param(), ratio: param(), connect() {}, disconnect() {}, stop() {},
    start(at) { if (at !== undefined) starts.push({ at, midi: Math.round(69 + 12 * Math.log2(this.frequency.value / 440)) }); } });
  class AudioContext {
    state = "suspended"; currentTime = 0; sampleRate = 100;
    constructor() {
      contexts.push(this);
      for (const kind of ["Gain", "Oscillator", "BufferSource", "BiquadFilter", "DynamicsCompressor"]) this["create" + kind] = node;
    }
    createBuffer(_channels, length) { return { getChannelData: () => new Float32Array(length) }; }
    resume() { if (allowed) this.become("running"); }
    suspend() { this.become("suspended"); }
    become(state) { this.state = state; this.onstatechange?.(); }
  }
  const target = () => ({ on: {}, addEventListener(kind, run) { this.on[kind] = run; } });
  const button = { ...target(), hidden: true, attributes: {}, textContent: "", setAttribute(key, value) { this.attributes[key] = value; } };
  const document = { ...target(), hidden: false, getElementById: () => button };
  const add = (run) => { timers.set(++id, run); return id; };
  const drop = (key) => timers.delete(key);
  const localStorage = storage || { getItem: (key) => saved[key] ?? null, setItem: (key, value) => { saved[key] = value; } };
  const context = vm.createContext({ AudioContext, document, localStorage, setInterval: add, setTimeout: add, clearInterval: drop, clearTimeout: drop });
  vm.runInContext(code, context);
  return {
    contexts, starts, timers, saved, button, document, Score: context.Score,
    allow() { allowed = true; },
    press() { button.on.click(); },
    tick(seconds = 0) {
      for (let t = 0; t <= seconds; t += 0.025) {
        if (contexts[0]) contexts[0].currentTime += 0.025;
        for (const run of [...timers.values()]) run();
      }
    },
    notes(seconds) { starts.length = 0; this.tick(seconds); return starts.length; },
  };
}

test("nothing is created before the button is used", () => {
  const p = page();
  p.Score.scene("title");
  p.Score.scene("city", "playing", true);
  p.Score.scene("end", "won", false);
  p.document.on.click({ target: {} });
  p.document.on.keydown({ target: {} });
  p.document.on.visibilitychange();
  assert.equal(p.contexts.length, 0);
  assert.equal(p.timers.size, 0);
  assert.equal(p.button.hidden, false);
});

test("on starts the music, off stops notes and scheduling", () => {
  const p = page();
  p.press();
  assert.equal(p.button.textContent, "Sound: on");
  assert.equal(p.button.attributes["aria-pressed"], "true");
  assert.ok(p.notes(4) > 0);
  p.press();
  assert.equal(p.button.textContent, "Sound: off");
  assert.equal(p.button.attributes["aria-pressed"], "false");
  assert.equal(p.timers.size, 1); // only the end of the fade
  [...p.timers.values()][0]();
  p.timers.clear();
  assert.equal(p.contexts[0].state, "suspended");
  p.Score.scene("end", "won", false);
  p.document.on.click({ target: {} });
  assert.equal(p.notes(4), 0);
  p.press();
  assert.equal(p.contexts.length, 1);
});

test("a remembered choice waits for a gesture, and the button says so", () => {
  const first = page();
  first.press();
  assert.equal(first.saved.sound, "on");

  const p = page({ saved: first.saved, allowed: false });
  assert.equal(p.contexts.length, 0);
  p.document.on.keydown({ target: {} }); // a key the browser does not accept
  assert.notEqual(p.button.textContent, "Sound: on");
  p.allow();
  p.document.on.click({ target: {} });
  assert.equal(p.button.textContent, "Sound: on");
  p.press();
  assert.equal(p.saved.sound, "off");
});

test("a first gesture on the button itself turns a remembered choice on, not off", () => {
  const p = page({ saved: { sound: "on" } });
  p.document.on.click({ target: p.button });
  p.press();
  assert.equal(p.button.textContent, "Sound: on");
});

test("blocked storage does not break the sound", () => {
  const blocked = () => { throw new Error("blocked"); };
  const p = page({ storage: { getItem: blocked, setItem: blocked } });
  p.press();
  assert.equal(p.button.textContent, "Sound: on");
});

test("the music tightens as time runs out", () => {
  const p = page();
  p.press();
  p.Score.scene("title");
  const calm = p.notes(20);
  p.Score.scene("city", "playing", false);
  const chase = p.notes(20);
  p.Score.scene("city", "playing", true);
  const urgent = p.notes(20);
  assert.ok(calm < chase && chase < urgent, [calm, chase, urgent].join());
  p.Score.scene("title", "timeout", true); // back at the start after a lost game
  assert.ok(p.notes(20) < chase);
});

test("a win rises, and both ways to lose fall", () => {
  for (const [status, rises] of [["won", true], ["wrongWarrant", false], ["timeout", false]]) {
    const p = page();
    p.press();
    p.Score.scene("end", status, true);
    const tune = p.starts.filter((_, i) => i % 2 === 0).slice(0, 5).map((n) => n.midi);
    assert.equal(tune[4] > tune[0], rises, status);
  }
});

test("a hidden tab goes quiet and comes back", () => {
  const p = page();
  p.press();
  p.document.hidden = true;
  p.document.on.visibilitychange();
  [...p.timers.values()].forEach((run) => run());
  p.timers.clear();
  assert.equal(p.contexts[0].state, "suspended");
  p.document.hidden = false;
  p.document.on.visibilitychange();
  assert.equal(p.button.textContent, "Sound: on");
  assert.ok(p.notes(4) > 0);
});
