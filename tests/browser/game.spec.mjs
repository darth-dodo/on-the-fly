import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { expect, test as base } from "@playwright/test";
import worker from "../../cloudflare/worker.mjs";

// Each day another case is the daily mystery, and then its briefing, its ending and "Share" are different.
// So every test plays on a day whose mystery no test uses, the Mopane Honeycomb Hunt. onDay() chooses another.
const QUIET_DAY = new Date("2027-01-21T12:00:00").getTime();
// Only Date, and it runs on. Playwright's clock also replaces performance.now(), which the game compares with the time of a tap.
const setDate = async (page, to) => {
  const shift = ({ ahead, start }) => {
    const Real = globalThis.Date.real ?? globalThis.Date;
    globalThis.Date = Real;
    const since = Real.now() - start;
    if (since >= 0 && since < 6 * 36e5) return; // page.clock has set that day already
    globalThis.Date = class extends Real {
      static real = Real;
      constructor(...given) { super(...(given.length ? given : [Real.now() + ahead])); }
      static now() { return Real.now() + ahead; }
    };
  };
  const day = { ahead: to - Date.now(), start: to };
  await page.addInitScript(shift, day);
  await page.evaluate(shift, day); // a page that is open already
};
const onDay = (page, day) => setDate(page, new Date(day + "T12:00:00").getTime());

// Every test fails on a console error, a script error, a failed request, or a request to anywhere but the test server.
const test = base.extend({
  // What the game counts. Kept here, so no test reaches the real counters.
  counted: async ({}, use) => use([]), // eslint-disable-line no-empty-pattern
  page: async ({ page, baseURL, counted }, use) => {
    await setDate(page, QUIET_DAY);
    const problems = [];
    page.on("console", (message) => message.type() === "error" && problems.push("console: " + message.text()));
    page.on("pageerror", (error) => problems.push("script: " + error.message));
    page.on("response", (response) => response.status() >= 400 && problems.push(response.status() + " " + response.url()));
    await page.route(/^https?:/, (route) => {
      const request = route.request();
      if (request.url().startsWith(baseURL + "/") && request.method() === "GET") return route.continue();
      if (request.url() === baseURL + "/api/play") {
        counted.push(request.postDataJSON());
        return route.fulfill({ status: 204 });
      }
      problems.push("not allowed: " + request.method() + " " + request.url());
      return route.abort();
    });
    await use(page);
    expect(problems).toEqual([]);
  },
});

const TITLE = "The Heavy Luggage Affair"; // case.js, built in
const STOPS = ["stop2", "stop3", "stop4", "stop5"];
// Sorted, because the words of an ending leave together.
const expectWords = (counted, words) => expect.poll(() => counted.map((one) => one.what).sort()).toEqual([...words].sort());

test("a shared link has a title, a text and a picture", async ({ page }) => {
  for (const path of ["/", "/story", "/flynn", "/vesper", "/take-home", "/tour"]) {
    await page.goto(path);
    const meta = (name) => page.locator(`meta[property="${name}"]`).getAttribute("content");
    expect(await meta("og:title")).toBeTruthy();
    expect(await meta("og:description")).toBeTruthy();
    const picture = new URL(await meta("og:image")); // other sites only follow a full address
    expect(picture.protocol).toBe("https:");
    const size = await page.evaluate(async (src) => {
      const image = globalThis.document.createElement("img");
      image.src = src;
      await image.decode();
      return [image.naturalWidth, image.naturalHeight];
    }, picture.pathname);
    expect(size.map(String)).toEqual([await meta("og:image:width"), await meta("og:image:height")]);
  }
});

const casesAreHere = (page) => expect.poll(() => page.evaluate(() => globalThis.CASES.length)).toBeGreaterThan(2); // two are built in

/** Starts a chase of a case, also when the browser still holds an unfinished one. */
const freshStart = (page) => page.getByRole("button", { name: /^(Take the case|Start over)$/ });

const travelTo = async (page, name) => {
  await page.locator(".board li button", { hasText: name }).click();
  await page.getByRole("button", { name: "Skip" }).click();
};

/** From the first stop to the arrest without a wrong turn, with a question in every place. */
async function followTheThief(page, { cities, suspects, thief }) {
  const place = (name) => page.locator("[data-screen=city] h1", { hasText: name });
  for (const [index, city] of cities.entries()) {
    await expect(place(city.name)).toBeVisible();
    await page.locator(".witness button").first().click();
    await expect(page.locator(".asked blockquote")).toHaveText(city.witnesses[0].says);
    if (index < cities.length - 1) await travelTo(page, cities[index + 1].name);
  }

  await page.getByRole("button", { name: "Make the arrest" }).click();
  const { name } = suspects.find((one) => one.id === thief);
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  // A case with a liar may ask first who it was. By keyboard, because a click so soon counts as a double tap.
  const ending = page.getByRole("heading", { level: 1, name: "Case closed" });
  const unsure = page.getByRole("button", { name: "I can't tell" });
  await expect(ending.or(unsure)).toBeVisible();
  if (await unsure.isVisible()) await unsure.press("Enter");
  await expect(ending).toBeVisible();
}

async function playToTheEnd(page) {
  await page.getByRole("link", { name: "All mysteries" }).click();
  await page.getByRole("link", { name: TITLE }).click();
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();

  // One wrong turn, then the right route.
  const wrong = cities[0].flights.find((flight) => flight.to !== cities[1].id);
  await travelTo(page, wrong.name);
  await expect(page.getByText(wrong.wrongLine)).toBeVisible();
  await page.getByRole("button", { name: "Pick up the trail" }).click();
  await expect(page.locator(".board li button", { hasText: wrong.name })).toBeDisabled();

  await followTheThief(page, { cities, suspects, thief });
  await expect(page.locator(".trail li")).toHaveCount(cities.length + 1);
}

test("a built-in case can be played from start to finish", async ({ page, counted }, { annotations }) => {
  const asked = { page: 0, api: 0 }; // game/limits.py allows 600 and 120 a minute, and 60 counted words
  page.on("request", (request) => {
    const { protocol, pathname } = new URL(request.url());
    if (protocol === "http:" && pathname !== "/api/play") asked[pathname.startsWith("/api/") ? "api" : "page"]++;
  });
  await page.goto("/");
  await casesAreHere(page);
  await playToTheEnd(page);
  await expectWords(counted, ["opened", "started", ...STOPS, "won", "rank2", "buyer"]); // one wrong turn
  annotations.push({ type: "requests", description: JSON.stringify(asked) });
  expect(asked.page).toBeLessThan(120); // a whole game in one minute stays far below the limits
  expect(asked.api).toBeLessThan(12);
  for (const one of counted) expect(one).toEqual({ case: "london", what: one.what }); // nothing that links them
});

// Every story of the repo, so a change of the server or the page cannot break an older one unseen.
for (const file of execFileSync("git", ["ls-files", "game/cases/*.json"], { encoding: "utf8" }).trim().split("\n")) {
  const story = JSON.parse(readFileSync(file, "utf8"));
  test(`the older story "${story.title}" can be played from start to finish`, async ({ page }) => {
    await page.goto("/" + story.id);
    await expect(page.getByRole("heading", { level: 1, name: story.title })).toBeVisible();
    await page.getByRole("button", { name: "Take the case" }).click();
    await followTheThief(page, story);
    await expect(page.locator(".trail li")).toHaveCount(story.cities.length);
  });
}

test("each word is counted once for a chase, however often it is clicked or drawn, and again for a new one", async ({ page, counted }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "All mysteries" }).click();
  await page.getByRole("link", { name: TITLE }).click();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  const travel = async (name) => {
    await page.locator(".board li button", { hasText: name }).click();
    await page.getByRole("button", { name: "Skip" }).evaluate((button) => { button.click(); button.click(); });
  };
  const take = freshStart(page);
  await take.click();
  await travel(cities[1].name);
  await page.locator(".witness button").first().click(); // draws the stop again
  await page.getByRole("button", { name: "Suspect files" }).click();
  await page.getByRole("button", { name: "Done" }).click(); // and again
  await travel(cities[1].flights.find((flight) => flight.to !== cities[2].id).name);
  await page.getByRole("button", { name: "Pick up the trail" }).click();
  await expectWords(counted, ["opened", "started", "stop2"]);

  await page.goBack();
  await expect(page.getByRole("heading", { level: 1, name: "All mysteries" })).toBeVisible();
  await page.goForward();
  await expect(take).toBeVisible();
  await expectWords(counted, ["opened", "started", "stop2"]); // Back does not go on with the chase

  await take.click();
  for (const { name } of cities.slice(1)) await travel(name);
  const { name } = suspects.find((one) => one.id === thief);
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).dblclick();
  await expectWords(counted, ["opened", "started", "stop2", "started", ...STOPS, "won", "rank3", "buyer"]);
});

test("a case page is counted once for each time it is loaded, whatever the player does on it", async ({ page, counted }) => {
  for (const path of ["/", "/mysteries", "/privacy"]) await page.goto(path);
  await page.goto("/london");
  await expectWords(counted, ["opened"]);
  await page.getByRole("link", { name: "Privacy" }).click();
  await page.goBack();
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.goForward(); // to the privacy page
  await expect(page).toHaveURL("/privacy");
  await page.goBack();
  await expect(freshStart(page)).toBeVisible();
  await expectWords(counted, ["opened", "started"]);
  await page.reload();
  await expectWords(counted, ["opened", "started", "opened"]);
  await page.getByRole("link", { name: "All mysteries" }).click();
  await page.getByRole("link", { name: "The Case of the Silent Nightingale" }).click();
  await expect.poll(() => counted.at(-1)).toEqual({ case: "lisbon", what: "opened" });
  expect(counted.length).toBe(4);
});

test("a thief caught after the handover counts no buyer", async ({ page, counted }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await page.getByRole("button", { name: "Take the case" }).click();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  for (const [i, city] of cities.entries()) {
    if (i) await page.locator(".board li button", { hasText: city.name }).click();
    for (const { role } of city.witnesses) await page.locator(".witness button", { hasText: role }).click();
  }
  const { name } = suspects.find((one) => one.id === thief);
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  await expect(page.getByText("The buyer got away.")).toBeVisible();
  await expectWords(counted, ["opened", "started", ...STOPS, "won", "rank1"]);
});

test("an arrest of the wrong suspect is counted as one", async ({ page, counted }) => {
  await page.goto("/london");
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();
  for (const { name } of cities.slice(1)) {
    await page.locator(".board li button", { hasText: name }).click();
    await page.getByRole("button", { name: "Skip" }).click();
  }
  const { name } = suspects.find((one) => one.id !== thief);
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Wrong name on the warrant" })).toBeVisible();
  await expectWords(counted, ["opened", "started", ...STOPS, "wrongWarrant"]);
  await page.getByRole("button", { name: "Play again" }).click();
  await page.getByRole("button", { name: "Take the case" }).click();
  await expectWords(counted, ["opened", "started", ...STOPS, "wrongWarrant", "started"]); // a new chase
});

base("the game does not wait for the counter, or mind when it fails", async ({ page }) => {
  let asked = 0;
  await page.route("**/api/play", (route) => { asked++; return route.abort(); });
  await page.goto("/london");
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.locator(".witness button").first().click();
  await expect(page.locator(".asked blockquote")).toBeVisible();
  expect(asked).toBe(2); // opened and started
});

test("the offline game can be played from start to finish", async ({ page, counted }) => {
  await page.goto(new URL("../../on-the-fly.html", import.meta.url).href);
  await page.getByRole("link", { name: "How it works" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("How it works");
  await page.getByRole("link", { name: "Privacy" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Privacy, in plain words");
  await page.getByRole("link", { name: "What's new" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("What's new");
  await expect(page.getByRole("heading", { level: 2, name: "The First Case" })).toBeVisible();
  await page.getByRole("link", { name: "All mysteries" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("All mysteries");
  await page.getByRole("link", { name: "On the Fly" }).click();
  await playToTheEnd(page);
  expect(counted).toEqual([]); // nobody to tell
  await expect(page.getByRole("button", { name: "Next case" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Share" })).toHaveCount(0); // a file has no address to share
  await expectPostcards(page, ["London", "Budapest", "Istanbul", "Nairobi", "Kyoto"]);
});

test("the privacy page opens from every footer", async ({ page }, { project }) => {
  for (const from of ["/", "/how", "/mysteries", "/story", "/lisbon"]) {
    await page.goto(from);
    if (from === "/lisbon" && process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-lisbon.png`, fullPage: true });
    await page.getByRole("link", { name: "Privacy" }).click();
    await expect(page).toHaveURL("/privacy");
    await expect(page.getByRole("heading", { level: 1, name: "Privacy, in plain words" })).toBeFocused();
  }
  await expect(page).toHaveTitle("Privacy | On the Fly");
  for (const [mode, width] of [["light", 1280], ["dark", 390]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
    const colour = (selector) => page.locator(selector).first().evaluate((node) => globalThis.getComputedStyle(node).color);
    expect(await colour(".page a")).toBe(await colour(".page p")); // blue cannot be read on the dark ground
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-privacy-${mode}.png`, fullPage: true });
  }
  expect(await page.context().cookies()).toEqual([]);
  expect(readFileSync(new URL("../../game/error.html", import.meta.url), "utf8")).toContain('<a href="/privacy">');
});

test("the page with what is new opens from every footer, and lists the newest release first", async ({ page }, { project }) => {
  for (const from of ["/", "/how", "/mysteries", "/privacy", "/story", "/lisbon"]) {
    await page.goto(from);
    await page.getByRole("link", { name: "What's new" }).click();
    await expect(page).toHaveURL("/whats-new");
    await expect(page.getByRole("heading", { level: 1, name: "What's new" })).toBeFocused();
  }
  await expect(page).toHaveTitle("What's new | On the Fly");
  await expect(page.getByRole("heading", { level: 2 }).last()).toHaveText("The First Case");
  await expect(page.locator("main section").last()).toContainText("Case 0.1.0, closed");
  for (const [mode, width] of [["light", 1280], ["dark", 390]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-whats-new-${mode}-${width}.png`, fullPage: true });
  }
  expect(readFileSync(new URL("../../game/error.html", import.meta.url), "utf8")).toContain('<a href="/whats-new">');
});

test("only the newest release is open, and a tap on a name opens or closes it", async ({ page }) => {
  for (const address of ["/whats-new", new URL("../../on-the-fly.html#whats-new", import.meta.url).href]) {
    await page.goto(address);
    const releases = page.locator("main section");
    await expect(releases.first().getByRole("heading").getByRole("button")).toHaveAttribute("aria-expanded", "true");
    await expect(releases.locator("ul").filter({ visible: true })).toHaveCount(1);
    await expect(releases.first().getByRole("list")).toBeVisible();
    const oldest = releases.last();
    const name = oldest.getByRole("button", { name: "The First Case", expanded: false });
    await expect(oldest.getByText("Case 0.1.0, closed")).toBeVisible();
    await name.click();
    await expect(oldest.getByRole("list")).toBeVisible();
    await expect(releases.first().getByRole("list")).toBeVisible(); // opening one does not close another
    await oldest.getByRole("button", { name: "The First Case", expanded: true }).press("Enter");
    await expect(oldest.getByRole("list")).toBeHidden();
    const line = await oldest.getByText("Case 0.1.0, closed").boundingBox();
    await page.mouse.click(line.x + 20, line.y + line.height / 2); // the line below the name works too
    await expect(oldest.getByRole("list")).toBeVisible();
  }
});

test("a suspect stands beside each release, and does not like to be tapped", async ({ page }) => {
  await page.goto("/whats-new");
  const releases = page.locator("main section");
  await expect(page.locator(".bystander")).toHaveCount(await releases.count());
  const first = releases.last(); // the oldest release keeps the first suspect
  const suspect = first.locator(".bystander");
  const excuse = first.getByRole("status");
  await expect(suspect).toHaveAccessibleName("Ines Quill, smiling");
  await expect(excuse).toBeEmpty();
  await suspect.click();
  await expect(suspect).toHaveAccessibleName("Ines Quill, surprised");
  await expect(excuse).toHaveText("\u201cMe?\u201d");
  await suspect.press("Enter");
  await expect(suspect).toHaveAccessibleName("Ines Quill, annoyed");
  await expect(excuse).toHaveText("\u201cI was nowhere near version 0.1.0.\u201d");
  await expect.poll(() => suspect.locator("img").evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  const [frame, face] = [await suspect.boundingBox(), await suspect.locator("img").boundingBox()];
  expect(face.x + face.width).toBeCloseTo(frame.x + frame.width, 0); // the last of the three faces shows
  await suspect.press("Space");
  await expect(suspect).toHaveAccessibleName("Ines Quill, smiling");
  await expect(excuse).toBeEmpty();

  const necklace = releases.filter({ has: page.getByRole("heading", { name: "The Queen's Necklace" }) }); // here the suspect was chosen
  await expect(necklace.locator(".bystander")).toHaveAccessibleName("Revathi Natarajan, smiling");

  const taxi = releases.filter({ has: page.getByRole("heading", { name: "Follow That Taxi!" }) }); // half of its name is Hindi
  await expect(taxi.locator("h2 [lang=hi]")).toHaveText("\u0909\u0938 \u091f\u0948\u0915\u094d\u0938\u0940 \u0915\u093e \u092a\u0940\u091b\u093e \u0915\u0930\u094b!");

  const withLove = releases.filter({ has: page.getByRole("heading", { name: "From Vesper, with Love" }) });
  await withLove.getByRole("button", { name: "Vesper, with an envelope" }).click();
  await expect(withLove.getByRole("status")).toHaveText("\u201cFor you, darling. Do take your time opening it.\u201d");

  const dial = releases.filter({ has: page.getByRole("heading", { name: "Dial V for Vesper" }) });
  await dial.getByRole("button", { name: "Vesper, with a cord" }).click();
  await expect(dial.getByRole("status")).toHaveText("\u201cYou rang, darling?\u201d");

  const inBlack = releases.filter({ has: page.getByRole("heading", { name: "The Android in Black" }) }); // here it is Flynn
  const flynn = inBlack.getByRole("button", { name: "Flynn, waving" });
  await flynn.click();
  await expect(inBlack.getByRole("status")).toHaveText("\u201cAn android in black? Never met one. Nice coat, though.\u201d");
  await expect.poll(() => flynn.locator("img").evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  const [square, whole] = [await flynn.boundingBox(), await flynn.locator("img").boundingBox()];
  expect(whole.width).toBeCloseTo(square.width, 0); // one picture, not a strip of three faces
  await flynn.press("Enter");
  await expect(inBlack.getByRole("status")).toBeEmpty();

  const atlas = releases.filter({ has: page.getByRole("heading", { name: "Grand Theft Atlas" }) }); // two lines, one for each tap
  for (const line of ["\u201cAnyone can steal a car. This took geography.\u201d", "\u201cThey took the atlas. I know the way by heart.\u201d", ""]) {
    await atlas.getByRole("button", { name: "Flynn, reading" }).click();
    await expect(atlas.getByRole("status")).toHaveText(line);
  }

  await page.goto(new URL("../../on-the-fly.html#whats-new", import.meta.url).href); // the offline file has no faces
  const [name, closed] = [await releases.last().getByRole("heading").boundingBox(), await releases.last().getByText("Case 0.1.0, closed").boundingBox()];
  expect(closed.x).toBe(name.x); // it does not slide into the empty place of the face
  expect(closed.y).toBeGreaterThan(name.y);
  await expect(page.locator(".bystander")).toHaveCount(0);
});

test("the privacy page names everything the browser keeps", () => {
  const read = (name) => readFileSync(new URL("../../game/" + name, import.meta.url), "utf8");
  const code = ["game.js", "story.js", "score.js", "settings.js", "error.js", "index.html", "story.html", "error.html"].map(read).join("\n");
  const words = { // key: what the page calls it
    ranks: "best rank for each case", posters: "how many of its places you reached", mode: "light or dark mode", easy: "whether easier reading is on", sound: "whether the sound is on", heard: "whether you hear the music, the voices or both", track: "which soundtrack you chose",
    tour: "which of Flynn's notes for new players you have seen", release: "the newest release you were told about",
    chase: "your last unfinished chase",
    daily: "your result of the last daily mystery and how many days in a row you solved it",
    ordered: "links to the cases you ordered", following: "links to the cases you ordered", "waiting-": "links to the cases you ordered",
    device: "a secret code, if the person who runs the site gave you a link that adds your browser",
    badge: "whether our server still knows that code",
  };
  const kept = [...code.matchAll(/localStorage\.setItem\(\s*("([^"]*)")?/g)].map((found) => found[2]);
  expect([...new Set(kept)].sort()).toEqual(Object.keys(words).sort());
  expect(code).not.toMatch(/document\.cookie|sessionStorage|indexedDB|sendBeacon/);
  const text = read("game.js").match(/function privacyScreen[\s\S]*?\n {2}}/)[0];
  for (const word of Object.values(words)) expect(text).toContain(word);
});

test("the offline game holds the portrait of every suspect, and none of the faces", () => {
  const packed = readFileSync(new URL("../../on-the-fly.html", import.meta.url), "utf8");
  expect(new Set(packed.match(/"thief-[a-z]+"(?=: "data:)/g)).size).toBe(22);
  expect(packed).not.toMatch(/"faces-[a-z]+": "data:/);
});

test("the offline game holds the fonts with their licences", () => {
  const packed = readFileSync(new URL("../../on-the-fly.html", import.meta.url), "utf8");
  for (const font of ["Jost", "Courier Prime"]) expect(packed).toContain(`The ${font} Project Authors`);
  expect(packed.match(/SIL OPEN FONT LICENSE Version 1\.1/g)).toHaveLength(2);
});

test("a mystery with a cover of its own shows it instead of its first place", async ({ page }) => {
  const [made, other] = await (await page.request.get("/api/cases")).json();
  await page.route("**/api/cases", (route) => route.fulfill({ json: [{ ...made, cover: "kandy" }, other] })); // any picture that exists
  await page.goto("/mysteries");
  const tile = (one) => page.locator(`.tiles a[href="${one.id}"] img`);
  await expect(tile(made)).toHaveAttribute("src", /card-kandy\.webp$/);
  await expect(tile(other)).toHaveAttribute("src", new RegExp(`card-${other.cities[0].id}\\.webp$`));
  await tile(made).click();
  await expect(page.locator(".title-poster img").first()).toHaveAttribute("src", /city-kandy\.webp$/);
});

test("the daily mystery is the same for everyone, and its first finished chase gives a result to share", async ({ page }) => {
  await page.addInitScript(() => { globalThis.navigator.share = async (data) => { globalThis.sent = data; }; });
  await onDay(page, "2027-01-02");
  await page.goto("/");
  await casesAreHere(page);
  await page.getByRole("link", { name: "Today's mystery" }).click();
  await expect(page).toHaveURL("/daily");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The daily mystery");
  await expect(page.getByText("2 January 2027")).toBeVisible();
  const title = "The Case of the Silent Nightingale";
  await expect(page.getByRole("heading", { level: 2 })).toHaveText(title);
  await page.getByRole("link", { name: "Take today's case" }).click();
  await expect(page.getByText("This is today's daily mystery.")).toBeVisible();
  await freshStart(page).click();
  await followTheThief(page, await page.evaluate((name) => globalThis.CASES.find((one) => one.title === name), title));

  await expect(page.locator(".result")).toContainText("Daily mystery, 2 January 2027");
  await page.getByRole("button", { name: "Share", exact: true }).click();
  const sent = await page.evaluate(() => globalThis.sent);
  expect(new URL(sent.url).pathname).toBe("/daily");
  expect(sent.text).toContain("Daily mystery, 2 January 2027\n" + title + "\n\u{1F7E9}\u{1F7E9}\u{1F7E9}\u{1F7E9}\u{1F7E9}\nThief and buyer caught, no wrong turn.");

  // A second try changes nothing, and is shared like any other chase
  await page.getByRole("button", { name: "Play again" }).click();
  await expect(page.getByText("This is today's daily mystery.")).toHaveCount(0);
  await freshStart(page).click();
  await giveUp(page).click();
  await reallyGiveUp(page).press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: "The trail went cold" })).toBeVisible();
  await expect(page.locator(".result")).toHaveCount(0);

  await page.goto("/daily");
  await expect(page.getByText("Thief and buyer caught, no wrong turn.")).toBeVisible();
  await expect(page.locator(".marks .right")).toHaveCount(5);
  await page.getByRole("button", { name: "Share your result" }).click();
  expect((await page.evaluate(() => globalThis.sent)).text).toBe(sent.text);

  await onDay(page, "2027-01-03");
  await page.reload();
  await expect(page.getByRole("heading", { level: 2 })).toHaveText("The Tidewater Sextant");
  await expect(page.getByRole("link", { name: "Take today's case" })).toBeVisible();
});

test("Vesper mode waits until the daily mystery has counted", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("ranks", '{"lisbon":3}'));
  const vesper = page.getByRole("button", { name: "Play against Vesper" });
  await onDay(page, "2027-01-02");
  await page.goto("/lisbon");
  await expect(page.getByText("This is today's daily mystery.")).toBeVisible();
  await expect(vesper).toHaveCount(0);
  await page.evaluate((day) => localStorage.setItem("daily", JSON.stringify({ day, marks: ["right"], rank: 1, streak: 1 })), Date.UTC(2027, 0, 2) / 864e5);
  await page.reload();
  await expect(vesper).toBeVisible();
  await expect(page.getByText("This is today's daily mystery.")).toHaveCount(0);
});

test("a daily mystery that ends after midnight counts for the day it started on", async ({ page }) => {
  await onDay(page, "2027-01-02");
  await page.goto("/lisbon");
  await freshStart(page).click();
  await onDay(page, "2027-01-03");
  await giveUp(page).click();
  await reallyGiveUp(page).press("Enter");
  await expect(page.locator(".result")).toContainText("Daily mystery, 2 January 2027");
  await expect(page.locator(".result")).toContainText("The thief got away");
});

test("without the server there is no daily mystery, because it could be the wrong one", async ({ page }) => {
  await onDay(page, "2027-01-01");
  await page.route("**/api/cases", (route) => route.fulfill({ body: "not JSON" }));
  await page.goto("/daily");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The case did not open");
});

test("a case can be ordered and followed on the story page", async ({ page }) => {
  // Nothing here reaches the server: a real order costs money.
  const ready = { id: 1, status: "done", step: "paint", title: "A test case", says: "Done." };
  let job;
  await page.route("**/api/job", (route) => route.fulfill({ json: { status: "idle", writing: 0, waiting: 0 } }));
  await page.route("**/api/job/1", (route) => route.fulfill({ json: job }));
  await page.route("**/api/credit", (route) => route.fulfill({ json: { outOfCredit: false } }));
  await page.route("**/api/live/1", (route) => route.fulfill({ contentType: "text/event-stream", body: 'data: {"doing": "Reading a page"}\n\ndata: {"thinking": "A spoiler"}\n\n' }));
  let order;
  await page.route("**/api/new", (route) => {
    order = route.request().postDataJSON();
    job = { id: 1, status: "queued", ahead: 2, says: "In the tray." };
    return route.fulfill({ json: job });
  });

  await page.goto("/story");
  await page.getByRole("radio", { name: "Family" }).check();
  await page.getByText("Choose more").click();
  await begins(page).click();
  await startPanel(page).getByRole("searchbox").fill("europe");
  await startPanel(page).getByRole("button", { name: "Anywhere in Europe" }).click();
  await page.getByRole("radio", { name: "Noir" }).focus();
  await page.keyboard.press("Space");
  await expect(send(page)).toBeEnabled();
  await page.keyboard.press("Enter"); // sends these choices
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeFocused();
  await expect(page.locator("#note")).toContainText("2 ahead of yours");
  await expect(page).toHaveURL(/story\?case=1$/);
  const waiting = () => page.evaluate(() => localStorage.getItem("waiting-1"));
  expect(await waiting()).toBe("1"); // the game says when it is finished
  await page.reload(); // the address brings people back to their own case
  await expect(page.locator("#note")).toContainText("2 ahead of yours");

  job = { ...ready, status: "running", step: "research" };
  await expect(page.locator("#doing")).toHaveText("Reading a page");
  expect(order).toEqual({ place: "europe", loot: "any", subject: "any", mood: "noir", players: "family" });
  await expect(page.locator("#stages li")).toHaveText([/Research five places: Now/, /Check the clues: Waiting/, /Waiting/, /Waiting/]);
  // A new remark is shown, but only a new stage is announced.
  await expect(page.locator("#stage")).toContainText("Research five places: Now. ");
  await page.evaluate(() => new globalThis.MutationObserver(() => { globalThis.announced = true; }).observe(globalThis.document.getElementById("stage"), { childList: true }));
  job.says = "Another remark.";
  await expect(page.locator("#says")).toHaveText("Another remark.");
  expect(await page.locator("#says").evaluate((says) => says.closest("[role=status], [aria-live]"))).toBe(null);
  expect(await page.evaluate(() => globalThis.announced)).toBeUndefined();
  await expect(page.getByText("A spoiler")).toBeHidden();
  await page.getByText("Show nod's thoughts").click();
  await expect(page.getByText("A spoiler")).toBeVisible();
  job = { ...ready, status: "running", step: "repair" };
  await expect(page.locator("#stages li")).toHaveText([/Done/, /Check the clues: Fixing/, /Waiting/, /Waiting/]);

  job = ready;
  await expect(page.getByRole("link", { name: "Take the case" })).toHaveAttribute("href", "1");
  await expect(page.getByRole("heading", { level: 1, name: "Your case is ready" })).toBeFocused();
  await expect(page.locator("#result")).toHaveText("A test case passed every check.");
  await expect(page.locator("#live")).toBeHidden();
  await expect(page.locator("#stage")).toBeEmpty(); // no stage is "Now" any more
  await expect.poll(waiting).toBe(null); // seen here
});

test("your own cases are listed for you, whatever their state, and for nobody else", async ({ page, browser, baseURL }) => {
  const id = (n) => `00000000-0000-4000-8000-00000000000${n}`;
  const jobs = {
    [id(1)]: { status: "failed", place: "world", reason: "unfair" },
    [id(2)]: { status: "done", place: "south-america", title: "A private case" },
    [id(3)]: { status: "running", place: "mumbai", step: "research" },
    [id(4)]: { status: "queued", place: "world", ahead: 2 },
  };
  let down = id(4); // no answer about this one at first
  await page.route("**/api/job/*", (route) => {
    const one = route.request().url().split("/").at(-1);
    if (one === down) return route.fulfill({ status: 200, body: "" });
    return route.fulfill({ json: { id: one, ...jobs[one] } });
  });
  const made = await (await page.request.get("/api/cases")).json();
  await page.route("**/api/case/*", (route) => {
    const one = route.request().url().split("/").at(-1);
    return route.fulfill({ json: { ...made[0], id: one, title: jobs[one].title, order: { who: "link" } } });
  });
  await page.addInitScript((ids) => {
    localStorage.setItem("ordered", JSON.stringify(Object.fromEntries(ids.map((one) => [one, one]))));
  }, Object.keys(jobs));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.clock.install({ time: QUIET_DAY });
  await page.goto("/mysteries");
  const rows = page.locator(".yours li");
  await expect(rows).toHaveText([/No answer/, /Being written/, /A private case/, /Could not be written/]);
  down = "";
  await page.clock.runFor(6000);
  await expect(rows).toHaveText([/2 ahead of yours.*Watch/, /Being written.*Watch/, /A private case.*Ready, South America.*Play.*Copy link/, /Could not be written.*Try again/]);
  await expect(rows.nth(2).getByRole("link", { name: "Play A private case", exact: true })).toBeVisible();
  await expect(rows.nth(2).getByRole("button", { name: "Copy link A private case", exact: true })).toBeVisible();
  await expect(page.locator(".tiles").getByText("A private case")).toHaveCount(0);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);

  // Something else changes: the keyboard stays on the same button.
  await rows.nth(2).getByRole("button", { name: "Copy link" }).focus();
  Object.assign(jobs[id(4)], { ahead: 1 });
  await page.clock.runFor(6000);
  await expect(rows.nth(0)).toContainText("1 ahead of yours");
  await expect(rows.nth(2).getByRole("button", { name: "Copy link" })).toBeFocused();

  // One gets ready while the page is open. The keyboard stays on its row.
  await rows.nth(1).getByRole("link").focus();
  Object.assign(jobs[id(3)], { status: "done", title: "Another private case" });
  await page.clock.runFor(6000);
  await expect(rows.nth(1)).toContainText("Another private case");
  await expect(rows.nth(1).getByRole("link", { name: "Play" })).toBeFocused();
  await page.reload();
  await expect(rows).toHaveCount(4);
  await rows.nth(1).getByRole("link", { name: "Play" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Another private case" })).toBeVisible();

  const other = await (await browser.newContext({ baseURL })).newPage();
  await other.goto("/mysteries");
  await expect(other.locator(".tiles li").first()).toBeVisible();
  await expect(other.getByText("Your cases")).toBeHidden();
  await other.context().close();
});

const HARMONIUM = "010dc617-74a2-47e5-8e08-9434d75a7df5"; // in one city, so its time bar shows hours

/** Takes the case on screen to its last stop and arrests the thief, or someone else. */
async function arrest(page, title, rightOne = true) {
  await expect(page.getByRole("heading", { level: 1, name: title })).toBeVisible();
  const { cities, suspects, thief } = await page.evaluate((name) => globalThis.CASES.find((one) => one.title === name), title);
  await page.getByRole("button", { name: "Take the case" }).click();
  for (const city of cities.slice(1)) await page.locator(".board li button", { hasText: city.name }).click();
  await page.getByRole("button", { name: "Make the arrest" }).click();
  const { name } = suspects.find((one) => (one.id === thief) === rightOne);
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  return suspects.find((one) => one.id === thief).name;
}

test("after a win, the next case has the arrested suspect in it again, and the ending says so without a hint", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(TITLE);
  // The next one on the shelf goes without the thief of this case. A later one has them, as a suspect who did not do it.
  const { caught, left, back } = await page.evaluate(() => {
    const { CASES, Game } = globalThis;
    const [now, neighbour, familiar] = Game.shelve(CASES).find((shelf) => shelf.name === "Start here").cases;
    const thief = now.suspects.find((one) => one.id === now.thief);
    const others = now.suspects.filter((one) => one !== thief);
    CASES.splice(0, CASES.length, now, neighbour, familiar);
    neighbour.suspects = others;
    familiar.suspects = [...others.slice(1), thief];
    familiar.thief = others[1].id;
    return { caught: thief.name.split(" ")[0], left: neighbour.title, back: familiar.title };
  });
  const line = page.getByText("is a suspect in the next case too.");
  const heading = page.getByRole("heading", { level: 1 });
  await arrest(page, TITLE, false);
  await expect(page.getByRole("button", { name: "Next case" })).toBeVisible();
  await expect(line).toHaveCount(0); // it could tell who did it, or point at the wrong one again
  await page.getByRole("button", { name: "Play again" }).click();
  await arrest(page, TITLE);
  await expect(line).toHaveText(caught + " is a suspect in the next case too.");
  await page.getByRole("button", { name: "Next case" }).click();
  await expect(heading).toHaveText(back);
  await arrest(page, back);
  await expect(line).toBeVisible(); // the thief of this one is on the shelf's next case
  await page.getByRole("button", { name: "Next case" }).click();
  await expect(heading).toHaveText(left);
  await arrest(page, left);
  await expect(page.getByRole("button", { name: "All mysteries" })).toBeVisible();
  await expect(line).toHaveCount(0); // nothing is left to play
});

test("the ending leads to the next case, and leaves out private and solved ones", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" }); // no flights to skip
  await page.goto("/london");
  const heading = page.getByRole("heading", { level: 1 });
  await expect(heading).toHaveText(TITLE);
  // Three cases are left: this one, a private one and one more.
  const other = await page.evaluate(() => {
    const { CASES } = globalThis;
    CASES.splice(2);
    CASES.splice(1, 0, { ...CASES[1], id: "private", order: { who: "link" } });
    return CASES[2].title;
  });
  const main = page.locator(".ending .cta");
  await arrest(page, TITLE, false);
  await expect(main).toHaveText("Play again");
  await expect(page.getByRole("button", { name: "Next case" })).toBeVisible();
  await main.click();
  await arrest(page, TITLE);
  await expect(main).toHaveText("Next case");
  await expect(page.getByRole("button", { name: "Play again" })).toBeVisible();
  await main.click();
  await expect(heading).toHaveText(other);
  await arrest(page, other);
  await expect(main).toHaveText("All mysteries");
  await main.click();
  await expect(heading).toHaveText("All mysteries");
});

for (const [twist, shown] of [[undefined, 1], ["classic", 1], ["liar", 0], ["late", 0]]) {
  test(`the tip to skip witnesses is ${shown ? "shown" : "left out"} with the twist ${twist ?? "none"}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/london");
    await page.getByRole("button", { name: "Take the case" }).waitFor();
    await page.evaluate(([title, value]) => { globalThis.CASES.find((one) => one.title === title).twist = value; }, [TITLE, twist]);
    await page.getByRole("button", { name: "Take the case" }).click();
    const tip = page.getByText("Sure already?");
    await page.locator(".witness button", { hasText: "Knows the way" }).first().click();
    await expect(page.locator(".asked")).toHaveCount(1);
    await expect(tip).toHaveCount(0); // nothing is known about the thief yet
    await page.locator(".witness button", { hasText: "Saw the thief" }).click();
    await expect(page.locator(".asked")).toHaveCount(2);
    await expect(tip).toHaveCount(shown);
  });
}

test("how it works has its own page, and the home page does not load its pictures", async ({ page }) => {
  const asked = [];
  page.on("request", (request) => asked.push(request.url()));
  const pictures = () => asked.filter((url) => url.includes("/how-")).length;
  await page.goto("/");
  await expect(page.locator(".cta").first()).toBeVisible();
  await page.waitForLoadState("networkidle");
  expect(pictures()).toBe(0);
  await page.getByRole("link", { name: "How it works" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "How it works" })).toBeFocused();
  await expect(page).toHaveTitle("How it works | On the Fly");
  await expect(page.getByRole("heading", { level: 2, name: "Another AI tests it" })).toBeVisible();
  await expect.poll(pictures).toBeGreaterThan(0);
  await page.goBack();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
});

/** Presses a postcard's button with the keyboard, and gives the file's name, its size, and a pixel of the paper beside the picture. */
async function takePostcard(page, name) {
  const button = page.getByRole("button", { name: name === "Says Flynn" ? "Download the postcard with Flynn's line" : "Download the postcard from " + name });
  await expect(button).toBeEnabled();
  const [download] = await Promise.all([page.waitForEvent("download"), button.press("Enter")]);
  const path = await download.path();
  if (process.env.SHOTS) await download.saveAs(`${process.env.SHOTS}/${page.context().browser().browserType().name()}-${download.suggestedFilename()}`);
  const drawn = await page.evaluate(async (src) => {
    const { document } = globalThis;
    const image = document.createElement("img");
    image.src = src;
    await image.decode();
    const canvas = document.createElement("canvas");
    [canvas.width, canvas.height] = [image.naturalWidth, image.naturalHeight];
    const pen = canvas.getContext("2d");
    pen.drawImage(image, 0, 0);
    const paper = [...pen.getImageData(1190, 840, 1, 1).data];
    // How much of the picture has another colour than its corner: an empty block has none
    const { data } = pen.getImageData(50, 50, 1100, 960);
    let drawnOn = 0;
    for (let i = 0; i < data.length; i += 4) if (Math.abs(data[i] - data[0]) + Math.abs(data[i + 1] - data[1]) + Math.abs(data[i + 2] - data[2]) > 90) drawnOn += 1;
    return { size: [canvas.width, canvas.height], paper, drawnOn: drawnOn / (data.length / 4) };
  }, "data:image/jpeg;base64," + readFileSync(path).toString("base64"));
  return { file: download.suggestedFilename(), ...drawn };
}

async function expectPostcards(page, names, line = /./) {
  const [last, ...before] = names.toReversed().map((name) => "Download the postcard from " + name);
  await expect(page.locator(".postcards button")).toHaveText([last, /^Download the postcard with Flynn's line: .{20,}/, ...before]);
  await expect(page.locator(".postcards button").nth(1)).toContainText(line);
  await expect(page.locator(".postcards li").filter({ visible: true })).toHaveCount(2); // the last place, and Flynn's
  if (names.length > 1) await page.getByRole("button", { name: "Show the others" }).press("Enter");
  await expect(page.getByRole("button", { name: "Show the others" })).toBeHidden();
  for (const name of [...names, "Says Flynn"]) {
    const { file, size, paper, drawnOn } = await takePostcard(page, name);
    expect(file).toBe("on-the-fly-" + name.toLowerCase().replaceAll(" ", "-") + ".jpg");
    expect(size).toEqual([1200, 1500]);
    expect(drawnOn).toBeGreaterThan(0.05);
    [246, 234, 208].forEach((value, i) => expect(Math.abs(paper[i] - value)).toBeLessThan(4)); // the cream paper
  }
}

for (const [ending, right, hours] of [["Case closed", true], ["Wrong name on the warrant", false], ["Out of time", true, 1]]) {
  test(`${ending}: the result and the next step are on the first screen of a phone, the rest is one step away`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/" + SEXTANT);
    const take = page.getByRole("button", { name: "Take the case" });
    await take.waitFor();
    const { title, cities } = await page.evaluate(([id, allowed]) => {
      const one = globalThis.CASES.find((other) => other.id === id);
      if (allowed) one.hoursAllowed = allowed;
      return one;
    }, [SEXTANT, hours]);
    if (hours) {
      await take.click();
      await page.locator(".board li button", { hasText: cities[1].name }).click();
    } else await arrest(page, title, right);
    await expect(page.getByRole("heading", { level: 1, name: ending })).toBeInViewport({ ratio: 1 });
    await expect(page.getByRole("button", { name: "Next case" })).toBeInViewport({ ratio: 1 });
    if (right && !hours) await expect(page.locator(".rank")).toBeInViewport({ ratio: 1 });

    expect(await page.evaluate(() => globalThis.document.documentElement.scrollHeight), "the page stays short").toBeLessThan(844 * (right && !hours ? 3.3 : 2.3)); // a win has the true story too
    await expect(page.getByRole("button", { name: /postcard with Flynn's line/ })).toBeVisible();
    const won = right && !hours;
    const facts = page.getByRole("heading", { name: "What the clues were built on" });
    await expect(page.getByRole("heading", { name: "The true story" })).toHaveCount(won ? 1 : 0);
    await expect(facts).toBeHidden();
    await page.locator("summary", { hasText: "How the case was built" }).press("Enter");
    await expect(facts).toHaveCount(won ? 0 : 1);
    if (!won) await expect(facts).toBeVisible();
    await expect(page.getByRole("heading", { name: "Your route" })).toBeVisible();
    for (const mode of ["light", "dark"]) {
      await page.getByRole("button", { name: "Settings" }).click();
      await page.getByRole("checkbox", { name: "Dark mode" }).setChecked(mode === "dark");
      await page.getByRole("button", { name: "Done" }).click();
      expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    }
  });
}

for (const [name, order, real, says] of [
  ["was not found", { theft: "real" }, undefined, "You asked for a real theft. We found none that we could confirm, so this crime is invented."],
  ["was found", { theft: "real" }, { text: "In 1871 a spoon vanished.", url: "https://en.wikipedia.org/wiki/Spoon" }, "It inspired this story. The crime you solved is invented."],
  ["only resembles the story", { theft: "real" }, { like: "case", text: "In 1871 a spoon vanished.", url: "https://en.wikipedia.org/wiki/Spoon" }, "It did not inspire this story. The crime you solved is invented."],
  ["was not ordered", {}, undefined, "The crime you solved is invented, and no real theft stands behind it."],
]) {
  test(`the ending is honest about a real theft that ${name}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const id = "00000000-0000-4000-8000-000000000001";
    const [sample] = await (await page.request.get("/api/cases")).json();
    await page.route("**/api/case/*", (route) => route.fulfill({ json: { ...sample, id, order: { who: "link", mood: "dry", place: "world", ...order }, real } }));
    await page.goto("/?case=" + id);
    await arrest(page, sample.title, true);
    const story = page.locator(".truth");
    await expect(story).toBeVisible();
    await expect(story).toContainText(says);
    const all = ["You asked for a real theft", "It inspired this story", "It did not inspire this story", "no real theft stands behind it"];
    for (const other of all.filter((one) => !says.includes(one))) await expect(story).not.toContainText(other);
    await expect(story.getByRole("heading", { name: "The real case behind it" })).toHaveCount(real && !real.like ? 1 : 0);
    await expect(story.getByRole("heading", { name: "A real case like this one" })).toHaveCount(real?.like ? 1 : 0);
    if (process.env.SHOTS && !real) await page.screenshot({ path: `${process.env.SHOTS}/invented-${order.theft ?? "none"}.png`, fullPage: true });
  });
}

const guideOf = (page) => page.locator("section.guide");

test("after a wrong arrest the guide shows which clue did not fit, and never the thief", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/london");
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  const guilty = suspects.find((one) => one.id === thief);
  const clue = cities[0].witnesses.find((w) => w.kind === "person");
  const other = suspects.find((one) => one[clue.trait] !== guilty[clue.trait]);
  for (const asks of [true, false]) {
    await page.getByRole("button", { name: "Take the case" }).click();
    if (asks) await page.locator(".witness button", { hasText: clue.role }).click();
    for (const { name } of cities.slice(1)) await page.locator(".board li button", { hasText: name }).click();
    await page.getByRole("button", { name: "Make the arrest" }).click();
    await page.getByRole("radio", { name: other.name }).check();
    await page.getByRole("button", { name: "Done" }).click();
    await page.getByRole("button", { name: "Arrest " + other.name }).click();
    await expect(guideOf(page).locator(".misfits li")).toHaveCount(asks ? 1 : 0);
    await expect(guideOf(page)).toContainText(asks ? clue.says : "You asked 0 of the 5 witnesses who saw the thief.");
    await expect(guideOf(page)).not.toContainText(guilty.name);
    await page.getByRole("button", { name: "Play again" }).click();
  }
});

test("after a wrong arrest one clue that does not fit is open, and the others are one tap away", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  const guilty = suspects.find((one) => one.id === thief);
  const saw = cities.map((city) => city.witnesses.find((w) => w.kind === "person"));
  const misses = (one) => saw.filter((w) => one[w.trait] !== guilty[w.trait]).length;
  const other = suspects.toSorted((a, b) => misses(b) - misses(a))[0];
  expect(misses(other)).toBeGreaterThan(1);
  await page.getByRole("button", { name: "Take the case" }).click();
  for (const [i, { role }] of saw.entries()) {
    await page.locator(".witness button", { hasText: role }).click();
    if (cities[i + 1]) await page.locator(".board li button", { hasText: cities[i + 1].name }).click();
  }
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name: other.name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + other.name }).click();
  const shown = guideOf(page).locator(".misfits li").filter({ visible: true });
  await expect(shown).toHaveCount(1);
  await guideOf(page).locator("summary", { hasText: "not fit" }).press("Enter");
  await expect(shown).toHaveCount(misses(other));
});

test("out of time, the guide shows where the time went and explains only the solved legs", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/london");
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  const { cities, wrong, right } = await page.evaluate((title) => {
    const one = globalThis.CASES.find((other) => other.title === title);
    const [first] = one.cities;
    const away = first.flights.find((flight) => flight.wrongLine);
    const on = first.flights.find((flight) => !flight.wrongLine);
    one.hoursAllowed = away.hours + on.hours + 1; // over on the way to the third stop
    return { cities: one.cities, wrong: away, right: on };
  }, TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.locator(".board li button", { hasText: wrong.name }).click();
  await page.getByRole("button", { name: "Pick up the trail" }).click();
  for (const { name } of cities.slice(1, 3)) await page.locator(".board li button", { hasText: name }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Out of time" })).toBeVisible();
  await expect(guideOf(page).locator(".spent li")).toHaveText([`Wrong turns, there and back ${wrong.hours} hours`, `The right way ${right.hours} hours`, "The last trip, cut short 1 hour"]);
  const clues = page.locator("details", { hasText: "How the clues worked" });
  await expect(clues.getByText(wrong.wrongLine)).toBeHidden();
  await clues.locator("summary").press("Enter");
  await expect(clues.getByText(wrong.wrongLine)).toBeVisible();
  await expect(clues.locator("h3")).toHaveText([`${cities[0].name} to ${cities[1].name}`]);
  for (const { name } of cities.slice(2)) for (const part of [guideOf(page), clues]) await expect(part).not.toContainText(name);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("only a win shows the thief's diary and the real case behind the story", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/london");
  const entries = await page.evaluate((title) => {
    const one = globalThis.CASES.find((c) => c.title === title);
    one.diary = one.cities.map((_, n) => `Entry ${n + 1} <b>of mine</b>.`);
    one.real = { text: "In 1871 somebody stole a silver spoon.", url: "https://en.wikipedia.org/wiki/An_old_theft" };
    return one.cities.map((city) => city.name);
  }, TITLE);
  const diary = page.locator("details", { has: page.getByText("The thief's diary", { exact: true }) });
  const real = page.locator(".truth");
  await arrest(page, TITLE);
  await expect(diary.getByText("Entry 1")).toBeHidden();
  await diary.locator("summary").press("Enter");
  await expect(diary.locator("h2")).toHaveText(entries);
  await expect(diary.getByText("Entry 5 <b>of mine</b>.")).toBeVisible();
  await expect(real.getByRole("heading", { name: "The real case behind it" })).toBeVisible();
  await expect(real.getByText("In 1871 somebody stole a silver spoon.")).toBeVisible();
  await expect(real.getByRole("link").first()).toHaveAttribute("href", "https://en.wikipedia.org/wiki/An_old_theft");
  if (process.env.SHOTS) await page.locator(".folds").screenshot({ path: `${process.env.SHOTS}/ending.png` });
  await page.getByRole("button", { name: "Play again" }).click();
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.getByRole("button", { name: "Give up the chase" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Give up the chase" }).press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: "The trail went cold" })).toBeVisible();
  for (const part of [diary, real]) await expect(part).toHaveCount(0);
});

for (const like of ["case", "mystery"]) {
  test(`a real ${like} that did not inspire the story is never called the one behind it, and every fact is one step away`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/london");
    await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
    const facts = await page.evaluate(([title, kind]) => {
      const one = globalThis.CASES.find((c) => c.title === title);
      one.real = { like: kind, title: "The Spoon, 1871", text: "Somebody stole a spoon.", url: "https://en.wikipedia.org/wiki/Spoon" };
      return one.cities.flatMap((city) => city.learned.map((f) => f.fact));
    }, [TITLE, like]);
    await arrest(page, TITLE);
    const truth = page.locator(".truth");
    await expect(truth.getByRole("heading", { name: `A real ${like} like this one` })).toBeVisible();
    await expect(truth.getByText("The Spoon, 1871")).toBeVisible();
    await expect(page.getByText("The real case behind it")).toHaveCount(0);
    await expect(truth.locator(".facts li").filter({ visible: true })).toHaveCount(3);
    await truth.locator("summary").press("Enter");
    await expect(truth.locator(".facts li").filter({ visible: true })).toHaveCount(facts.length);
    const [cards, story] = await Promise.all([page.locator(".postcards"), truth].map((part) => part.boundingBox()));
    expect(cards.y, "the postcards come first").toBeLessThan(story.y);
  });
}

test("after a win, or when nothing was solved, there is no guide", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await arrest(page, TITLE);
  await expect(guideOf(page)).toHaveCount(0);
  await page.getByRole("button", { name: "Play again" }).click();
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.getByRole("button", { name: "Give up the chase" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Give up the chase" }).press("Enter"); // a quick second click counts as a double tap
  await expect(page.getByRole("heading", { level: 1, name: "The trail went cold" })).toBeVisible();
  await expect(guideOf(page)).toHaveCount(0);
});

test("after an ending the postcards of all stops can be downloaded", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/lisbon");
  await arrest(page, "The Case of the Silent Nightingale", false);
  await expectPostcards(page, ["Lisbon", "Mexico City", "Quebec City", "Marrakech", "Valletta"], "The brass nightingale and I share a desk. It asked for my autograph.");
  for (const [width, columns] of [[1280, 6], [390, 2]]) {
    await page.setViewportSize({ width, height: 844 });
    const lefts = await page.locator(".shelf li").evaluateAll((all) => all.map((one) => Math.round(one.getBoundingClientRect().left)));
    expect(lefts).toHaveLength(6);
    expect(new Set(lefts).size).toBe(columns);
  }
});

test("out of time, only the stops reached have a postcard, and one without a picture has none", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.route("**/assets/city-budapest.webp", (route) => route.fulfill({ contentType: "image/webp", body: "" }));
  await page.goto("/london");
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  const cities = await page.evaluate((title) => {
    const one = globalThis.CASES.find((other) => other.title === title);
    const [first, second] = one.cities.map((city, i) => city.flights.find((flight) => flight.to === one.cities[i + 1]?.id)?.hours);
    one.hoursAllowed = first + second + 1; // over on the way to the fourth stop
    delete one.quip; // an older case: the page has lines of its own
    return one.cities.map((city) => city.name);
  }, TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();
  for (const name of cities.slice(1, 4)) await page.locator(".board li button", { hasText: name }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Out of time" })).toBeVisible();
  await expectPostcards(page, [cities[0], cities[2]]);
  const row = await page.locator(".ending").innerHTML();
  for (const name of cities.slice(3)) expect(row).not.toContain(name);
});

const giveUp = (page) => page.getByRole("button", { name: "Give up the chase" });
const reallyGiveUp = (page) => page.getByRole("dialog").getByRole("button", { name: "Give up the chase" });
const trailCold = (page) => page.getByRole("heading", { level: 1, name: "The trail went cold" });

test("giving up asks once, and a wrong tap changes nothing", async ({ page, counted }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/london");
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.locator(".witness button").first().click();
  await page.getByRole("button", { name: "Suspect files" }).click(); // the same dialog, so its closing may not run again
  await page.getByRole("radio").first().check();
  await page.getByRole("button", { name: "Done" }).click();
  await expect(page.getByRole("button", { name: "Change suspect" })).toBeFocused();
  const before = await page.locator("#app").innerHTML();

  const keep = page.getByRole("button", { name: "Keep chasing" });
  const question = page.getByRole("dialog", { name: "Give up the chase?" });
  for (const leave of [() => keep.click(), () => page.keyboard.press("Enter"), () => page.keyboard.press("Escape")]) {
    await giveUp(page).click();
    await expect(question).toContainText("The thief gets away. The postcards from the places you reached stay yours.");
    await expect(keep).toBeFocused();
    await expect(keep).toHaveAccessibleDescription(/thief gets away.*postcards.*stay yours/);
    await expect(question.getByRole("button")).toHaveText(["Keep chasing", "Give up the chase"]);
    for (const button of await question.getByRole("button").all()) expect((await button.boundingBox()).height).toBeGreaterThanOrEqual(44);
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);
    await leave();
    await expect(question).toBeHidden();
    await expect(giveUp(page)).toBeFocused();
    expect(await page.locator("#app").innerHTML()).toBe(before);
  }

  await giveUp(page).click();
  await reallyGiveUp(page).evaluate((button) => button.dispatchEvent(new globalThis.MouseEvent("click", { detail: 2 })));
  await expect(question).toBeVisible(); // a double click on the first button does not answer
  await keep.click();
  await page.getByRole("button", { name: "Change suspect" }).click();
  await expect(page.getByRole("dialog", { name: "Suspect files" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expectWords(counted, ["opened", "started"]);
});

test("a chase given up at the third stop shows what was earned and nothing else", async ({ page, counted }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/" + SEXTANT); // it has a liar
  await page.getByRole("button", { name: "Take the case" }).click();
  const { cities, suspects, thief } = await page.evaluate((id) => globalThis.CASES.find((one) => one.id === id), SEXTANT);
  const guilty = suspects.find((one) => one.id === thief);
  const wrong = cities[0].flights.find((flight) => flight.to !== cities[1].id);
  await page.locator(".board li button", { hasText: wrong.name }).click();
  await page.getByRole("button", { name: "Pick up the trail" }).click();
  for (const [i, city] of cities.slice(0, 3).entries()) {
    if (i) await page.locator(".board li button", { hasText: city.name }).click();
    for (const { role } of city.witnesses) await page.locator(".witness button", { hasText: role }).click();
  }
  await page.getByRole("button", { name: "Suspect files" }).click();
  await page.getByRole("radio", { name: guilty.name }).check(); // the right name, which the ending may not confirm
  await page.getByRole("button", { name: "Done" }).click();
  await expect(page.getByRole("button", { name: "Change suspect" })).toBeFocused(); // drawn anew, or Enter opens the files again
  const clock = await page.locator(".clock .now").textContent();
  await giveUp(page).press("Enter");
  await reallyGiveUp(page).press("Enter");

  await expect(trailCold(page)).toBeFocused();
  await expect(page.locator(".deadline")).toHaveText(`It is ${clock}.`);
  await expect(page.locator(".trail b")).toHaveText([cities[0].name, wrong.name, cities[1].name, cities[2].name]);
  await expect(page.locator(".facts a")).toHaveCount(cities[0].learned.length + cities[1].learned.length);
  for (const { fact } of cities.slice(0, 2).flatMap((city) => city.learned)) await expect(page.locator(".facts")).toContainText(fact);
  await expect(page.locator(".rank, .lie, .portrait")).toHaveCount(0);
  await expectPostcards(page, cities.slice(0, 3).map((city) => city.name));
  await page.evaluate(() => { globalThis.navigator.share = async (data) => { globalThis.sent = data.text; }; });
  await page.getByRole("button", { name: "Share", exact: true }).press("Enter");
  const all = await page.evaluate(() => { // hidden parts and the addresses of pictures too
    const body = globalThis.document.body.cloneNode(true);
    body.querySelectorAll("script").forEach((one) => one.remove());
    return (globalThis.document.title + body.innerHTML + globalThis.sent).toLowerCase();
  });
  expect(all).toContain(cities[2].name.toLowerCase());
  const liar = cities.flatMap((city) => city.witnesses).find((one) => one.lie);
  for (const secret of [guilty.name, "thief-", "who lied", liar.role, liar.says, ...cities.slice(3).flatMap((city) => [city.name, "city-" + city.id])]) {
    expect(all).not.toContain(secret.toLowerCase());
  }
  await expectWords(counted, ["opened", "started", "stop2", "stop3", "gaveUp"]);
});

test("a chase can be given up at the first and the last stop, and a best rank stays", async ({ page, counted }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await arrest(page, TITLE);
  const ranks = () => page.evaluate(() => globalThis.localStorage.getItem("ranks"));
  const best = await ranks();
  expect(best).toBe('{"london":3}');
  const cities = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title).cities.map((city) => city.name), TITLE);
  for (const stops of [1, 5]) {
    await page.getByRole("button", { name: "Play again" }).press("Enter");
    counted.length = 0;
    await page.getByRole("button", { name: "Take the case" }).click();
    for (const name of cities.slice(1, stops)) await page.locator(".board li button", { hasText: name }).click();
    await giveUp(page).click();
    await reallyGiveUp(page).press("Enter");
    await expect(trailCold(page)).toBeFocused();
    await expect(page.locator(".postcards li")).toHaveCount(stops + 1); // and nod's
    await expect(page.getByText("Solve a leg of the chase to unlock the facts behind its clues.")).toHaveCount(stops === 1 ? 1 : 0);
    await expect(page.locator(".ending .buttons button")).toHaveText(["Play again", "Next case", "Share"]);
    await expect(page.locator(".ending .cta")).toHaveText("Play again");
    await expectWords(counted, ["started", ...STOPS.slice(0, stops - 1), "gaveUp"]);
    expect(await ranks()).toBe(best);
  }
});

test("a double tap on the answer stays on the ending, and the keyboard works at once", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 320, height: 568 });
  await page.goto("/london");
  const cities = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title).cities.map((city) => city.name), TITLE);
  const again = page.getByRole("button", { name: "Play again" });
  for (const stops of [1, 3]) {
    await page.getByRole("button", { name: "Take the case" }).click();
    for (const name of cities.slice(1, stops)) await page.locator(".board li button", { hasText: name }).click();
    await giveUp(page).click();
    await page.waitForTimeout(500); // until the question takes a tap
    const { x, y, width, height } = await reallyGiveUp(page).boundingBox();
    await page.mouse.dblclick(x + width / 2, y + height / 2); // the second one hits what is under the finger by then
    await expect(trailCold(page)).toBeVisible();
    await expect(page.locator(".postcards li")).toHaveCount(stops + 1); // and nod's
    await page.waitForTimeout(500);
    await again.click();
  }
  await page.getByRole("button", { name: "Take the case" }).click();
  await giveUp(page).click();
  await reallyGiveUp(page).press("Enter");
  await again.evaluate((button) => button.click()); // as the keyboard does it, without waiting
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
});

test("a double tap stays on the ending also when the browser is busy drawing it", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 320, height: 568 });
  await page.goto("/london");
  await page.getByRole("button", { name: "Take the case" }).click();
  await giveUp(page).click();
  await page.waitForTimeout(600);
  await page.evaluate(() => { // the ending is there, and the browser needs a while before it can show it
    new globalThis.MutationObserver((_, watch) => {
      watch.disconnect();
      for (const end = globalThis.performance.now() + 900; globalThis.performance.now() < end;);
    }).observe(globalThis.document.getElementById("app"), { childList: true });
  });
  const { x, y, width, height } = await reallyGiveUp(page).boundingBox();
  await page.mouse.dblclick(x + width / 2, y + height / 2);
  await page.waitForTimeout(300);
  await expect(trailCold(page)).toBeVisible();
});

test("a chase can be given up in the offline game", async ({ page, counted }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(new URL("../../on-the-fly.html", import.meta.url).href + "#london");
  await page.getByRole("button", { name: "Take the case" }).click();
  await giveUp(page).click();
  await reallyGiveUp(page).press("Enter");
  await expect(trailCold(page)).toBeVisible();
  await expectPostcards(page, ["London"]);
  expect(counted).toEqual([]);
});

for (const apple of [false, true]) test(`a phone shares the postcard ${apple ? "alone, as an iPhone would lose it" : "with the link"}, and a cancelled share does nothing`, async ({ page, baseURL }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript((iPhone) => {
    const { navigator, matchMedia } = globalThis;
    delete Object.getPrototypeOf(navigator).standalone;
    if (iPhone) navigator.standalone = false;
    globalThis.matchMedia = (query) => query === "(pointer: coarse)" ? { matches: true } : matchMedia.call(globalThis, query);
    navigator.canShare = ({ files }) => files.length === 1;
    navigator.share = async ({ files, ...words }) => {
      globalThis.sent = [files[0].name, files[0].type, navigator.userActivation?.isActive ?? true];
      globalThis.words = words;
      throw new globalThis.DOMException("", globalThis.refusal);
    };
  }, apple);
  let downloads = 0;
  page.on("download", () => downloads++);
  await page.goto("/lisbon");
  await arrest(page, "The Case of the Silent Nightingale");
  await page.getByRole("button", { name: "Show the others" }).click();
  const button = page.getByRole("button", { name: "Share the postcard from Quebec City" });
  await page.evaluate(() => { globalThis.refusal = "AbortError"; });
  await button.click();
  await expect.poll(() => page.evaluate(() => globalThis.sent)).toEqual(["on-the-fly-quebec-city.jpg", "image/jpeg", true]);
  expect(await page.evaluate(() => globalThis.words)).toEqual(apple ? {} : {
    text: expect.stringMatching(/^A postcard from The Case of the Silent Nightingale\. Can you catch the thief\?\n\nOn the Fly: free detective mysteries/), url: baseURL + "/lisbon",
  });
  await page.evaluate(() => { globalThis.refusal = "NotAllowedError"; });
  const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
  expect(download.suggestedFilename()).toBe("on-the-fly-quebec-city.jpg");
  expect(downloads).toBe(1); // none for the cancelled one
});

for (const width of [320, 390]) test(`a long name next to "Misses the buyer" fits on a ${width} px screen`, async ({ page }) => {
  await page.setViewportSize({ width, height: 800 });
  await page.goto("/london");
  await page.evaluate((title) => {
    const story = globalThis.CASES.find((one) => one.title === title);
    const wrong = story.cities[0].flights.filter((one) => one.to !== story.cities[1].id);
    ["Georgetown", "Hackescher Markt"].forEach((name, i) => Object.assign(wrong[i], { name, hours: 2 * (story.hoursAllowed - 1) }));
  }, TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();
  await expect(page.locator(".board").getByText("Misses the buyer")).toHaveCount(2);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(width);
  // The words stay inside their button and apart from each other
  for (const row of await page.locator(".board li button").all()) {
    const [button, name, cost] = await Promise.all([row, row.locator("b"), row.locator(".cost")].map((one) => one.evaluate((e) => {
      const range = globalThis.document.createRange();
      range.selectNodeContents(e);
      const { left, right, top, bottom } = range.getBoundingClientRect();
      return { left, right, top, bottom, inner: e.getBoundingClientRect().right };
    })));
    expect(name.right <= cost.left || name.bottom <= cost.top).toBe(true); // beside it, or under it
    expect(cost.right).toBeLessThanOrEqual(button.inner);
  }
});

test("a late player misses the buyer and still wins", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  await expect(page.locator(".deadline")).toContainText("The thief meets a buyer on ");
  await page.getByRole("button", { name: "Take the case" }).click();
  await expect(page.locator(".clock .left")).toContainText(/ to the buyer$/);
  let warned = 0;
  for (const [index, city] of cities.entries()) {
    const cards = page.locator(".witness");
    for (const [i, witness] of city.witnesses.entries()) {
      await expect(cards.nth(i).locator("small")).toHaveText(witness.kind === "person" ? "Saw the thief"
        : index === cities.length - 1 ? "Local gossip" : "Knows the way");
      warned += await cards.nth(i).getByText("Misses the buyer").count();
      await cards.nth(i).getByRole("button").click();
    }
    if (index === cities.length - 1) continue;
    const route = page.locator(".board li button", { hasText: cities[index + 1].name });
    warned += await route.getByText("Misses the buyer").count();
    await route.click();
  }
  expect(warned).toBe(1); // only the question or the journey that crosses the line
  await expect(page.locator(".clock .left")).toHaveText(/^\d+ hours left, buyer gone$/);
  await expect(page.locator("#live")).toContainText(/The buyer is gone, but you still have \d+ hours to catch the thief\./);
  const { name } = suspects.find((one) => one.id === thief);
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Case closed" })).toBeVisible();
  await expect(page.getByText("The buyer got away.")).toBeVisible();
  await expect(page.locator(".rank")).toHaveText("Detective To become a sharp detective, get there before the buyer.");
});

test("the best rank of a solved case stays after a reload", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const ranks = () => page.evaluate(() => JSON.parse(globalThis.localStorage.getItem("ranks")));
  await page.goto("/london");
  await arrest(page, TITLE, false);
  await expect(page.locator(".rank")).toHaveCount(0);
  expect(await ranks()).toBeNull();
  await page.getByRole("button", { name: "Play again" }).click();
  await arrest(page, TITLE);
  await expect(page.locator(".rank")).toHaveText("Chief inspector There is no higher rank.");
  await page.getByRole("button", { name: "Play again" }).click();

  // Now with a wrong turn.
  await page.getByRole("button", { name: "Take the case" }).click();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  const wrong = cities[0].flights.find((flight) => flight.to !== cities[1].id);
  await page.locator(".board li button", { hasText: wrong.name }).click();
  await page.getByRole("button", { name: "Pick up the trail" }).click();
  for (const { name } of cities.slice(1)) await page.locator(".board li button", { hasText: name }).click();
  const { name } = suspects.find((one) => one.id === thief);
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  await expect(page.locator(".rank")).toHaveText("Sharp detective To become chief inspector, beat the buyer again and take no wrong turn.");
  expect(await ranks()).toEqual({ london: 3 });

  await page.goto("/mysteries");
  await page.reload();
  await expect(page.locator("h1 + .solved")).toBeVisible();
  const cases = await page.locator(".tiles li").count();
  await expect(page.locator("h1 + .solved")).toHaveText(`1 of ${cases} solved`);
  await expect(page.locator(".tiles .solved")).toHaveText("Solved: Chief inspector");
  await expect(page.locator(".tiles li", { hasText: TITLE }).locator(".solved")).toBeVisible();
});

for (const [what, broken] of [["blocked", null], ["damaged", "not json"], ["odd", '{"london":"x"}'], ["too high", '{"london":9}']]) {
  test(`a case can be solved when the browser's storage is ${what}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.addInitScript((text) => {
      if (text) globalThis.localStorage.setItem("ranks", text);
      else Object.defineProperty(globalThis, "localStorage", { get() { throw new Error("blocked"); } });
    }, broken);
    await page.goto("/london");
    await arrest(page, TITLE);
    await expect(page.locator(".rank b")).toHaveText("Chief inspector");
    await page.evaluate(() => { globalThis.location.hash = "mysteries"; });
    await expect(page.locator(".tiles .solved")).toHaveText("Solved: Chief inspector");
  });
}

const goOn = (page) => page.getByRole("button", { name: "Continue your chase" });
const chaseKept = (page) => page.evaluate(() => globalThis.localStorage.getItem("chase"));

test("a chase goes on after a reload, with its clock, clues and warrant", async ({ page, counted }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await expect(goOn(page)).toHaveCount(0);
  await page.getByRole("button", { name: "Take the case" }).click();
  const { cities, suspects } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  await page.locator(".board li button", { hasText: cities[1].name }).click();
  await page.locator(".witness button").first().click();
  await expect(page.locator(".asked blockquote")).toHaveText(cities[1].witnesses[0].says);
  await page.getByRole("button", { name: "Suspect files" }).click();
  await page.getByRole("radio", { name: suspects[1].name }).check();
  const clock = await page.locator(".clock .now").textContent();

  await page.reload(); // with the suspect files open: the name counts from the moment it is picked
  await expect(page.locator(".kept")).toContainText(`You are at stop 2 of 5, ${cities[1].name}. It is ${clock}.`);
  await expect(page.locator(".deadline")).not.toContainText("It is");
  await goOn(page).click();
  await expect(page.locator(".clock .now")).toHaveText(clock);
  await expect(page.locator("h1")).toContainText(cities[1].name);
  await expect(page.locator(".asked blockquote")).toHaveText(cities[1].witnesses[0].says);
  await expect(page.locator(".warrant b")).toHaveText(suspects[1].name);
  await page.locator(".board li button", { hasText: cities[2].name }).click();
  await expectWords(counted, ["opened", "opened", "started", "stop2", "stop3"]); // one chase

  // Giving up ends it for good.
  await page.getByRole("button", { name: "Give up the chase" }).click();
  await page.locator("dialog").getByRole("button", { name: "Give up the chase" }).press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: "The trail went cold" })).toBeVisible();
  expect(await chaseKept(page)).toBeNull();
  await page.getByRole("button", { name: "Play again" }).press("Enter"); // a click so soon counts as a double tap
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
});

test("a kept chase can be started over, and a new one elsewhere takes its place", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.locator(".witness button").first().click();
  await page.reload();
  await page.getByRole("button", { name: "Start over" }).click();
  await expect(page.locator(".asked")).toHaveCount(0);

  await page.goto("/lisbon"); // looking at another case changes nothing
  await expect(goOn(page)).toHaveCount(0);
  await page.goto("/london");
  await expect(goOn(page)).toBeVisible();
  await page.goto("/lisbon");
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.goto("/london");
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
  await expect(goOn(page)).toHaveCount(0);
});

for (const odd of ["not json", "null", "[]", '{"case":"london","state":{}}']) {
  test(`a case starts afresh when the kept chase is ${odd}`, async ({ page }) => {
    await page.addInitScript((text) => globalThis.localStorage.setItem("chase", text), odd);
    await page.goto("/london");
    await page.getByRole("button", { name: "Take the case" }).click();
    await expect(page.locator(".trail-strip")).toContainText("Stop 1 of 5");
  });
}

test("a result can be shared without naming the thief", async ({ page, baseURL }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript(() => {
    const { navigator } = globalThis;
    Object.defineProperty(navigator, "share", { value: undefined, writable: true });
    Object.defineProperty(navigator, "clipboard", { value: { writeText: async (text) => { globalThis.sent = text; } } });
  });
  await onDay(page, "2027-01-03"); // not a day on which it is the daily mystery, whose result has other words
  await page.goto("/" + HARMONIUM);
  const title = "The Lamplight Harmonium";
  const share = page.getByRole("button", { name: "Share" });
  const link = `${baseURL}/${HARMONIUM}`;

  const thief = await arrest(page, title);
  await share.click();
  await expect(page.getByRole("button", { name: "Link copied" })).toBeVisible();
  const copied = await page.evaluate(() => globalThis.sent);
  expect(copied).toMatch(/^Case closed: I solved The Lamplight Harmonium and caught the buyer too\. My rank: Chief inspector\. Can you match it\?\n\nOn the Fly: free detective mysteries, .*\n\nhttp/);
  expect(copied.endsWith(link)).toBe(true);
  for (const word of thief.split(" ")) expect(copied).not.toContain(word);

  // With the device's own share menu, after a loss.
  await page.evaluate(() => { globalThis.navigator.share = async (data) => { globalThis.sent = data; }; });
  await page.getByRole("button", { name: "Play again" }).click();
  await arrest(page, title, false);
  await share.click();
  expect(await page.evaluate(() => globalThis.sent)).toEqual({
    text: expect.stringMatching(/^The thief in The Lamplight Harmonium got away from me\. Can you catch them\?\n\nOn the Fly: free detective mysteries, /), url: link,
  });
});

test("at a stop, the time bar and the first witness fit, and the next picture is fetched", async ({ page }) => {
  for (const [width, height] of [[390, 844], [600, 900], [1280, 800]]) {
    await page.setViewportSize({ width, height });
    await page.goto("/?case=" + HARMONIUM);
    await expect(freshStart(page)).toBeVisible();
    const next = await page.evaluate((id) => globalThis.CASES.find((one) => one.id === id).cities[1].id, HARMONIUM);
    if (width === 390) {
      const fetched = page.waitForResponse((response) => response.url().endsWith(`/city-${next}.webp`));
      await freshStart(page).click();
      await fetched;
    } else await freshStart(page).click();
    await expect(page.locator(".witness").first()).toBeInViewport({ ratio: 1 });
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(width);
    // Each label is on one line, and either fits its part or is cut off completely.
    const labels = await page.locator(".days span").evaluateAll((spans) => spans.map((span) => {
      const range = globalThis.document.createRange();
      range.selectNodeContents(span.lastChild);
      const lines = [...range.getClientRects()].filter((line) => line.width);
      const box = span.getBoundingClientRect();
      return { text: span.textContent, lines: lines.length, fits: lines[0].right <= box.right, hidden: lines[0].top >= box.bottom - 1 };
    }));
    expect(labels.filter((one) => one.lines !== 1 || !(one.fits || one.hidden))).toEqual([]);
    expect(labels.slice(0, -1).filter((one) => one.hidden)).toEqual([]);
  }
});

test("every route shows its guidebook, on a phone, on a laptop and offline, and an older case plays without one", async ({ page }) => {
  const offline = new URL("../../on-the-fly.html", import.meta.url).href;
  for (const [address, width] of [["/london", 390], ["/london", 1280], [offline, 390]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto(address);
    if (address === offline) {
      await page.getByRole("link", { name: "All mysteries" }).click();
      await page.getByRole("link", { name: TITLE }).click();
    }
    const routes = await page.evaluate((title) => globalThis.Game.board(globalThis.CASES.find((one) => one.title === title), { city: 0 }), TITLE);
    await freshStart(page).click();
    await expect(page.locator(".board li button b")).toHaveText(routes.map(({ name }) => name));
    for (const { name, facts } of routes) {
      await expect(page.getByRole("list", { name: "About " + name }).getByRole("listitem")).toHaveText(facts);
    }
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(width);
  }

  await page.goto("/london");
  await expect(freshStart(page)).toBeVisible();
  const [, right] = await page.evaluate((title) => {
    const { cities } = globalThis.CASES.find((one) => one.title === title);
    for (const flight of cities.flatMap((city) => city.flights)) delete flight.facts;
    cities[0].flights[0].hint = "Known for its bridges";
    return cities.map((city) => city.name);
  }, TITLE);
  await freshStart(page).click();
  await expect(page.locator(".board")).toContainText("Known for its bridges");
  await expect(page.locator(".board .guide")).toHaveCount(0);
  await page.locator(".board li button", { hasText: right }).click();
  await page.getByRole("button", { name: "Skip" }).click();
  await expect(page.locator("[data-screen=city] h1", { hasText: right })).toBeVisible();
});

test("a case ordered on the story page is listed after going back", async ({ page }) => {
  const id = "00000000-0000-4000-8000-000000000001";
  await page.route("**/api/job/*", (route) => route.fulfill({ json: { id, status: "running", place: "mumbai" } }));
  await page.clock.install({ time: QUIET_DAY });
  await page.goto("/mysteries");
  await expect(page.getByRole("heading", { name: "All mysteries" })).toBeVisible();
  // What the browser does when it shows a page from memory. Playwright switches the real thing off.
  await page.evaluate((one) => {
    localStorage.setItem("ordered", JSON.stringify({ [one]: one }));
    globalThis.dispatchEvent(new globalThis.PageTransitionEvent("pageshow", { persisted: true }));
  }, id);
  await page.clock.runFor(6000);
  await expect(page.locator(".yours li")).toContainText("Being written");
});

const send = (page) => page.getByRole("button", { name: "Send nod to work" });

// Nothing here reaches the server. `answer` is what an order gets back, and the orders are counted.
const begins = (page) => page.getByRole("button", { name: /^Where does it start\?/ });
const startPanel = (page) => page.getByRole("dialog");
async function openForOrders(page, answer) {
  const orders = [];
  await page.route("**/api/job", (route) => route.fulfill({ json: { status: "idle", writing: 0, waiting: 0 } }));
  await page.route("**/api/credit", (route) => route.fulfill({ json: { outOfCredit: false } }));
  await page.route("**/api/new", (route) => { orders.push(route.request().postDataJSON()); return route.fulfill({ json: answer }); });
  await page.route("**/api/job/*", (route) => route.fulfill({ json: answer }));
  return orders;
}

test("the order form asks two questions, and its button orders one case, also after a double click", async ({ page }) => {
  const orders = await openForOrders(page, { id: 1, status: "queued", ahead: 0, says: "In the tray." });
  await page.addInitScript(() => { Math.random = () => 0.99; });
  for (const [width, height] of [[320, 640], [1280, 800], [390, 844]]) {
    await page.setViewportSize({ width, height });
    await page.goto("/story");
    await expect(send(page)).toBeEnabled();
    await expect(page.locator("#order").getByRole("group")).toHaveCount(3); // the questions, and the closed part
    await expect(page.locator("#order").getByRole("radio")).toHaveCount(6);
    await expect(page.locator("#order").getByRole("button")).toHaveCount(1);
    await expect(page.getByRole("combobox")).toHaveCount(0);
    if (height > 640) await expect(page.getByText("Choose more")).toBeInViewport({ ratio: 1 });
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(width);
  }
  await page.getByRole("radio", { name: "Family" }).check();
  await page.getByRole("radio", { name: "Yes, an old one" }).check();
  // Both clicks before the answer: after it, the second would hit the next page and take the focus from its heading.
  await send(page).evaluate((button) => { button.click(); button.click(); });
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeFocused();
  await expect(page).toHaveURL(/story\?case=1$/);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);
  // Nobody opened "Choose more", so chance picked the place and the mood.
  expect(orders).toEqual([{ players: "family", place: "mumbai", loot: "any", theft: "real", subject: "any", mood: "noir" }]);
});

// A pretend Turnstile. `says` is what Cloudflare would do with this browser.
const withCheck = async (page, says) => {
  await page.route("**/api/job", (route) => route.fulfill({ json: { status: "idle", writing: 0, waiting: 0, check: "the-site-key" } }));
  await page.route("https://challenges.cloudflare.com/**", (route) => route.fulfill({ contentType: "text/javascript", body: `
    globalThis.turnstile = {
      render: (place, options) => { globalThis.asked = [options.sitekey, options.action]; place.textContent = "Cloudflare"; setTimeout(() => ${says}); return "1"; },
      remove: () => {},
    };` }));
  // The server of the tests has no keys, so its policy does not name Cloudflare. tests/test_server.py checks the real one.
  await page.route("**/story*", async (route) => {
    const answer = await route.fetch();
    const policy = answer.headers()["content-security-policy"].replace("script-src 'self'", "script-src 'self' https://challenges.cloudflare.com");
    return route.fulfill({ response: answer, headers: { ...answer.headers(), "content-security-policy": policy } });
  });
};

test("an order carries Cloudflare's answer, and the check is gone afterwards", async ({ page }) => {
  await openForOrders(page, { id: "1", status: "queued", ahead: 0, says: "In the tray." });
  await withCheck(page, 'options.callback("a person")');
  const sent = [];
  page.on("request", (request) => request.url().endsWith("/api/new") && sent.push(request.headers()["x-person"]));
  await page.goto("/story");
  await expect(send(page)).toBeEnabled();
  expect(await page.evaluate(() => typeof globalThis.turnstile)).toBe("undefined"); // not before an order
  await send(page).click();
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeVisible();
  expect(sent).toEqual(["a person"]);
  expect(await page.evaluate(() => globalThis.asked)).toEqual(["the-site-key", "order"]);
  await expect(page.getByText("Cloudflare", { exact: true })).toHaveCount(0);
});

for (const [why, says, code] of [
  ["for good", 'options["error-callback"]("110200")', "110200"],
  ["three times", '{ for (let i = 0; i < 3; i++) options["error-callback"]("300010"); }', "300010"],
]) {
  test(`when Cloudflare's check fails ${why} nothing is ordered, and the page says so`, async ({ page }) => {
    const orders = await openForOrders(page, { id: "1", status: "queued", ahead: 0 });
    await withCheck(page, says);
    await page.goto("/story");
    await send(page).click();
    await expect(page.locator("#problem")).toContainText(`(code ${code}), so nothing was ordered`);
    await expect(send(page)).toBeEnabled();
    expect(orders).toEqual([]);
  });
}

test("a check that fails once and then asks for a click still leads to an order", async ({ page }) => {
  await openForOrders(page, { id: "1", status: "queued", ahead: 0, says: "In the tray." });
  await withCheck(page, '{ options["error-callback"]("600010"); options["before-interactive-callback"](); place.onclick = () => options.callback("a person"); }');
  await page.goto("/story");
  await send(page).click();
  await expect(page.getByText("confirm here that you are a person")).toBeInViewport();
  await page.getByText("Cloudflare", { exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeVisible();
});

test("a source in a case that nobody has looked at is a link only when it leads to Wikipedia", async ({ page }) => {
  const SAFE = "https://en.wikipedia.org/wiki/Lisbon";
  const urls = [SAFE, "https://wikipedia.org.example.com/", "https://en.wikipedia.org@example.com/", "https://example.com/?https://en.wikipedia.org/"];
  let who = "link";
  await page.route("**/api/cases", async (route) => {
    const cases = await (await route.fetch()).json();
    const one = cases.find(({ id }) => id === SEXTANT);
    one.order = { ...one.order, who };
    one.cities[0].learned = urls.map((url) => ({ fact: "A fact.", url }));
    return route.fulfill({ json: cases });
  });
  for (const [whose, links] of [["link", [SAFE]], ["public", urls]]) {
    who = whose;
    await page.goto("/" + SEXTANT);
    await page.evaluate(() => localStorage.removeItem("chase"));
    await page.reload();
    await page.getByRole("button", { name: "Take the case" }).click();
    const { cities } = await page.evaluate((id) => globalThis.CASES.find((one) => one.id === id), SEXTANT);
    await page.locator(".board li button", { hasText: cities[1].name }).click();
    await giveUp(page).press("Enter");
    await reallyGiveUp(page).press("Enter");
    await expect(page.locator(".facts li")).toHaveCount(urls.length);
    expect(await page.locator(".facts a").evaluateAll((all) => all.map((one) => one.getAttribute("href")))).toEqual(links);
    await expect(page.locator(".facts")).toContainText("Source: wikipedia.org.example.com");
  }
});

// The server's answer to a link that adds a device. `sent` holds what the page asked with.
async function openLinks(page, status, json) {
  const sent = [];
  await page.addInitScript(([code, answer]) => { // a real 403 would be an error in the console
    const real = globalThis.fetch;
    globalThis.fetch = async (path, options) => {
      if (path !== "api/device") return real(path, options);
      await real("api/job", { headers: { "X-Sent": options.body } });
      if (!code) throw new TypeError("Failed to fetch");
      return globalThis.Response.json(answer, { status: code });
    };
  }, [status, json]);
  page.on("request", (request) => {
    expect(request.url()).not.toContain("the-code");
    const body = request.headers()["x-sent"];
    if (body) sent.push(JSON.parse(body));
  });
  return sent;
}
const device = (page) => page.evaluate(() => globalThis.localStorage.getItem("device"));

test("a link adds this browser, leaves the address bar, and every order says which device it is", async ({ page }) => {
  const id = "0b9f3c1e-7a52-4d1b-9c58-2f6a1d3e4b70";
  await openForOrders(page, { id, status: "queued", ahead: 0, says: "In the tray." });
  const sent = await openLinks(page, 200, { added: true });
  const devices = [];
  page.on("request", (request) => {
    const from = request.headers()["x-order-device"];
    if (request.url().endsWith("/api/new")) devices.push(from); else if (!request.url().endsWith("/api/badge")) expect(from).toBeUndefined();
  });
  await page.addInitScript(() => globalThis.localStorage.setItem("pass", "from before"));
  await page.goto("/story");
  await expect(send(page)).toBeEnabled();
  expect(await page.evaluate(() => globalThis.localStorage.getItem("pass"))).toBeNull(); // nobody needs it any more
  await send(page).click();
  await expect(page).toHaveURL(/case=/); // the order is through
  expect(devices).toEqual([""]);

  await page.goto("/story#device=the-code_1");
  await expect(page).toHaveURL(/\/story$/);
  await expect(page.getByText("This browser has the Chief's badge now. Its orders do not count towards the five a day.")).toBeVisible();
  await expect(badge(page)).toBeVisible();
  const mine = await device(page);
  expect(mine).toMatch(/^[0-9a-f]{64}$/);
  expect(sent).toEqual([{ code: "the-code_1", secret: mine }]);
  await page.evaluate(() => { globalThis.location.hash = "device=the-code_2"; }); // pasted while the page is open
  await expect(page).toHaveURL(/\/story$/);
  await expect.poll(() => sent[1]).toEqual({ code: "the-code_2", secret: mine }); // the same browser stays the same device
  await expect(send(page)).toBeEnabled();
  await send(page).click();
  await expect(page).toHaveURL(/case=/);
  expect(devices).toEqual(["", mine]);

  // "Try again" on the list of mysteries orders too. The newest route wins, so the open page never asks without an answer.
  await page.route("**/api/job/*", (route) => route.fulfill({ json: { id, status: "failed", reason: "unfair", players: "any", place: "world", loot: "any", subject: "any", mood: "dry" } }));
  await page.goto("/mysteries");
  await page.getByRole("button", { name: "Try again" }).first().click();
  await expect.poll(() => devices).toEqual(["", mine, mine]);
});

test("a link that was used already says so, and leaves nothing behind", async ({ page }) => {
  await openForOrders(page, {});
  await openLinks(page, 403, { error: "This link was used already, or is too old." });
  await page.goto("/story#device=the-code");
  await expect(page.getByText("This link was used already, or is too old.")).toBeVisible();
  expect(await device(page)).toBeNull();
  await page.evaluate(() => { globalThis.localStorage.setItem("device", "of a device"); });
  await page.goto("/story?again#device=the-code");
  await expect(page.getByText("This link was used already, or is too old.")).toBeVisible();
  expect(await device(page)).toBe("of a device"); // an old link does not remove a device
});

test("an old link that is refused late does not take the secret of the good one after it", async ({ page }) => {
  await openForOrders(page, {});
  await page.addInitScript(() => {
    const real = globalThis.fetch;
    globalThis.fetch = async (path, options) => {
      if (path !== "api/device") return real(path, options);
      const { code, secret } = JSON.parse(options.body);
      if (code === "good") { globalThis.added = secret; return globalThis.Response.json({ added: true }); }
      await new Promise((later) => { setTimeout(later, 300); });
      globalThis.refused = true;
      return globalThis.Response.json({ error: "This link was used already, or is too old." }, { status: 403 });
    };
  });
  await page.goto("/story#device=old");
  await page.evaluate(() => { globalThis.location.hash = "device=good"; });
  await page.waitForFunction(() => globalThis.refused && globalThis.added);
  await page.waitForTimeout(100); // for what the page does with the second answer
  await expect(page.getByText("This browser has the Chief's badge now.")).toBeVisible();
  expect(await device(page)).toBe(await page.evaluate(() => globalThis.added));
});

const badge = (page) => page.getByText("You have the Chief's badge. Your orders do not count towards the five a day, and your plays are not counted.");
const serverSays = (page, answer) => page.route("**/api/badge", (route) => route.fulfill({ json: { badge: answer } }));

test("a browser with the badge sees it on every visit, also when it opens an old link again", async ({ page }) => {
  await openForOrders(page, {});
  await openLinks(page, 403, { error: "This link was used already, or is too old." });
  await serverSays(page, true);
  await page.goto("/story");
  await expect(send(page)).toBeEnabled();
  await expect(badge(page)).toBeHidden(); // no secret, so nobody asked
  await page.evaluate(() => { globalThis.localStorage.setItem("device", "of a device"); });
  const asked = page.waitForRequest("**/api/badge");
  await page.reload();
  expect((await asked).headers()["x-order-device"]).toBe("of a device");
  await expect(badge(page)).toBeInViewport({ ratio: 1 });
  await page.evaluate(() => { globalThis.location.hash = "device=the-code"; });
  await expect(page.getByText("This browser already has the Chief's badge. This link was used already, or is too old.")).toBeVisible();
  await expect(badge(page)).toBeVisible();
});

test("plays are left out only while the server knows the badge", async ({ page, counted }) => {
  const visit = async (answer) => {
    await page.unroute("**/api/badge");
    await serverSays(page, answer);
    const asked = page.waitForResponse("**/api/badge");
    await page.goto("/story");
    await asked;
    if (answer) await expect(badge(page)).toBeVisible(); else await expect.poll(() => page.evaluate(() => globalThis.localStorage.getItem("badge"))).toBeNull();
  };
  const play = async () => {
    await page.goto("/london");
    await page.getByRole("button", { name: "Take the case" }).click();
    await expect(page.locator(".witness").first()).toBeVisible();
  };
  await openForOrders(page, {});
  await page.goto("/story");
  await page.evaluate(() => { globalThis.localStorage.setItem("device", "never accepted"); }); // the connection dropped
  await play();
  await expectWords(counted, ["opened", "started"]);
  await visit(true);
  await page.goto("/london");
  await page.evaluate(() => { globalThis.localStorage.removeItem("chase"); });
  await play();
  await visit(false); // it was removed
  await expectWords(counted, ["opened", "started"]); // nothing new from the badge
  await expect(badge(page)).toBeHidden();
  await page.evaluate(() => { globalThis.localStorage.removeItem("chase"); });
  await play();
  await expectWords(counted, ["opened", "opened", "started", "started"]);
});

test("a new link for a browser that was removed does not wait for the question about its badge", async ({ page }) => {
  await openForOrders(page, {});
  await openLinks(page, 200, { added: true });
  let asked = 0;
  await page.route("**/api/badge", () => { asked++; }); // never answers
  await page.addInitScript(() => { globalThis.localStorage.setItem("device", "removed"); });
  await page.goto("/story#device=the-code");
  await expect(badge(page)).toBeVisible();
  expect(await page.evaluate(() => globalThis.localStorage.getItem("badge"))).toBe("on");
  expect(asked).toBe(0);
});

test("the badge stays as it is while the server cannot be asked", async ({ page }) => {
  await openForOrders(page, {});
  await page.addInitScript(() => { // a request that fails would be an error in the console
    globalThis.localStorage.setItem("device", "of a device");
    globalThis.localStorage.setItem("badge", "on");
    const real = globalThis.fetch;
    globalThis.fetch = (path, options) => path === "api/badge" ? Promise.reject(new TypeError("Failed to fetch")) : real(path, options);
  });
  await page.goto("/story");
  await expect(send(page)).toBeEnabled();
  await expect(badge(page)).toBeVisible();
});

test("a link opened without a connection can be opened again", async ({ page }) => {
  await openForOrders(page, {});
  const sent = await openLinks(page, 0);
  await page.goto("/story#device=the-code");
  await expect(page.getByText("The connection dropped. Open the link again.")).toBeVisible();
  await page.evaluate(() => { globalThis.location.hash = "device=the-code"; });
  await expect.poll(() => sent.length).toBe(2);
  expect(sent[1]).toEqual(sent[0]); // the server may know this browser already
});

test("a browser that saves nothing does not use the link up", async ({ page }) => {
  await openForOrders(page, {});
  const sent = await openLinks(page, 200, { added: true });
  await page.addInitScript(() => { globalThis.Storage.prototype.setItem = () => { throw new Error("full"); }; });
  await page.goto("/story#device=the-code");
  await expect(page.getByText("This browser saves nothing, so it cannot keep the Chief's badge. The link still works in another one.")).toBeVisible();
  expect(sent).toEqual([]);
});

test("a device that is added after the sixth order says how to go on", async ({ page }) => {
  await openForOrders(page, {});
  await openLinks(page, 200, { added: true });
  await page.addInitScript(() => { // a real 429 would be an error in the console
    const real = globalThis.fetch;
    globalThis.fetch = (path, options) => path === "api/new" ? Promise.resolve(globalThis.Response.json({ error: "Five orders a day.", again: 1798426800000 }, { status: 429 })) : real(path, options);
  });
  await page.goto("/story");
  await expect(send(page)).toBeEnabled();
  await send(page).click();
  await expect(page.locator("#intro")).toContainText("Five orders a day.");
  await page.evaluate(() => { globalThis.location.hash = "device=the-code"; });
  await expect(page.getByText("This browser has the Chief's badge now. Reload the page.")).toBeVisible();
  await page.reload();
  await expect(send(page)).toBeEnabled();
});

test("the folded choices open with the keyboard, and once seen they are sent as they stand, also when closed again", async ({ page }) => {
  const orders = await openForOrders(page, { id: 1, status: "queued", ahead: 0, says: "In the tray." });
  await page.addInitScript(() => { Math.random = () => 0.99; });
  await page.goto("/story");
  await expect(send(page)).toBeEnabled();
  await send(page).focus();
  await page.keyboard.press("Tab");
  await expect(page.locator("summary", { hasText: "Choose more" })).toBeFocused();
  await expect(page.locator("summary", { hasText: "Choose more" })).toHaveCSS("outline-style", "solid");
  await page.keyboard.press("Tab");
  await expect(begins(page)).toBeHidden(); // the closed part is no stop on the way
  await page.keyboard.press("Shift+Tab");
  const spots = () => page.evaluate(() => ["#title", "#send", "#order img"].map((one) => {
    const { top, height } = globalThis.document.querySelector(one).getBoundingClientRect();
    return [top + globalThis.scrollY, height];
  }));
  const before = await spots();
  await page.keyboard.press("Enter");
  await expect(begins(page)).toBeVisible();
  expect(await spots()).toEqual(before); // nothing jumps
  await page.keyboard.press("Tab");
  await expect(begins(page)).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Enter");
  await expect(begins(page)).toBeHidden();
  await send(page).click();
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeFocused();
  expect(orders).toEqual([{ players: "any", place: "world", loot: "any", subject: "any", mood: "dry" }]);
});

test("a full queue is said next to the button that was pressed, which can be pressed again", async ({ page }) => {
  await openForOrders(page);
  // An answer of 409 would fail this test, as every failed request does, so the page gets it from here.
  await page.addInitScript(() => {
    const real = globalThis.fetch;
    globalThis.fetch = (path, options) => path === "api/new" ? Promise.resolve(globalThis.Response.json({ error: "nod's queue is full." }, { status: 409 })) : real(path, options);
  });
  await page.goto("/story");
  for (const button of [send(page), send(page)]) {
    await button.click();
    await expect(button.locator("xpath=following-sibling::*[1]")).toHaveText("nod's queue is full.");
    await expect(button).toBeFocused();
  }
});

test("a ready case has a button that copies its link", async ({ page }) => {
  await openForOrders(page, { id: 1, status: "done", title: "The Moonlit Accordion", says: "Done." });
  await page.addInitScript(() => {
    const clipboard = { writeText: async (text) => { if (globalThis.blocked) throw new Error("blocked"); globalThis.copied = text; } };
    Object.defineProperty(globalThis.navigator, "clipboard", { value: clipboard });
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/story?case=1");
  await page.getByRole("button", { name: "Copy link" }).click();
  await expect(page.getByRole("button", { name: "Link copied" })).toBeVisible();
  await expect(page.locator("#copied")).toHaveText("Link copied"); // read out
  const link = new URL("/1", page.url()).href;
  expect(await page.evaluate(() => globalThis.copied)).toBe(link);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);

  await page.evaluate(() => { globalThis.blocked = true; });
  const asked = page.waitForEvent("dialog");
  const click = page.getByRole("button", { name: "Link copied" }).click();
  const dialog = await asked;
  expect(dialog.defaultValue()).toBe(link);
  await dialog.dismiss();
  await click;
});

const ORDERED = "00000000-0000-4000-8000-000000000001";
const OTHER = "00000000-0000-4000-8000-000000000003";
const DONE = "00000000-0000-4000-8000-000000000004";
const CHOICES = { players: "friends", place: "mumbai", loot: "recipe", subject: "food", mood: "noir" };
const READY = { status: "done", title: "The Moonlit Accordion" };
const NEW = "00000000-0000-4000-8000-000000000002";
/** Counts the orders. Each gets the next of the answers, as { status, json }, or no answer at all if there is none. */
async function countOrders(page, ...answers) {
  const orders = [];
  await page.exposeFunction("ordering", (body) => { orders.push(JSON.parse(body)); return answers.shift(); });
  // From inside the page, because every failed request would fail the test.
  await page.addInitScript(() => {
    const real = globalThis.fetch;
    globalThis.fetch = async (path, options) => {
      if (path !== "api/new") return real(path, options);
      const answer = await globalThis.ordering(options.body);
      if (!answer) throw new TypeError("Failed to fetch");
      return globalThis.Response.json(answer.json, { status: answer.status });
    };
  });
  return orders;
}
const ACCEPTED = { status: 202, json: { id: NEW, status: "queued", ahead: 0, ...CHOICES } };
const keptIds = (page) => page.evaluate(() => Object.values(JSON.parse(localStorage.getItem("ordered") || "{}")));
const tryAgain = (where) => where.getByRole("button", { name: /^Try again/ });

/** Two failed cases and a finished one in this browser. A new order is in the queue. */
async function withFailedCases(page) {
  const ids = [OTHER, ORDERED, DONE];
  await page.route("**/api/job/*", (route) => {
    const id = route.request().url().split("/").at(-1);
    return route.fulfill({ json: id === NEW ? ACCEPTED.json : { id, ...CHOICES, ...(id === DONE ? READY : { status: "failed", reason: "unfair" }) } });
  });
  const made = await (await page.request.get("/api/cases")).json();
  await page.route("**/api/case/*", (route) => route.fulfill({ json: { ...made[0], id: DONE, title: READY.title, order: { who: "link" } } }));
  await page.goto("/health");
  await page.evaluate((all) => localStorage.setItem("ordered", JSON.stringify(Object.fromEntries(all.map((id) => [id, id])))), ids);
}

test("a failed case in the list is ordered again with one tap, and the new order takes its place", async ({ page }) => {
  const orders = await countOrders(page, ACCEPTED);
  await withFailedCases(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/mysteries");
  const rows = page.locator(".yours li");
  await expect(rows).toHaveText([/Ready/, /Could not be written/, /Could not be written/]);
  await tryAgain(rows.nth(1)).focus();
  await tryAgain(rows.nth(1)).evaluate((button) => { button.click(); button.click(); }); // a double tap
  await expect(rows).toHaveText([/Ready/, /Next in the queue.*Watch/, /Could not be written/]);
  await expect(page).toHaveURL("/mysteries");
  await expect(rows.nth(1).getByRole("link", { name: "Watch" })).toBeFocused();
  await expect(page.locator("#live")).toHaveText("Ordered again.");
  expect(orders).toEqual([CHOICES]);
  expect(await keptIds(page)).toEqual([OTHER, NEW, DONE]);
  await page.reload();
  await expect(rows).toHaveText([/Ready/, /Next in the queue/, /Could not be written/]);
});

test("a failed case stays, with the reason, until an order is accepted", async ({ page }) => {
  const orders = await countOrders(page,
    { status: 429, json: { error: "Enough.", again: 1798426800000 } },
    { status: 409, json: { error: "nod's queue is full." } },
    { status: 503, json: { error: "nod is out of credit.", outOfCredit: true } },
    undefined, ACCEPTED);
  await withFailedCases(page);
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/mysteries");
  const row = page.locator(".yours li").nth(1);
  await tryAgain(row).focus();
  for (const reason of [/^Enough\. New ones are possible from .+\.$/, "nod's queue is full.", "nod is out of credit.", /may already be writing/]) {
    await page.keyboard.press("Enter");
    await expect(row.locator("p")).toHaveText(reason);
    await expect(page.locator("#live")).toHaveText(reason);
    await expect(tryAgain(row)).toBeFocused();
    expect(await keptIds(page)).toEqual([OTHER, ORDERED, DONE]);
  }
  expect(await row.evaluate((one) => [one.scrollWidth <= one.clientWidth, one.getBoundingClientRect().right <= 320])).toEqual([true, true]);
  await page.keyboard.press("Enter");
  await expect(row).toContainText("Next in the queue");
  expect(orders).toHaveLength(5);
});

test("a failed case that was ordered again in another tab is not ordered twice", async ({ page }) => {
  const orders = await countOrders(page);
  await withFailedCases(page);
  // Only the storage changes here, as if this tab had not heard of it yet.
  const elsewhere = () => page.evaluate((ids) => localStorage.setItem("ordered", JSON.stringify(Object.fromEntries(ids.map((id) => [id, id])))), [NEW]);
  await page.goto("/mysteries");
  await expect(page.locator(".yours li")).toHaveCount(3);
  await elsewhere();
  await tryAgain(page.locator(".yours li").nth(1)).click();
  await expect(page.locator(".yours li")).toHaveText([/Next in the queue/]);

  await withFailedCases(page);
  await page.goto("/story?case=" + ORDERED);
  await expect(tryAgain(page)).toBeVisible();
  await elsewhere();
  await tryAgain(page).click();
  await expect(page).toHaveURL("/mysteries");
  await expect(page.locator(".yours li")).toHaveText([/Next in the queue/]);
  expect(orders).toEqual([]);
});

test("a failed case on the story page is ordered again with one tap", async ({ page }) => {
  const orders = await countOrders(page, { status: 409, json: { error: "nod's queue is full." } }, ACCEPTED);
  await withFailedCases(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/story?case=" + ORDERED);
  await expect(page.locator("#result")).toContainText("unfair after two repairs");
  await tryAgain(page).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#trouble")).toHaveText("nod's queue is full.");
  await expect(tryAgain(page)).toBeFocused();
  expect(await keptIds(page)).toEqual([OTHER, ORDERED, DONE]);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);

  await tryAgain(page).dblclick();
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeFocused();
  await expect(page).toHaveURL("/story?case=" + NEW);
  await expect(tryAgain(page)).toBeHidden();
  expect(orders).toEqual([CHOICES, CHOICES]);
  expect(await keptIds(page)).toEqual([OTHER, NEW, DONE]);
});

test("a slow order says it is being sent, and a lost answer that nod may be writing already", async ({ page }) => {
  await openForOrders(page);
  await page.addInitScript(() => {
    const real = globalThis.fetch;
    globalThis.fetch = (path, options) => path === "api/new" ? new Promise((_, lose) => { globalThis.lose = () => lose(new TypeError("Failed to fetch")); }) : real(path, options);
  });
  await page.goto("/story");
  await send(page).click();
  await expect(page.locator("#sending")).toHaveText("Sending your order.");
  await page.waitForFunction(() => globalThis.lose); // the order leaves a moment after the words
  await page.evaluate(() => globalThis.lose());
  await expect(page.locator("#problem")).toContainText("nod may already be writing your case");
  await expect(page.locator("#sending")).toBeEmpty();
  await expect(send(page)).toBeFocused();
});

test("an order refused for the day leads to a finished case", async ({ page }) => {
  await openForOrders(page);
  await page.addInitScript(() => {
    const real = globalThis.fetch;
    globalThis.fetch = (path, options) => path === "api/new" ? Promise.resolve(globalThis.Response.json({ error: "Enough.", again: 1798426800000 }, { status: 429 })) : real(path, options);
  });
  await page.goto("/story");
  await send(page).click();
  await expect(page.getByRole("link", { name: "Play a finished case" })).toBeFocused();
  await expect(page.locator("#intro")).toHaveText(/^Enough\. New ones are possible from /); // the server says whose limit it was
});

test("an old case without a remark does not show an empty one", async ({ page }) => {
  await openForOrders(page, { id: 1, status: "done", title: "The Moonlit Accordion" });
  await page.goto("/story?case=1");
  await expect(page.getByRole("link", { name: "Take the case" })).toBeVisible();
  await expect(page.getByText("Flynn says:")).toBeHidden();
});

test("when the day's cases are used up, the story page says until when and offers a finished one", async ({ page }) => {
  const again = new Date(2026, 11, 28, 1).getTime();
  await page.route("**/api/job", (route) => route.fulfill({ json: { status: "idle", writing: 0, waiting: 0, again } }));
  await page.route("**/api/credit", (route) => route.fulfill({ json: { outOfCredit: false } }));
  await page.goto("/story");
  await expect(page.locator("#intro")).toContainText(/possible from 0?1:00/);
  await expect(send(page)).toBeDisabled();
  await expect(page.getByRole("link", { name: "Play a finished case" })).toBeVisible();

  await page.unroute("**/api/credit");
  await page.route("**/api/credit", (route) => route.fulfill({ json: { outOfCredit: true } }));
  await page.reload();
  await expect(page.locator("#intro")).toContainText("out of credit");
  await expect(send(page)).toBeDisabled();
});

const play = (page) => page.getByRole("link", { name: /^Play the .+ case$/ });

test("the home page shows one city after another, and the button plays the one on screen", async ({ page }) => {
  const cities = new Set();
  page.on("request", (request) => /(sunset|night|city)-/.test(request.url()) && cities.add(request.url().split("/").at(-1)));
  await page.clock.install({ time: QUIET_DAY });
  await page.goto("/", { waitUntil: "networkidle" });
  await expect(play(page)).toHaveText("Play the Berlin case");
  expect([...cities].sort()).toEqual(["sunset-berlin.webp", "sunset-mumbai.webp"]); // this one and the next, not all of them
  await page.clock.runFor(4100);
  await expect(play(page)).toHaveText("Play the Mumbai case");

  // It holds still in a hidden tab.
  const hide = (hidden) => page.evaluate((value) => Object.defineProperty(globalThis.document, "hidden", { value, configurable: true }), hidden);
  await hide(true);
  await page.clock.runFor(9000);
  await expect(play(page)).toHaveText("Play the Mumbai case");
  await hide(false);

  // It holds still for someone about to press the button.
  await play(page).focus();
  await page.clock.runFor(9000);
  await expect(play(page)).toHaveText("Play the Mumbai case");
  await page.getByRole("button", { name: "Show the next place" }).click();
  await expect(play(page)).toHaveText("Play the San Francisco case");
  await expect(page.locator(".hero .tag")).toHaveText("The Salt Meadow Gouache");
  await page.locator("h1").focus();
  await page.mouse.move(0, 0);
  await page.clock.runFor(9000);
  await expect(play(page)).toHaveText("Play the San Francisco case"); // pressing it also stops the changing

  await play(page).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The Salt Meadow Gouache");
  await page.goBack();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
});

test("while a city picture loads, the home page shows it blurred", async ({ page }) => {
  let arrive;
  const arrived = new Promise((ready) => { arrive = ready; });
  await page.route(/(sunset|night)-/, async (route) => { await arrived; await route.fallback(); });
  await page.goto("/", { waitUntil: "domcontentloaded" });
  const view = page.locator(".hero .on.sunset");
  await expect(view).toBeVisible();
  expect(await view.locator("img").evaluate((img) => img.naturalWidth)).toBe(0); // still on its way
  const all = await page.locator(".city .picture").evaluateAll((views) => Promise.all(views.map(async (one) => {
    const small = globalThis.document.createElement("img");
    small.src = globalThis.getComputedStyle(one).backgroundImage.match(/^url\("(data:[^"]+)"\)$/)?.[1];
    await small.decode();
    return small.naturalWidth + " " + small.src;
  })));
  expect(all).toHaveLength(20); // six cities by sunset and by night, and eight with one picture for both modes
  expect(new Set(all).size).toBe(20); // each has its own
  expect(all.filter((one) => !/^[23]0 /.test(one))).toEqual([]);
  arrive();
  await expect.poll(() => view.locator("img").evaluate((img) => img.naturalWidth)).toBeGreaterThan(20);
});

test("the home page has one main button and a quieter one, and nothing moves when the server answers", async ({ page }) => {
  let answer;
  let asked;
  await page.route("**/api/cases", async (route) => { await asked; return route.continue(); });
  for (const [width, height] of [[390, 844], [1280, 800]]) {
    asked = new Promise((resolve) => { answer = resolve; });
    await page.setViewportSize({ width, height });
    await page.goto("/");
    const order = page.getByRole("link", { name: "Have nod write yours" });
    const spots = () => Promise.all([play(page), order].map((one) => one.boundingBox()));
    const before = await spots();
    await expect(play(page)).toHaveText("Play the Berlin case"); // and not first a built-in one
    await expect(page.locator(".hero .tag")).toBeHidden();
    answer();
    await casesAreHere(page);
    await expect(page.locator(".hero .tag")).toHaveText("The Pneumatic Owl Affair");
    await expect(play(page)).toHaveText("Play the Berlin case");
    expect(await spots()).toEqual(before);
    for (const one of [play(page), order]) await expect(one).toBeInViewport({ ratio: 1 });
    await expect(order).toHaveCSS("background-color", "rgba(0, 0, 0, 0)");
    await expect(page.locator(".pitch .ways a")).toHaveCount(2); // nothing else competes
    await expect(page.locator(".pitch > p a")).toHaveText(["Watch the tour", "Today's mystery"]); // two quiet lines below them
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(width);
  }
  await page.getByRole("link", { name: "Have nod write yours" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Have nod write a case" })).toBeVisible();
});

test("without the server the home page does not offer to order", async ({ page }) => {
  await page.addInitScript(() => { globalThis.fetch = () => Promise.reject(new TypeError("Failed to fetch")); });
  await page.goto("/");
  await expect(page.getByRole("link", { name: /Have nod write/ })).toHaveCount(0);
  await expect(play(page)).toHaveText("Play the Lisbon case"); // the one that is built in
});

// One ordered case whose state the test changes. Nothing reaches the server's queue.
async function orderedCase(page, status) {
  const job = { id: ORDERED, status, ...CHOICES, asked: 0 };
  const made = await (await page.request.get("/api/cases")).json();
  await page.route("**/api/job/*", (route) => { job.asked += 1; return route.fulfill({ json: job }); });
  await page.route("**/api/case/*", (route) => route.fulfill({ json: { ...made[0], id: ORDERED, title: "The Moonlit Accordion", order: { who: "link" } } }));
  await page.addInitScript(([id, version]) => {
    localStorage.setItem("ordered", JSON.stringify({ [id]: id }));
    localStorage.release ??= version;
  }, [ORDERED, NEWEST().version]);
  await page.clock.install({ time: QUIET_DAY });
  return job;
}
const NEWEST = () => JSON.parse(readFileSync(new URL("../../game/game.js", import.meta.url), "utf8").match(/const WHATS_NEW = (\[[\s\S]*?\n {2}\]);/)[1])[0];
const bar = (page) => page.getByRole("region", { name: "News", exact: true });

test("a case that gets ready is announced on how it works until it is closed", async ({ page }) => {
  const job = await orderedCase(page, "running");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/how"); // a long page, so it can show that the text does not jump
  await expect(page.getByRole("heading", { level: 1, name: "How it works" })).toBeVisible();
  await expect(bar(page)).toBeHidden();
  await page.locator(".tiles li").first().evaluate((node) => node.scrollIntoView());
  const spot = () => page.locator(".tiles li").first().evaluate((node) => Math.round(node.getBoundingClientRect().top));
  const before = await spot();
  Object.assign(job, READY);
  await page.clock.runFor(6000);
  await expect(bar(page)).toContainText("Your case is ready: The Moonlit Accordion");
  await expect(page.locator("#live")).toHaveText("Your case is ready: The Moonlit Accordion");
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused(); // where it was
  await page.clock.runFor(100);
  expect(Math.abs(await spot() - before)).toBeLessThanOrEqual(1); // WebKit scrolls by whole pixels
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);

  // At the top of the page it takes its own space, and nothing is asked any more.
  await page.evaluate(() => globalThis.scrollTo(0, 0));
  const [news, app] = [await bar(page).boundingBox(), await page.locator("#app").boundingBox()];
  expect(Math.abs(news.y + news.height - app.y)).toBeLessThan(1);
  const { asked } = job;
  await page.clock.runFor(30_000);
  expect(job.asked).toBe(asked);

  // The next page keeps the bar, but does not read it out again.
  await page.evaluate(() => { globalThis.location.hash = "lisbon"; });
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
  await expect(bar(page)).toBeVisible();
  await expect(page.locator("#live")).toBeEmpty();

  await bar(page).getByRole("button", { name: "Close" }).focus();
  await page.keyboard.press("Enter");
  await expect(bar(page)).toBeHidden();
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
  await page.reload();
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
  await expect(bar(page)).toBeHidden();
});

test("a case ordered in another tab is announced in this one", async ({ page, context }) => {
  await page.route("**/api/job/*", (route) => route.fulfill({ json: { id: ORDERED, ...CHOICES, status: "failed" } }));
  await page.goto("/");
  await expect(play(page)).toBeVisible();
  const other = await context.newPage();
  await other.goto("/story");
  await other.evaluate((id) => {
    localStorage.setItem("waiting-" + id, "1");
    localStorage.setItem("ordered", JSON.stringify({ [id]: id }));
  }, ORDERED);
  await expect(bar(page)).toContainText("Your case could not be written");
});

test("an ending seen on the story page is not announced again, also when it came while the tab was hidden", async ({ page }) => {
  const job = await orderedCase(page, "running");
  await page.goto("/story?case=" + ORDERED);
  await page.evaluate((id) => {
    localStorage.setItem("waiting-" + id, "1");
    Object.defineProperty(globalThis.document, "hidden", { value: true, configurable: true });
  }, ORDERED);
  const waiting = () => page.evaluate((id) => localStorage.getItem("waiting-" + id), ORDERED);
  Object.assign(job, { status: "failed" });
  await page.clock.runFor(4000);
  await expect(page.getByText("No case this time")).toBeVisible();
  expect(await waiting()).toBe("1");
  await page.evaluate(() => {
    delete globalThis.document.hidden;
    globalThis.document.dispatchEvent(new Event("visibilitychange"));
  });
  expect(await waiting()).toBeNull();
});

test("a case that got ready while the player was away is announced until it is opened", async ({ page }) => {
  const job = await orderedCase(page, "queued");
  await page.goto("/");
  await expect(play(page)).toBeVisible();
  Object.assign(job, READY);
  await page.goto("/health"); // away. A reload right after a change of page breaks WebKit now and then
  await page.goto("/mysteries");
  await expect(page.locator(".yours li")).toContainText("Ready");
  await expect(page.locator("#live")).toHaveText("Your case is ready: The Moonlit Accordion");
  await expect(bar(page)).toBeHidden(); // the list says it already
  await page.getByRole("link", { name: "On the Fly" }).click();
  await bar(page).getByRole("link", { name: "Play" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: "The Moonlit Accordion" })).toBeVisible();
  await expect(bar(page)).toBeHidden();
  await page.goto("/health");
  await page.goto("/");
  await expect(play(page)).toBeVisible();
  await expect(bar(page)).toBeHidden();
});

test("a case that was finished before is not announced, and nothing more is asked", async ({ page }) => {
  const job = await orderedCase(page, "running");
  Object.assign(job, READY);
  await page.goto("/");
  await expect(play(page)).toBeVisible();
  expect(job.asked).toBe(1); // once, for the list
  await page.clock.runFor(30_000);
  await expect(bar(page)).toBeHidden();
  expect(job.asked).toBe(1);
});

test("the news waits for the end of a chase", async ({ page, counted }) => {
  const job = await orderedCase(page, "running");
  // Flynn's notes speak in the same place, so this player has seen them.
  await page.addInitScript(() => localStorage.setItem("tour", '["ask","go","files","warrant","clock"]'));
  await page.goto("/lisbon");
  await page.getByRole("button", { name: "Take the case" }).click();
  Object.assign(job, READY);
  await page.clock.runFor(6000);
  await expect(page.locator("[data-screen=city]")).toBeVisible();
  await expect.poll(() => job.asked).toBeGreaterThan(1);
  const lisbon = await page.evaluate(() => globalThis.CASES.find((one) => one.id === "lisbon" || one.cities[0].id === "lisbon"));
  // Wrong turns until the time is up.
  const seen = new Set();
  for (const city of lisbon.cities) {
    for (const flight of [...city.flights].sort((a) => (a.to === lisbon.cities[lisbon.cities.indexOf(city) + 1]?.id ? 1 : -1))) {
      if (await page.locator("[data-screen=end]").count()) break;
      await page.locator(".board li button", { hasText: flight.name }).click();
      await expect(page.locator("[data-screen=travel]")).toBeVisible();
      await expect(bar(page)).toBeHidden();
      await page.getByRole("button", { name: "Skip" }).click();
      seen.add(await page.evaluate(() => globalThis.document.body.dataset.screen));
      if (await page.locator("[data-screen=end]").count()) break;
      await expect(bar(page)).toBeHidden();
      await expect(page.locator("#live")).toBeEmpty();
      if (await page.locator("[data-screen=wrong]").count()) await page.getByRole("button", { name: "Pick up the trail" }).click();
    }
  }
  expect([...seen].sort()).toEqual(["city", "end", "wrong"]);
  await expect(bar(page)).toContainText("Your case is ready");
  await expect(page.locator("#live")).toContainText("Your case is ready");
  await expect(page.getByRole("heading", { level: 1, name: "Out of time" })).toBeFocused();
  await expect.poll(() => counted.map((one) => one.what)).toEqual(["opened", "started", "stop2", "stop3", "timeout"]);
});

const stored = (page, key) => page.evaluate((name) => localStorage.getItem(name), key);
const openWith = async (page, storage, path = "/") => { // as someone who has been here before
  await page.goto("/health");
  await page.evaluate((all) => Object.entries(all).forEach(([key, value]) => localStorage.setItem(key, value)), storage);
  await page.goto(path);
  await casesAreHere(page);
};

test("a player who comes back is told about a new release once, until it is closed", async ({ page }, { project }) => {
  await openWith(page, { release: "0.1.0" });
  await expect(bar(page).locator("p")).toHaveText("New release: " + NEWEST().name);
  await expect(page.locator("#live")).toHaveText("New release: " + NEWEST().name);
  for (const [mode, width] of [["light", 1280], ["dark", 390]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-release-${mode}-${width}.png` });
  }
  await bar(page).getByRole("button", { name: "Close" }).click();
  await expect(bar(page)).toBeHidden();
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
  expect(await stored(page, "release")).toBe(NEWEST().version);
  await page.goto("/health");
  await page.goto("/");
  await casesAreHere(page);
  await expect(bar(page)).toBeHidden();
});

test("the news of a release leads to What's new, and opening that page is enough", async ({ page }) => {
  await openWith(page, { ranks: "{}" }); // played before the game remembered releases
  await bar(page).getByRole("link", { name: "See what's new" }).click();
  await expect(page).toHaveURL("/whats-new");
  await expect(bar(page)).toBeHidden();
  await page.getByRole("link", { name: "On the Fly" }).click();
  await expect(play(page)).toBeVisible();
  await expect(bar(page)).toBeHidden();
});

test("a first visit gets no news of a release, and neither does a browser that knows a newer one", async ({ page }) => {
  await page.goto("/");
  await casesAreHere(page);
  await expect(bar(page)).toBeHidden();
  expect(await stored(page, "release")).toBe(NEWEST().version);
  await openWith(page, { release: "99.0.0" }); // an old copy of the page, or the site went back a version
  await expect(bar(page)).toBeHidden();
  expect(await stored(page, "release")).toBe("99.0.0");
});

test("a finished case comes before the news of a release, and a chase before both", async ({ page }) => {
  const job = await orderedCase(page, "running");
  await openWith(page, { release: "0.1.0" }, "/lisbon");
  await expect(bar(page)).toContainText("New release");
  await page.getByRole("button", { name: "Take the case" }).click();
  await expect(page.locator("[data-screen=city]")).toBeVisible();
  await expect(bar(page)).toBeHidden();
  await page.goto("/health");
  await page.goto("/");
  await expect(bar(page)).toContainText("New release");
  Object.assign(job, READY);
  await page.clock.runFor(6000);
  await expect(bar(page)).toContainText("Your case is ready");
  await bar(page).getByRole("button", { name: "Close" }).click();
  await expect(bar(page)).toContainText("New release");
});

test("the news stays in view for someone who reads further down", async ({ page }) => {
  const job = await orderedCase(page, "running");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/how");
  await casesAreHere(page);
  await page.evaluate(() => globalThis.scrollTo(0, 900));
  Object.assign(job, READY);
  await page.clock.runFor(6000);
  await expect(bar(page)).toContainText("Your case is ready");
  await expect(bar(page)).toBeInViewport({ ratio: 1 });
  expect((await bar(page).boundingBox()).y).toBe(0);
});

test("a failed case on the news bar is ordered again with one tap", async ({ page }) => {
  const orders = await countOrders(page, { status: 409, json: { error: "nod's queue is full." } }, ACCEPTED);
  await withFailedCases(page);
  await page.evaluate(([id, version]) => {
    localStorage.setItem("waiting-" + id, "1");
    localStorage.setItem("release", version);
  }, [ORDERED, NEWEST().version]);
  await page.goto("/");
  await expect(bar(page)).toContainText("Your case could not be written");
  await expect(page.locator("#live")).toHaveText("Your case could not be written");
  await tryAgain(bar(page)).click();
  await expect(bar(page)).toContainText("nod's queue is full.");
  await tryAgain(bar(page)).click();
  await expect(page).toHaveURL("/story?case=" + NEW);
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeFocused();
  expect(orders).toEqual([CHOICES, CHOICES]);
  expect(await keptIds(page)).toEqual([OTHER, NEW, DONE]);
  await page.goto("/");
  await expect(play(page)).toBeVisible();
  await expect(bar(page)).toBeHidden();
});

const openChoices = async (page, width = 320, height = 640) => {
  const orders = await openForOrders(page, { id: 1, status: "queued", ahead: 0, says: "In the tray." });
  await page.setViewportSize({ width, height });
  await page.goto("/story");
  await expect(send(page)).toBeEnabled();
  const loaded = page.waitForResponse("**/api/starts");
  await page.getByText("Choose more").click();
  await loaded;
  return orders;
};
const orderIt = async (page) => {
  await send(page).click();
  await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeFocused();
};
const PLAIN = { players: "any", place: "world", loot: "any", subject: "any", mood: "dry" };

test("a city is found by typing, and then the chase can stay in its continent or in the city", async ({ page }) => {
  const orders = await openChoices(page);
  await expect(begins(page)).toHaveAccessibleName("Where does it start? Anywhere nod picks the city Change");
  await expect(page.getByRole("group", { name: "And where does it go?" })).toBeHidden();
  await begins(page).click();
  await expect(page.getByRole("heading", { name: "Where does it start?", level: 2 }).last()).toBeFocused(); // not the search, or a phone covers the panel with its keyboard
  const find = startPanel(page).getByRole("searchbox");
  const rows = startPanel(page).locator(".row");
  expect(await find.evaluate((one) => parseFloat(globalThis.getComputedStyle(one).fontSize))).toBeGreaterThanOrEqual(16); // or an iPhone zooms in
  for (const [typed, found] of [
    ["yaounde", ["YaoundéCameroon"]], ["NUKU’A", ["Nuku'alofaTonga"]], ["nukualofa", ["Nuku'alofaTonga"]], ["bombay", ["Only through Mumbai"]],
    ["janeiro", ["Rio de JaneiroBrazil"]], ["atlantis", []],
  ]) {
    await find.fill(typed);
    await expect(rows).toHaveText(found);
  }
  await expect(startPanel(page).getByRole("status")).toHaveText("Our bureau has no branch there yet. Flynn blames the budget. Try its country.");
  await find.fill("holland");
  await expect(rows.first()).toContainText("Netherlands");
  await find.fill("europe");
  await expect(rows).toHaveText(["Anywhere in Europenod picks the city"]);
  await find.fill("berlin");
  await expect(startPanel(page).getByRole("status")).toHaveText("1 city");
  await rows.filter({ hasText: "Germany" }).click();
  await expect(startPanel(page)).toBeHidden();
  await expect(begins(page)).toBeFocused();
  await expect(begins(page)).toContainText("BerlinGermany");
  const way = (name) => page.getByRole("radio", { name });
  await expect(way("Around the world")).toBeChecked();
  await page.getByRole("radio", { name: "Yes, an old one" }).check();
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(320);
  await way("Only in Europe").check();
  await orderIt(page);
  expect(orders).toEqual([{ ...PLAIN, place: "europe", start: "Berlin", theft: "real" }]);
});

test("a chase that stays inside Berlin has no first city", async ({ page }) => {
  const orders = await openChoices(page);
  await begins(page).click();
  await startPanel(page).getByRole("searchbox").fill("berl");
  await page.keyboard.press("Enter"); // to the first answer
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(begins(page)).toContainText("BerlinGermany");
  await page.getByRole("radio", { name: "Only through Berlin" }).check();
  await orderIt(page);
  expect(orders).toEqual([{ ...PLAIN, place: "berlin" }]);
});

test("the panel leads from a continent to its cities and back, and works with the keyboard", async ({ page }) => {
  const orders = await openChoices(page);
  await begins(page).focus();
  await page.keyboard.press("Enter");
  const africa = startPanel(page).getByRole("button", { name: /^Africa \d+ cities$/ });
  await africa.focus();
  await page.keyboard.press("Enter");
  await expect(startPanel(page).getByRole("heading", { name: "Africa", exact: true })).toBeFocused();
  await expect(startPanel(page).getByRole("searchbox")).toBeHidden();
  await expect(startPanel(page).getByRole("heading", { level: 3 }).first()).toHaveText("Algeria");
  for (const one of await startPanel(page).getByRole("button").all()) expect((await one.boundingBox()).height).toBeGreaterThanOrEqual(44);
  expect(await startPanel(page).locator(".pick-body").evaluate((one) => one.scrollWidth - one.clientWidth)).toBe(0);
  await startPanel(page).getByRole("button", { name: "Back" }).click();
  await expect(africa).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(begins(page)).toBeFocused();
  await expect(begins(page)).toContainText("Anywhere"); // closing changes nothing
  await begins(page).click();
  await africa.click();
  await startPanel(page).getByRole("button", { name: /^Anywhere in Africa/ }).click();
  await expect(begins(page)).toContainText("Anywhere in Africa");
  await expect(page.getByRole("group", { name: "And where does it go?" })).toBeHidden();
  await begins(page).click();
  await africa.click();
  await startPanel(page).getByRole("button", { name: "Algiers" }).click();
  await expect(page.getByRole("radio", { name: "Only in Africa" })).toBeChecked(); // it was asked for before
  await begins(page).click();
  await startPanel(page).getByRole("button", { name: "Kyoto" }).click();
  await expect(page.getByRole("radio", { name: "Around the world" })).toBeChecked(); // Kyoto is not in Africa
  await orderIt(page);
  expect(orders).toEqual([{ ...PLAIN, start: "Kyoto" }]);
});

test("the twelve well known cities have their pictures, on a phone and on a laptop", async ({ page }) => {
  await openChoices(page, 390, 844);
  await begins(page).click();
  const pictures = startPanel(page).locator(".sights img");
  await expect(pictures).toHaveCount(12);
  for (const one of await pictures.all()) await expect.poll(() => one.evaluate((img) => img.naturalWidth)).toBeGreaterThan(0);
  await startPanel(page).getByRole("button", { name: "Paris" }).click();
  await page.setViewportSize({ width: 1280, height: 800 });
  expect((await begins(page).boundingBox()).height).toBeLessThan(90); // the large picture of the page has a rule of its own
});

test("Berlin among the well known cities starts a chase around the world, and Mumbai one that stays there", async ({ page }) => {
  const orders = await openChoices(page);
  const sight = (name) => startPanel(page).locator(".sights").getByRole("button", { name });
  await begins(page).click();
  await sight("Berlin").click();
  await expect(page.getByRole("radio", { name: "Around the world" })).toBeChecked();
  await begins(page).click();
  await sight("Mumbai").click();
  await expect(begins(page)).toContainText("The whole chase stays there");
  await expect(page.getByRole("group", { name: "And where does it go?" })).toBeHidden();
  await orderIt(page);
  expect(orders).toEqual([{ ...PLAIN, place: "mumbai" }]);
});

test("without the list of cities a story can still be ordered, and stay in one part of the world", async ({ page }) => {
  await page.route("**/api/starts", (route) => route.fulfill({ body: "not JSON" }));
  const orders = await openChoices(page);
  await begins(page).click();
  await expect(startPanel(page).getByRole("searchbox")).toBeHidden();
  await expect(startPanel(page).locator(".row")).toHaveText(["Anywherenod picks the city", "Africa", "Asia", "Europe", "North America", "Oceania", "South America", "The Mediterranean", "Berlin", "Mumbai"]);
  await startPanel(page).getByRole("button", { name: "The Mediterranean" }).click();
  await expect(begins(page)).toContainText("Anywhere around the Mediterranean");
  await orderIt(page);
  expect(orders).toEqual([{ ...PLAIN, place: "mediterranean" }]);
});

const filters = (page) => ({
  search: page.getByRole("searchbox", { name: "Search" }), where: page.getByRole("combobox", { name: "Where?" }),
  unsolved: page.getByRole("button", { name: "Not solved yet" }), found: page.locator(".found"),
  all: page.getByRole("button", { name: "Show all mysteries" }), titles: page.locator(".tiles li:visible h3"),
});

test("search, place and not solved yet narrow the list, alone and together, and stay after a visit to a case", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("ranks", '{"9314053b-211d-4f26-899f-dc2f4efa663a":2}')); // The Pneumatic Owl Affair
  await page.goto("/mysteries");
  const { search, where, unsolved, found, all, titles } = filters(page);
  await expect(found).toHaveText(/^\d+ mysteries$/);
  const count = await page.locator(".tiles li").count();
  await expect(found).toHaveText(count + " mysteries");
  await expect(found).toHaveRole("status");

  for (const typed of ["krakow", "KRAKÓW", "  metronome velvet "]) {
    await search.fill(typed);
    await expect(titles).toHaveText(["The Velvet Metronome"]);
    await expect(found).toHaveText(`1 of ${count} mysteries`);
  }
  await search.fill("");
  await expect(titles).toHaveCount(count);
  await expect(page.locator(".shelf:visible")).not.toHaveCount(0);

  // Only places on the list, as the cards name them.
  expect(await where.evaluate((select) => [...select.children].map((one) => one.label + [...one.children].map((city) => " " + city.label).join("")))).toEqual([
    "All places", "Deep space", "The inner planets", "Worldwide", "Continents and seas Africa Asia Europe North America Oceania South America The Mediterranean", "Cities Berlin Mumbai Thane"]);
  await where.selectOption("Worldwide");
  await expect(page.locator(".tiles li:visible p:not(.solved, .lies)")).toHaveText(Array(await titles.count()).fill(/^Five days around the world, from /));
  await where.selectOption("Mumbai");
  const inMumbai = (await (await page.request.get("/api/cases")).json()).filter((one) => one.order?.place === "mumbai").length;
  await expect(found).toHaveText(`${inMumbai} of ${count} mysteries, Mumbai`);
  await where.selectOption("Berlin");
  await expect(found).toHaveText(`8 of ${count} mysteries, Berlin`);
  await expect(titles).toHaveCount(8);
  await search.fill("affair");
  await expect(titles).toHaveCount(2);
  await expect(unsolved).toHaveAttribute("aria-pressed", "false");
  await unsolved.focus();
  await page.keyboard.press("Space");
  await expect(unsolved).toHaveAttribute("aria-pressed", "true");
  await expect(titles).toHaveText(["The Gramophone Lark Affair"]);
  await expect(page).toHaveURL("/mysteries");

  await page.getByRole("link", { name: /Gramophone/ }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The Gramophone Lark Affair");
  await page.goBack();
  await expect(titles).toHaveText(["The Gramophone Lark Affair"]);
  await expect(search).toHaveValue("affair");
  await expect(where).toHaveValue("Berlin");
  await expect(unsolved).toHaveAttribute("aria-pressed", "true");
  expect(await page.evaluate(() => Object.keys(localStorage))).toEqual(["ranks"]);

  await search.fill("nothing like this");
  await expect(titles).toHaveCount(0);
  await expect(found).toHaveText("No mystery fits that."); // with everything solved, no thief is pleased
  await unsolved.click();
  await expect(found).toHaveText("No mystery fits that. The thief would be pleased.");
  await all.focus();
  await page.keyboard.press("Enter");
  await expect(titles).toHaveCount(count);
  await expect(found).toBeFocused();
  await expect(all).toBeHidden();
  await expect(search).toHaveValue("");
  await expect(where).toHaveValue("");
  await expect(unsolved).toHaveAttribute("aria-pressed", "false");
});

const shelfOf = (page, name) => page.locator(".shelf", { has: page.getByRole("heading", { level: 2, name, exact: true }) }).locator("h3");

test("all mysteries stand on shelves, best first, and a search or a filter shows one list", async ({ page }) => {
  await page.goto("/mysteries");
  const { search, where, all, titles } = filters(page);
  const names = page.locator(".shelf h2");
  await expect(names).toHaveText(["Start here", "Inspired by real thefts", "One day in Mumbai", "Odd things to steal", "One day in Berlin", "The missing orchestra", "Jewels and paintings", "Nowhere on Earth", "Explore more mysteries"]);
  await expect(shelfOf(page, "Start here")).toHaveText([TITLE, "The Case of the Silent Nightingale", "The Velvet Metronome"]);
  await expect(shelfOf(page, "Inspired by real thefts")).toHaveCount(5);
  await expect(shelfOf(page, "One day in Mumbai")).toHaveText(["The Lamplight Harmonium", "The Ninefold Tanpura Affair", "The Thirteenth Chutney", "The Monsoon Barometer", "The Lantern Over Sion Lane", "The Brass Ghost of Ballard Pier", "The First Whistle to Thane", "The Case of the Chowpatty Sitar Bell", "The Case of the Dadar Shed Ticket Punch", "The Case of the Sealed Kulfi Recipe", "The Case of the Amber Lantern Tear"]);
  await expect(shelfOf(page, "One day in Berlin")).toHaveText(["The Case of the Marzipan Ledger", "The Tin Cuckoo Caper", "The Gramophone Lark Affair", "The Case of the Pallasstrasse Glockenspiel", "The Case of the Spreewald Moonbrooch", "The Case of the Gaslit Heron Study", "The Case of the Kreuzberg Cinnamon Dumpling Recipe"]);

  const fits = page.getByRole("heading", { level: 2, name: "What fits" });
  await expect(fits).toBeHidden();
  await where.selectOption("Berlin");
  await expect(fits).toBeVisible();
  await expect(page.locator(".shelf:visible")).toHaveCount(0);
  await expect(titles).toHaveText(["The Case of the Marzipan Ledger", "The Tin Cuckoo Caper", "The Gramophone Lark Affair", "The Case of the Pallasstrasse Glockenspiel", "The Case of the Spreewald Moonbrooch", "The Case of the Gaslit Heron Study", "The Case of the Kreuzberg Cinnamon Dumpling Recipe", "The Pneumatic Owl Affair"]);
  await search.fill("nothing like this");
  await expect(fits).toBeHidden(); // no heading above nothing
  await all.click();
  await expect(page.locator(".shelf:visible")).toHaveCount(9);
  await expect(shelfOf(page, "One day in Berlin")).toHaveCount(7); // back in their places
});

test("a shelf has a page of its own, with only its mysteries and a way to all of them", async ({ page }) => {
  await page.goto("/mysteries");
  await page.getByRole("link", { name: "One day in Berlin", exact: true }).click();
  await expect(page).toHaveURL("/one-day-in-berlin");
  const berlin = async () => {
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("One day in Berlin");
    await expect(page).toHaveTitle("One day in Berlin | On the Fly");
    await expect(page.locator(".tiles h2")).toHaveText(["The Case of the Marzipan Ledger", "The Tin Cuckoo Caper", "The Gramophone Lark Affair", "The Case of the Pallasstrasse Glockenspiel", "The Case of the Spreewald Moonbrooch", "The Case of the Gaslit Heron Study", "The Case of the Kreuzberg Cinnamon Dumpling Recipe"]);
  };
  await berlin();
  await page.reload(); // as somebody who got the link
  await berlin();
  await page.getByRole("link", { name: /^See all \d+ mysteries$/ }).click();
  await expect(page).toHaveURL("/mysteries");
  await page.goBack();
  await berlin();
});

test("a shelf can be shared from the list and from its page, with its link and what the site is", async ({ page }) => {
  await page.addInitScript(() => { globalThis.navigator.share = async (data) => { globalThis.sent = data; }; });
  for (const from of ["/mysteries", "/one-day-in-mumbai"]) {
    await page.goto(from);
    await page.getByRole("button", { name: "Share One day in Mumbai" }).click();
    const { text, url } = await page.evaluate(() => globalThis.sent);
    expect(new URL(url).pathname).toBe("/one-day-in-mumbai");
    expect(text).toContain('"One day in Mumbai": 11 mysteries');
    expect(text).toContain("written by an AI agent");
  }
});

test("a special edition fills a row, says so there and on its own page, and a shelf with one story counts properly", async ({ page }) => {
  await page.addInitScript(() => { globalThis.navigator.share = async (data) => { globalThis.sent = data; }; });
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/mysteries");
    const special = page.locator(".shelf .special");
    await expect(special).toHaveCount(1);
    await expect(special.getByText("Special edition", { exact: true })).toBeVisible();
    const [tile, row, page_, room] = await special.evaluate((one) => [one.offsetWidth, one.parentElement.clientWidth, globalThis.document.documentElement.scrollWidth, globalThis.innerWidth]);
    expect(tile).toBeGreaterThan(row * 0.85);
    expect(page_).toBeLessThanOrEqual(room);
  }
  await page.getByRole("button", { name: "Share Nowhere on Earth" }).click();
  expect(await page.evaluate(() => globalThis.sent.text)).toContain('"Nowhere on Earth": one mystery');
  await page.locator(".special a").click();
  await expect(page.locator(".title-words .edition")).toHaveText("Special edition");
  await page.goto("/lisbon");
  await expect(page.locator(".title-words h1")).toBeVisible();
  await expect(page.locator(".edition")).toHaveCount(0);
});

test("without a share menu the link of a shelf is copied, and the button says so", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(globalThis.navigator, "share", { value: undefined });
    Object.defineProperty(globalThis.navigator, "clipboard", { value: { writeText: async (text) => { globalThis.copied = text; } } });
  });
  await page.goto("/start-here");
  await page.getByRole("button", { name: "Share Start here" }).click();
  await expect(page.getByRole("button", { name: "Link copied Start here" })).toBeVisible();
  expect(await page.evaluate(() => globalThis.copied)).toMatch(/\/start-here$/);
});

test("the page of a shelf without its mysteries shows all that are there", async ({ page }) => {
  await page.route("**/api/cases", (route) => route.fulfill({ json: [] }));
  await page.goto("/one-day-in-berlin");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("All mysteries");
});

test("a mystery says that somebody lies exactly when a witness does", async ({ page }) => {
  await page.goto("/mysteries");
  await expect(page.locator(".shelf")).not.toHaveCount(0);
  const liars = await page.evaluate(() => globalThis.CASES.filter((one) => one.cities.some((city) => city.witnesses.some((w) => w.lie))).map((one) => one.title));
  expect(liars.length).toBeGreaterThan(2);
  const said = await page.locator(".tiles li", { has: page.getByText("Somebody lies", { exact: true }) }).locator("h3").allTextContents();
  expect(said.sort()).toEqual(liars.sort());
});

test("a new public mystery waits on the last shelf", async ({ page }) => {
  await page.route("**/api/cases", async (route) => {
    const cases = await (await route.fetch()).json();
    const make = (title, made) => ({ ...cases.find((one) => one.title === "The Velvet Metronome"), id: title, title, made });
    return route.fulfill({ json: [...cases, make("older", 101), make("newer", 102)] });
  });
  await page.goto("/mysteries");
  await expect(page.locator(".shelf h2").last()).toHaveText("Fresh from nod");
  await expect(page.getByRole("button", { name: "Share Fresh from nod" })).toHaveCount(0); // what stands on it changes
  await expect(shelfOf(page, "Fresh from nod")).toHaveText(["newer", "older"]);
});

test("on a phone a shelf is a row to swipe, and the page itself stays still", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/mysteries");
  const row = page.locator(".shelf:not(.beyond) .tiles").first(); // the special edition stands alone
  await expect(row).toBeVisible();
  const [tops, inside, room] = await row.evaluate((list) => [new Set([...list.children].map((one) => one.offsetTop)).size, list.scrollWidth, list.clientWidth]);
  expect(tops).toBe(1);
  expect(inside).toBeGreaterThan(room);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await row.getByRole("link").last().focus(); // by keyboard too
  await expect(row.getByRole("link").last()).toBeInViewport({ ratio: 0.9 });
});

test("the search finds only what a card shows: no later stop, thief or wrong route", async ({ page }) => {
  await page.goto("/mysteries");
  const { search, titles } = filters(page);
  await search.fill("tokyo"); // a later stop of The Ember Tortoise
  await expect(titles).toHaveCount(0);
  const [asked, given] = await page.evaluate(() => {
    const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
    const field = globalThis.document.querySelector("[type=search]");
    const secrets = globalThis.CASES.flatMap((one) => [
      one.stolen, ...one.suspects.map((suspect) => suspect.name),
      ...one.cities.flatMap((city, at) => [...(at ? [city.name, city.country] : []), ...(city.flights || []).map((flight) => flight.name)]),
    ]);
    return [secrets.length, secrets.filter((secret) => {
      field.value = secret;
      field.dispatchEvent(new Event("input"));
      return [...globalThis.document.querySelectorAll(".tiles li:not([hidden])")].some((card) => !plain(secret).split(/\s+/).every((word) => plain(card.textContent).includes(word)));
    })];
  });
  expect(asked).toBeGreaterThan(100);
  expect(given).toEqual([]);
});

test("the filters fit a small phone and keep what is typed while your cases change", async ({ page }) => {
  let status = "running";
  await page.route("**/api/job/*", (route) => route.fulfill({ json: { id: ORDERED, place: "world", status } }));
  await page.addInitScript((id) => localStorage.setItem("ordered", JSON.stringify({ one: id })), ORDERED);
  await page.setViewportSize({ width: 320, height: 640 });
  await page.clock.install({ time: QUIET_DAY });
  await page.goto("/mysteries");
  const { search, where, unsolved, titles } = filters(page);
  await expect(unsolved).toBeHidden(); // nothing is solved
  for (const one of [search, where]) {
    const { x, width, height } = await one.boundingBox();
    expect(height).toBeGreaterThanOrEqual(44);
    expect(x + width).toBeLessThanOrEqual(320);
    expect(await one.evaluate((field) => parseFloat(globalThis.getComputedStyle(field).fontSize))).toBeGreaterThanOrEqual(16); // or an iPhone zooms in
  }
  await search.pressSequentially("owl");
  status = "failed";
  await page.clock.runFor(6000);
  await expect(page.locator(".yours li")).toContainText("Could not be written");
  await expect(search).toBeFocused();
  await expect(search).toHaveValue("owl");
  await expect(titles).toHaveText(["The Pneumatic Owl Affair"]);
});

test("a list as short as one row has no filters", async ({ page }) => {
  await page.route("**/api/cases", (route) => route.fulfill({ json: [] }));
  await page.goto("/mysteries");
  await expect(page.locator(".tiles li")).toHaveCount(2);
  await expect(page.getByRole("searchbox")).toHaveCount(0);
  await expect(page.locator(".found")).toHaveCount(0);
});

test("the offline game can be searched", async ({ page }) => {
  await page.goto(new URL("../../on-the-fly.html#mysteries", import.meta.url).href);
  const { search, titles } = filters(page);
  await expect(page.locator(".shelf h2").first()).toHaveText("Start here");
  await search.fill("krakow");
  await expect(titles).toHaveText(["The Velvet Metronome"]);
});

test("the city stays still when the device asks for less motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: QUIET_DAY });
  await page.goto("/");
  await casesAreHere(page); // or the clock below also runs out the 10 seconds the server has to answer, and only Lisbon is built in
  await expect(play(page)).toHaveText("Play the Berlin case");
  await page.clock.runFor(20_000);
  await expect(play(page)).toHaveText("Play the Berlin case");
});

test("light and dark follow the device until someone chooses", async ({ page }) => {
  const paper = () => page.evaluate(() => globalThis.getComputedStyle(globalThis.document.body).backgroundColor);
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  const dark = page.getByRole("checkbox", { name: "Dark mode" });
  const settings = async (is, change) => {
    await page.getByRole("button", { name: "Settings" }).click();
    await expect(dark).toBeChecked({ checked: is });
    if (change) await dark.click();
    await page.getByRole("button", { name: "Done" }).click();
    await expect(page.getByRole("button", { name: "Settings" })).toBeFocused();
  };
  expect(await paper()).toBe("rgb(18, 60, 64)");
  await expect(page.locator(".hero .on.night")).toBeVisible();
  await expect(page.locator(".hero .on.sunset")).toBeHidden();
  await settings(true, true);
  expect(await paper()).toBe("rgb(246, 234, 208)");
  await expect(page.locator(".hero .on.sunset")).toBeVisible();
  await page.reload();
  await settings(false);
  expect(await paper()).toBe("rgb(246, 234, 208)");

  // The story page shares the choice, both ways.
  await page.getByRole("link", { name: "Have nod write yours" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Have nod write a case" })).toBeVisible();
  expect(await paper()).toBe("rgb(246, 234, 208)");
  await settings(false, true);
  expect(await paper()).toBe("rgb(18, 60, 64)");
  await page.goto("/");
  expect(await paper()).toBe("rgb(18, 60, 64)");
  await page.evaluate(() => localStorage.removeItem("mode"));
  await page.goto("/story");
  await settings(true); // the device again
});

const flynnSays = (page) => page.getByRole("region", { name: "Flynn shows you around" });
const takeTheCase = async (page, path = "/london") => {
  await page.goto(path);
  await page.getByRole("button", { name: "Take the case" }).click();
};
const askWho = (page, what) => page.locator(".witness button", { hasText: what }).first().click();

test("on a phone, one clue is enough to be led to the routes, where the clue stands again", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => localStorage.setItem("tour", '["ask","go","files","warrant","clock"]'));
  await takeTheCase(page);
  const onward = page.getByRole("button", { name: "Choose the next city" });
  await expect(page.getByText("Start with someone who knows the way.")).toBeVisible();
  await expect(onward).toBeHidden();
  await askWho(page, "Saw the thief");
  await expect(page.locator(".asked")).toHaveCount(1);
  await expect(onward).toBeHidden(); // that says nothing about the route
  await askWho(page, "Knows the way");
  await expect(page.getByText("Got a clue? Compare it with the cities below.")).toBeVisible();
  const clue = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title).cities[0].witnesses.find((one) => one.kind !== "person").says, TITLE);
  await expect(page.locator(".recap p")).toHaveText([clue]);
  await expect(onward).toBeInViewport({ ratio: 1 });
  await onward.click();
  await expect(page.getByRole("heading", { name: "Where did the thief go next?" })).toBeFocused();
  await expect(page.locator(".recap")).toBeInViewport({ ratio: 1 });
  await expect(page.locator(".board li button").first()).toBeInViewport({ ratio: 1 });
  await expect(onward).toBeHidden(); // it would cover what it leads to
  await page.evaluate(() => globalThis.scrollTo(0, 0));
  await expect(onward).toBeVisible();

  await page.setViewportSize({ width: 1280, height: 800 });
  await expect(onward).toBeHidden();
  await expect(page.locator(".recap")).toBeHidden();
});

for (const [width, scheme, easy] of [[390, "light"], [320, "dark", "on"], [1280, "dark"]]) {
  test(`one call to the bureau marks the fact to compare, ${width} px, ${scheme}`, async ({ page }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: scheme });
    await page.setViewportSize({ width, height: 844 });
    await page.addInitScript((on) => {
      localStorage.setItem("tour", JSON.stringify(["ask", "go", "files", "warrant", "clock"]));
      if (on) localStorage.setItem("easy", on);
    }, easy);
    const call = page.getByRole("button", { name: "Stuck? Phone the bureau" });
    const looksRight = async (where) => {
      if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-bureau-${width}-${where}.png` });
      expect(await cutText(page), where).toEqual([]);
      expect(await hardToRead(page), where).toEqual([]);
    };
    await takeTheCase(page);
    await askWho(page, "Saw the thief");
    await expect(call).toHaveCount(0); // there is nothing to help with yet
    // A part of the page that is left out leaves no word behind, such as "false".
    expect(await page.locator("#app").evaluate((app) => [...app.childNodes].filter((node) => node.nodeType === 3).map((node) => node.data))).toEqual([]);
    await askWho(page, "Knows the way");
    await expect(call).toContainText("2 hours");
    await call.scrollIntoViewIfNeeded();
    await looksRight("before");

    const time = await page.locator(".left strong").textContent();
    await call.press("Enter");
    const answer = page.locator(".bureau");
    await expect(answer).toBeFocused();
    await expect(answer).toBeInViewport({ ratio: 1 });
    await expect(answer).toContainText("Start with the museum guide. Compare only the second fact of each city.");
    await expect(page.locator("#live")).toContainText("Flynn says: Flynn here. One fact is all you need. Start with");
    expect(parseInt(time) - parseInt(await page.locator(".left strong").textContent())).toBe(2);
    await expect(page.locator(".pointed")).toHaveText([/united in 1873/, /united in 1784/, /Viking/]);
    await looksRight("after");

    await askWho(page, "Knows the way");
    await expect(answer).toBeVisible(); // it stays for as long as the player is here
    await expect(call).toHaveCount(0);
    await page.locator(".board li button", { hasText: "Budapest" }).click();
    await askWho(page, "Knows the way");
    await expect(page.locator(".bureau, .pointed, .call")).toHaveCount(0); // one call in each chase
  });
}

for (const width of [390, 1280]) {
  test(`a call to the bureau closes the open note, which would dim the answer, ${width} px`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width, height: 844 });
    await takeTheCase(page);
    await askWho(page, "Knows the way");
    await expect(flynnSays(page)).toContainText("a clue about the route");
    await page.getByRole("button", { name: "Stuck? Phone the bureau" }).press("Enter");
    const answer = page.locator(".bureau");
    await expect(answer).toBeFocused();
    await expect(answer).toBeInViewport({ ratio: 1 });
    await expect(page.locator(".nod-note, .lit")).toHaveCount(0);
    expect(await page.evaluate(() => globalThis.document.documentElement.style.scrollPaddingBottom)).toBe("");
    await askWho(page, "Saw the thief");
    await expect(flynnSays(page)).toContainText("Flynn, 3 of 5"); // the tour goes on
  });
}

test("a chase inside one city speaks of places, and the oldest cases of no facts", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await takeTheCase(page, "/9314053b-211d-4f26-899f-dc2f4efa663a"); // Berlin
  await expect(page.locator(".board")).toContainText("then tap a place. Times are one way. A wrong turn costs the trip back too.");
  await askWho(page, "Knows the way");
  await expect(flynnSays(page).getByRole("button", { name: "Show me the places" })).toBeVisible();
  await expect(page.locator(".steer")).toHaveText("Got a clue? Compare it with the places below.");
  await page.goto("/london");
  await page.getByRole("button", { name: "Take the case" }).waitFor();
  await page.evaluate((title) => { for (const { flights } of globalThis.CASES.find((one) => one.title === title).cities) for (const flight of flights) delete flight.facts; }, TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();
  await expect(page.locator(".board")).toContainText("Tap the city that fits the clues.");
});

for (const [width, height, easy] of [[390, 844], [320, 568], [320, 640, "on"], [1280, 800]]) {
  test(`in a first chase Flynn explains each step once, ${width} by ${height} px`, async ({ page }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: easy ? "dark" : "light" });
    await page.setViewportSize({ width, height });
    if (easy) await page.addInitScript(() => localStorage.setItem("easy", "on"));
    const note = flynnSays(page);
    const reads = async (where) => {
      if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-tour-${width}-${height}-${where}.png` });
      await expect(note).toBeInViewport({ ratio: 1 });
      if (width > 340) expect(await note.locator("img").evaluate((img) => img.decode().then(() => img.naturalWidth))).toBeGreaterThan(0);
      expect(await cutText(page), where).toEqual([]);
      expect(await hardToRead(page), where).toEqual([]);
      if (where === "warrant") return; // a part of the suspect files, so it covers nothing
      const [{ y, height: tall }, top] = [await page.locator(".lit").last().boundingBox(), (await note.boundingBox()).y];
      if (width < 860 && where !== "ask") expect(y + tall, "the note does not cover what it is about").toBeLessThanOrEqual(top);
    };
    await takeTheCase(page);
    await expect(note).toContainText("Flynn, 1 of 5");
    await reads("ask");
    await note.getByRole("button", { name: "Got it" }).click();
    await expect(note).toHaveCount(0);
    await expect(page.locator(".witness button").first()).toBeFocused();

    await askWho(page, "Knows the way"); // the clue can be read before anything moves
    await expect(note).toContainText("a clue about the route");
    await expect(page.locator(".asked")).toBeFocused();
    await expect(page.locator("#live")).toContainText("Flynn says: That was a clue about the route.");
    await reads("go");
    await note.getByRole("button", { name: "Show me the cities" }).click();
    await expect(page.getByRole("heading", { name: "Where did the thief go next?" })).toBeInViewport({ ratio: 1 });

    await askWho(page, "Saw the thief");
    await expect(note).toContainText("Flynn, 3 of 5");
    await reads("files");
    await note.getByRole("button", { name: "Show me the suspects" }).click();
    const files = page.getByRole("dialog", { name: "Suspect files" });
    await expect(files).toContainText("Flynn, 4 of 5");
    await expect(note).toContainText("Your warrant names the suspect you will arrest");
    await reads("warrant");
    await note.getByRole("button", { name: "Got it" }).click();
    await expect(note).toHaveCount(0);
    await expect(files).toBeVisible();
    await files.getByRole("radio").last().check();
    await expect(files.getByRole("button", { name: "Done" }), "the way out stays in view").toBeInViewport({ ratio: 1 });
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-tour-${width}-${height}-last-suspect.png` });
    await files.getByRole("button", { name: "Done" }).click();

    await expect(note).toContainText("Flynn, 5 of 5");
    await expect(note).toContainText("Take all the time you need to think.");
    await expect(page.locator("#live")).toContainText("Flynn says: Take all the time");
    await expect(page.locator(".clock")).toHaveClass(/lit/);
    await expect(note.getByRole("button", { name: "Skip the tour" })).toHaveCount(0); // nothing is left to skip
    await reads("clock");
    await note.getByRole("button", { name: "Got it" }).click();
    await expect(page.locator(".lit")).toHaveCount(0);
    await askWho(page, "Knows the way");
    await expect(page.locator(".asked")).toHaveCount(3);
    await expect(note).toHaveCount(0);

    await page.reload();
    await freshStart(page).click();
    await expect(page.locator(".witness button")).toHaveCount(3);
    await expect(note).toHaveCount(0);
  });
}

test("whoever never opens the suspect files hears about the clock at the second stop, and about the warrant when they do", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await takeTheCase(page);
  await askWho(page, "Knows the way");
  await page.locator(".board li button", { hasText: "Budapest" }).click();
  await expect(flynnSays(page)).toContainText("Flynn, 3 of 5");
  await expect(flynnSays(page)).toContainText("The clock at the top is the time in the story");
  await flynnSays(page).getByRole("button", { name: "Got it" }).click();
  await page.getByRole("button", { name: "Suspect files" }).click();
  await expect(flynnSays(page)).toContainText("Flynn, 4 of 5");
  await flynnSays(page).getByRole("button", { name: "Skip the tour" }).click();
  await expect(page.getByRole("dialog", { name: "Suspect files" })).toContainText("Pick the name for your warrant.");
  await page.getByRole("button", { name: "Done" }).click();
  await askWho(page, "Saw the thief");
  await expect(page.locator(".asked")).toHaveCount(1);
  await expect(flynnSays(page)).toHaveCount(0);
});

for (const [width, height, easy] of [[390, 844], [320, 568, "on"], [1280, 800]]) {
  test(`"Help" replays the tour, also for whoever has finished a chase, ${width} by ${height} px`, async ({ page }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: easy ? "dark" : "light" });
    await page.setViewportSize({ width, height });
    await page.addInitScript((on) => { localStorage.setItem("ranks", '{"somewhere":1}'); if (on) localStorage.setItem("easy", on); }, easy);
    await page.goto("/london");
    const help = page.getByRole("button", { name: "Help" }), note = flynnSays(page);
    await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
    await expect(help).toHaveCount(0); // only where there is something to show
    await page.getByRole("button", { name: "Take the case" }).click();
    await askWho(page, "Knows the way");
    await expect(note).toHaveCount(0);
    const time = await page.locator(".left strong").textContent();
    if (process.env.SHOTS) await page.evaluate(() => globalThis.scrollTo(0, 0)).then(() => page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-help-${width}-0.png` }));
    await help.press("Enter");
    for (const [n, words, part] of [[1, "These people saw something", "section"], [2, "leads to the next city", ".board"], [3, "one of five suspects", ".warrant"], [4, "Your warrant names", ".warrant"], [5, "Take all the time you need", ".clock"]]) {
      await expect(note).toContainText(`Flynn, ${n} of 5`);
      await expect(note).toContainText(words);
      await expect(page.locator("#live")).toContainText(words);
      await expect(page.locator(".lit")).toHaveCount(1);
      await expect(page.locator(part + ".lit")).toBeInViewport();
      await expect(note).toBeInViewport({ ratio: 1 });
      if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-help-${width}-${n}.png` });
      expect(await cutText(page), words).toEqual([]);
      expect(await hardToRead(page), words).toEqual([]);
      if (n === 4) { // the note is still there after a look at the suspects
        await expect(page.locator("#open-files")).toBeInViewport({ ratio: 1 });
        await page.locator("#open-files").click();
        await page.getByRole("button", { name: "Done" }).click();
        await expect(note).toContainText("Flynn, 4 of 5");
      }
      await note.getByRole("button", { name: n < 5 ? "Next" : "Got it" }).click();
    }
    await expect(page.locator(".nod-note, .lit")).toHaveCount(0);
    await expect(help).toBeFocused();
    await expect(page.locator(".left strong")).toHaveText(time); // help is free

    await help.click();
    await note.getByRole("button", { name: "Skip the tour" }).click();
    await askWho(page, "Saw the thief");
    await expect(page.locator(".asked")).toHaveCount(2);
    await expect(note).toHaveCount(0);
  });
}

for (const [width, easy] of [[390], [320, "on"], [1280]]) {
  test(`the trail shows how many of the five stops are left, ${width} px`, async ({ page }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width, height: 844 });
    await page.addInitScript((on) => { localStorage.setItem("tour", '["ask","go","files","warrant","clock"]'); if (on) localStorage.setItem("easy", on); }, easy);
    await takeTheCase(page);
    const cities = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title).cities.map(({ name, flights }) => ({ name, flights })), TITLE);
    const strip = page.getByRole("navigation", { name: "Trail so far" });
    const stop = async (n, wrong = 0) => {
      await expect(strip).toContainText(`Stop ${n} of 5`);
      await expect(strip.locator("li")).toHaveCount(5 + wrong); // a wrong turn is no stop of the five
      await expect(strip.locator(".later")).toHaveCount(Math.max(0, 4 - n));
      if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-trail-${width}-${n}-${wrong}.png` });
      expect(await cutText(page)).toEqual([]);
    };
    await stop(1);
    const wrong = cities[0].flights.find((flight) => flight.name !== cities[1].name);
    await page.locator(".board li button", { hasText: wrong.name }).click();
    await page.getByRole("button", { name: "Pick up the trail" }).click();
    await stop(1, 1);
    for (const n of [2, 3, 4, 5]) {
      await page.locator(".board li button", { hasText: cities[n - 1].name }).click();
      await stop(n, 1);
    }
  });
}

test("at the last stop, Help leaves out the routes, and it takes the place of a note that is open", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await takeTheCase(page);
  await expect(flynnSays(page)).toContainText("Flynn, 1 of 5");
  await page.getByRole("button", { name: "Help" }).click();
  await expect(flynnSays(page)).toHaveCount(1);
  await flynnSays(page).getByRole("button", { name: "Skip the tour" }).click();
  const right = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title).cities.map((city) => city.name), TITLE);
  for (const name of right.slice(1)) await page.locator(".board li button", { hasText: name }).click();
  await expect(page.getByRole("heading", { name: "The thief is in town" })).toBeVisible();
  await page.getByRole("button", { name: "Help" }).click();
  await flynnSays(page).getByRole("button", { name: "Next" }).click();
  await expect(flynnSays(page)).toContainText("Flynn, 2 of 4");
  await expect(flynnSays(page)).toContainText("one of five suspects");
});

test("Flynn's note stays after a look at the suspects, and the Tab key never leads behind it", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [width, height] of [[390, 844], [900, 700], [640, 400]]) {
    await page.setViewportSize({ width, height });
    await page.goto("/london");
    await page.evaluate(() => localStorage.clear());
    await takeTheCase(page);
    await flynnSays(page).evaluate((note) => { note.dataset.old = ""; });
    await page.getByRole("button", { name: "Suspect files" }).click();
    await page.getByRole("button", { name: "Done" }).click();
    await expect(page.locator(".nod-note:not([data-old])")).toHaveCount(1); // the page is drawn again a moment after the dialog has closed
    await expect(page.locator("#open-files")).toBeFocused();
    await expect(flynnSays(page)).toContainText("Flynn, 1 of 5");
    await page.getByRole("heading", { level: 1 }).focus();
    for (let press = 1; press <= 10; press++) {
      await page.keyboard.press("Tab");
      // Safari's engine scrolls to a focused button only a moment later, so this asks until it has.
      await expect.poll(() => page.evaluate(() => {
        const { document } = globalThis;
        const one = document.activeElement, note = document.querySelector(".nod-note");
        const [box, cover] = [one, note].map((node) => node.getBoundingClientRect());
        const free = note.contains(one) || box.right <= cover.left || box.left >= cover.right || box.bottom <= cover.top || box.top >= cover.bottom;
        return free ? "" : one.textContent;
      }), `hidden behind the note at ${width} by ${height}, after Tab ${press}`).toBe("");
    }
  }
});

test("the tour can be skipped by keyboard, never blocks the game, and leaves out who has played before", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await takeTheCase(page);
  await askWho(page, "Knows the way"); // without an answer to nod
  await expect(flynnSays(page)).toContainText("a clue about the route");
  await page.getByRole("button", { name: "Give up the chase" }).click(); // the last thing on the page is not hidden behind the note
  await page.getByRole("button", { name: "Keep chasing" }).click();
  await expect(flynnSays(page)).toBeVisible();
  await page.locator(".lit").evaluate((lit) => globalThis.scrollBy(0, lit.getBoundingClientRect().top - 40));
  expect(await page.evaluate(() => globalThis.document.elementFromPoint(195, 60).closest(".clock") !== null), "the clock stays on top").toBe(true);
  await flynnSays(page).getByRole("button", { name: "Skip the tour" }).press("Enter");
  await expect(page.locator(".asked")).toBeFocused();
  await expect(page.locator(".lit")).toHaveCount(0);
  await askWho(page, "Saw the thief");
  await expect(page.locator(".asked")).toHaveCount(2);
  await expect(flynnSays(page)).toHaveCount(0);

  for (const [key, value] of [["ranks", '{"somewhere":1}'], ["posters", '{"somewhere":2}']]) {
    await page.evaluate(([name, text]) => { localStorage.clear(); localStorage.setItem(name, text); }, [key, value]);
    await takeTheCase(page);
    await expect(page.locator(".witness button")).toHaveCount(3);
    await expect(flynnSays(page)).toHaveCount(0);
  }
});

test("with a blocked storage Flynn's notes come once for each time the page is loaded", async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(globalThis, "localStorage", { get() { throw new Error("blocked"); } }));
  await takeTheCase(page);
  await flynnSays(page).getByRole("button", { name: "Skip the tour" }).click();
  await askWho(page, "Knows the way");
  await expect(page.locator(".asked")).toHaveCount(1);
  await expect(flynnSays(page)).toHaveCount(0);
});

// Text outside the window, or cut by a frame around it.
const cutText = (page) => page.evaluate(() => {
  const { document, innerWidth, getComputedStyle } = globalThis;
  const cut = [];
  if (document.documentElement.scrollWidth > innerWidth) cut.push("the page scrolls sideways");
  const texts = document.createTreeWalker(document.body, 4); // text nodes
  while (texts.nextNode()) {
    const text = texts.currentNode, parent = text.parentElement;
    if (!text.data.trim() || !parent.checkVisibility() || parent.closest(".sr, script, .icon")) continue;
    const range = document.createRange();
    range.selectNodeContents(text);
    const { left, right, top, bottom } = range.getBoundingClientRect();
    let frame = parent;
    while (frame && !["hidden", "clip"].includes(getComputedStyle(frame).overflowX)) frame = frame.parentElement;
    const box = frame?.getBoundingClientRect() ?? { left: 0, right: innerWidth, top: -Infinity, bottom: Infinity };
    if (left < box.left - 1 || right > box.right + 1 || top < box.top - 4 || bottom > box.bottom + 4) cut.push(text.data.trim().slice(0, 60));
  }
  for (const select of document.querySelectorAll("select")) {
    if (!select.checkVisibility()) continue;
    const { font, letterSpacing, wordSpacing, paddingLeft, paddingRight } = getComputedStyle(select);
    const words = document.createElement("span");
    words.textContent = select.selectedOptions[0].text;
    Object.assign(words.style, { position: "fixed", whiteSpace: "nowrap" });
    for (const [name, value] of Object.entries({ font, "letter-spacing": letterSpacing, "word-spacing": wordSpacing })) words.style.setProperty(name, value, "important");
    document.body.append(words);
    if (words.offsetWidth > select.clientWidth - parseFloat(paddingLeft) - parseFloat(paddingRight) + 1) cut.push("the menu " + words.textContent);
    words.remove();
  }
  return cut;
});

// Text that is too small or too faint: 14 px at least, 16 for sentences, and a contrast of 4.5, or 3 from 24 px.
const hardToRead = (page) => page.evaluate(() => {
  const { document, getComputedStyle } = globalThis;
  const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const light = (colours) => { // drawn on top of each other, as the browser does it
    for (const colour of colours) { pen.fillStyle = colour; pen.fillRect(0, 0, 1, 1); }
    const [red, green, blue] = [...pen.getImageData(0, 0, 1, 1).data].map((one) => one / 255).map((one) => one <= 0.04045 ? one / 12.92 : ((one + 0.055) / 1.055) ** 2.4);
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  };
  const found = new Set();
  const texts = document.createTreeWalker(document.body, 4); // text nodes
  while (texts.nextNode()) {
    const words = texts.currentNode.data.trim(), node = texts.currentNode.parentElement;
    if (!words || !node.checkVisibility() || node.closest(".sr, script, .icon")) continue;
    const { color, fontSize } = getComputedStyle(node);
    const size = parseFloat(fontSize);
    if (size < (words.split(" ").length > 6 ? 16 : 14)) found.add(`${size} px: ${words.slice(0, 40)}`);
    const grounds = [];
    for (let one = node; one; one = one.parentElement) grounds.unshift(getComputedStyle(one).backgroundColor);
    const [low, high] = [light(grounds), light([...grounds, color])].sort((a, b) => a - b);
    const contrast = (high + 0.05) / (low + 0.05);
    if (contrast < (size >= 24 ? 3 : 4.5)) found.add(`contrast ${contrast.toFixed(1)}: ${words.slice(0, 40)}`);
  }
  return [...found];
});

// SHOTS=folder also saves pictures.
for (const [mode, width] of [["light", 1280], ["dark", 1280], ["light", 390], ["dark", 390]]) {
  test(`a chase can be read in ${mode} mode, ${width} px wide`, async ({ page }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: mode });
    await page.setViewportSize({ width, height: 844 });
    let shot = 0;
    const reads = async (where) => {
      await expect(page.getByRole("button", { name: "Settings" })).toBeVisible();
      await page.mouse.move(0, 0);
      if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-${mode}-${width}-${String(shot++).padStart(2, "0")}-${where}.png`, fullPage: true });
      await expect(page.locator("body")).toHaveCSS("background-color", mode === "dark" ? "rgb(18, 60, 64)" : "rgb(246, 234, 208)");
      expect(await hardToRead(page), where).toEqual([]);
      expect(await cutText(page), where).toEqual([]);
    };
    await page.goto("/" + SEXTANT); // it has a liar
    await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
    const { cities, suspects, thief } = await page.evaluate((id) => globalThis.CASES.find((one) => one.id === id), SEXTANT);
    await reads("briefing");
    await page.getByRole("button", { name: "Take the case" }).click();
    await reads("first-stop");
    const wrong = cities[0].flights.find((flight) => flight.to !== cities[1].id);
    await page.locator(".board li button", { hasText: wrong.name }).click();
    await expect(page.getByRole("button", { name: "Pick up the trail" })).toBeVisible();
    await reads("wrong-turn");
    await page.getByRole("button", { name: "Pick up the trail" }).click();
    for (const [i, city] of cities.entries()) {
      if (i) await page.locator(".board li button", { hasText: city.name }).click();
      for (const { role } of city.witnesses) await page.locator(".witness button", { hasText: role }).click();
      await reads("stop-" + (i + 1));
    }
    await page.getByRole("button", { name: "Make the arrest" }).click();
    const { name } = suspects.find((one) => one.id === thief);
    await page.getByRole("radio", { name }).check();
    await reads("files");
    await page.getByRole("button", { name: "Done" }).click();
    await page.getByRole("button", { name: "Arrest " + name }).click();
    await expect(page.getByRole("button", { name: "I can't tell" })).toBeVisible();
    await reads("liar");
  });
}

// SHOTS=folder also saves pictures.
for (const width of [320, 390, 1280]) {
  test(`easier to read works on every page and through a chase, ${width} px wide`, async ({ page }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: width === 390 ? "dark" : "light" });
    await page.setViewportSize({ width, height: 844 });
    const button = page.getByRole("button", { name: "Easier to read" });
    let shot = 0;
    const fits = async (where) => {
      await expect(button).toHaveAttribute("aria-pressed", "true");
      const { x, width: size } = await page.locator("#settings, #easy").filter({ visible: true }).last().boundingBox();
      expect(x + size, "the header fits").toBeLessThanOrEqual(width);
      const tops = await page.locator(".icon").filter({ visible: true }).evaluateAll((all) => all.map((one) => one.getBoundingClientRect().top));
      expect(new Set(tops).size, "the buttons stand in one row").toBe(1);
      if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-easy-${width}-${String(shot++).padStart(2, "0")}-${where}.png`, fullPage: true });
      expect(await cutText(page), where).toEqual([]);
    };
    await page.goto("/");
    await expect(button).toHaveAttribute("aria-pressed", "false");
    expect(await cutText(page), "off").toEqual([]); // the third button still fits
    await button.click();
    await page.reload();
    for (const path of ["home", "mysteries", "how", "privacy", "whats-new", "suspects", "ines", "flynn", "vesper", "why-nod", "postcards", "take-home", "tour", "story"]) {
      await page.goto(path === "home" ? "/" : "/" + path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await expect(page.getByRole("heading", { level: 1 })).toHaveCSS("font-family", /^Verdana/);
      await fits(path);
    }

    await page.goto("/" + SEXTANT); // it has a liar
    await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
    const { cities, suspects, thief } = await page.evaluate((id) => globalThis.CASES.find((one) => one.id === id), SEXTANT);
    await fits("briefing");
    await page.getByRole("button", { name: "Take the case" }).click();
    const wrong = cities[0].flights.find((flight) => flight.to !== cities[1].id);
    await page.locator(".board li button", { hasText: wrong.name }).click();
    await expect(page.getByRole("button", { name: "Pick up the trail" })).toBeVisible();
    await fits("wrong-turn");
    await page.getByRole("button", { name: "Pick up the trail" }).click();
    for (const [i, city] of cities.entries()) {
      if (i) await page.locator(".board li button", { hasText: city.name }).click();
      for (const { role } of city.witnesses) await page.locator(".witness button", { hasText: role }).click();
      await fits("stop-" + (i + 1));
    }
    await page.getByRole("button", { name: "Make the arrest" }).click();
    const { name } = suspects.find((one) => one.id === thief);
    await page.getByRole("radio", { name }).check();
    await fits("files");
    await page.getByRole("button", { name: "Done" }).click();
    await page.getByRole("button", { name: "Arrest " + name }).click();
    const unsure = page.getByRole("button", { name: "I can't tell" });
    await expect(unsure).toBeVisible();
    await fits("liar");
    await unsure.press("Enter");
    await expect(page.getByRole("heading", { level: 1, name: "Case closed" })).toBeVisible();
    await page.locator("summary", { hasText: "How the case was built" }).press("Enter");
    await fits("ending");
    await button.click();
    await page.reload();
    await expect(button).toHaveAttribute("aria-pressed", "false");
  });
}

test("a link to a case opens it, and one to a case that is gone opens the home page", async ({ page }) => {
  await page.goto("/?case=010dc617-74a2-47e5-8e08-9434d75a7df5");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The Lamplight Harmonium");
  await page.getByRole("link", { name: "On the Fly" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
  await page.goto("/?case=nothing-here");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
});

// These two use "base": a page that expects an error must not fail because of it.
base("a wrong address shows a page that leads back, in light and dark, at any depth", async ({ page }) => {
  const missing = [];
  page.on("response", (answer) => answer.status() >= 400 && missing.push(new URL(answer.url()).pathname));
  const refused = [];
  page.on("console", (message) => /policy/i.test(message.text()) && refused.push(message.text()));
  await page.setViewportSize({ width: 360, height: 780 });
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/a/b");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("A wrong turn");
  await expect(page).toHaveTitle("A wrong turn | On the Fly");
  const picture = page.getByRole("img", { name: /red suitcase/ });
  await expect.poll(() => picture.evaluate((image) => image.naturalWidth)).toBeGreaterThan(0);
  const paper = () => page.evaluate(() => globalThis.getComputedStyle(globalThis.document.body).backgroundColor);
  expect(await paper()).toBe("rgb(18, 60, 64)");
  await page.getByRole("button", { name: "Dark mode" }).click();
  expect(await paper()).toBe("rgb(246, 234, 208)");
  await page.getByRole("button", { name: "Easier to read" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveCSS("font-family", /^Verdana/);
  expect(await cutText(page)).toEqual([]);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(360);
  expect([missing, refused]).toEqual([["/a/b"], []]);
  await page.getByRole("link", { name: "Go to the home page" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
  expect(await paper()).toBe("rgb(246, 234, 208)"); // the choice counts everywhere
});

base("without the server, the Worker's page loads nothing and can be tried again", async ({ page, baseURL }) => {
  const real = globalThis.fetch;
  Object.assign(globalThis, { fetch: async () => new Response("", { status: 503 }) });
  const answer = await worker.fetch(new Request("https://onthefly.cc/lisbon", { headers: { Accept: "text/html" } }));
  Object.assign(globalThis, { fetch: real });
  const body = await answer.text();
  const asked = [];
  let down = true;
  await page.route(/^https?:/, (route) => {
    if (!down) return route.continue();
    asked.push(route.request().url());
    return route.fulfill({ status: answer.status, headers: Object.fromEntries(answer.headers), body });
  });
  const refused = [];
  page.on("console", (message) => /policy/i.test(message.text()) && refused.push(message.text()));
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto("/lisbon");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The game is not answering");
  await expect(page.getByRole("img", { name: /railway platform/ })).toBeVisible();
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(360);
  expect([asked, refused]).toEqual([[baseURL + "/lisbon"], []]);
  down = false;
  await page.getByRole("link", { name: "Try again" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The Case of the Silent Nightingale");
});

test("each page has a normal address: links, Back, reload and old links", async ({ page, context }) => {
  const heading = page.getByRole("heading", { level: 1 });
  let loads = 0;
  page.on("domcontentloaded", () => { loads += 1; });
  await page.goto("/mysteries");
  await expect(page.locator(".tiles li").first()).toBeVisible(); // before the cases are known, a link loads its page
  await page.getByRole("link", { name: "On the Fly", exact: true }).click();
  await expect(heading).toContainText("You catch the thief");
  await page.getByRole("link", { name: "How it works" }).click();
  await expect(page).toHaveURL("/how");
  await page.getByRole("link", { name: "All mysteries" }).click();
  await expect(page).toHaveURL("/mysteries");
  await expect(heading).toHaveText("All mysteries");
  expect(await page.locator("a[href*='#']").count()).toBe(0);
  await page.locator(".tiles a", { hasText: "The Case of the Silent Nightingale" }).click();
  await expect(page).toHaveURL("/lisbon");
  await expect(heading).toHaveText("The Case of the Silent Nightingale");
  await page.goBack();
  await expect(heading).toHaveText("All mysteries");
  await page.goBack();
  await expect(heading).toHaveText("How it works");
  await page.goForward();
  await expect(heading).toHaveText("All mysteries");
  expect(loads).toBe(1); // the music would stop otherwise
  await page.reload();
  await expect(heading).toHaveText("All mysteries");

  const [tab] = await Promise.all([context.waitForEvent("page"), page.locator(".tiles a").first().click({ modifiers: ["ControlOrMeta"] })]);
  await expect(tab.getByRole("button", { name: "Take the case" })).toBeVisible();
  await tab.close();
  await expect(page).toHaveURL("/mysteries");

  for (const [old, now, title] of [["/#lisbon", "/lisbon", "The Case of the Silent Nightingale"], ["/#mysteries", "/mysteries", "All mysteries"],
    ["/#home", "/", /You catch the thief/], ["/?case=" + HARMONIUM, "/" + HARMONIUM, "The Lamplight Harmonium"], ["/#//example.com", "/#//example.com", /You catch the thief/]]) {
    await page.goto("/health");
    await page.goto(old);
    await expect(heading).toHaveText(title);
    await expect(page).toHaveURL(now);
  }
});

test("a slow server does not make another page look like the home page", async ({ page }) => {
  let answer;
  const held = new Promise((resolve) => { answer = resolve; });
  await page.route("**/api/cases", async (route) => { await held; await route.continue(); });
  const heading = page.getByRole("heading", { level: 1 });
  await page.goto("/story");
  await page.getByRole("link", { name: "All mysteries" }).click();
  await expect(heading).toHaveText("All mysteries");
  await expect(page.getByText("Loading the cases")).toBeVisible();
  await page.goto("/lisbon");
  await expect(heading).toHaveText("Opening the case");
  await page.goto("/how");
  await expect(heading).toHaveText("How it works");
  await page.goto("/");
  await expect(heading).toContainText("You catch the thief");
  await page.goto("/mysteries");
  await expect(page.getByText("Loading the cases")).toBeVisible();
  answer();
  await expect(page.locator(".tiles li").nth(3)).toBeVisible();
  await expect(page.getByText("Loading the cases")).toBeHidden();
});

test("the list of cases is asked for once, before the scripts run, and the footer does not jump", async ({ page }) => {
  const asked = [];
  page.on("request", (request) => request.url().endsWith("/api/cases") && asked.push(request.url()));
  let answer;
  const held = new Promise((resolve) => { answer = resolve; });
  await page.route("**/game.js*", async (route) => { await held; await route.continue(); });
  await page.goto("/lisbon", { waitUntil: "commit" });
  await expect.poll(() => asked.length).toBe(1);
  const below = () => page.locator(".foot").evaluate((foot) => foot.getBoundingClientRect().top >= globalThis.innerHeight);
  await expect.poll(below).toBe(true);
  answer();
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
  expect(asked).toHaveLength(1);
});

// The other tests fail on an answer like 503. These need one, so they use a page of their own.
for (const [what, address] of [["public", "/1798374116488"], ["private", "/00000000-0000-4000-8000-000000000003"]]) {
  test("a link to a " + what + " case waits for a server that is just starting, and says so when it does not come back", async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL });
    const page = await context.newPage();
    await page.route("**/api/play", (route) => route.fulfill({ status: 204 }));
    const shell = await (await page.request.get("/lisbon")).text();
    if (what === "private") await page.route("**" + address, (route) => route.fulfill({ contentType: "text/html", body: shell }));
    let down = true;
    const [made] = await (await page.request.get("/api/cases")).json();
    await page.route(/\/api\/cases?(\/|$)/, (route) => {
      if (down) return route.fulfill({ status: 503, json: { error: "Sprite is unavailable" } });
      if (route.request().url().endsWith("/cases")) return route.continue();
      return route.fulfill({ json: { ...made, id: address.slice(1), order: { who: "link" } } });
    });
    await page.clock.install({ time: QUIET_DAY });
    await page.goto(address);
    await expect(heading1(page)).toHaveText("Opening the case");
    for (let n = 0; n < 9; n++) await page.clock.runFor(1000);
    await expect(heading1(page)).toHaveText("The case did not open");
    await page.getByRole("button", { name: "Try again" }).click();
    await expect(heading1(page)).toHaveText("Opening the case");
    down = false;
    for (let n = 0; n < 4; n++) await page.clock.runFor(1000);
    await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
    await context.close();
  });
}

test("Back while the cases are loading shows the page of the address", async ({ page }) => {
  const heading = page.getByRole("heading", { level: 1 });
  await page.goto("/how");
  await page.getByRole("link", { name: "All mysteries" }).click();
  await expect(page.locator(".tiles li").first()).toBeVisible();
  let answer;
  const held = new Promise((resolve) => { answer = resolve; });
  await page.route("**/api/cases", async (route) => { await held; await route.continue(); });
  await page.reload();
  await expect(page.getByText("Loading the cases")).toBeVisible();
  await page.evaluate(() => globalThis.history.back());
  await expect(page).toHaveURL("/how");
  answer();
  await expect(heading).toHaveText("How it works");
});

test("a phone without the fonts of a Mac gets ours", async ({ page }) => {
  const offline = new URL("../../on-the-fly.html", import.meta.url).href;
  await page.route("/no-such-page", async (route) => route.fulfill({ response: await route.fetch(), status: 200 })); // a 404 would count as a problem
  for (const address of ["/", "/story", "/no-such-page", offline]) {
    await page.goto(address);
    // A Mac does not need them, so ask for each one. The last letter is in a second file.
    const loaded = await page.evaluate(async () => {
      const fonts = ["700 20px Jost", "400 20px 'Courier Prime'", "700 20px 'Courier Prime'"];
      const found = await Promise.all(fonts.map((font) => globalThis.document.fonts.load(font, "Pozna\u0144")));
      return found.map((faces) => faces.map(({ status }) => status));
    });
    expect(loaded, address).toEqual(Array(3).fill(["loaded", "loaded"]));
    // Android draws "Courier New" with a very thin font of its own, so ours has to come first.
    const stacks = await page.evaluate(() => ["--poster", "--type"].map((name) => globalThis.getComputedStyle(globalThis.document.documentElement).getPropertyValue(name)));
    expect(stacks[0]).toMatch(/^\s*Futura, Jost,/);
    expect(stacks[1]).toMatch(/^\s*"American Typewriter", "Courier Prime",/);
  }
});

test("the new pages fit a phone, and the footer says who made what", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  // Fonts differ between devices, so leave room for a wide one.
  await page.addInitScript(() => globalThis.addEventListener("DOMContentLoaded", () => globalThis.document.documentElement.style.setProperty("--poster", "Verdana, 'DejaVu Sans', sans-serif")));
  for (const address of ["/", "/mysteries"]) {
    await page.goto(address);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(360);
    const footer = page.locator("footer");
    await expect(footer.getByRole("link", { name: "Hack-mas 2026" })).toHaveAttribute("href", "https://fly.io/hackmas/");
    await expect(footer.getByRole("link", { name: "GitHub" })).toHaveAttribute("href", "https://github.com/darth-dodo/on-the-fly");
    await expect(footer).not.toContainText("nod"); // How it works says who writes the cases
  }
  await page.goto("/");
  await expect(play(page)).toBeInViewport();
});

test("how it works shows a real rejected case, and it fits a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/how");
  const section = page.locator("section", { has: page.getByRole("heading", { level: 2, name: "A case that was thrown away" }) });
  await expect(section).toBeVisible();
  await expect(section.getByRole("heading", { level: 3 })).toHaveText(["nod writes a clue", "The other AI objects", "nod repairs it", "The case still fails"]);
  await expect(section.locator("blockquote")).toHaveText([
    "“They bought chai, paid in coins, and wanted to know if the next stop was still busy on a Tuesday.”",
    "“They bought chai, paid in coins, and said the next road was built on land taken back from the sea.”",
  ]);
  await expect(page.locator(".credit cite")).toHaveText(["Noir", "Where in the World Is Carmen Sandiego?", "Scotland Yard"]);
  await expect(page.locator(".credit")).toContainText("Dan Brown and Agatha Christie, to the city by city Noir books of Akashic Books");
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);
});

for (const [id, way] of [["london", "air"], [HARMONIUM, "road"]]) {
  test(`the trip looks the same for a right and a wrong turn, by ${way}`, async ({ page }, info) => {
    const shown = page.locator(".travel .view img");
    const seen = async (right, startHour) => {
      await page.goto("/");
      await casesAreHere(page);
      const { flights, next } = await page.evaluate(([key, hour]) => {
        const found = globalThis.CASES.find((one) => (one.id || one.cities[0].id) === key);
        found.startHour = hour;
        return { flights: found.cities[0].flights, next: found.cities[1].id };
      }, [id, startHour]);
      await page.goto("/#" + id); // the same page, so the change above stays
      await freshStart(page).click();
      await page.locator(".board li button", { hasText: flights.find((one) => (one.to === next) === right).name }).click();
      await expect.poll(() => shown.evaluate((img) => img.naturalWidth)).toBeGreaterThan(0);
      if (process.env.SHOTS && info.project.name === "chromium") {
        for (const width of [390, 1280]) {
          await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
          await page.screenshot({ path: `${process.env.SHOTS}/${way}-${startHour}-${width}.png` });
        }
      }
      return shown.getAttribute("src");
    };
    // The clock shows the time on the board, never the way back of a wrong turn.
    for (const right of [true, false]) {
      await seen(right, 9);
      const times = await page.evaluate(() => new Promise((resolve) => {
        const said = [];
        new globalThis.MutationObserver((changes) => {
          for (const { target } of changes) if (target.className === "now") said.push(target.textContent);
          if (globalThis.document.body.dataset.screen !== "travel") resolve(said);
        }).observe(globalThis.document.body, { subtree: true, childList: true });
      }));
      const expected = await page.evaluate(([key, ok]) => {
        const c = globalThis.CASES.find((one) => (one.id || one.cities[0].id) === key);
        const flight = c.cities[0].flights.find((one) => (one.to === c.cities[1].id) === ok);
        return globalThis.Game.clockText(c, globalThis.Game.oneWayHours(c, globalThis.Game.newGame(c), flight));
      }, [id, right]);
      expect(times.at(-1)).toBe(expected);
    }
    for (const [hour, sky] of [[9, "day"], [22, "night"]]) {
      expect(await seen(true, hour)).toBe(`assets/travel-${way}-${sky}.webp`);
      expect(await seen(false, hour)).toBe(`assets/travel-${way}-${sky}.webp`);
    }
  });
}

test("leaving during a flight ends the chase", async ({ page }) => {
  await page.clock.install({ time: QUIET_DAY });
  await page.goto("/lisbon");
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.locator(".board li button").first().click();
  await expect(page.getByRole("button", { name: "Skip" })).toBeVisible();
  await page.evaluate(() => { globalThis.location.hash = "mysteries"; });
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("All mysteries");
  await page.clock.runFor(10_000);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("All mysteries");
});

test("the game works when the browser blocks storage", async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(globalThis, "localStorage", { get() { throw new Error("blocked"); } }));
  await page.goto("/");
  await expect(play(page)).toBeVisible();
});

// The hidden mood. SHOTS=folder also saves pictures.
const shoot = async (page, info, name) => {
  if (!process.env.SHOTS || info.project.name !== "chromium") return;
  for (const [width, height] of [[390, 844], [1280, 900]]) {
    await page.setViewportSize({ width, height });
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(width);
    await page.locator(name === "found" ? "#moods" : ".signoff").evaluate((one) => one.scrollIntoView({ block: "center" }));
    await page.screenshot({ path: `${process.env.SHOTS}/space-${name}-${width}.png` });
  }
};

for (const way of ["mouse", "keyboard"]) {
  test(`three presses on Noir in a row bring out the hidden mood, with the ${way}`, async ({ page }, info) => {
    const orders = await openForOrders(page, { id: 1, status: "queued", ahead: 0, says: "In the tray." });
    await page.goto("/story");
    await expect(send(page)).toBeEnabled();
    await page.getByText("Choose more").click();
    const noir = page.getByRole("radio", { name: "Noir" });
    const press = async () => {
      if (way === "mouse") return page.getByText("Noir", { exact: true }).click();
      await noir.focus();
      await page.keyboard.press("Space");
    };
    const space = page.getByRole("radio", { name: "Space" });
    await press();
    await press();
    await page.getByRole("radio", { name: "Cosy" }).check(); // starts the count again
    await press();
    await press();
    await expect(space).toHaveCount(0);
    await press();
    await expect(space).toBeChecked();
    await expect(page.locator("#found")).toContainText("See you, space detective.");
    for (let n = 0; n < 3; n++) await press();
    await expect(space).toHaveCount(1); // never a second one, and it does not take the choice back
    await expect(noir).toBeChecked();
    await space.check();
    await expect(begins(page)).toContainText("The inner planets");
    await begins(page).click();
    await expect(startPanel(page).locator("h3", { hasText: "Far out" }).locator("+ div .row")).toHaveText(["The inner planets", "The outer planets", "Deep space", "Earth and space"]);
    await startPanel(page).getByRole("button", { name: "Close" }).click();
    await shoot(page, info, "found");
    await send(page).click();
    await expect(page.getByRole("heading", { level: 1, name: "Your case is in the queue" })).toBeVisible();
    expect(orders).toEqual([{ players: "any", place: "inner-planets", loot: "any", subject: "any", mood: "space" }]);
  });
}

for (const mood of ["space", "noir"]) {
  test(`a chase in the mood ${mood} ends ${mood === "space" ? "with" : "without"} the farewell, also when it is lost`, async ({ page }, info) => {
    const id = "00000000-0000-4000-8000-000000000001";
    const [sample] = await (await page.request.get("/api/cases")).json();
    await page.route("**/api/case/*", (route) => route.fulfill({ json: { ...sample, id, order: { who: "link", mood, place: mood === "space" ? "space" : "world" }, ...(mood === "space" && { invented: "Deep space" }) } }));
    await page.goto("/?case=" + id);
    for (const guilty of [true, false]) {
      await page.getByRole("button", { name: "Take the case" }).click();
      for (const next of sample.cities.slice(1)) {
        await page.locator(".board li button", { hasText: next.name }).click();
        await page.getByRole("button", { name: "Skip" }).click();
      }
      const { name } = sample.suspects.find((one) => (one.id === sample.thief) === guilty);
      await page.getByRole("button", { name: "Make the arrest" }).click();
      await page.getByRole("radio", { name }).check();
      await page.getByRole("button", { name: "Done" }).click();
      await page.getByRole("button", { name: "Arrest " + name }).click();
      await expect(page.getByRole("heading", { level: 1, name: guilty ? "Case closed" : "Wrong name on the warrant" })).toBeVisible();
      await expect(page.getByText("See you, space detective.")).toHaveCount(mood === "space" ? 1 : 0);
      await expect(page.getByText("makes up two places in deep space")).toHaveCount(mood === "space" ? 1 : 0);
      await page.getByText("How the case was built").click();
      await expect(page.getByText("Please do not book.")).toHaveCount(mood === "space" ? 1 : 0);
      if (guilty && mood === "space") await shoot(page, info, "ending");
      await page.getByRole("button", { name: "Play again" }).click();
    }
  });
}

test("a chase among real places in space says at the end what is made up, and has its own line on the shelf", async ({ page }) => {
  const id = "00000000-0000-4000-8000-000000000001";
  const [sample] = await (await page.request.get("/api/cases")).json();
  const far = { ...sample, id, space: true, order: { who: "everyone", mood: "space", place: "deep-space" } };
  await page.route("**/api/case/*", (route) => route.fulfill({ json: far }));
  await page.route("**/api/cases", (route) => route.fulfill({ json: [far] }));
  await page.goto("/mysteries");
  await expect(page.getByText("Five days across deep space, from " + sample.cities[0].name)).toBeVisible();
  await page.goto("/?case=" + id);
  await page.getByRole("button", { name: "Take the case" }).click();
  for (const next of sample.cities.slice(1)) {
    await page.locator(".board li button", { hasText: next.name }).click();
    await page.getByRole("button", { name: "Skip" }).click();
  }
  const { name } = sample.suspects.find((one) => one.id === sample.thief);
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  await page.getByText("How the case was built").click();
  await expect(page.getByText("Only the people who live there are made up.")).toBeVisible();
});

// Both kinds: among real places in space, and a space bounty on Earth.
for (const [kind, space, mood, track] of [["in space", true, "funny", "space"], ["with the mood space", undefined, "space", "space"], ["like any other", undefined, "noir", "trio"]]) {
  test(`a case ${kind} starts with the track ${track}, and a chosen track stays`, async ({ page }) => {
    const id = "00000000-0000-4000-8000-000000000001";
    const [sample] = await (await page.request.get("/api/cases")).json();
    await page.route("**/api/case/*", (route) => route.fulfill({ json: { ...sample, id, space, order: { who: "link", mood } } }));
    await page.goto("/?case=" + id);
    await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
    expect(await page.evaluate(() => globalThis.Score.track)).toBe(track);
    await page.evaluate(() => localStorage.setItem("track", "marine"));
    await page.goto("/?case=" + id);
    await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
    expect(await page.evaluate(() => globalThis.Score.track)).toBe("marine");
  });
}

// A twist is shown before the chase, and the liar only after it. SHOTS=folder also saves pictures.
for (const [twist, says] of [["liar", "exactly one witness lies"], ["late", "until the very last stop"], ["classic", "every witness tells the truth"], [undefined, ""]]) {
  test(`a case with ${twist ? "the twist " + twist : "no twist"} says so, and only a liar is explained at the end`, async ({ page }, info) => {
    const id = "00000000-0000-4000-8000-000000000001";
    const [sample] = await (await page.request.get("/api/cases")).json();
    const thief = sample.suspects.find((one) => one.id === sample.thief);
    const other = sample.suspects.find((one) => one.hair !== thief.hair);
    const liar = sample.cities[0].witnesses.find((one) => one.kind === "person");
    if (twist === "liar") Object.assign(liar, { trait: "hair", lie: other.hair, says: `Lovely ${other.hair} hair, in all this wind.` });
    await page.route("**/api/case/*", (route) => route.fulfill({ json: { ...sample, id, twist, order: { who: "link" } } }));
    const shot = async (name, width) => {
      if (!process.env.SHOTS || info.project.name !== "chromium") return;
      await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
      await page.screenshot({ path: `${process.env.SHOTS}/twist-${twist || "none"}-${name}-${width}.png` });
    };
    const shots = async (name) => { await shot(name, 390); await shot(name, 1280); };

    await page.goto("/?case=" + id);
    const take = page.getByRole("button", { name: "Take the case" });
    await expect(take).toBeVisible();
    if (twist) await expect(page.locator(".title-words")).toContainText(says);
    else await expect(page.locator(".title-words p")).toHaveCount(3);
    await shots("briefing");
    await take.click();
    for (const next of sample.cities.slice(1)) {
      await page.locator(".board li button", { hasText: next.name }).click();
      await page.getByRole("button", { name: "Skip" }).click();
    }
    await expect(page.getByText("Who lied?")).toHaveCount(0);
    await page.getByRole("button", { name: "Make the arrest" }).click();
    if (twist) await expect(page.locator("#files")).toContainText(says);
    await shots("files");
    await page.getByRole("radio", { name: thief.name }).check();
    await page.getByRole("button", { name: "Done" }).click();
    await page.getByRole("button", { name: "Arrest " + thief.name }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Case closed" })).toBeVisible();
    await expect(page.getByText("Who lied? " + liar.role)).toHaveCount(twist === "liar" ? 1 : 0);
    await shots("ending");
  });
}

const SEXTANT = "b6424e9c-999f-4aec-a2e0-50c6148f8f06"; // the public case with a liar
for (const [answer, right, says] of [["the liar", true, "You caught the liar."], ["the liar", false, "You caught the liar."],
  ["an honest one", true, "You accused an honest witness."], ["I can't tell", true, "You could not tell who lied."]]) {
  test(`asked who lied, the player says ${answer} and arrests the ${right ? "right" : "wrong"} one`, async ({ page, counted }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width: 390, height: 844 });
    const shot = async (name) => {
      if (process.env.SHOTS && info.project.name === "chromium") await page.screenshot({ path: `${process.env.SHOTS}/liar-${right}-${name}.png`, fullPage: true });
    };
    await page.goto("/" + SEXTANT);
    await page.getByRole("button", { name: "Take the case" }).click();
    const { cities, suspects, thief } = await page.evaluate((id) => globalThis.CASES.find((one) => one.id === id), SEXTANT);
    for (const [i, city] of cities.entries()) {
      if (i) await page.locator(".board li button", { hasText: city.name }).click();
      await page.locator(".witness button", { hasText: city.witnesses.find((w) => w.kind === "person").role }).click();
    }
    const people = cities.flatMap((city) => city.witnesses.filter((w) => w.kind === "person"));
    const liar = people.find((w) => w.lie);
    const { name } = suspects.find((one) => (one.id === thief) === right);
    await page.getByRole("button", { name: "Make the arrest" }).click();
    await page.getByRole("radio", { name }).check();
    await page.getByRole("button", { name: "Done" }).click();
    await page.getByRole("button", { name: "Arrest " + name }).click();

    await expect(page.getByRole("heading", { level: 1, name: "Who lied to you?" })).toBeFocused();
    await page.locator(".witness button").first().evaluate((button) => button.dispatchEvent(new globalThis.MouseEvent("click", { detail: 2 })));
    await expect(page.getByRole("heading", { level: 1, name: "Who lied to you?" })).toBeVisible(); // a double click answers nothing
    await expect(page.locator(".witness button")).toHaveCount(people.length);
    await expect(page.locator("#app")).not.toContainText(/Case closed|Wrong name|clue about/);
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await shot("question");
    const pick = answer === "the liar" ? liar : people.find((w) => !w.lie);
    await page.getByRole("button", { name: answer === "I can't tell" ? answer : pick.says }).press("Enter");

    await expect(page.getByRole("heading", { level: 1, name: right ? "Case closed" : "Wrong name on the warrant" })).toBeVisible();
    await expect(page.locator(".lie summary")).toHaveText(says);
    await expect(page.locator(".lie s")).toBeHidden();
    await page.locator(".lie summary").press("Enter");
    await expect(page.locator(".lie s")).toBeVisible();
    await expect(page.locator(".lie s")).toHaveText(liar.says);
    if (!right) await expect(page.locator("#app")).not.toContainText(suspects.find((one) => one.id === thief).name);
    const said = { "the liar": "liar", "an honest one": "honest", "I can't tell": "unsure" }[answer];
    const ending = !right ? ["wrongWarrant"] : ["won", "buyer", said === "liar" ? "rank3" : "rank2"];
    await expectWords(counted, ["opened", "started", ...STOPS, said, ...ending]);
    await page.evaluate(() => { globalThis.navigator.share = async (data) => { globalThis.sent = data.text; }; });
    await page.getByRole("button", { name: "Share" }).click();
    const sent = await page.evaluate(() => globalThis.sent);
    for (const secret of [liar.role, liar.lie, suspects.find((one) => one.id === thief).name]) expect(sent.toLowerCase()).not.toContain(secret.toLowerCase());
    await shot("ending");
  });
}

// Set SHOTS to a folder to also save pictures.
test("a new Mumbai case shows its own five suspects, each with a portrait", async ({ page }, info) => {
  const id = "00000000-0000-4000-8000-000000000002";
  const five = [
    ["haroon", "Haroon Attarwala", "silver", "opera", "pastries", "red scarf", "Can name any hotel by the smell of its lobby."],
    ["omkar", "Omkar Velankar", "black", "opera", "pastries", "bow tie", "Once returned a stolen sofa because the stairs were hard work."],
    ["perin", "Perin Ghadiali", "silver", "sailing", "pastries", "round glasses", "Repairs clocks and is late for everything."],
    ["meenal", "Meenal Karkera", "black", "knitting", "popcorn", "red scarf", "Reads the terms and conditions for fun, then finds the gap in them."],
    ["evaristo", "Evaristo Luz", "silver", "knitting", "popcorn", "bow tie", "Has given the same farewell speech in nine cities."],
  ].map(([key, name, hair, hobby, food, accessory, blurb]) => ({ id: key, name, hair, hobby, food, accessory, blurb }));
  const made = await (await page.request.get("/api/cases")).json();
  const sample = { ...made.find((one) => one.cities[0].country === "Mumbai"), id, suspects: five, thief: "haroon", twist: "classic",
    win: "The bag is found before the last train.", order: { who: "link" } };
  await page.route("**/api/case/*", (route) => route.fulfill({ json: sample }));
  const shots = async (name) => {
    if (!process.env.SHOTS || info.project.name !== "chromium") return;
    for (const width of [390, 1280]) {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
      await page.screenshot({ path: `${process.env.SHOTS}/roster-${name}-${width}.png` });
    }
  };
  const drawn = (image) => expect.poll(() => image.evaluate((one) => one.naturalWidth)).toBe(600);

  await page.goto("/?case=" + id);
  await page.getByRole("button", { name: "Take the case" }).click();
  for (const next of sample.cities.slice(1)) {
    await page.locator(".board li button", { hasText: next.name }).click();
    await page.getByRole("button", { name: "Skip" }).click();
  }
  await page.getByRole("button", { name: "Make the arrest" }).click();
  const cards = page.locator("#files .suspect");
  await expect(cards).toHaveCount(5);
  for (const one of five) {
    const card = cards.filter({ hasText: one.name });
    await expect(card).toContainText(one.blurb);
    await card.scrollIntoViewIfNeeded();
    await drawn(card.locator("img"));
  }
  await cards.first().scrollIntoViewIfNeeded();
  await shots("files");
  await page.getByRole("radio", { name: "Haroon Attarwala" }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await expect(page.locator(".warrant")).toContainText("Haroon Attarwala");
  await shots("warrant");
  await page.getByRole("button", { name: "Arrest Haroon Attarwala" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Case closed" })).toBeVisible();
  await drawn(page.getByRole("img", { name: "Portrait of Haroon Attarwala" }));
  await shots("ending");
});

test("the music plays on when nod is asked to write a case, and on the way back", async ({ page }) => {
  const sound = page.locator("#sound");
  await page.goto("/");
  await sound.click();
  await expect(sound).toHaveText("Sound: on");
  await page.getByRole("link", { name: "Have nod write yours" }).click();
  await expect(page).toHaveURL("/story");
  await page.getByText("Just me").click(); // some browsers want a click on every page
  await expect(sound).toHaveText("Sound: on");
  await sound.click();
  await expect(sound).toHaveText("Sound: off");
  await sound.click();
  await page.getByRole("link", { name: "On the Fly", exact: true }).click();
  await expect(page).toHaveURL("/");
  await page.locator(".pitch h1").click();
  await expect(sound).toHaveText("Sound: on");
});

// SHOTS=folder also saves pictures.
for (const [mode, width, easy] of [["light", 1280, false], ["dark", 390, false], ["light", 320, true]]) {
  test(`a soundtrack can be chosen, also during a chase, ${mode}, ${width} px wide`, async ({ page }, info) => {
    const loaded = [];
    page.on("response", (answer) => answer.url().endsWith(".mp3") && loaded.push([new URL(answer.url()).pathname, answer.status()]));
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: mode });
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/" + SEXTANT);
    if (easy) await page.getByRole("button", { name: "Easier to read" }).click();
    await page.getByRole("button", { name: "Take the case" }).click();
    const panel = page.getByRole("dialog", { name: "Settings" });
    const playing = panel.getByRole("checkbox", { name: "Play music" });
    await page.getByRole("button", { name: "Settings" }).click();
    await expect(panel.locator("[name=track]")).toHaveCount(11);
    await expect(panel.getByRole("radio")).toHaveCount(4); // the group of the chosen track is open, the others are not
    await expect(panel.getByRole("radio", { name: "Jazz trio" })).toBeChecked();
    await panel.getByText("Dark and hypnotic").click();
    await expect(panel.getByRole("radio")).toHaveCount(7);
    await expect(playing).not.toBeChecked();
    expect(loaded).toEqual([]);

    await expect(panel.getByRole("link")).toHaveCount(0); // none leads out of a chase

    await panel.getByText("Synth noir").click();
    await expect(playing).toBeChecked();
    await expect.poll(() => loaded.toSorted()).toEqual([["/assets/music-noir-hurry.mp3", 200], ["/assets/music-noir.mp3", 200]]);
    await page.mouse.move(0, 0);
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-settings-${mode}-${width}.png` });
    expect(await hardToRead(page)).toEqual([]);
    expect(await cutText(page)).toEqual([]);
    expect(await panel.evaluate((node) => node.scrollWidth - node.clientWidth)).toBe(0);
    for (const word of [...await panel.getByRole("heading").all(), panel.getByRole("button")]) expect((await word.boundingBox()).height, "one line").toBeLessThan(48);

    await playing.click();
    await expect(playing).not.toBeChecked();
    await panel.getByRole("button", { name: "Done" }).click();
    await expect(page.getByRole("button", { name: "Settings" })).toBeFocused();
    await expect(page.locator("#sound")).toHaveText("Sound: off");

    await page.goto("/story"); // it has the same panel and remembers the choice
    await page.getByRole("button", { name: "Settings" }).click();
    await expect(panel.getByRole("radio", { name: "Synth noir" })).toBeChecked();
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${info.project.name}-settings-story-${mode}-${width}.png` });
    expect(await cutText(page)).toEqual([]);
  });
}

for (const [mode, width] of [["light", 1280], ["dark", 390], ["light", 320]]) {
  test(`the music can be played and taken home, ${mode}, ${width} px wide`, async ({ page }, { project }) => {
    await page.emulateMedia({ colorScheme: mode });
    await page.setViewportSize({ width, height: 844 });
    await page.goto(width === 390 ? "/story" : "/mysteries");
    await page.getByRole("button", { name: "Settings" }).click();
    await page.getByRole("link", { name: "Download the music" }).click();
    await expect(page).toHaveURL("/take-home");
    await expect(page).toHaveTitle("The soundtrack | On the Fly");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await expect(heading1(page)).toBeFocused();

    const row = page.locator(".tracks li").filter({ hasText: "See you, space detective" });
    await expect(page.locator(".tracks li")).toHaveCount(11);
    await expect(page.locator("main h2")).toHaveText(["The title track", "Slow and smoky", "Dark and hypnotic", "On the chase"]);
    await page.locator("main").getByText("On the chase").click();
    await expect(page.getByRole("button", { name: "Play Bombay 1974" })).toBeHidden();
    await page.locator("main").getByText("On the chase").click();
    await expect(page.getByRole("button", { name: "Play Bombay 1974" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Download all eleven as one album (ZIP, 54 MB)" })).toHaveAttribute("href", "https://files.onthefly.cc/on-the-fly-soundtrack.zip");
    for (const cover of await page.locator(".tracks img").all()) await expect.poll(() => cover.evaluate((one) => one.naturalWidth)).toBe(240);
    await row.getByRole("button", { name: "Play See you, space detective" }).click();
    await expect(page.locator("#sound")).toHaveText("Sound: on");
    await page.getByRole("button", { name: "Play Jazz trio" }).click();
    await expect(page.getByRole("button", { name: /^Stop / })).toHaveCount(1); // only one plays
    await expect(page.getByRole("link", { name: "CC BY 3.0" })).toHaveAttribute("href", "https://creativecommons.org/licenses/by/3.0/"); // the recordings' licence asks for it
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-take-home-${mode}-${width}.png`, fullPage: true });
    expect(await hardToRead(page)).toEqual([]);
    expect(await cutText(page)).toEqual([]);
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    for (const target of await page.locator(":is(.tracks, .album) :is(a, button)").all()) expect((await target.boundingBox()).height).toBeGreaterThanOrEqual(44);
    await page.getByRole("button", { name: "Stop Jazz trio" }).click();
    await expect(page.locator("#sound")).toHaveText("Sound: off");

    const coming = page.waitForEvent("download");
    await row.getByRole("link", { name: /^Download See you, space detective \(MP3, [\d.]+ MB\)$/ }).click();
    const download = await coming;
    expect(download.suggestedFilename().replaceAll("_", " ")).toBe("On the Fly - See you, space detective.mp3"); // WebKit on Linux writes "_" for a space
    expect(readFileSync(await download.path()).subarray(0, 3).toString()).toBe("ID3");
    await page.getByRole("link", { name: "see the postcards" }).click();
    await expect(page).toHaveURL("/postcards");
  });
}

test("Vesper speaks on the page and at a stop, but only with the sound on", async ({ page }) => {
  const voices = [];
  page.on("response", (answer) => answer.url().includes("/assets/voice-") && voices.push([new URL(answer.url()).pathname, answer.status()]));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/vesper");
  const portrait = main(page).getByRole("button");
  await portrait.click();
  await expect(portrait).toContainText("Not so loud");
  await expect(main(page)).toContainText("A computer made the voice");
  await page.locator("#sound").click();
  await expect(page.locator("#sound")).toHaveText("Sound: on");
  expect(voices).toEqual([]);
  await portrait.click();
  await expect(portrait).toContainText("Is that the time?");
  await expect.poll(() => voices).toEqual([["/assets/voice-vesper-page-watch.mp3", 200]]);

  await page.evaluate(() => globalThis.localStorage.setItem("ranks", '{"london":3}'));
  await page.goto("/london");
  await expect(page.locator(".vesper-mode")).toContainText("a voice made by a computer");
  await page.getByRole("button", { name: "Play against Vesper" }).click();
  await expect(page.locator("#sound")).toHaveText("Sound: on");
  const second = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title).cities[1].name, TITLE);
  await page.locator(".board li button", { hasText: second }).click();
  await expect(page.locator(".vesper blockquote")).toHaveText("You travel light. So do I.");
  await expect.poll(() => voices).toEqual([["/assets/voice-vesper-page-watch.mp3", 200], ["/assets/voice-vesper-rush-a.mp3", 200]]);
});

test("music and voices have a switch each, and the sound button turns on what was chosen", async ({ page }) => {
  const loaded = [];
  page.on("response", (answer) => answer.url().endsWith(".mp3") && loaded.push(new URL(answer.url()).pathname));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/vesper");
  const music = page.getByRole("checkbox", { name: "Play music" }), voices = page.getByRole("checkbox", { name: "Play voices" });
  const sound = page.locator("#sound"), portrait = main(page).getByRole("button");
  await page.getByRole("button", { name: "Settings" }).click();
  await voices.check();
  await expect(music).not.toBeChecked();
  await page.getByRole("button", { name: "Done" }).click();
  await expect(sound).toHaveText("Sound: on");
  await portrait.click();
  await expect.poll(() => loaded).toEqual(["/assets/voice-vesper-page-hush.mp3"]);

  await page.reload(); // the choice is remembered
  await page.getByRole("button", { name: "Settings" }).click();
  await expect(voices).toBeChecked();
  await expect(music).not.toBeChecked();
  await music.check();
  await expect(voices).toBeChecked();
  await voices.uncheck();
  await expect(music).toBeChecked();
  await page.getByRole("button", { name: "Done" }).click();
  await expect(sound).toHaveText("Sound: on");
  await portrait.click();
  await expect(portrait).toContainText("Not so loud");
  await sound.click();
  await expect(sound).toHaveText("Sound: off");
  await sound.click();
  await page.getByRole("button", { name: "Settings" }).click();
  await expect(music).toBeChecked();
  await expect(voices).not.toBeChecked();
  expect(loaded).toHaveLength(1);
});

test("Flynn speaks each note of a first chase, on the phone and on the page, and stops when a note is closed", async ({ page }) => {
  const voices = [];
  page.on("response", (answer) => answer.url().includes("/assets/voice-") && voices.push(new URL(answer.url()).pathname.slice(14, -4)));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await page.locator("#sound").click();
  await expect(page.locator("#sound")).toHaveText("Sound: on");
  await page.getByRole("button", { name: "Take the case" }).click();
  await expect.poll(() => voices).toEqual(["flynn-note-ask"]);
  await page.evaluate(() => { // counts when a voice is told to stop
    globalThis.hushed = 0;
    const { hush } = globalThis.Score;
    globalThis.Score.hush = () => { globalThis.hushed++; hush(); };
  });
  await page.getByRole("button", { name: "Got it" }).click();
  expect(await page.evaluate(() => globalThis.hushed)).toBe(1);
  await page.locator(".witness button", { hasText: "Knows the way" }).first().click();
  await expect.poll(() => voices.at(-1)).toMatch(/^flynn-note-go-(city|place)$/);
  await page.locator(".nod-note .primary").click();
  await page.locator(".witness button", { hasText: "Saw the thief" }).first().click();
  await expect.poll(() => voices.at(-1)).toBe("flynn-note-files");
  await page.locator(".nod-note .primary").click();
  await expect.poll(() => voices.at(-1)).toBe("flynn-note-warrant");
  await page.getByRole("button", { name: "Done" }).click();
  await expect.poll(() => voices.at(-1)).toBe("flynn-note-clock");
  await page.getByRole("button", { name: "Got it" }).click();
  await page.getByRole("button", { name: "Phone the bureau" }).click();
  await expect(page.locator("#bureau")).toContainText("Flynn here. One fact is all you need.");
  await expect.poll(() => voices.at(-1)).toBe("flynn-call");
  expect(voices).toHaveLength(6);

  await page.goto("/flynn");
  await expect(main(page)).toContainText("A computer made the voice");
  await heading1(page).click();
  await expect(page.locator("#sound")).toHaveText("Sound: on");
  await main(page).getByRole("button").click();
  await expect.poll(() => voices.at(-1)).toBe("flynn-page-think");
});

test("a soundtrack that does not load leaves the trio playing, and the panel says so", async ({ page }) => {
  await page.route("**/*.mp3", (route) => route.fulfill({ status: 200, body: "not music" }));
  await page.goto("/");
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByRole("radio", { name: "Midnight trumpet" }).check();
  await expect(page.getByRole("dialog").getByRole("status")).toContainText("the jazz trio plays");
  await expect(page.getByRole("checkbox", { name: "Play music" })).toBeChecked();
});

test("the offline game has the panel, but only the trio", async ({ page }) => {
  await page.goto(new URL("../../on-the-fly.html", import.meta.url).href);
  await page.getByRole("button", { name: "Settings" }).click();
  await expect(page.getByRole("checkbox")).toHaveCount(2);
  await expect(page.getByRole("radio")).toHaveCount(0);
  await expect(page.getByRole("dialog").getByRole("link")).toHaveCount(0);
});

const main = (page) => page.locator("main");
const heading1 = (page) => page.getByRole("heading", { level: 1 });

test("all 22 suspects can be met from All mysteries, and each leads to a mystery", async ({ page }) => {
  await page.goto("/mysteries");
  await page.getByRole("link", { name: "Meet the suspects" }).click();
  await expect(page).toHaveURL("/suspects");
  await expect(page).toHaveTitle("The suspects | On the Fly");
  await expect(heading1(page)).toBeFocused();
  const names = await page.locator(".people h2").allTextContents();
  expect(names).toHaveLength(22);
  expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b)));

  await page.getByRole("link", { name: "Kojo Reinke" }).press("Enter");
  await expect(page).toHaveURL("/kojo");
  await expect(page).toHaveTitle("Kojo Reinke | On the Fly");
  await expect(heading1(page)).toBeFocused();
  await expect(page.getByRole("term")).toHaveText(["Hair", "Hobby", "Food", "Accessory", "Home"]);
  await expect(page.getByRole("definition")).toHaveText(["black", "knitting", "pastries", "round glasses", "Berlin"]);
  for (const alt of ["A portrait with black hair and round glasses", "Kojo Reinke three times: smiling, surprised and annoyed"]) {
    const image = page.getByRole("img", { name: alt });
    await image.scrollIntoViewIfNeeded();
    await expect.poll(() => image.evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  }
  await page.getByRole("link", { name: "The Tidal Opal Brooch of Pampa Row" }).click();
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
  await page.goBack();
  await expect(heading1(page)).toHaveText("Kojo Reinke");
  await page.getByRole("link", { name: "All suspects" }).click();
  await expect(heading1(page)).toHaveText("The suspects");

  await page.goto("/ines"); // straight from a shared link
  await expect(heading1(page)).toHaveText("Ines Quill");
  await expect(page.getByRole("definition").last()).toHaveText("Anywhere in the world");
  const titles = await page.locator(".tiles h3").allTextContents();
  expect(titles.length).toBeGreaterThan(3);
  expect(titles).toEqual([...titles].sort((a, b) => a.localeCompare(b)));
});

test("a suspect answers when the portrait is tapped", async ({ page }) => {
  await page.goto("/ines");
  const portrait = main(page).getByRole("button");
  const other = portrait.locator(".other");
  await expect(portrait).toHaveAccessibleName("A portrait with silver hair and green gloves Question Ines");
  await expect(other).toBeHidden();
  await portrait.locator("img").first().click();
  await expect(portrait).toContainText("\u201cMe?\u201d");
  await expect(page.locator("#live")).toHaveText("Ines Quill, surprised: \u201cMe?\u201d");
  await expect.poll(() => other.locator("img").evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  await portrait.press("Enter");
  await expect(portrait).toContainText("\u201cIt was like that when I got here.\u201d");
  const [frame, face] = [await other.boundingBox(), await other.locator("img").boundingBox()];
  expect(face.x + face.width).toBeCloseTo(frame.x + frame.width, 0); // the last of the three faces shows
  await portrait.press("Space");
  await expect(portrait).toContainText("Question Ines");
  await expect(other).toBeHidden();
});

test("the arrested can be met on the result page, and the result stays", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" }); // no flights to skip
  for (const [width, right] of [[390, false], [1280, true]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/lisbon");
    await arrest(page, "The Case of the Silent Nightingale", right);
    const result = await heading1(page).textContent();
    const portrait = page.locator(".arrested");
    await portrait.locator("img").click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByRole("term")).toHaveText(["Hair", "Hobby", "Food", "Accessory", "Home"]);
    const name = await dialog.getByRole("heading").textContent();
    await expect(portrait).toHaveAccessibleName(`Portrait of ${name} About ${name.split(" ")[0]}`);
    await expect.poll(() => dialog.getByRole("img", { name: name + " three times" }).evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
    await expect(dialog).not.toContainText(/thief|guilty|culprit/i);
    expect(await dialog.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
    await dialog.getByRole("button", { name: "Close" }).click();
    await expect(portrait).toBeFocused();
    await expect(heading1(page)).toHaveText(result);
  }
});

test("a suspect in no public mystery says so, and private cases stay out", async ({ page }) => {
  await page.route("**/api/cases", async (route) => {
    const made = (await (await route.fetch()).json()).filter((one) => !one.suspects.some(({ id }) => id === "perin")); // a new case in the repo may have this suspect
    const secret = { ...made[0], id: "00000000-0000-4000-8000-000000000001", title: "A private matter", order: { who: "link" } };
    secret.suspects = [{ ...made[0].suspects[0], id: "perin" }, ...made[0].suspects.slice(1)];
    await route.fulfill({ json: [...made, secret] });
  });
  await page.goto("/perin");
  await expect(main(page)).toContainText("No public mystery yet.");
  await expect(main(page)).not.toContainText("A private matter");
  await expect(main(page).getByRole("link", { name: "Have nod write a new one" })).toHaveAttribute("href", "story");
});

test("the pages of the suspects are the same whoever the thief is, also after the case was solved", async ({ page }) => {
  let thief = 0;
  await page.route("**/api/cases", async (route) => {
    const made = await (await route.fetch()).json();
    await route.fulfill({ json: made.map((one) => ({ ...one, thief: one.suspects[thief].id })) });
  });
  for (const ranks of ["{}", JSON.stringify({ [HARMONIUM]: 2 })]) {
    const seen = [];
    for (thief of [0, 1]) {
      const all = [];
      for (const name of ["suspects", "ines", "bruno", "odette", "casper", "mina"]) {
        await page.goto("/" + name);
        await page.evaluate((to) => globalThis.localStorage.setItem("ranks", to), ranks);
        await page.reload();
        await expect(page.locator(".tiles li").first()).toBeVisible();
        all.push(await main(page).innerHTML());
      }
      seen.push(all);
      // The five look alike too: each says whether the case was solved, and nobody who did it
      const solved = all.slice(1).map((html) => html.split("Solved: ").length - 1);
      expect(solved).toEqual(Array(5).fill(ranks === "{}" ? 0 : 1));
      expect(all.join(" ")).not.toMatch(/thief(?!-[a-z]+\.webp)|guilty|culprit/i);
    }
    expect(seen[0]).toEqual(seen[1]);
  }
});

test("no link leads from a chase to the suspects", async ({ page }) => {
  await page.goto("/lisbon");
  await page.getByRole("button", { name: "Take the case" }).click();
  await expect(page.locator("[data-screen=city]")).toBeVisible();
  await expect(page.getByRole("link")).toHaveCount(0);
  await page.getByRole("button", { name: "Suspect files" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByRole("link")).toHaveCount(0);
});

test("the suspects fit a small phone and a laptop, in light and dark", async ({ page }, { project }) => {
  for (const [mode, width] of [["light", 1280], ["dark", 390], ["light", 320]]) {
    await page.setViewportSize({ width, height: 844 });
    for (const [name, title] of [["suspects", "The suspects"], ["evaristo", "Evaristo Luz"]]) {
      await page.goto("/" + name);
      await expect(heading1(page)).toHaveText(title);
      await expect(page.locator(".tiles li").first()).toBeVisible();
      await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
      expect(await page.evaluate(() => globalThis.document.querySelector("#app").scrollWidth)).toBeLessThanOrEqual(width);
      const colour = (selector) => page.locator(selector).first().evaluate((node) => globalThis.getComputedStyle(node).color);
      if (name === "evaristo") expect(await colour(".page > p a")).toBe(await colour("h1"));
      for (const box of await main(page).getByRole("link").all()) expect((await box.boundingBox()).height).toBeGreaterThanOrEqual(44);
      if (process.env.SHOTS) {
        for (const image of await page.locator("main img").all()) await image.scrollIntoViewIfNeeded();
        await page.waitForLoadState("networkidle");
        await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-${name}-${mode}-${width}.png`, fullPage: true });
      }
    }
  }
});

test("the page of a suspect says so when the server has no mysteries, and works with a blocked storage", async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(globalThis, "localStorage", { get() { throw new Error("blocked"); } }));
  let answer;
  const held = new Promise((resolve) => { answer = resolve; });
  await page.route("**/api/cases", async (route) => { await held; await route.fulfill({ body: "not json" }); });
  await page.goto("/kojo");
  await expect(heading1(page)).toHaveText("Kojo Reinke"); // also while the cases are on their way
  await expect(main(page)).toContainText("One moment...");
  answer();
  await expect(main(page)).toContainText("our server does not answer");
  await expect(main(page)).not.toContainText("No public mystery yet");
  await page.goto("/suspects");
  await expect(page.locator(".people li")).toHaveCount(22);
});

test("the offline game has the suspects, without the faces", async ({ page }) => {
  await page.goto(new URL("../../on-the-fly.html", import.meta.url).href);
  await page.getByRole("link", { name: "All mysteries" }).click();
  await page.getByRole("link", { name: "Meet the suspects" }).click();
  await expect(page.locator(".people li")).toHaveCount(22);
  await page.getByRole("link", { name: "Bhavesh Kapasi" }).click();
  await expect(heading1(page)).toHaveText("Bhavesh Kapasi");
  await expect(main(page).getByRole("link", { name: "The Harbour Lantern" })).toBeVisible();
  await expect(page.locator("main .person img")).toHaveCount(1);
  await expect(page.getByRole("img", { name: "Bhavesh Kapasi three times" })).toHaveCount(0);
  await expect(page.locator("main a[href=story]")).toHaveCount(0);
});

test("Flynn has a page, shows its feelings when questioned, and is no suspect", async ({ page }) => {
  await page.goto("/suspects");
  await page.getByRole("link", { name: "Flynn" }).click();
  await expect(page).toHaveURL("/flynn");
  await expect(page).toHaveTitle("Flynn | On the Fly");
  await expect(heading1(page)).toBeFocused();
  await expect(page.locator(".duties li")).toHaveCount(6);
  for (const image of await page.locator("main img").filter({ visible: true }).all()) {
    await image.scrollIntoViewIfNeeded();
    await expect.poll(() => image.evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  }
  const portrait = main(page).getByRole("button");
  await expect(portrait).toContainText("Question Flynn");
  await portrait.click();
  const face = portrait.locator("img").filter({ visible: true });
  await expect(page.locator("#live")).toHaveText("Flynn, thinking: \u201cI ask the questions here.\u201d");
  await expect(face).toHaveAttribute("src", "assets/flynn-think.webp");
  await expect.poll(() => face.evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  await portrait.press("Enter");
  await expect(portrait).toContainText("\u201cSorry, I have to take this.\u201d");
  await expect(face).toHaveAttribute("src", "assets/flynn-phone.webp");
  await portrait.press("Enter");
  await expect(portrait).toContainText("\u201cVesper said what?\u201d");
  await expect(face).toHaveAttribute("src", "assets/flynn-frown.webp");
  await portrait.press("Enter");
  await expect(portrait).toContainText("\u201cNo further questions.\u201d");
  await expect(face).toHaveAttribute("src", "assets/flynn-tired.webp");
  await portrait.press("Space");
  await expect(portrait).toContainText("Question Flynn");
  await page.getByRole("link", { name: "Meet the suspects" }).click();
  await expect(page.locator(".people li")).toHaveCount(22);
  await expect(page.locator(".people")).not.toContainText("Flynn");
  await page.goto("/how");
  await expect(page.getByRole("link", { name: "Flynn" })).toHaveAttribute("href", "flynn");

  await page.goto(new URL("../../on-the-fly.html#flynn", import.meta.url).href);
  await expect(heading1(page)).toHaveText("Flynn");
  await expect.poll(() => main(page).getByRole("button").locator("img").first().evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
});

test("Vesper has a page, answers when questioned, and says when Vesper mode opens", async ({ page }) => {
  await page.goto("/suspects");
  await page.getByRole("link", { name: "Vesper" }).click();
  await expect(page).toHaveURL("/vesper");
  await expect(page).toHaveTitle("Vesper | On the Fly");
  await expect(page.locator(".duties li")).toHaveCount(6);
  for (const image of await page.locator("main img").filter({ visible: true }).all()) {
    await image.scrollIntoViewIfNeeded();
    await expect.poll(() => image.evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  }
  const portrait = main(page).getByRole("button");
  for (const words of ["Not so loud", "Is that the time", "a very personal question", "You thought", "Give my love to Flynn", "Question Vesper"]) {
    await portrait.press("Enter");
    await expect(portrait).toContainText(words);
  }
  await expect(main(page)).toContainText("Solve a case as chief inspector, and its briefing offers it.");
  await keep(page, { ranks: '{"london":3}' });
  await page.reload();
  await expect(main(page)).toContainText("Every case you have solved as chief inspector offers it");
  await main(page).getByRole("link", { name: "Flynn" }).click();
  await main(page).getByRole("link", { name: "Vesper" }).click();
  await expect(heading1(page)).toHaveText("Vesper");
});

test("the tour loads its video only when it is pressed, and says so when it does not come", async ({ page }) => {
  const asked = [];
  await page.route("https://files.onthefly.cc/**", (route) => { asked.push(route.request().url()); return route.fulfill({ status: 200, body: "not a video" }); });
  await page.goto("/story");
  await expect(page.locator(".foot").getByRole("link", { name: "The tour" })).toHaveAttribute("href", "tour");
  expect(readFileSync(new URL("../../game/error.html", import.meta.url), "utf8")).toContain('<a href="/tour">');
  await page.goto("/");
  await expect(page.locator(".foot").getByRole("link", { name: "The tour" })).toHaveAttribute("href", "tour");
  await main(page).getByRole("link", { name: "Watch the tour" }).click();
  await expect(page).toHaveURL("/tour");
  await page.goto("/how");
  await main(page).getByRole("link", { name: "Watch the tour" }).click();
  await expect(page).toHaveURL("/tour");
  await expect(page).toHaveTitle("The tour | On the Fly");
  await expect(heading1(page)).toBeFocused();
  const video = page.locator("video");
  await expect(video).toHaveJSProperty("controls", true);
  await expect(video).toHaveJSProperty("playsInline", true); // or an iPhone leaves the page for it
  for (const [mode, width] of [["light", 1280], ["dark", 390], ["light", 320]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    expect(await hardToRead(page)).toEqual([]);
    expect(await cutText(page)).toEqual([]);
  }
  const sorry = page.getByText("The video did not load");
  await expect(sorry).toBeHidden();
  expect(asked).toEqual([]);
  await video.evaluate((one) => { one.play().catch(() => {}); });
  await expect(sorry).toBeVisible();
  expect(asked[0]).toBe("https://files.onthefly.cc/on-the-fly-tour-2.mp4"); // the rules of the page let it through
  for (const [name, url] of [["How it works", "/how"], ["Why nod", "/why-nod"], ["Play a mystery", "/"]]) {
    await main(page).getByRole("link", { name }).click();
    await expect(page).toHaveURL(url);
    await page.goBack();
  }
});

test("a page says why nod, thanks it by link, and shows only abstract pictures", async ({ page }) => {
  await page.goto("/how");
  await page.getByRole("link", { name: "Why nod?" }).click();
  await expect(page).toHaveURL("/why-nod");
  await expect(page).toHaveTitle("Why nod | On the Fly");
  await expect(heading1(page)).toBeFocused();
  await expect(main(page).getByRole("link", { name: "nod", exact: true })).toHaveAttribute("href", "https://github.com/n8n-io/nod");
  await expect(main(page)).toContainText("n8n does not run or endorse it");
  await expect(main(page).getByRole("link", { name: "Have nod write yours" })).toHaveAttribute("href", "story");
  await expect(page.locator("main ol.tiles li")).toHaveCount(3);
  for (const name of ["It takes your wishes", "It looks for a real theft", "It lets you watch"]) await expect(main(page).getByRole("heading", { level: 3, name })).toBeVisible();
  for (const image of await page.locator("main img").all()) {
    await expect(image).toHaveAttribute("src", /^assets\/why-nod-/);
    await expect(image).toHaveAttribute("alt", "");
    await image.scrollIntoViewIfNeeded();
    await expect.poll(() => image.evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  }
  for (const [mode, width] of [["light", 1280], ["dark", 390], ["light", 320]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
    expect(await page.evaluate(() => globalThis.document.querySelector("#app").scrollWidth)).toBeLessThanOrEqual(width);
  }
  await page.goto("/flynn");
  await page.getByRole("link", { name: "Why we chose nod" }).click();
  await expect(page).toHaveURL("/why-nod");
});

for (const name of ["flynn", "vesper"]) test(`the page of ${name} fits a small phone and a laptop, in light and dark`, async ({ page }) => {
  for (const [mode, width] of [["light", 1280], ["dark", 390], ["light", 320]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/" + name);
    await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
    expect(await page.evaluate(() => globalThis.document.querySelector("#app").scrollWidth)).toBeLessThanOrEqual(width);
    const link = main(page).getByRole("link", { name: "Meet the suspects" });
    expect((await link.boundingBox()).height).toBeGreaterThanOrEqual(44);
    expect(await link.evaluate((node) => globalThis.getComputedStyle(node).color)).toBe(await heading1(page).evaluate((node) => globalThis.getComputedStyle(node).color));
  }
});

const rowOf = (page, title) => page.locator(".gallery").filter({ has: page.getByRole("heading", { level: 2, name: title }) });
const toCollect = (page) => rowOf(page, "Still to collect");
/** Its tile on the shelf of the mysteries that nobody has played here. */
const firstOf = (page, title) => toCollect(page).locator("li").filter({ has: page.getByRole("link", { name: "Play " + title, exact: true }) });
const keep = (page, kept) => page.evaluate((all) => { for (const [key, value] of Object.entries(all)) globalThis.localStorage.setItem(key, value); }, kept);
const allCases = (page) => page.evaluate(() => globalThis.CASES);

test("a new visitor sees the first postcard of each mystery, and nothing about the other places", async ({ page }) => {
  await page.goto("/mysteries");
  const requests = [];
  page.on("request", (request) => requests.push(request.url()));
  await page.getByRole("link", { name: "See the postcards" }).click();
  await expect(page).toHaveURL("/postcards");
  await expect(page).toHaveTitle("The postcards | On the Fly");
  await expect(heading1(page)).toBeFocused();
  const cases = await allCases(page);
  await expect(page.locator(".gallery")).toHaveCount(1);
  await expect(toCollect(page).locator("summary")).toContainText(cases.length + " mysteries");
  await expect(toCollect(page)).toContainText("The first postcard is on the house.");
  await expect(page.locator(".gallery li")).toHaveCount(cases.length);
  for (const one of cases) {
    const row = firstOf(page, one.title);
    await expect(row.getByRole("button", { name: one.cities[0].name, exact: true })).toBeVisible();
    await row.scrollIntoViewIfNeeded();
    const html = await row.evaluate((node) => node.outerHTML);
    for (const { id, name } of one.cities.slice(1)) {
      expect(html).not.toContain(name);
      expect(html).not.toContain(`-${id}.`);
    }
  }
  // Not in what is downloaded either, except where a place opens another mystery
  const open = new Set(cases.map((one) => one.cities[0].id));
  for (const { id } of cases.flatMap((one) => one.cities)) if (!open.has(id)) expect(requests.filter((url) => url.includes(`-${id}.`))).toEqual([]);
});

test("the gallery keeps what a chase earned, and a shorter one takes nothing away", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  const cities = (await allCases(page)).find((one) => one.title === TITLE).cities.map((city) => city.name);
  const row = rowOf(page, TITLE);
  for (const stops of [3, 1]) {
    await page.getByRole("button", { name: "Take the case" }).click();
    for (const name of cities.slice(1, stops)) await page.locator(".board li button", { hasText: name }).click();
    await expect(page.getByRole("link")).toHaveCount(0); // none leads out of a chase
    await giveUp(page).click();
    await reallyGiveUp(page).press("Enter");
    await expect(trailCold(page)).toBeVisible();
    await page.getByRole("link", { name: "All your postcards" }).press("Enter");
    await expect(heading1(page)).toHaveText("The postcards");
    await expect(row).toContainText("2 missing");
    await expect(page.getByText("3 collected, from 1 mystery.")).toBeVisible();
    await expect(row.getByRole("link", { name: "Play it again " + TITLE, exact: true })).toBeVisible();
    await expect(firstOf(page, TITLE)).toHaveCount(0);
    await expect(row.locator("li")).toHaveCount(4); // and nod's
    await expect(page.locator(".gallery h2").first()).toHaveText(TITLE); // the started ones come first
    for (const name of cities.slice(3)) await expect(row).not.toContainText(name);
    await page.reload();
    await expect(row).toContainText("2 missing");
    await page.goto("/london");
  }
  // A chase that was left adds nothing
  await page.goto("/lisbon");
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.goto("/postcards");
  await expect(firstOf(page, "The Case of the Silent Nightingale")).toHaveCount(1);
  await expect(rowOf(page, "The Case of the Silent Nightingale")).toHaveCount(0);
});

test("a case solved before there was a gallery shows all its postcards, and each opens to download", async ({ page }) => {
  await page.goto("/how");
  await keep(page, { ranks: '{"london":1}', posters: "{broken" });
  await page.goto("/postcards");
  const row = rowOf(page, TITLE);
  await expect(row).toBeVisible();
  await expect(row).not.toContainText("missing");
  await expect(row.locator("li")).toHaveCount(6);
  for (const at of [4, 5]) {
    const small = row.getByRole("button").nth(at);
    await small.click(); // Safari leaves the focus elsewhere after a click
    const dialog = page.getByRole("dialog");
    const button = dialog.getByRole("button", { name: /^Download/ });
    await expect(button).toBeEnabled();
    const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
    expect(download.suggestedFilename()).toMatch(/^on-the-fly-[a-z-]+\.jpg$/);
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(small).toBeFocused();
  }
});

test("each group of postcards folds, and stays closed after a visit to a case", async ({ page }) => {
  await page.goto("/how");
  await keep(page, { posters: '{"london":3,"lisbon":2}' });
  await page.goto("/postcards");
  const london = rowOf(page, TITLE), lisbon = rowOf(page, "The Case of the Silent Nightingale");
  await expect(page.locator(".gallery[open]")).toHaveCount(3);
  await london.locator("summary").focus();
  await page.keyboard.press("Enter");
  await expect(london.locator("ul")).toBeHidden();
  await expect(london).toContainText("2 missing"); // the line of a closed group still says it
  await toCollect(page).locator("summary").click();
  await expect(toCollect(page).locator("ul")).toBeHidden();
  await expect(lisbon.locator("ul")).toBeVisible();

  await lisbon.getByRole("link", { name: /^Play it again/ }).click();
  await expect(heading1(page)).toHaveText("The Case of the Silent Nightingale");
  await page.goBack();
  await expect(lisbon.locator("ul")).toBeVisible();
  await expect(london.locator("ul")).toBeHidden();

  // A search looks into closed groups too, and leaves them as they were
  await page.getByRole("searchbox", { name: "Search" }).fill("luggage");
  await expect(london.locator("ul")).toBeVisible();
  await page.getByRole("searchbox", { name: "Search" }).fill("");
  await expect(london.locator("ul")).toBeHidden();
  await london.locator("summary").click();
  await expect(london.locator("ul")).toBeVisible();
});

test("search, place and some missing narrow the postcards, and tell of no place that was not reached", async ({ page }) => {
  await page.goto("/how");
  await keep(page, { ranks: '{"london":1}', posters: '{"lisbon":3}' });
  await page.goto("/postcards");
  await expect(toCollect(page).locator("li").nth(3)).toBeVisible(); // the cases are known
  const cases = await allCases(page);
  const count = 5 + 3 + cases.length - 2;
  const { search, where, found } = filters(page);
  const missing = page.getByRole("button", { name: "Some missing" });
  const london = rowOf(page, TITLE), lisbon = rowOf(page, "The Case of the Silent Nightingale");
  await expect(found).toHaveText(count + " postcards");

  await search.fill("kyoto"); // one postcard of a row, without Flynn's
  await expect(london.locator("li:visible")).toHaveText(["Kyoto"]);
  await expect(lisbon).toBeHidden();
  await search.fill("nightingale"); // a whole row, with Flynn's
  await expect(lisbon.locator("li:visible")).toHaveCount(4);
  await expect(found).toHaveText(`3 of ${count} postcards`);
  const hidden = cases.find((one) => one.title === "The Case of the Silent Nightingale").cities[4].name;
  await search.fill(hidden);
  await expect(lisbon).toBeHidden();

  await search.fill("");
  await missing.click();
  await expect(missing).toHaveAttribute("aria-pressed", "true");
  await expect(london).toBeHidden(); // it has all five
  await expect(lisbon).toBeVisible();
  await where.selectOption("Berlin");
  await expect(toCollect(page).locator("li:visible")).toHaveCount(8);
  await expect(found).toHaveText(`8 of ${count} postcards, Berlin`);
  await search.fill("nothing like this");
  await expect(page.locator(".gallery:visible")).toHaveCount(0);
  await expect(found).toHaveText("No postcard fits that.");
  await page.getByRole("button", { name: "Show all postcards" }).click();
  await expect(found).toHaveText(count + " postcards");
  await expect(found).toBeFocused();

  // "All mysteries" does not look for the same thing
  await search.fill("kyoto");
  await page.getByRole("link", { name: "All mysteries" }).first().click();
  await expect(heading1(page)).toHaveText("All mysteries");
  await expect(search).toHaveValue("");
});

test("old links to the posters open the postcards, with the ones earned before", async ({ page }) => {
  await page.goto("/");
  await keep(page, { posters: '{"london":3}' }); // the postcards were called posters when these were earned
  for (const link of ["/posters", "/#posters"]) {
    await page.goto("about:blank");
    await page.goto(link);
    await expect(page).toHaveURL("/postcards");
    await expect(heading1(page)).toHaveText("The postcards");
    await expect(rowOf(page, TITLE)).toContainText("2 missing");
  }
  await page.goto(new URL("../../on-the-fly.html#posters", import.meta.url).href);
  await expect(heading1(page)).toHaveText("The postcards");
});

test("a postcard without its picture is left out of the gallery", async ({ page }) => {
  await page.route(/assets\/card-lisbon/, (route) => route.fulfill({ contentType: "image/jpeg", body: "" }));
  await page.goto("/postcards");
  await toCollect(page).locator("li").last().scrollIntoViewIfNeeded(); // the oldest mysteries are at the end of the shelf
  await expect(firstOf(page, "The Case of the Silent Nightingale")).toHaveCount(0);
  expect(await page.locator(".gallery li").count()).toBeGreaterThan(3);
});

test("the gallery works with a blocked storage and in the offline game", async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(globalThis, "localStorage", { get() { throw new Error("blocked"); } }));
  await page.goto(new URL("../../on-the-fly.html", import.meta.url).href + "#london");
  await page.getByRole("button", { name: "Take the case" }).click();
  await giveUp(page).click();
  await reallyGiveUp(page).press("Enter");
  await page.getByRole("link", { name: "All your postcards" }).press("Enter");
  await expect(rowOf(page, TITLE)).toContainText("4 missing");
  await expect(rowOf(page, TITLE).locator("li")).toHaveCount(2); // nod's shows that the chase was kept, until the page is closed
});

test("the gallery fits a small phone and a laptop, in light and dark", async ({ page }, { project }) => {
  await page.goto("/how");
  await keep(page, { ranks: '{"london":1}', posters: '{"lisbon":3}' });
  for (const [mode, width] of [["light", 1280], ["dark", 390], ["light", 320]]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/postcards");
    await expect(toCollect(page).locator("li").nth(3)).toBeVisible();
    await page.evaluate((to) => { globalThis.document.documentElement.dataset.mode = to; }, mode);
    expect(await page.evaluate(() => globalThis.document.querySelector("#app").scrollWidth)).toBeLessThanOrEqual(width);
    // Only the shelf moves sideways, not the page
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    // The shelf can be moved sideways, and stands below each other with "Easier to read"
    const slides = () => toCollect(page).locator("ul").evaluate((node) => node.scrollWidth > node.clientWidth);
    expect(await slides()).toBe(true);
    await page.evaluate(() => { globalThis.document.documentElement.dataset.easy = ""; });
    expect(await slides()).toBe(false);
    await page.evaluate(() => { delete globalThis.document.documentElement.dataset.easy; });
    const lines = page.locator(".quip");
    for (const line of await lines.all()) expect(await line.evaluate((node) => node.scrollHeight <= node.clientHeight + 1)).toBe(true);
    for (const target of await page.locator(".gallery :is(a, button, summary)").all()) expect((await target.boundingBox()).height).toBeGreaterThanOrEqual(44);
    await page.locator(".gallery button").first().click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByRole("button", { name: /^Download/ })).toBeEnabled();
    expect(await dialog.evaluate((node) => node.scrollHeight <= node.clientHeight && node.scrollWidth <= node.clientWidth)).toBe(true);
    expect(await dialog.locator("canvas").evaluate((card) => card.clientWidth)).toBeGreaterThan(Math.min(280, width * 0.75)); // large, on a phone too
    if (process.env.SHOTS) {
      await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-postcard-${mode}-${width}.png` });
      await page.keyboard.press("Escape");
      for (const image of await page.locator("main img").all()) await image.scrollIntoViewIfNeeded();
      await page.waitForLoadState("networkidle");
      await page.screenshot({ path: `${process.env.SHOTS}/${project.name}-postcards-${mode}-${width}.png`, fullPage: true });
    }
  }
});

test("a private case played from somebody's link keeps its postcards in this browser, and only there", async ({ page }) => {
  const id = "00000000-0000-4000-8000-000000000002";
  await page.route("**/api/case/" + id, async (route) => {
    const [made] = await (await page.request.get("/api/cases")).json();
    await route.fulfill({ json: { ...made, id, title: "A friend's mystery", order: { who: "link" } } });
  });
  await page.goto("/postcards");
  await expect(toCollect(page).locator("li").nth(3)).toBeVisible();
  await expect(page.getByText("A friend's mystery")).toHaveCount(0);
  await keep(page, { posters: JSON.stringify({ [id]: 2 }) });
  await page.reload();
  await expect(rowOf(page, "A friend's mystery")).toContainText("3 missing");
});

test("without the server the gallery says that postcards may be missing", async ({ page }) => {
  await page.route("**/api/cases", (route) => route.fulfill({ body: "not json" }));
  await page.goto("/postcards");
  await expect(page.getByText("our server does not answer")).toBeVisible();
  await expect(page.locator(".gallery li")).toHaveCount(2); // the built-in ones
  await page.unroute("**/api/cases");
  await page.reload();
  await expect(toCollect(page).locator("li").nth(3)).toBeVisible();
  await expect(page.getByText("our server does not answer")).toBeHidden();
});

test("a full storage does not hide a postcard that was just earned", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/how");
  await keep(page, { posters: '{"london":1}' });
  await page.goto("/london");
  await page.evaluate(() => { globalThis.Storage.prototype.setItem = () => { throw new Error("full"); }; });
  const { cities } = (await allCases(page)).find((one) => one.title === TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();
  await page.locator(".board li button", { hasText: cities[1].name }).click();
  await giveUp(page).click();
  await reallyGiveUp(page).press("Enter");
  await page.getByRole("link", { name: "All your postcards" }).press("Enter");
  await expect(rowOf(page, TITLE)).toContainText("3 missing");
});

test("the gallery is the same whoever the thief is, and Back closes an open postcard", async ({ page }) => {
  let thief = 0;
  await page.route("**/api/cases", async (route) => {
    const made = await (await route.fetch()).json();
    await route.fulfill({ json: made.map((one) => ({ ...one, thief: one.suspects[thief].id })) });
  });
  await page.goto("/how");
  await keep(page, { ranks: JSON.stringify({ [HARMONIUM]: 2 }) });
  const seen = [];
  for (thief of [0, 1]) {
    await page.goto("/postcards");
    await expect(rowOf(page, "The Lamplight Harmonium")).toBeVisible();
    seen.push(await main(page).innerHTML());
  }
  expect(seen[0]).toBe(seen[1]);
  await page.goto("/mysteries");
  await page.getByRole("link", { name: "See the postcards" }).click();
  await page.locator(".gallery button").first().click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.goBack();
  await expect(heading1(page)).toHaveText("All mysteries");
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("How it works says that the cases are written with nod, links to it, and calls the detective ours", async ({ page }) => {
  await page.goto("/how");
  const first = page.locator(".tiles li").first();
  await expect(first).toContainText("The cases are written with nod, an AI agent by n8n.");
  await expect(first).toContainText("The detective in the picture is ours");
  const link = first.getByRole("link", { name: "nod", exact: true });
  await expect(link).toHaveAttribute("href", "https://github.com/n8n-io/nod");
  await expect(link).toHaveCSS("display", "inline");
  await expect(first.getByRole("img")).toHaveAccessibleName(/android in a black hat and trench coat/);
});

test("no link has the blue or the purple of the browser", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("ranks", '{"lisbon":3}'));
  for (const path of ["/", "/lisbon", "/mysteries", "/how", "/privacy", "/whats-new", "/suspects", "/ines", "/flynn", "/vesper", "/why-nod", "/postcards", "/take-home", "/tour", "/story", "/one-day-in-mumbai"]) {
    await page.goto(path);
    await expect(heading1(page)).toBeVisible();
    expect(await page.locator("a").count(), path).toBeGreaterThan(0);
    // The page cannot see the colour of a visited link, but a colour of our own also counts for those.
    expect(await page.locator("a").evaluateAll((links) => links.filter((a) => globalThis.getComputedStyle(a).color === "rgb(0, 0, 238)").map((a) => a.textContent)), path).toEqual([]);
  }
  await page.goto("/lisbon");
  await expect(page.locator(".vesper-mode a")).toHaveText("Vesper");
});

test("Vesper mode opens on a case solved as chief inspector, and Vesper answers how it is played", async ({ page, counted }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/london");
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
  await expect(page.locator(".vesper-mode")).toHaveCount(0);
  await page.evaluate(() => globalThis.localStorage.setItem("ranks", '{"lisbon":3,"london":2}')); // another case does not count, nor does a lower rank
  await page.reload();
  await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
  await expect(page.locator(".vesper-mode")).toHaveCount(0);
  await page.evaluate(() => globalThis.localStorage.setItem("ranks", '{"london":3}'));
  await page.reload();
  await expect(page.locator(".vesper-mode h2")).toHaveText("Vesper mode Beta");
  await page.getByRole("button", { name: "Play against Vesper" }).click();
  await expect(page.locator(".vesper")).toHaveCount(0); // no move at the first stop
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  const note = page.locator(".vesper");
  const go = (index) => page.locator(".board li button", { hasText: cities[index].name }).click();

  await go(1); // nobody asked, so the meeting comes earlier
  await expect(note).toContainText("The meeting is 2 hours earlier.");
  await expect(note.locator("img")).toHaveAttribute("src", /vesper-watch/);
  await expect.poll(() => note.locator("img").evaluate((node) => node.naturalWidth)).toBeGreaterThan(0);
  await expect(page.locator("#live")).toContainText("A note from Vesper: You travel light.");
  await expect(page.locator(".clock .left")).toContainText("to Vesper");
  for (let n = 0; n < 3; n++) await page.locator(".witness button").first().click();
  await go(2); // everybody asked, so one who knows the way is warned
  await expect(note).toContainText("you win back 1 hour.");
  await expect(note).toContainText("That question takes 2 hours longer.");
  await page.reload();
  await goOn(page).click();
  await expect(note).toContainText("That question takes 2 hours longer."); // kept with the chase
  await page.locator(".board li button", { hasText: cities[2].flights.find((one) => one.to !== cities[3].id).name }).click();
  await expect(note).toContainText("Vesper will enjoy that one.");
  await expect(note.locator("img")).toHaveAttribute("src", /flynn-frown/);
  await page.getByRole("button", { name: "Pick up the trail" }).click();
  await go(3);
  await expect(note).toContainText(/You cannot phone the bureau at this stop|warned a witness|did not wait/);
  expect((await page.locator("#app").boundingBox()).width).toBeLessThanOrEqual(page.viewportSize().width);
  await go(4);
  await page.getByRole("button", { name: "Make the arrest" }).click();
  await page.getByRole("radio", { name: suspects.find((one) => one.id === thief).name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.locator("#arrest").click();
  await expect(note).toHaveText(/^Vesper made \d moves?, and you beat \d\. “.+”$/);
  for (const width of [320, 390, 1280]) { // the portrait of the arrested may not squeeze it
    await page.setViewportSize({ width, height: 800 });
    expect((await note.boundingBox()).width).toBeGreaterThan(250);
  }
  await expect.poll(() => counted.map((one) => one.what)).toContain("vesper");
});

test("the pages do not scroll sideways on a 320 px screen", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  for (const address of ["/", "/how", "/mysteries", "/suspects", "/whats-new"]) {
    await page.goto(address);
    await expect(page.locator("h1")).toBeVisible();
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth), address).toBe(320);
  }
});
