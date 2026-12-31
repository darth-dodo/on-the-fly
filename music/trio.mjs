// Records the jazz trio, which the browser makes, as raw sound for take-home-trio.flac: the calm tune twice, then
// its first chord, which rings out. It runs game/score.js as it is, with time ahead and dice that repeat.
// Usage: node music/trio.mjs trio.pcm. README.md says how it becomes a FLAC file.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";

const RATE = 44100, ROUNDS = 2, ROUND = 64 * 60 / 84, RING = 6; // seconds. 64 beats at the calm tempo of score.js
let code = readFileSync(new URL("../game/score.js", import.meta.url), "utf8");
const swap = (from, to) => {
  if (code.split(from).length !== 2) throw new Error("Not found once in score.js: " + from);
  code = code.replace(from, to);
};
swap("const AHEAD = 0.2;", "const AHEAD = " + (ROUNDS * ROUND + 0.1 + 1.6) + ";"); // up to the first chord of one more round

const browser = await chromium.launch();
const page = await browser.newPage();
await page.setContent('<button id="sound"></button>');
await page.evaluate(({ seconds, rate }) => {
  let seed = 4242;
  Math.random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  const Offline = globalThis.OfflineAudioContext;
  globalThis.AudioContext = function () {
    const context = new Offline(2, Math.ceil(rate * seconds), rate);
    context.resume = () => {};
    globalThis.recording = context;
    return context;
  };
  globalThis.setInterval = (run) => { globalThis.playAhead = run; };
}, { seconds: ROUNDS * ROUND + RING, rate: RATE });
await page.addScriptTag({ content: code });
const sound = await page.evaluate(async (rate) => {
  globalThis.Score.scene("home");
  globalThis.document.getElementById("sound").click();
  globalThis.playAhead();
  const all = await globalThis.recording.startRendering();
  const sides = [0, 1].map((side) => all.getChannelData(side));
  const from = Math.round(0.09 * rate); // the first note comes after 0.1 seconds
  let peak = 0;
  for (const side of sides) for (const value of side) peak = Math.max(peak, Math.abs(value));
  const out = new Int16Array((sides[0].length - from) * 2);
  for (let i = 0; i < out.length; i++) out[i] = Math.round(sides[i % 2][from + (i >> 1)] / peak * 0.8 * 32767);
  const bytes = new Uint8Array(out.buffer);
  let text = "";
  for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(text); // a list of 16 million numbers is too much for the browser
}, RATE);
await browser.close();
writeFileSync(process.argv[2], sound, "base64");
