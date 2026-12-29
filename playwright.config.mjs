// Browser tests. Run them with `make browser`, which builds the offline game first.
import { createServer } from "node:net";
import { defineConfig, devices } from "@playwright/test";

async function freePort() {
  const server = createServer();
  await new Promise((ready) => server.listen(0, "127.0.0.1", ready));
  const { port } = server.address();
  await new Promise((closed) => server.close(closed));
  return String(port);
}
// Test workers load this file again and must get the same port, so it is kept in the environment.
process.env.GAME_PORT ??= await freePort();
const address = `http://127.0.0.1:${process.env.GAME_PORT}`;
const NOWHERE = "http://127.0.0.1:9"; // nothing listens here

export default defineConfig({
  testDir: "tests/browser",
  forbidOnly: !!process.env.CI,
  fullyParallel: true,
  timeout: 60_000, // WebKit is several times slower on GitHub than on a Mac
  expect: { timeout: 15_000 },
  reporter: "list",
  use: { baseURL: address, screenshot: "only-on-failure", trace: "retain-on-failure" },
  projects: [
    { name: "chromium", use: devices["Desktop Chrome"] },
    { name: "webkit", use: devices["Desktop Safari"] },
  ],
  webServer: {
    command: "uv run python game/server.py",
    url: address + "/health",
    // This server can never order a case or spend money, even on a machine with a key.
    env: { WEB_PART: process.env.WEB_PART ?? "fastapi", HOST: "127.0.0.1", PORT: process.env.GAME_PORT, NOD_URL: NOWHERE, OPENROUTER_BASE_URL: NOWHERE, OPENROUTER_API_KEY: "", SENTRY_DSN: "" },
  },
});
