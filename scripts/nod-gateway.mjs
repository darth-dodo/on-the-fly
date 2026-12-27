// Lets nod's server container use the Sprite's OpenRouter connector, which only the Sprite itself can reach.
// Run on the Sprite: CONNECTOR_URL=<gateway_base_url> node nod-gateway.mjs
import http from "node:http";

const { CONNECTOR_URL, BIND = "172.21.0.1", PORT = "4311" } = process.env;
const NETWORK = BIND.replace(/\d+$/, "");
// shortcut: assumes nod's outbound network is a /24 or its containers sit in the first 254 addresses, change if it grows.
const allowed = (ip = "") => ip.replace("::ffff:", "").startsWith(NETWORK);

http.createServer((request, response) => {
  const refuse = (code) => { response.writeHead(code).end(); request.resume(); };
  // nod's browser container opens untrusted pages and can reach this port, so only nod's own network may spend.
  if (!allowed(request.socket.remoteAddress)) return refuse(403);
  // Only plain API paths: the same host also serves the Sprite's management API.
  if (!/^\/v1\/[\w./:-]+(\?[^#]*)?$/.test(request.url) || /\.\.|\/\.|\/\//.test(request.url)) return refuse(404);
  const { host, authorization, connection, ...headers } = request.headers;
  const upstream = http.request(CONNECTOR_URL + request.url, { method: request.method, headers }, (reply) => {
    response.writeHead(reply.statusCode, reply.headers);
    reply.pipe(response);
    reply.on("error", () => response.destroy());
  });
  upstream.on("error", (error) => { console.error(error.message); response.headersSent ? response.destroy() : refuse(502); });
  response.on("close", () => upstream.destroy());
  request.pipe(upstream);
}).listen(Number(PORT), BIND, () => console.log(`nod gateway on ${BIND}:${PORT}`));
