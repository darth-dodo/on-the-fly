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

// The home page, its scripts and the list of public cases are kept at Cloudflare, so nobody waits for a Sprite that sleeps.
// Only these addresses, so nothing about a private case is ever kept. docs/adr/0028 says why, and what it costs.
const NEW = 10 * 60 * 1000; // so long the Sprite is not asked at all
const OLDEST = 12 * 60 * 60; // seconds. After that a copy is gone, also for somebody in a place where nobody else played
const SCRIPT = /^\/[a-z0-9-]+\.js\?v=[0-9a-f]{7}$/;
const SCRIPTS = /<script src="(\/?[a-z0-9-]+\.js[^"]*)"/g;
const refreshing = new Map(); // address to when it began. Cloudflare can end one early, so a mark counts for a minute

/** The Sprite's answer, for Cloudflare's store. That refuses "no-store", so what a browser is told waits in a header. */
async function keep(store, url, answer) {
  const headers = new Headers(answer.headers);
  for (const name of ["Content-Encoding", "Content-Length", "Vary", "Set-Cookie"]) headers.delete(name); // it is stored unpacked
  headers.set("X-Told", headers.get("Cache-Control") || "no-store");
  headers.set("X-Kept-At", String(Date.now()));
  headers.set("Cache-Control", "public, s-maxage=" + OLDEST);
  await store.put(url, new Response(await answer.arrayBuffer(), { headers }));
}

/** Asks the Sprite again. The page is kept last, and only when the Sprite had each script in exactly its version. */
async function refresh(store, { origin, pathname }, headers) {
  const get = async (path) => {
    const answer = await fetch(new Request(GAME + path, { headers }), { cache: "no-store", signal: AbortSignal.timeout(20_000) });
    if (answer.status !== 200) throw new Error(path.split("?")[0] + " said " + answer.status);
    return answer;
  };
  const answer = await get(pathname);
  if (pathname === "/") {
    const scripts = scriptsOf(await answer.clone().text());
    await Promise.all(scripts.map(async (path) => {
      const script = await get(path);
      // The Sprite says this only for the version that is live. In the middle of a deploy there is nothing to keep.
      if (!/max-age=[1-9]/.test(script.headers.get("Cache-Control"))) throw new Error("another version is live");
      await keep(store, origin + path, script);
    }));
  }
  await keep(store, origin + pathname, answer);
}

/** The addresses of a page's scripts. Without a version nobody can tell whether they belong to it. */
function scriptsOf(html) {
  const scripts = [...html.matchAll(SCRIPTS)].map(([, src]) => "/" + src.replace(/^\//, ""));
  if (!scripts.length || !scripts.every((path) => SCRIPT.test(path))) throw new Error("scripts without a version");
  return scripts;
}

/** The kept answer, or nothing. Any trouble with the store only means that the Sprite is asked, as before. */
async function kept(store, url, later, headers) {
  const { origin, pathname, search } = url;
  const path = pathname + search;
  const renews = path === "/" || path === "/api/cases";
  if (!renews && !SCRIPT.test(path)) return;
  try {
    const copy = await store.match(origin + path);
    let body = copy && await copy.arrayBuffer();
    if (body && path === "/") { // never a page without its own scripts
      const there = await Promise.all(scriptsOf(new TextDecoder().decode(body)).map((script) => store.match(origin + script)));
      if (!there.every(Boolean)) body = undefined;
    }
    const age = body ? Date.now() - Number(copy.headers.get("X-Kept-At")) : Infinity;
    if (renews && age > NEW && !(Date.now() - refreshing.get(path) < 60_000)) {
      refreshing.set(path, Date.now());
      later(refresh(store, url, headers)
        .catch((error) => { console.error("Nothing new is kept:", error); })
        .finally(() => refreshing.delete(path)));
    }
    if (!body) return;
    const told = new Headers(copy.headers);
    told.set("Cache-Control", copy.headers.get("X-Told"));
    told.set("X-Kept-Seconds", String(Math.round(age / 1000))); // for deploy-worker, to see that it works
    for (const name of ["X-Told", "X-Kept-At", "Age", "Expires", "CF-Cache-Status"]) told.delete(name);
    return new Response(body, { headers: told });
  } catch (error) {
    console.error("The store does not work:", error);
  }
}

export default {
  async fetch(request, env = {}, context = undefined) {
    const url = new URL(request.url);
    const { protocol, host, pathname, search } = url;
    if (protocol === "http:") return Response.redirect("https://" + host + pathname + search, 301);
    const target = new URL(GAME);
    target.pathname = pathname;
    target.search = search;
    const passed = new Request(target, request);
    // game/limits.py believes the address only with the secret. What a visitor sends under these names never gets through.
    passed.headers.delete("X-Visitor-Address");
    passed.headers.delete("X-Worker-Secret");
    passed.headers.delete("Authorization");
    // With a token the Sprite's own address can be private, and this is the only way in. Without one it must be public.
    if (env.SPRITE_TOKEN) passed.headers.set("Authorization", "Bearer " + env.SPRITE_TOKEN);
    if (env.WORKER_SECRET) {
      passed.headers.set("X-Visitor-Address", request.headers.get("CF-Connecting-IP") || "");
      passed.headers.set("X-Worker-Secret", env.WORKER_SECRET);
    }
    if (request.method === "GET" && context && globalThis.caches && env.KEEP !== "off") {
      const visitor = new Headers(); // the limits count a refresh for whoever caused it. Nothing else of the visitor goes along
      for (const name of ["X-Visitor-Address", "X-Worker-Secret", "Authorization"]) if (passed.headers.has(name)) visitor.set(name, passed.headers.get(name));
      const copy = await kept(globalThis.caches.default, url, (work) => context.waitUntil(work), visitor);
      if (copy) return copy;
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
