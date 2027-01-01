// The story page: order a new case, then follow it through the real stages.
(() => {
  const $ = (id) => document.getElementById(id);
  const form = $("order");
  const send = $("send");
  const more = $("more");
  const STAGES = [
    ["research", "Research five places", "nod reads real pages about each stop"],
    ["check", "Check the clues", "Strict rules, so the chase can be won and lost"],
    ["solve", "Try to solve it", "A second AI plays the route without the answer"],
    ["paint", "Paint the stops", "One postcard for every place"],
  ];
  let drawn;

  async function api(path, options) {
    const response = await fetch("api/" + path, options);
    const body = await response.json();
    if (!response.ok) throw Object.assign(new Error(body.error), body, { gone: response.status === 404 });
    return body;
  }

  const look = document.documentElement.dataset;
  // Easier to read: a plain font and more space. The page sets it before anything is drawn.
  const easy = $("easy");
  const showEasy = () => easy.setAttribute("aria-pressed", String("easy" in look));
  easy.addEventListener("click", () => {
    if ("easy" in look) delete look.easy; else look.easy = "";
    try { localStorage.setItem("easy", "easy" in look ? "on" : "off"); } catch { /* not remembered */ }
    showEasy();
  });
  showEasy();

  const device = () => { // game.js sends it too
    try { return { "X-Order-Device": localStorage.getItem("device") || "" }; } catch { return {}; } // storage blocked
  };
  /** Shows the Chief's badge. game.js reads the note and does not count the plays of this browser. */
  function wearBadge(on) {
    $("badge").hidden = !on;
    try { if (on) localStorage.setItem("badge", "on"); else localStorage.removeItem("badge"); } catch { /* not remembered */ }
  }
  /** Only the server knows whether the secret still counts: the owner can remove a device, and a link can fail halfway. */
  async function askForBadge() {
    const mine = device();
    if (!mine["X-Order-Device"]) { wearBadge(false); return false; }
    const { badge } = await api("badge", { headers: mine });
    wearBadge(badge);
    return badge;
  }

  /** A link from devices.py, /story#device=..., gives this browser the Chief's badge: it is one of the owner's. It works once. */
  function openLink(event) {
    // One at a time, also in two tabs, or an old link that is refused takes the secret of the good one with it.
    const alone = (work) => navigator.locks ? navigator.locks.request("device", work) : work();
    if (!location.hash.startsWith("#device=")) {
      if (!event) alone(() => askForBadge().catch(() => {})); // without an answer it stays as it was
      return;
    }
    const code = location.hash.slice("#device=".length);
    history.replaceState(null, "", location.pathname + location.search);
    alone(() => addDevice(code, event));
  }
  async function addDevice(code, event) {
    const say = (text) => { $("sending").textContent = text; };
    let before, secret;
    try { // first, so a browser that saves nothing does not use the link up
      before = localStorage.getItem("device");
      secret = before || [...crypto.getRandomValues(new Uint8Array(32))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
      localStorage.setItem("device", secret);
    } catch { return say("This browser saves nothing, so it cannot keep the Chief's badge. The link still works in another one."); }
    try {
      await api("device", { method: "POST", headers: { "X-New-Case": "1", "Content-Type": "application/json" }, body: JSON.stringify({ code, secret }) });
      wearBadge(true);
      // The second one is for a page that was already closed for the day.
      say("This browser has the Chief's badge now. " + (event && send.disabled ? "Reload the page." : "Its orders do not count towards the five a day."));
    } catch (error) {
      if (!("gone" in error)) return say("The connection dropped. Open the link again.");
      if (!before) localStorage.removeItem("device");
      const already = await askForBadge().catch(() => false);
      say((already ? "This browser already has the Chief's badge. " : "") + error.message);
    }
  }
  try { $("badge").hidden = localStorage.getItem("badge") !== "on"; } catch { /* storage blocked */ }
  addEventListener("hashchange", openLink);
  openLink();
  try { localStorage.removeItem("pass"); } catch { /* storage blocked */ } // from before each device had its own link

  const NO_CREDIT = "nod is out of credit and can't write new cases for now.";

  const allow = (yes) => { send.disabled = !yes; };

  /** No new cases for now. The reason is at the top. */
  function close(reason) {
    allow(false);
    $("intro").textContent = reason;
    $("usual").hidden = true;
    $("finished").hidden = false;
  }
  function until(again, reason = "nod has reached its limit of new cases for today.") {
    const time = new Date(again).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    return `${reason} New ones are possible from ${time}.`;
  }

  // The case this page follows. Its address brings people back to it.
  let following = new URLSearchParams(location.search).get("case");
  // The cases this browser ordered. game.js reads this list too.
  const ordered = () => JSON.parse(localStorage.getItem("ordered") || "{}");
  const isListed = (id) => {
    try { return Object.values(ordered()).includes(id); } catch { return false; } // storage blocked
  };
  const busy = (job) => job.status === "running" || job.status === "queued";

  let failed; // the case on this page, if it could not be written, and whether this browser lists it
  let doing = ""; // what nod is doing, from the live stream

  function stages(job) {
    const now = STAGES.findIndex(([step]) => step === (job.step === "repair" ? "check" : job.step)); // -1 in the queue
    return STAGES.map(([, name, line], index) => {
      const [kind, word] = index < now ? ["done", "Done"] : index > now ? ["", "Waiting"] : ["now", job.step === "repair" ? "Fixing" : "Now"];
      const item = document.createElement("li");
      item.className = kind;
      item.innerHTML = "<span class=\"sr\"></span>";
      item.prepend(name);
      item.querySelector("span").textContent = ": " + word + ". ";
      if (index === now) {
        const small = document.createElement("small");
        const writing = ["research", "repair"].includes(job.step);
        if (writing) small.id = "doing";
        small.textContent = writing && doing || line;
        item.append(small);
      }
      return item;
    });
  }

  function draw({ says, ...job }) {
    // The remark changes every 20 seconds, so it is not read out. The stage below is.
    $("says").textContent = says || "";
    $("says").parentElement.hidden = !says; // the queue forgets the remarks of old cases
    if (JSON.stringify(job) === drawn) return; // a repeated line would be read out again
    drawn = JSON.stringify(job);
    const first = $("wait").hidden;
    const waiting = busy(job);
    const done = job.status === "done";
    const noCredit = job.reason === "credit";
    form.hidden = true;
    $("wait").hidden = false;
    $("heading").textContent = { queued: "Your case is in the queue", running: "Your case is being written", done: "Your case is ready", failed: "No case this time" }[job.status];
    document.title = $("heading").textContent + " | On the Fly";
    $("stages").hidden = !waiting;
    $("stages").replaceChildren(...stages(job));
    $("stage").textContent = waiting && $("stages").querySelector(".now")?.textContent || "";
    $("take").hidden = waiting || !done && !noCredit;
    $("again").hidden = waiting || done || noCredit;
    $("copy").hidden = !done;
    $("other").hidden = noCredit; // the main button says the same
    $("note").textContent = job.status === "queued"
      ? (job.ahead ? `${job.ahead} ahead of yours in the queue.` : "Yours is next.") + " You can close this page and come back to the same address."
      : waiting ? "You can close this page and come back: the work carries on."
      : done ? "Share the link to let others play:" : "";
    if (done) {
      const title = document.createElement("b");
      title.textContent = job.title;
      $("result").replaceChildren(title, " passed every check.");
      $("take").href = job.id;
      $("other").textContent = "Have nod write another";
      $("other").href = "story";
      show("how-solve", "50%", "Five suspects stand in silhouette behind a lit window, with a red bag on the ground outside");
    } else if (!waiting) {
      const { id, players, place, start, loot, theft, subject, mood } = job;
      failed = { id, listed: isListed(id), choices: { players, place, start, loot, theft, subject, mood } };
      $("result").textContent = noCredit ? NO_CREDIT
        : job.reason === "unfair" ? "A clue was still unfair after two repairs, so the case was thrown away." : "The case could not be written.";
      $("take").textContent = "Play a finished case"; // only without credit
      $("take").href = "mysteries";
      $("other").textContent = "Play a finished case";
      show("city-wrong", "62%", "A lone red suitcase on a baggage belt in an empty airport");
    }
    // At the end too: what had the focus may be gone.
    if (first || !waiting) { scrollTo(0, 0); $("heading").focus({ preventScroll: true }); }
  }

  /** The picture for the end of the wait. `at` is the part that stays in view when the sides are cut off. */
  function show(file, at, alt) {
    $("picture").src = "assets/" + file + ".jpg";
    $("picture").alt = alt;
    $("wait").style.setProperty("--at", at);
  }

  $("copy").addEventListener("click", async () => {
    const url = $("take").href;
    $("copied").textContent = "";
    try {
      await navigator.clipboard.writeText(url);
      $("copy").textContent = $("copied").textContent = "Link copied";
    } catch { prompt("Copy this link", url); }
  });

  let stream;
  /** Follows nod live while a case is being written. The stages do not depend on it. */
  function listen(job) {
    const running = job.status === "running";
    $("live").hidden = !running;
    if (!running) return stream?.close();
    if (stream && stream.readyState !== EventSource.CLOSED) return; // a restart can close it for good
    stream = new EventSource("api/live/" + following);
    stream.onopen = () => $("thoughts").replaceChildren(); // every connection starts from the first line
    stream.onmessage = ({ data }) => {
      const { doing: now, thinking } = JSON.parse(data);
      if (now) {
        doing = now.startsWith("Pen down") ? "" : now; // server.py says this while others work, and a repair may follow
        if (doing && $("doing")) $("doing").textContent = doing;
      }
      if (thinking) {
        const item = document.createElement("li");
        item.textContent = thinking;
        $("thoughts").prepend(item);
      }
    };
  }

  async function watch() {
    let job;
    try { job = await api("job/" + following); } catch (error) {
      if (error.gone) return location.replace("story"); // a very old case
      // A short network gap must not end the wait. The form is still there if this was the first try.
      if (drawn !== "") $("note").textContent = $("intro").textContent = "Lost touch with nod. Trying again."; // read out once
      drawn = "";
      return setTimeout(watch, 5000);
    }
    draw(job);
    listen(job);
    if (busy(job)) return void setTimeout(watch, 3000);
    // Seen here, so game.js need not say it again.
    const seen = () => {
      if (document.hidden) return document.addEventListener("visibilitychange", seen, { once: true });
      try { localStorage.removeItem("waiting-" + following); } catch { /* storage blocked */ }
    };
    seen();
  }

  const noCheck = (why, help) => Object.assign(new Error(`Cloudflare's check for people ${why}, so nothing was ordered. Please ${help}.`), { gone: false });
  let turnstile; // loaded with the first order, never before
  function loadCheck() {
    turnstile ||= new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      script.onload = () => resolve(globalThis.turnstile);
      script.onerror = () => { turnstile = null; script.remove(); reject(noCheck("could not load", "allow challenges.cloudflare.com in your browser, and try again")); };
      document.head.append(script);
    });
    return turnstile;
  }
  /** What Cloudflare says about this browser, for one order. It shows something only when a person has to click. */
  async function proof(sitekey) {
    const check = await loadCheck();
    const place = document.createElement("div");
    const words = document.createElement("p");
    words.setAttribute("role", "status");
    const box = document.createElement("div");
    place.append(words, box);
    ($("wait").hidden ? $("sending") : $("trouble")).after(place);
    let widget;
    let misses = 0;
    try {
      return await new Promise((resolve, reject) => {
        // Cloudflare tries again by itself after these: the browser looked odd, or something took too long. The code tells us which.
        const missed = (code) => {
          misses += 1;
          if (misses > 2 || !/^(1106|2005|300|600)/.test(code)) reject(noCheck(`did not work (code ${code})`, "try again, or use another browser"));
          return true;
        };
        widget = check.render(box, {
          sitekey, action: "order", appearance: "interaction-only", theme: look.mode === "dark" ? "dark" : "light",
          callback: resolve, "error-callback": missed, "unsupported-callback": () => missed("unsupported"),
          "before-interactive-callback": () => {
            words.textContent = "One more step: please confirm here that you are a person.";
            place.scrollIntoView({ block: "center" });
          },
        });
      });
    } finally {
      if (widget) check.remove(widget);
      place.remove();
    }
  }

  /** Orders a case and remembers it. It takes the place of `old`, a failed one, once the server has accepted it. */
  async function request(choices, old) {
    const { check } = await api("job").catch(() => ({})); // without it the server says what is missing
    const person = check ? { "X-Person": await proof(check) } : {};
    const job = await api("new", {
      method: "POST", headers: { "X-New-Case": "1", "Content-Type": "application/json", ...device(), ...person },
      body: JSON.stringify(choices),
    });
    following = job.id;
    history.replaceState(null, "", "story?case=" + job.id); // the only key to the case, so it comes first
    try {
      const ids = Object.values(ordered());
      if (ids.includes(old)) ids[ids.indexOf(old)] = job.id; else ids.push(job.id);
      localStorage.setItem("following", job.id);
      localStorage.setItem("waiting-" + job.id, "1"); // game.js says when it is finished
      localStorage.setItem("ordered", JSON.stringify(Object.fromEntries(ids.map((id) => [id, id]))));
    } catch { /* storage blocked: the address still brings people back */ }
    return job;
  }

  const refusal = (error) => error.again ? until(error.again, error.message)
    : error.outOfCredit ? NO_CREDIT
    : "gone" in error ? error.message // the server said no
    : "The connection dropped, so nod may already be writing your case. Sending again could order a second one.";

  async function order(choices) {
    allow(false); // at once, so a double click orders one case
    $("problem").textContent = "";
    $("sending").textContent = "Sending your order.";
    try {
      draw(await request(choices));
      watch();
    } catch (error) {
      if (error.outOfCredit || error.again) {
        close(refusal(error));
        return $("finished").focus();
      }
      $("problem").textContent = refusal(error);
      allow(true);
      send.focus();
    } finally { $("sending").textContent = ""; }
  }

  async function orderAgain() {
    if (failed.listed && !isListed(failed.id)) return location.replace("mysteries"); // another tab did it already
    $("trouble").textContent = "Sending your order.";
    await request(failed.choices, failed.id);
    location.reload(); // the address is the new case now
  }
  let sending; // a double click orders one case
  $("again").addEventListener("click", () => {
    sending ||= orderAgain().catch((error) => {
      $("trouble").textContent = refusal(error);
      sending = null;
    });
  });

  // A mood and four places that are on no list: three presses on "Noir" in a row bring them out. Until then chance cannot pick them either.
  let presses = 0;
  let typed = false; // the space bar makes a click too, but not in every browser when the answer is already chosen
  const press = ({ target }) => {
    if (target.name !== "mood") return; // a press on the words comes back as one on their button
    presses = target.value === "noir" ? presses + 1 : 0;
    if (presses < 3 || $("space")) return;
    const label = document.createElement("label");
    label.innerHTML = '<input type="radio" name="mood" value="space" id="space">Space';
    $("moods").append(label);
    $("space").checked = true;
    far = FAR;
    begin("inner-planets");
    $("found").textContent = "You found the fourth mood: a bounty hunt in space. Under \"Where does it start?\" you choose how far out it goes. See you, space detective.";
  };
  $("moods").addEventListener("click", (event) => { if (!typed) press(event); });
  $("moods").addEventListener("keyup", (event) => {
    if (event.key !== " ") return;
    typed = true;
    setTimeout(() => { typed = false; press(event); }); // after the browser has chosen "Noir", or it would take the choice back
  });

  const pick = (name) => form.elements[name][Math.floor(Math.random() * form.elements[name].length)].value;
  // The second half of a double click on a link to this page must not order anything.
  send.addEventListener("click", (event) => { if (event.detail > 1) event.preventDefault(); });
  let seen = false; // whether the folded choices were ever open
  more.addEventListener("toggle", () => { seen = true; loadStarts(); });

  // Where a case begins and where it goes, which are `start` and `place` in an order.
  const REGIONS = [["africa", "Africa"], ["asia", "Asia"], ["europe", "Europe"], ["north-america", "North America"], ["oceania", "Oceania"], ["south-america", "South America"], ["mediterranean", "The Mediterranean"]];
  const INSIDE = [["berlin", "Berlin"], ["mumbai", "Mumbai", "Bombay"]]; // the whole chase can stay in one of these cities
  const FAR = [["inner-planets", "The inner planets"], ["outer-planets", "The outer planets"], ["deep-space", "Deep space"], ["space", "Earth and space"]];
  const PLACES = ["world", ...REGIONS.map(([id]) => id), ...INSIDE.map(([id]) => id)]; // chance picks from these
  // At least one from each continent, in rows of three, and each needs a picture. Mumbai is no city to start in, so its chase stays there.
  const SIGHTS = ["Paris", "London", "Berlin", "New York City", "Mexico City", "New Orleans", "Rio de Janeiro", "Buenos Aires", "Cape Town", "Mumbai", "Kyoto", "Sydney"];
  const ALSO = { "United States": "USA America", "United Kingdom": "UK Great Britain", "United Arab Emirates": "UAE Emirates", Netherlands: "Holland" }; // what people type
  let far = []; // empty until somebody finds them
  let cities = []; // they come when somebody opens the choices. Without them only the larger places can be chosen
  let place = "world";
  let start; // one of the cities, or nothing

  const pickPanel = $("pick");
  const find = $("find");
  const el = (tag, props, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };
  const photo = (city) => el("img", { src: `assets/city-${city.picture}.jpg`, alt: "" });
  const inRegion = (id) => id === "mediterranean" ? "around the Mediterranean" : "in " + REGIONS.find(([one]) => one === id)[1];
  const isRegion = (id) => REGIONS.some(([one]) => one === id);
  const own = (city) => INSIDE.find(([, name]) => name === city.name)?.[0];
  const fits = (city, id) => id === "world" || city.in.includes(id) || id === own(city);

  /** Takes the answer of the panel: a larger place, or a city. A city keeps how far the chase goes, if it is a part of that. */
  function begin(id, city) {
    place = id || (fits(city, place) ? place : "world");
    start = city;
    const [name, about] = city ? [city.name, city.country]
      : id === "world" ? ["Anywhere", "nod picks the city"]
      : isRegion(id) ? ["Anywhere " + inRegion(id), "The whole chase stays there"]
      : [[...INSIDE, ...FAR].find(([one]) => one === id)[1], far.length && !INSIDE.some(([one]) => one === id) ? "Far out" : "The whole chase stays there"];
    $("begin").replaceChildren(...(city?.picture ? [photo(city)] : []), el("span", {}, el("b", {}, name), about), el("u", {}, "Change"));
    const goes = $("goes");
    goes.hidden = !city;
    goes.replaceChildren(goes.firstElementChild);
    if (!city) return;
    const ways = [["world", "Around the world"], ...city.in.map((one) => [one, "Only " + inRegion(one)]), ...(own(city) ? [[own(city), "Only through " + city.name]] : [])];
    goes.append(...ways.map(([value, words]) => el("label", {}, el("input", { type: "radio", name: "goes", value, checked: value === place, onchange: () => { place = value; } }), words)));
  }

  const choose = (...answer) => { begin(...answer); pickPanel.close(); };
  const row = (name, about, onclick) => el("button", { type: "button", className: "row", onclick }, el("b", {}, name), el("span", {}, about));
  /** Small letters without accents, one for each letter, so that what was found can be underlined. */
  const plain = (words) => [...words].map((one) => ({ "ł": "l", "ø": "o", "ı": "i", "’": "'", "‘": "'", "-": " " })[one.toLowerCase()] || one.normalize("NFKD")[0].toLowerCase()).join("");
  const foundAt = (words, part) => (" " + plain(words)).indexOf(" " + part); // only at the beginning of a word
  const marked = (words, part) => {
    const at = foundAt(words, part);
    const letters = [...words];
    return at < 0 ? [words] : [letters.slice(0, at).join(""), el("mark", {}, letters.slice(at, at + part.length).join("")), letters.slice(at + part.length).join("")];
  };

  function drawPanel(title, back, ...rows) {
    $("pick-title").textContent = title;
    $("back").hidden = !back;
    find.hidden = back || !cities.length;
    $("hits").textContent = "";
    $("spots").replaceChildren(...rows);
    document.querySelector(".pick-body").scrollTop = 0;
  }
  function drawHome() {
    const sights = !cities.length ? [] : SIGHTS.map((name) => cities.find((city) => city.name === name) || { name, picture: INSIDE.find(([, one]) => one === name)?.[0], inside: true }).filter((city) => city.picture);
    const larger = (list) => el("div", { className: "lands" }, ...list.map(([id, name]) => {
      const many = isRegion(id) && cities.filter((city) => city.in.includes(id)).length;
      const one = row(name, many ? many + " cities" : "", () => many ? drawRegion(id, name) : choose(id));
      one.dataset.place = id;
      return one;
    }));
    drawPanel("Where does it start?", false,
      row("Anywhere", "nod picks the city", () => choose("world")),
      ...(far.length ? [el("h3", {}, "Far out"), larger(far)] : []),
      ...(sights.length ? [el("h3", {}, "Well known"), el("div", { className: "sights" }, ...sights.map((city) => el("button", { type: "button", onclick: () => city.inside ? choose(city.picture) : choose(null, city) }, photo(city), city.name)))] : []),
      el("h3", {}, "Or look around"), larger(REGIONS),
      el("h3", {}, "Or stay in one city"), larger(INSIDE));
  }
  function drawRegion(id, name) {
    const countries = new Map();
    for (const city of cities.filter((one) => one.in.includes(id))) countries.set(city.country, [...countries.get(city.country) || [], city]);
    drawPanel(name, true,
      row("Anywhere " + inRegion(id), "nod picks the city", () => choose(id)),
      ...[...countries].sort(([a], [b]) => a.localeCompare(b)).map(([country, all]) => el("div", { className: "land" }, el("h3", {}, country),
        el("div", {}, ...all.map((city) => el("button", { type: "button", onclick: () => choose(null, city) }, city.name))))));
    $("back").onclick = () => { drawHome(); $("spots").querySelector(`[data-place=${id}]`).focus(); };
    $("pick-title").focus();
  }
  find.addEventListener("input", () => {
    const part = plain(find.value.trim());
    if (!part) return drawHome();
    const named = (words) => foundAt(`${words} ${ALSO[words] || ""}`, part) >= 0 || foundAt(words.replace(/'/g, ""), part) >= 0;
    const found = [...cities.filter((city) => named(city.name)), ...cities.filter((city) => !named(city.name) && named(city.country))];
    const regions = REGIONS.filter(([, name]) => foundAt(name, part) >= 0);
    const inside = INSIDE.filter((names) => names.slice(1).some((name) => foundAt(name, part) >= 0));
    $("spots").replaceChildren(
      ...regions.map(([id]) => row("Anywhere " + inRegion(id), "nod picks the city", () => choose(id))),
      ...inside.map(([id, name]) => row("Only through " + name, "", () => choose(id))),
      ...found.map((city) => {
        const one = row("", "", () => choose(null, city));
        one.firstChild.append(...marked(city.name, part));
        one.lastChild.append(...marked(city.country, part));
        return one;
      }));
    $("hits").textContent = found.length ? found.length + (found.length === 1 ? " city" : " cities")
      : regions.length || inside.length ? "" : "Our bureau has no branch there yet. Flynn blames the budget. Try its country.";
  });
  find.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== "ArrowDown") return;
    event.preventDefault();
    $("spots").querySelector("button")?.focus();
  });
  $("begin").addEventListener("click", () => {
    find.value = "";
    drawHome();
    pickPanel.showModal();
  });
  $("shut").addEventListener("click", () => pickPanel.close());
  pickPanel.addEventListener("close", () => { if (document.activeElement === document.body) $("begin").focus(); }); // Safari does not do it after a click. Somebody fast may be further on already
  async function loadStarts() {
    if (cities.length) return;
    try { takeCities(await api("starts")); } catch { /* asked again when the choices are opened again */ }
  }
  function takeCities(all) {
    cities = all.sort((a, b) => a.name.localeCompare(b.name));
    if (pickPanel.open) drawHome();
  }
  begin("world");
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const sent = Object.fromEntries([...new FormData(form)].filter(([name, answer]) => name !== "goes" && answer)); // without "all invented"
    sent.place = place;
    if (start && place !== own(start)) sent.start = start.name; // a chase inside one city has no first city
    // Nobody saw a place or a mood, so chance picks them, and not every story is worldwide and dry.
    if (!seen && !more.open) Object.assign(sent, { place: PLACES[Math.floor(Math.random() * PLACES.length)], mood: pick("mood") });
    order(sent);
  });

  if (following) return void watch();
  let last;
  try { last = localStorage.getItem("following"); } catch { /* storage blocked */ }
  if (last) api("job/" + last).then((job) => {
    $("going").hidden = !busy(job);
    $("going").querySelector("a").href = "story?case=" + last;
  }, () => {}); // finished long ago, or forgotten
  api("job").then(async ({ again }) => {
    const { outOfCredit } = await api("credit").catch(() => ({})); // the server checks again on every order
    if (outOfCredit) close(NO_CREDIT);
    else if (again) close(until(again));
    else allow(true);
  }, () => close("nod can't be reached right now."));
})();
