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

async function playToTheEnd(page) {
  await page.getByRole("button", { name: TITLE }).click();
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
  await expect(page.getByRole("link", { name: "Generate your own" }).first()).toBeVisible(); // the server answered
  await playToTheEnd(page);
});

test("the offline game can be played from start to finish", async ({ page }) => {
  await page.goto(new URL("../../on-the-fly.html", import.meta.url).href);
  await playToTheEnd(page);
});

test("a case can be ordered and followed on the story page", async ({ page }) => {
  // Nothing here reaches the server: a real order costs money.
  const ready = { id: 1, status: "done", step: "paint", who: "public", title: "A test case", says: "Done." };
  let job;
  await page.route("**/api/job", (route) => route.fulfill({ json: { status: "idle", writing: 0, waiting: 0, watch: null } }));
  await page.route("**/api/job/1", (route) => route.fulfill({ json: job }));
  await page.route("**/api/credit", (route) => route.fulfill({ json: { outOfCredit: false } }));
  await page.route("**/api/live/1", (route) => route.fulfill({ contentType: "text/event-stream", body: 'data: {"doing": "Reading a page"}\n\n' }));
  let order;
  await page.route("**/api/new", (route) => {
    order = route.request().postDataJSON();
    job = { id: 1, status: "queued", ahead: 2, who: "public", says: "In the tray." };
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
