// Our own address in front of the Sprite, which has no custom domains. It answers only to its own name,
// so the request goes to that address instead of passing our host name on.
const GAME = "https://on-the-fly-canvf.sprites.app";

export default {
  fetch(request) {
    const { pathname, search } = new URL(request.url);
    const target = new URL(GAME);
    target.pathname = pathname;
    target.search = search;
    return fetch(new Request(target, request));
  },
};
