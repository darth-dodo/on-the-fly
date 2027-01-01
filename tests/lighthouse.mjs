// Lighthouse checks whether everybody can use the pages (accessibility), and loads the main ones like a phone does.
// Run it with `make lighthouse`. It needs Chrome, or CHROME_PATH. Each part is a process of its own: pages, light and dark.
// What does not depend on the computer has a limit and fails the check. The speed does, so it is only shown.
import { spawn } from "node:child_process";
import { appendFileSync, mkdirSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { launch } from "chrome-launcher";
import lighthouse, { snapshot } from "lighthouse";
import puppeteer from "puppeteer-core";

const PAGES = ["/", "/mysteries", "/lisbon", "/how", "/story"];
const LOOKS = [...PAGES, "/suspects", "/flynn", "/vesper", "/why-nod", "/postcards", "/take-home", "/tour", "/privacy", "/whats-new", "/no-such-page"]; // in light and dark
const LEAST = { accessibility: 100, "best-practices": 95, seo: 90 }; // points out of 100
const MOST = { "total-byte-weight": 1_500_000, "cumulative-layout-shift": 0.1 }; // bytes, and how far things jump. 0.1 is what Google calls good
const SHOWN = ["first-contentful-paint", "largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift"];
const NOWHERE = "http://127.0.0.1:9"; // nothing listens here

async function freePort() {
  const server = createServer();
  await new Promise((ready) => server.listen(0, "127.0.0.1", ready));
  const { port } = server.address();
  await new Promise((closed) => server.close(closed));
  return String(port);
}

/** Our own server, never the live site. It can never order a case or spend money, even on a machine with a key. */
async function serve() {
  const port = await freePort();
  const server = spawn("uv", ["run", "python", "game/server.py"], {
    detached: true, // uv starts Python as a second process, and both have to stop
    stdio: ["ignore", "ignore", "inherit"],
    env: { ...process.env, HOST: "127.0.0.1", PORT: port, NOD_URL: NOWHERE, OPENROUTER_BASE_URL: NOWHERE, OPENROUTER_API_KEY: "", SENTRY_DSN: "" },
  });
  const address = "http://127.0.0.1:" + port;
  const stop = () => { try { process.kill(-server.pid, "SIGKILL"); } catch { /* it has stopped already */ } };
  for (let tries = 0; tries < 120; tries++) {
    if (await fetch(address + "/health").then((answer) => answer.ok, () => false)) return { address, stop };
    await new Promise((later) => setTimeout(later, 250));
  }
  stop();
  throw new Error("The game did not start");
}

/** What takes points away in one part of a result, with the first element it was found on. */
const reasons = (lhr, id) => lhr.categories[id].auditRefs.map((ref) => lhr.audits[ref.id])
  .filter((audit) => audit.score !== null && audit.score < 1)
  .map((audit) => [audit.title, audit.details?.items?.[0]?.node?.snippet].filter(Boolean).join(": ")).join(". ");

/** Accessibility of every page and of a running chase, as they stand on a phone. */
async function look(browser, scheme) {
  const page = await (await browser.createBrowserContext()).newPage();
  await page.setViewport({ width: 412, height: 823, isMobile: true, hasTouch: true });
  await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: scheme }, { name: "prefers-reduced-motion", value: "reduce" }]);
  const check = async (name) => {
    const { lhr } = await snapshot(page, { flags: { onlyCategories: ["accessibility"], screenEmulation: { disabled: true }, disableFullPageScreenshot: true, logLevel: "error" } });
    const points = Math.round(lhr.categories.accessibility.score * 100);
    if (points < LEAST.accessibility) problems.push(`${name}, ${scheme}: accessibility has ${points} points and needs ${LEAST.accessibility}. ${reasons(lhr, "accessibility")}`);
    looked++;
  };
  for (const path of LOOKS) {
    await page.goto(address + path, { waitUntil: "networkidle0" });
    await check(path);
  }
  await page.goto(address + "/lisbon", { waitUntil: "networkidle0" });
  await page.locator("::-p-text(Take the case)").click();
  await page.locator("::-p-text(Got it)").wait();
  await check("the first note of Flynn");
  await page.locator("::-p-text(Skip the tour)").click();
  await page.waitForSelector("::-p-text(Skip the tour)", { hidden: true });
  await check("a chase");
  await page.locator("::-p-text(Suspect files)").click();
  await page.waitForSelector("dialog[open]");
  await check("the suspect files");
  await page.close();
}

/** The main pages, loaded like on a phone: all points, the speed and the size. */
async function load(page, port) {
  const { lhr, report } = await lighthouse(address + page, { port, output: "html", logLevel: "error" });
  writeFileSync(`test-results/lighthouse${page.replaceAll("/", "-")}.html`, report);
  if (lhr.runtimeError) throw new Error(page + ": " + lhr.runtimeError.message);
  const points = (id) => Math.round(lhr.categories[id].score * 100);
  for (const [id, least] of Object.entries(LEAST)) {
    if (points(id) < least) problems.push(`${page}: ${id} has ${points(id)} points and needs ${least}. ${reasons(lhr, id)}`);
  }
  for (const [id, most] of Object.entries(MOST)) {
    const { numericValue, title } = lhr.audits[id];
    if (!(numericValue <= most)) problems.push(`${page}: "${title}" is ${numericValue}, and the most is ${most}`);
  }
  const shown = SHOWN.map((id) => lhr.audits[id].displayValue);
  lines.push(`| ${[page, points("performance"), ...Object.keys(LEAST).map(points), ...shown, Math.round(lhr.audits["total-byte-weight"].numericValue / 1000) + " KB"].join(" | ")} |`);
}

const part = process.argv[2];
if (!["pages", "light", "dark"].includes(part)) throw new Error("Which part? pages, light or dark");
const problems = [];
const lines = [];
let looked = 0;
const { address, stop } = await serve();
let chrome;
try {
  // 90 seconds for Chrome to start: 25 were once too few on GitHub
  chrome = await launch({ maxConnectionRetries: 180, chromeFlags: ["--headless=new", ...(process.env.CHROME_FLAGS || "").split(" ").filter(Boolean)] });
  if (part === "pages") {
    mkdirSync("test-results", { recursive: true });
    lines.push("| Page | Speed | Accessibility | Best practices | Search | First paint | Largest picture | Blocked | Jumps | Size |", "|---|---|---|---|---|---|---|---|---|---|");
    for (const page of PAGES) await load(page, chrome.port);
    lines.push("", "The speed depends on the computer, so it never fails the check.");
  } else {
    const browser = await puppeteer.connect({ browserURL: "http://127.0.0.1:" + chrome.port });
    await look(browser, part);
    await browser.disconnect();
    lines.push(`Accessibility in ${part} colours: ${looked} looks at the pages and a chase, ${problems.length} with a problem.`);
  }
} finally {
  chrome?.kill();
  stop();
}
const said = [...lines, ...problems.map((problem) => "- **Problem:** " + problem)].join("\n") + "\n";
console.log(said);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, said + "\n");
process.exitCode = problems.length ? 1 : 0;
