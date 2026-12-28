// Our own address in front of the Sprite, which has no custom domains. It answers only to its own name,
// so the request goes to that address instead of passing our host name on.
const GAME = "https://on-the-fly-canvf.sprites.app";

export default {
  fetch(request) {
    const { protocol, host, pathname, search } = new URL(request.url);
    if (protocol === "http:") return Response.redirect("https://" + host + pathname + search, 301);
    const target = new URL(GAME);
    target.pathname = pathname;
    target.search = search;
    // Without this Cloudflare tells browsers to keep scripts for 4 hours, and a new page would run with old ones.
    return fetch(new Request(target, request), { cache: "no-store" });
  },
};
