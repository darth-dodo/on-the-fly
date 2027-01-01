// Draws the three abstract pictures of the page "Why nod": loose ribbons come together, cross and become one.
// node scripts/why_nod_art.mjs, then python3 game/make_art.py --webp for the copies that the game shows (delete the old ones first)
import { chromium } from "playwright";

const [W, H] = [900, 604];
const NAVY = "#14203a", CREAM = "#f6ead0", MUSTARD = "#e0a432", BRICK = "#a13a2b", TEAL = "#1d5a59", PALE = "#6f9f97";

/** Stripes side by side along one curve. `side` is the direction in which they lie next to each other at the start. */
const ribbon = (colours, width, [x, y], first, second, [endX, endY], [sideX, sideY] = [0, 1]) => colours.map((colour, i) => {
  const off = (i - (colours.length - 1) / 2) * width;
  const path = `M${x + off * sideX},${y + off * sideY} C${first[0]},${first[1] + off} ${second[0]},${second[1] + off} ${endX},${endY + off}`;
  return `<path d="${path}" fill="none" stroke="${colour}" stroke-width="${width + 1}"/>`;
}).join("");

const PICTURES = {
  search: [TEAL,
    ribbon([NAVY, PALE], 36, [-40, 90], [380, 40], [520, 206], [940, 206]),
    ribbon([BRICK, MUSTARD], 36, [330, -60], [330, 230], [560, 278], [940, 278], [-1, 0]),
    ribbon([CREAM, MUSTARD], 36, [-40, 520], [360, 560], [500, 350], [940, 350]),
    ribbon([PALE, NAVY], 36, [560, 660], [560, 480], [680, 422], [940, 422], [1, 0])],
  write: [NAVY,
    ribbon([CREAM, MUSTARD, CREAM], 36, [-40, 140], [330, 140], [570, 464], [940, 464]),
    ribbon([BRICK, PALE, BRICK], 36, [-40, 464], [330, 464], [560, 302], [940, 302]),
    ribbon([TEAL, PALE, TEAL], 36, [-40, 302], [260, 302], [620, 140], [940, 140])],
  finish: [MUSTARD, ribbon([NAVY, TEAL, CREAM, BRICK, NAVY], 50, [-40, 330], [360, 560], [520, 20], [940, 200])]
};
// The light paper grain of the painted pictures
const GRAIN = `<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="3"/>
  <feColorMatrix values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  .9 0 0 0 -.28"/></filter><rect width="100%" height="100%" filter="url(#grain)" opacity=".22"/>`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: W, height: H } });
for (const [name, [ground, ...ribbons]] of Object.entries(PICTURES)) {
  await page.setContent(`<style>body { margin: 0 } svg { display: block; background: ${ground} }</style>
    <svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">${ribbons.join("")}${GRAIN}</svg>`);
  await page.screenshot({ path: new URL(`../game/assets/why-nod-${name}.jpg`, import.meta.url).pathname, type: "jpeg", quality: 90 });
}
await browser.close();
