import { expect, test as base } from "@playwright/test";

// Every test fails on a console error, a script error, a failed request, or a request to anywhere but the test server.
const test = base.extend({
  page: async ({ page, baseURL }, use) => {
    const problems = [];
    page.on("console", (message) => message.type() === "error" && problems.push("console: " + message.text()));
    page.on("pageerror", (error) => problems.push("script: " + error.message));
    page.on("response", (response) => response.status() >= 400 && problems.push(response.status() + " " + response.url()));
    await page.route(/^https?:/, (route) => {
      const request = route.request();
      if (request.url().startsWith(baseURL + "/") && request.method() === "GET") return route.continue();
      problems.push("not allowed: " + request.method() + " " + request.url());
      return route.abort();
    });
    await use(page);
    expect(problems).toEqual([]);
  },
});

const TITLE = "The Heavy Luggage Affair"; // case.js, built in

test("a shared link has a title, a text and a picture", async ({ page }) => {
  for (const path of ["/", "/story"]) {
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

async function playToTheEnd(page) {
  await page.getByRole("link", { name: "All mysteries" }).click();
  await page.getByRole("link", { name: TITLE }).click();
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  const { cities, suspects, thief } = await page.evaluate((title) => globalThis.CASES.find((one) => one.title === title), TITLE);
  await page.getByRole("button", { name: "Take the case" }).click();

  const place = (name) => page.locator("[data-screen=city] h1", { hasText: name });
  const travel = async (name) => {
    await page.locator(".board li button", { hasText: name }).click();
    await page.getByRole("button", { name: "Skip" }).click();
  };

  // One wrong turn, then the right route, with a question in every place.
  const wrong = cities[0].flights.find((flight) => flight.to !== cities[1].id);
  await travel(wrong.name);
  await expect(page.getByText(wrong.wrongLine)).toBeVisible();
  await page.getByRole("button", { name: "Pick up the trail" }).click();
  await expect(page.locator(".board li button", { hasText: wrong.name })).toBeDisabled();

  for (const [index, city] of cities.entries()) {
    await expect(place(city.name)).toBeVisible();
    await page.locator(".witness button").first().click();
    await expect(page.locator(".asked blockquote")).toHaveText(city.witnesses[0].says);
    if (index < cities.length - 1) await travel(cities[index + 1].name);
  }

  await page.getByRole("button", { name: "Make the arrest" }).click();
  const { name } = suspects.find((one) => one.id === thief);
  await page.getByRole("radio", { name }).check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Arrest " + name }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Case closed" })).toBeVisible();
  await expect(page.locator(".trail li")).toHaveCount(cities.length + 1);
}

test("a built-in case can be played from start to finish", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Have nod write a new one" })).toBeVisible(); // the server answered
  await playToTheEnd(page);
});

test("the offline game can be played from start to finish", async ({ page }) => {
  await page.goto(new URL("../../on-the-fly.html", import.meta.url).href);
  await playToTheEnd(page);
  await expect(page.getByRole("button", { name: "Next case" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Share" })).toHaveCount(0); // a file has no address to share
});

test("a case can be ordered and followed on the story page", async ({ page }) => {
  // Nothing here reaches the server: a real order costs money.
  const ready = { id: 1, status: "done", step: "paint", title: "A test case", says: "Done." };
  let job;
  await page.route("**/api/job", (route) => route.fulfill({ json: { status: "idle", writing: 0, waiting: 0 } }));
  await page.route("**/api/job/1", (route) => route.fulfill({ json: job }));
  await page.route("**/api/credit", (route) => route.fulfill({ json: { outOfCredit: false } }));
  await page.route("**/api/live/1", (route) => route.fulfill({ contentType: "text/event-stream", body: 'data: {"doing": "Reading a page"}\n\n' }));
  let order;
  await page.route("**/api/new", (route) => {
    order = route.request().postDataJSON();
    job = { id: 1, status: "queued", ahead: 2, says: "In the tray." };
    return route.fulfill({ json: job });
  });

  await page.goto("/story");
  await page.getByRole("radio", { name: "Mumbai" }).check();
  await expect(page.locator("#place")).toHaveText("Mumbai");
  await page.locator("#order button").click();
  await expect(page.locator("#fact")).toContainText("2 ahead of yours");
  await expect(page).toHaveURL(/story\?case=1$/);
  await page.reload(); // the address brings people back to their own case
  await expect(page.locator("#fact")).toContainText("2 ahead of yours");

  job = { ...ready, status: "running", step: "research" };
  await expect(page.locator("#doing")).toHaveText("Reading a page");
  expect(order.place).toBe("mumbai");

  job = ready;
  await expect(page.locator("#take")).toHaveAttribute("href", "./?case=1");
});

test("your own cases are listed for you, whatever their state, and for nobody else", async ({ page, browser, baseURL }) => {
  const id = (n) => `00000000-0000-4000-8000-00000000000${n}`;
  const jobs = {
    [id(1)]: { status: "failed", place: "world", reason: "unfair" },
    [id(2)]: { status: "done", place: "berlin", title: "A private case" },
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
  await page.clock.install();
  await page.goto("/#mysteries");
  const rows = page.locator(".yours li");
  await expect(rows).toHaveText([/No answer/, /Being written/, /A private case/, /Could not be written/]);
  down = "";
  await page.clock.runFor(6000);
  await expect(rows).toHaveText([/2 ahead of yours.*Watch/, /Being written.*Watch/, /A private case.*Ready.*Play.*Copy link/, /Could not be written.*Try again/]);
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
  await other.goto("/#mysteries");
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

test("the ending leads to the next case, and leaves out private and solved ones", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" }); // no flights to skip
  await page.goto("/#london");
  const heading = page.getByRole("heading", { level: 1 });
  await expect(heading).toHaveText(TITLE);
  // Three cases are left: this one, a private one and one more.
  const other = await page.evaluate(() => {
    const { CASES } = globalThis;
    CASES.splice(2);
    CASES.splice(1, 0, { ...CASES[1], id: "private", order: { who: "link" } });
    return CASES[2].title;
  });
  const main = page.locator(".ending .primary");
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

test("a result can be shared without naming the thief", async ({ page, baseURL }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript(() => {
    const { navigator } = globalThis;
    Object.defineProperty(navigator, "share", { value: undefined, writable: true });
    Object.defineProperty(navigator, "clipboard", { value: { writeText: async (text) => { globalThis.sent = text; } } });
  });
  await page.goto("/#" + HARMONIUM);
  const title = "The Lamplight Harmonium";
  const share = page.getByRole("button", { name: "Share" });
  const link = `${baseURL}/?case=${HARMONIUM}`;

  const thief = await arrest(page, title);
  await share.click();
  await expect(page.getByRole("button", { name: "Link copied" })).toBeVisible();
  const copied = await page.evaluate(() => globalThis.sent);
  expect(copied).toMatch(/^I solved The Lamplight Harmonium with \d+ h( \d+ min)? to spare\. Can you\? http/);
  expect(copied.endsWith(link)).toBe(true);
  for (const word of thief.split(" ")) expect(copied).not.toContain(word);

  // With the device's own share menu, after a loss.
  await page.evaluate(() => { globalThis.navigator.share = async (data) => { globalThis.sent = data; }; });
  await page.getByRole("button", { name: "Play again" }).click();
  await arrest(page, title, false);
  await share.click();
  expect(await page.evaluate(() => globalThis.sent)).toEqual({ text: title + " got away from me. Can you do better?", url: link });
});

test("at a stop, the time bar and the first witness fit, and the next picture is fetched", async ({ page }) => {
  for (const [width, height] of [[390, 844], [600, 900], [1280, 800]]) {
    await page.setViewportSize({ width, height });
    await page.goto("/?case=" + HARMONIUM);
    await expect(page.getByRole("button", { name: "Take the case" })).toBeVisible();
    const next = await page.evaluate((id) => globalThis.CASES.find((one) => one.id === id).cities[1].id, HARMONIUM);
    if (width === 390) {
      const fetched = page.waitForResponse((response) => response.url().endsWith(`/city-${next}.jpg`));
      await page.getByRole("button", { name: "Take the case" }).click();
      await fetched;
    } else await page.getByRole("button", { name: "Take the case" }).click();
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

test("a case ordered on the story page is listed after going back", async ({ page }) => {
  const id = "00000000-0000-4000-8000-000000000001";
  await page.route("**/api/job/*", (route) => route.fulfill({ json: { id, status: "running", place: "mumbai" } }));
  await page.clock.install();
  await page.goto("/#mysteries");
  await expect(page.getByRole("heading", { name: "All mysteries" })).toBeVisible();
  // What the browser does when it shows a page from memory. Playwright switches the real thing off.
  await page.evaluate((one) => {
    localStorage.setItem("ordered", JSON.stringify({ [one]: one }));
    globalThis.dispatchEvent(new globalThis.PageTransitionEvent("pageshow", { persisted: true }));
  }, id);
  await page.clock.runFor(6000);
  await expect(page.locator(".yours li")).toContainText("Being written");
});

test("when the day's cases are used up, the story page says until when and offers a finished one", async ({ page }) => {
  const again = new Date(2026, 11, 28, 1).getTime();
  await page.route("**/api/job", (route) => route.fulfill({ json: { status: "idle", writing: 0, waiting: 0, again } }));
  await page.route("**/api/credit", (route) => route.fulfill({ json: { outOfCredit: false } }));
  await page.goto("/story");
  await expect(page.locator("#intro")).toContainText(/possible from 0?1:00/);
  await expect(page.locator("#order button")).toBeDisabled();
  await expect(page.getByRole("link", { name: "Play a finished case" }).first()).toBeVisible();
});

const play = (page) => page.getByRole("link", { name: /^Play the .+ case$/ });

test("the home page shows one city after another, and the button plays the one on screen", async ({ page }) => {
  const cities = new Set();
  page.on("request", (request) => /(sunset|night)-/.test(request.url()) && cities.add(request.url().split("/").at(-1)));
  await page.clock.install();
  await page.goto("/", { waitUntil: "networkidle" });
  await expect(play(page)).toHaveText("Play the Lisbon case");
  expect([...cities].sort()).toEqual(["sunset-lisbon.jpg", "sunset-mumbai.jpg"]); // this one and the next, not all twelve
  await page.clock.runFor(4100);
  await expect(play(page)).toHaveText("Play the Mumbai case");

  // It holds still for someone about to press the button.
  await play(page).focus();
  await page.clock.runFor(9000);
  await expect(play(page)).toHaveText("Play the Mumbai case");
  await page.getByRole("button", { name: "Show the next place" }).click();
  await expect(play(page)).toHaveText("Play the Seville case");
  await expect(page.locator(".hero .tag")).toHaveText("The Case of the Glass Astrolabe");
  await page.locator("h1").focus();
  await page.mouse.move(0, 0);
  await page.clock.runFor(9000);
  await expect(play(page)).toHaveText("Play the Seville case"); // pressing it also stops the changing

  await play(page).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The Case of the Glass Astrolabe");
  await page.goBack();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
});

test("the city stays still when the device asks for less motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install();
  await page.goto("/");
  await expect(play(page)).toHaveText("Play the Lisbon case");
  await page.clock.runFor(20_000);
  await expect(play(page)).toHaveText("Play the Lisbon case");
});

test("light and dark follow the device until someone chooses", async ({ page }) => {
  const paper = () => page.evaluate(() => globalThis.getComputedStyle(globalThis.document.body).backgroundColor);
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  const button = page.getByRole("button", { name: "Dark mode" });
  await expect(button).toHaveAttribute("aria-pressed", "true");
  expect(await paper()).toBe("rgb(18, 60, 64)");
  await expect(page.locator(".hero .on.night")).toBeVisible();
  await expect(page.locator(".hero .on.sunset")).toBeHidden();
  await button.click();
  expect(await paper()).toBe("rgb(246, 234, 208)");
  await expect(page.locator(".hero .on.sunset")).toBeVisible();
  await page.reload();
  await expect(button).toHaveAttribute("aria-pressed", "false");
  expect(await paper()).toBe("rgb(246, 234, 208)");
});

test("a link to a case opens it, and one to a case that is gone opens the home page", async ({ page }) => {
  await page.goto("/?case=010dc617-74a2-47e5-8e08-9434d75a7df5");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The Lamplight Harmonium");
  await page.getByRole("link", { name: "On the Fly" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
  await page.goto("/#nothing-here");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("You catch the thief");
});

test("the new pages fit a phone, and the footer says who made what", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  // Fonts differ between devices, so leave room for a wide one.
  await page.addInitScript(() => globalThis.addEventListener("DOMContentLoaded", () => globalThis.document.documentElement.style.setProperty("--poster", "Verdana, 'DejaVu Sans', sans-serif")));
  for (const address of ["/#home", "/#mysteries"]) {
    await page.goto(address);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(360);
    const footer = page.locator("footer");
    await expect(footer.getByRole("link", { name: "Hack-mas 2026" })).toHaveAttribute("href", "https://fly.io/hackmas/");
    await expect(footer.getByRole("link", { name: "GitHub" })).toHaveAttribute("href", "https://github.com/darth-dodo/on-the-fly");
  }
  await expect(page.locator(".tiles li h2").first()).toHaveText("The Case of the Silent Nightingale"); // home page cases first
  await expect(page.locator(".tiles li h2").last()).not.toHaveText("The Velvet Metronome");
  await page.goto("/#home");
  await expect(play(page)).toBeInViewport();
});

test("the home page shows a real rejected case, and it fits a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const section = page.locator("section", { has: page.getByRole("heading", { level: 2, name: "A case that was thrown away" }) });
  await expect(section).toBeVisible();
  await expect(section.getByRole("heading", { level: 3 })).toHaveText(["nod writes a clue", "The other AI objects", "nod repairs it", "The case still fails"]);
  await expect(section.locator("blockquote")).toHaveText([
    "“They bought chai, paid in coins, and wanted to know if the next stop was still busy on a Tuesday.”",
    "“They bought chai, paid in coins, and said the next road was built on land taken back from the sea.”",
  ]);
  expect(await page.evaluate(() => globalThis.document.documentElement.scrollWidth)).toBe(390);
});

test("leaving during a flight ends the chase", async ({ page }) => {
  await page.clock.install();
  await page.goto("/#lisbon");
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
