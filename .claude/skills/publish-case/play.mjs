// Plays a collected case to both endings, on a phone and a laptop, and prints every problem. Nothing is counted on the site.
// Usage: node play.mjs <folder from case.py>
import { readFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const folder = process.argv[2];
const c = JSON.parse(readFileSync(folder + "/case.json", "utf8"));
const browser = await chromium.launch();

async function play(width, height, right) {
  const name = `${width === 390 ? "phone" : "laptop"}-${right ? "won" : "wrong"}`;
  const seen = new Set();
  const problem = (said) => {
    const text = said.replaceAll(c.id, "<id>"); // the id is the key of a private case
    if (!seen.has(text)) console.log("PROBLEM", name + ":", text);
    seen.add(text);
    process.exitCode = 1;
  };
  const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
  page.setDefaultTimeout(10_000);
  await page.route("**/api/play", (route) => route.fulfill({ status: 204 }));
  page.on("pageerror", (error) => problem(error.message));
  page.on("response", (reply) => { if (reply.status() >= 400) problem(`${reply.status()} for ${new URL(reply.url()).pathname}`); });
  const look = async (shot) => {
    const wide = await page.evaluate(() => globalThis.document.documentElement.scrollWidth - globalThis.innerWidth);
    if (wide > 0) problem(`${shot} is ${wide} px too wide`);
    await page.waitForTimeout(600); // the portrait on the ending needs a moment
    await page.screenshot({ path: `${folder}/${name}-${shot}.png`, fullPage: true });
  };
  try {
    await page.goto(c.site + "/#" + c.id);
    await page.getByRole("heading", { level: 1, name: c.title }).waitFor();
    await look("briefing");
    await page.getByRole("button", { name: "Take the case" }).click();
    for (const [i, city] of c.cities.entries()) {
      if (i) await page.locator(".board li button").nth(c.cities[i - 1].flights.findIndex((flight) => flight.to === city.id)).click();
      await page.locator("[data-screen=city] h1", { hasText: city.name }).waitFor();
      for (let left = city.witnesses.length; left; left--) await page.locator(".witness button").first().click();
      const image = page.locator(".poster .picture img");
      await image.scrollIntoViewIfNeeded().catch(() => {});
      const drawn = await image.evaluate((img) => new Promise((done) => {
        if (img.complete) done(img.naturalWidth > 0);
        img.onload = () => done(true);
        img.onerror = () => done(false);
      })).catch(() => false);
      if (!drawn) problem("no picture for " + city.name);
      await look("stop-" + (i + 1));
    }
    const suspect = c.suspects.find((one) => (one.id === c.thief) === right);
    await page.getByRole("button", { name: "Make the arrest" }).click();
    await page.getByRole("radio", { name: suspect.name }).check();
    await page.getByRole("button", { name: "Done" }).click();
    await page.getByRole("button", { name: "Arrest " + suspect.name }).click();
    if (c.twist === "liar") await page.getByRole("button", { name: "I can't tell" }).press("Enter");
    await page.getByRole("heading", { level: 1, name: right ? "Case closed" : "Wrong name on the warrant" }).waitFor();
    await look("ending");
    console.log("played", name);
  } catch (error) {
    problem(error.message.split("\n")[0]);
  }
  await page.close();
}

await Promise.all([[390, 844], [1280, 800]].flatMap(([w, h]) => [play(w, h, true), play(w, h, false)]));
await browser.close();
