import page from "./page.mjs";

// Our own address in front of the Sprite, which has no custom domains. It answers only to its own name,
// so the request goes to that address instead of passing our host name on.
const GAME = "https://on-the-fly-canvf.sprites.app";

/** Someone looking at a browser window, and not a script, a picture or the API. The same rule as in game/onthefly/web. */
const wantsPage = ({ method, headers }, pathname) => ["GET", "HEAD"].includes(method)
  && (headers.get("Accept") || "").includes("text/html") && !/^\/(api|assets)\//.test(pathname);
/** Nobody answered behind the Sprite's address. The game's own 500 has a page already. */
const isDown = (status) => [502, 503, 504].includes(status) || (status >= 520 && status <= 530);
const downPage = (method, status) => new Response(method === "HEAD" ? null : page, {
  status,
  headers: {
    "Content-Type": "text/html; charset=utf-8",
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Robots-Tag": "noindex",
  },
});

export default {
  async fetch(request, env = {}) {
    const { protocol, host, pathname, search } = new URL(request.url);
    if (protocol === "http:") return Response.redirect("https://" + host + pathname + search, 301);
    const target = new URL(GAME);
    target.pathname = pathname;
    target.search = search;
    const passed = new Request(target, request);
    // game/limits.py believes the address only with the secret. What a visitor sends under these names never gets through.
    passed.headers.delete("X-Visitor-Address");
    passed.headers.delete("X-Worker-Secret");
    if (env.WORKER_SECRET) {
      passed.headers.set("X-Visitor-Address", request.headers.get("CF-Connecting-IP") || "");
      passed.headers.set("X-Worker-Secret", env.WORKER_SECRET);
    }
    // Without this Cloudflare tells browsers to keep scripts for 4 hours, and a new page would run with old ones.
    const asked = fetch(passed, { cache: "no-store" });
    if (!wantsPage(request, pathname)) return asked;
    try {
      const answer = await asked;
      return isDown(answer.status) ? downPage(request.method, answer.status) : answer;
    } catch (error) {
      console.error("The Sprite cannot be reached:", error);
      return downPage(request.method, 502);
    }
  },
};
