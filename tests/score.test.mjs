import { test } from "node:test";
import assert from "node:assert";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const code = readFileSync(new URL("../game/score.js", import.meta.url), "utf8");

// A page with a clock that only moves when a test says so.
function page({ saved = {}, storage, allowed = true, random, from = "", answer = async () => ({ ok: true, arrayBuffer: async () => "sound" }) } = {}) {
  const contexts = [], starts = [], files = [], voices = [], asked = [], timers = new Map();
  let id = 0;
  const param = () => ({ value: 0, peak: 0, setValueAtTime() {}, linearRampToValueAtTime(to) { this.peak = to; }, exponentialRampToValueAtTime() {}, setTargetAtTime(to, at) { (this.targets ||= []).push([to, at]); } });
  const node = () => ({ gain: param(), frequency: param(), threshold: param(), ratio: param(), knee: param(), pan: param(),
    connect(to) { this.to = to; }, disconnect() {}, stop() { this.stopped = true; },
    start(at, offset) { if (this.loop) files.push(Object.assign(this, { at, offset })); else if (this.onended) voices.push(Object.assign(this, { at })); else if (at !== undefined) starts.push({ at, level: this.to.gain.peak, midi: Math.round(69 + 12 * Math.log2(this.frequency.value / 440)) }); } });
  class AudioContext {
    state = "suspended"; currentTime = 0; sampleRate = 100;
    constructor() {
      contexts.push(this);
      for (const kind of ["Gain", "Oscillator", "BufferSource", "BiquadFilter", "DynamicsCompressor", "Convolver", "StereoPanner"]) this["create" + kind] = node;
    }
    createBuffer(_channels, length) { return { getChannelData: () => new Float32Array(length) }; }
    async decodeAudioData(data) { return data; }
    resume() { if (allowed) this.become("running"); }
    suspend() { this.become("suspended"); }
    become(state) { this.state = state; this.onstatechange?.(); }
  }
  const target = () => ({ on: {}, addEventListener(kind, run) { this.on[kind] = run; } });
  const button = { ...target(), hidden: true, attributes: {}, textContent: "", setAttribute(key, value) { this.attributes[key] = value; } };
  const document = { ...target(), hidden: false, referrer: from, getElementById: () => button };
  const add = (run) => { timers.set(++id, run); return id; };
  const drop = (key) => timers.delete(key);
  const localStorage = storage || { getItem: (key) => saved[key] ?? null, setItem: (key, value) => { saved[key] = value; } };
  const context = vm.createContext({ AudioContext, document, localStorage, location: { origin: "https://game.test" }, AbortSignal, fetch: (path) => { asked.push(path); return answer(path); }, setInterval: add, setTimeout: add, clearInterval: drop, clearTimeout: drop });
  if (random !== undefined) vm.runInContext(`Math.random = () => ${random}`, context);
  vm.runInContext(code, context);
  return {
    contexts, starts, files, voices, asked, timers, saved, button, document, Score: context.Score,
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

test("the music carries on from another page of the game, but a fresh visit stays silent", () => {
  const p = page({ saved: { sound: "on" }, from: "https://game.test/" });
  assert.equal(p.button.textContent, "Sound: on");
  assert.ok(p.notes(5) > 0);
  assert.equal(page({ saved: { sound: "off" }, from: "https://game.test/" }).contexts.length, 0);
  for (const from of ["", "https://other.test/", "https://game.test.other/"]) assert.equal(page({ saved: { sound: "on" }, from }).contexts.length, 0);
});

test("when the browser blocks the music on a new page, the first click starts it", () => {
  const p = page({ saved: { sound: "on" }, from: "https://game.test/", allowed: false });
  assert.notEqual(p.button.textContent, "Sound: on");
  p.allow();
  p.document.on.click({ target: {} });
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

test("a win rises, and every other ending falls", () => {
  for (const [status, rises] of [["won", true], ["wrongWarrant", false], ["timeout", false], ["gaveUp", false]]) {
    const p = page();
    p.press();
    p.Score.scene("end", status, true);
    const tune = p.starts.filter((n, i, all) => n.at !== all[i - 1]?.at).slice(0, 5).map((n) => n.midi); // the first tone of each note
    assert.equal(tune[4] > tune[0], rises, status);
  }
});

test("the tune runs 16 bars before it repeats", () => {
  const p = page({ random: 0 });
  p.press();
  p.Score.scene("city", "playing", false);
  const bars = (16 * 4 * 60) / 126;
  p.notes(bars * 2 + 1);
  assert.ok(p.starts.every((n) => !Number.isNaN(n.midi)), "a note is missing from the tune");
  const tune = p.starts.filter((n) => n.midi !== -Infinity); // leaves out the brushes, which have no pitch
  const repeats = (length) => tune.every((n, i) => i < length || n.midi === tune[i - length].midi);
  let length = 1;
  while (!repeats(length)) length++;
  assert.ok(length < tune.length, "never repeated");
  const seconds = tune[length].at - tune[0].at;
  assert.ok(Math.abs(seconds - bars) < 0.1, `repeats after ${seconds} seconds, not ${bars}`);
});

test("notes vary a little in time and loudness, and never by much", () => {
  const [least, most] = [0, 0.999].map((random) => {
    const p = page({ random });
    p.press();
    p.Score.scene("city", "playing", true);
    p.notes(20);
    return p.starts;
  });
  for (let i = 0; i < 200; i++) {
    const late = most[i].at - least[i].at, louder = most[i].level / least[i].level;
    assert.ok(late > 0 && late <= 0.02, `${late} seconds late`);
    assert.ok(louder > 1.05 && louder <= 1.5, `${louder} times louder`);
  }
});

test("the same kind of note is not played the same way twice", () => {
  for (const scene of [["title"], ["city", "playing", false], ["city", "playing", true]]) {
    const [plain, played] = [{ random: 0 }, {}].map((options) => {
      const p = page(options);
      p.press();
      p.Score.scene(...scene);
      p.notes(40);
      return p.starts;
    });
    const kinds = Map.groupBy(plain.map((n, i) => ({ kind: n.level.toFixed(4), late: played[i].at - n.at, louder: played[i].level / n.level })), (n) => n.kind);
    for (const [kind, notes] of kinds) {
      if (notes.length < 10) continue;
      for (const what of ["late", "louder"]) {
        const different = new Set(notes.map((n) => n[what].toFixed(6))).size;
        assert.ok(different >= 5, `${scene}: ${notes.length} notes at level ${kind}, ${different} values of ${what}`);
      }
    }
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

const loading = () => new Promise((done) => { setTimeout(done, 5); });
const chosen = async (options) => {
  const p = page(options);
  p.Score.choose("noir");
  await loading();
  return p;
};

test("a chosen track turns the music on, loops without its edges, and is remembered", async () => {
  const p = await chosen();
  assert.equal(p.button.textContent, "Sound: on");
  assert.deepEqual(p.asked, ["assets/music-noir.mp3", "assets/music-noir-hurry.mp3"]);
  assert.equal(p.files.length, 2);
  for (const file of p.files) assert.deepEqual([file.at, file.offset, file.loopStart, file.loopEnd], [p.files[0].at, 0.5, 0.5, 0.5 + p.Score.tracks.noir.seconds]);
  assert.equal(p.notes(5), 0); // the trio is silent
  assert.deepEqual([p.saved.track, p.saved.sound], ["noir", "on"]);

  const next = page({ saved: p.saved, from: "https://game.test/" });
  await loading();
  assert.equal(next.files.length, 2);
  assert.equal(page({ saved: { track: "constructor" } }).Score.track, "trio");
});

test("no file is loaded for the trio, or before the music is on", async () => {
  const p = page({ saved: { track: "noir" } });
  p.Score.scene("city", "playing", false);
  await loading();
  assert.deepEqual(p.asked, []);
  p.Score.choose("trio");
  await loading();
  assert.deepEqual(p.asked, []);
  assert.ok(p.notes(5) > 0);
});

test("the second layer of a track comes in as time runs out, and an ending has a pause of its own", async () => {
  const p = await chosen();
  const [tune, hurry] = p.files.map((file) => file.to.gain);
  const now = (gain) => gain.targets.at(-1)[0];
  assert.equal(now(hurry), 0);
  p.Score.scene("city", "playing", false);
  const chase = now(hurry);
  p.Score.scene("city", "playing", true);
  assert.ok(now(hurry) > chase && chase > 0);
  p.starts.length = 0;
  p.Score.scene("end", "won", false);
  assert.ok(p.starts.length >= 6); // the flourish of the trio
  const [[quiet, from], [back, to]] = tune.targets.slice(-2);
  assert.ok(quiet === 0 && back > 0 && to - from > 3);
  assert.equal(now(hurry), 0);
});

test("a track that cannot be loaded leaves the trio playing, and can be tried again", async () => {
  let ok = false;
  const p = await chosen({ answer: async () => ({ ok, arrayBuffer: async () => "sound" }) });
  assert.equal(p.Score.failed, true);
  assert.equal(p.files.length, 0);
  assert.ok(p.notes(5) > 0);
  ok = true;
  p.Score.choose("noir");
  await loading();
  assert.equal(p.Score.failed, false);
  assert.equal(p.files.length, 2);
  assert.equal(p.notes(5), 0);
});

test("only the last choice plays, and nothing after the music is turned off", async () => {
  const p = page();
  p.Score.choose("noir");
  p.Score.choose("space");
  await loading();
  assert.equal(p.files.length, 2);
  assert.equal(p.files[0].loopEnd, 0.5 + p.Score.tracks.space.seconds);
  p.Score.choose("trio");
  assert.ok(p.files.every((file) => file.stopped));

  const off = page();
  off.Score.choose("noir");
  off.press();
  await loading();
  assert.equal(off.files.length, 0);
});

test("a case can bring a track of its own, and the next case has the usual one again", async () => {
  const p = page();
  p.Score.suit("space");
  await loading();
  assert.deepEqual(p.asked, []); // nothing is loaded while the music is off
  p.press();
  await loading();
  assert.equal(p.Score.track, "space");
  assert.equal(p.files.length, 2);
  p.Score.suit("space");
  await loading();
  assert.equal(p.files.length, 2); // the next screen of the case does not start it again
  p.Score.suit();
  assert.equal(p.Score.track, "trio");
  assert.ok(p.files.every((file) => file.stopped));
  assert.ok(p.notes(5) > 0);
  assert.equal("track" in p.saved, false);
});

test("music that carries on from another page changes to the track of the case", async () => {
  const p = page({ saved: { sound: "on" }, from: "https://game.test/" });
  p.Score.suit("space");
  await loading();
  assert.equal(p.files.length, 2);
});

test("the player's own choice wins over the track of a case", async () => {
  for (const track of ["noir", "trio"]) {
    const p = page({ saved: { track } });
    p.Score.suit("space");
    assert.equal(p.Score.track, track);
  }
  const blocked = () => { throw new Error("blocked"); };
  const p = page({ storage: { getItem: blocked, setItem: blocked } });
  p.Score.suit("space");
  p.Score.choose("trumpet");
  p.Score.suit("space");
  assert.equal(p.Score.track, "trumpet");
});

/** How loud the music is under a voice: the part that all of it goes through. */
const music = (p) => p.files[0].to.to.to.gain.targets?.at(-1)[0] ?? 1;

test("a voice is heard over quieter music, and the music comes back after it", async () => {
  const p = await chosen();
  p.Score.setVoices(true);
  p.Score.scene("city", "playing", false);
  assert.equal(music(p), 1);
  await p.Score.say("vesper-hush-a");
  assert.equal(p.asked.at(-1), "assets/voice-vesper-hush-a.mp3");
  assert.equal(p.voices.length, 1);
  assert.ok(music(p) < 0.5);
  p.Score.scene("city", "playing", false); // a question draws the stop again
  assert.ok(!p.voices[0].stopped);
  p.voices[0].onended();
  assert.equal(music(p), 1);
});

test("no voice is loaded before the sound is on, or after it is turned off", async () => {
  const p = page();
  await p.Score.say("vesper-hush-a");
  p.press();
  p.press();
  await p.Score.say("vesper-hush-a");
  assert.deepEqual(p.asked, []);
  assert.equal(p.voices.length, 0);
});

test("a voice stops with the next line, the next screen and the sound", async () => {
  const p = await chosen();
  p.Score.setVoices(true);
  p.Score.scene("vesper");
  await Promise.all([p.Score.say("vesper-page-hush"), p.Score.say("vesper-page-watch")]);
  assert.equal(p.voices.length, 1); // the first was still loading
  await p.Score.say("vesper-page-frown");
  assert.ok(p.voices[0].stopped);
  p.voices[0].onended(); // late, and the music stays quiet for the new one
  assert.ok(music(p) < 0.5);
  p.Score.scene("flynn");
  assert.ok(p.voices[1].stopped);
  assert.equal(music(p), 1);
  await p.Score.say("vesper-page-laugh");
  p.press();
  assert.ok(p.voices[2].stopped);
  const late = page();
  late.press();
  const line = late.Score.say("vesper-page-wave");
  late.press();
  await line;
  assert.equal(late.voices.length, 0);
});

test("a voice that does not load leaves the music as it is", async () => {
  for (const answer of [async () => ({ ok: false }), async () => { throw new Error("offline"); }]) {
    const p = page({ answer });
    p.press();
    await p.Score.say("vesper-hush-a");
    assert.equal(p.voices.length, 0);
    assert.ok(p.notes(5) > 0);
  }
});

test("voices without music, and music without voices", async () => {
  const p = page();
  p.Score.setVoices(true);
  assert.equal(p.button.textContent, "Sound: on");
  assert.deepEqual([p.Score.music, p.Score.voices], [false, true]);
  assert.equal(p.notes(5), 0);
  assert.equal(p.contexts[0].state, "running"); // also after the time in which the music would fade
  p.Score.scene("end", "won", false); // the tune for a win is music too
  assert.equal(p.notes(5), 0);
  await p.Score.say("vesper-hush-a");
  assert.equal(p.voices.length, 1);

  p.Score.setMusic(true);
  assert.ok(!p.voices[0].stopped); // the music does not interrupt
  assert.ok(p.notes(5) > 0);
  p.Score.setMusic(false);
  assert.ok(!p.voices[0].stopped);
  p.tick(1);
  assert.equal(p.notes(5), 0);

  p.Score.setMusic(true);
  p.Score.setVoices(false);
  assert.ok(p.voices[0].stopped);
  await p.Score.say("vesper-hush-b");
  assert.equal(p.voices.length, 1);
  assert.ok(p.notes(5) > 0);
});

test("the voices can be switched without starting the music again", async () => {
  const p = await chosen();
  const playing = p.files.length;
  p.Score.setVoices(true);
  p.Score.setVoices(false);
  await Promise.resolve();
  assert.equal(p.files.length, playing);
  assert.ok(!p.files[0].stopped);
});

test("the sound button brings back what was heard, also after a visit, and both after neither", () => {
  const p = page();
  p.Score.setVoices(true);
  p.press();
  assert.deepEqual([p.Score.music, p.Score.voices], [false, false]);
  p.press();
  assert.deepEqual([p.Score.music, p.Score.voices], [false, true]);

  const next = page({ saved: p.saved, from: "https://game.test/" });
  assert.deepEqual([next.Score.music, next.Score.voices], [false, true]);
  next.Score.setVoices(false);
  assert.equal(next.button.textContent, "Sound: off");
  next.press();
  assert.deepEqual([next.Score.music, next.Score.voices], [true, true]);

  const before = page({ saved: { sound: "on" }, from: "https://game.test/" }); // from before there were two switches
  assert.deepEqual([before.Score.music, before.Score.voices], [true, true]);
});

test("a chosen track turns the music on and leaves the voices as they are", async () => {
  const p = page();
  p.Score.setVoices(true);
  p.Score.choose("trio");
  assert.deepEqual([p.Score.music, p.Score.voices], [true, true]);
  const quiet = page();
  quiet.Score.choose("trio");
  assert.deepEqual([quiet.Score.music, quiet.Score.voices], [true, false]);
});

test("a switch stays where the player put it while the browser still starts the sound", () => {
  const p = page({ allowed: false });
  const seen = [];
  p.Score.onchange = () => seen.push([p.Score.music, p.Score.voices, p.Score.playing]);
  p.Score.setVoices(true);
  p.Score.setMusic(true);
  assert.deepEqual(seen.map((one) => one.join()), ["false,true,false", "true,true,false"]);
  p.contexts[0].become("running");
  assert.equal(p.Score.playing, true);
});
