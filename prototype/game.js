/* Rules first (pure, no page access), drawing second. Loadable in Node through vm. */
(function () {
  "use strict";

  const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

  // ---------- Rules ----------

  function newGame(c) {
    return {
      city: 0,
      hours: 0,
      status: "playing", // playing | won | wrongWarrant | timeout
      warrant: null,
      asked: [], // "cityId:witnessIndex"
      tried: [], // "cityId:flightTo", decoys only
      notes: [], // { city, role, says }
      trail: [{ name: c.cities[0].name, at: 0, wrong: false }],
    };
  }

  function clockText(c, hours) {
    const total = c.startHour * 60 + hours * unit(c);
    const day = DAYS[(DAYS.indexOf(c.startDay) + Math.floor(total / 1440)) % 7];
    const two = (n) => String(n).padStart(2, "0");
    return day + " " + two(Math.floor(total / 60) % 24) + ":" + two(total % 60);
  }

  // One "hour" in a case file is this many minutes. A chase inside one city uses fewer than 60.
  function unit(c) {
    return c.unitMinutes || 60;
  }

  function spanText(c, hours) {
    if (unit(c) === 60) return hours + (hours === 1 ? " hour" : " hours");
    const h = Math.floor((hours * unit(c)) / 60), m = (hours * unit(c)) % 60;
    return [h && h + " h", (m || !h) && m + " min"].filter(Boolean).join(" ");
  }

  function hoursLeft(c, s) {
    return c.hoursAllowed - s.hours;
  }

  function isUrgent(c, s) {
    return hoursLeft(c, s) <= 24;
  }

  function spend(c, s, hours) {
    const used = Math.min(s.hours + hours, c.hoursAllowed);
    return { ...s, hours: used, status: used >= c.hoursAllowed ? "timeout" : s.status };
  }

  function wasAsked(c, s, index) {
    return s.asked.includes(c.cities[s.city].id + ":" + index);
  }

  function wasTried(c, s, to) {
    return s.tried.includes(c.cities[s.city].id + ":" + to);
  }

  function ask(c, s, index) {
    const city = c.cities[s.city];
    const witness = city.witnesses[index];
    if (s.status !== "playing" || !witness || wasAsked(c, s, index)) return s;
    return {
      ...spend(c, s, witness.hours),
      asked: [...s.asked, city.id + ":" + index],
      notes: [...s.notes, { city: city.name, role: witness.role, says: witness.says }],
    };
  }

  function fly(c, s, to) {
    const city = c.cities[s.city];
    const flight = city.flights.find((f) => f.to === to);
    if (s.status !== "playing" || !flight || wasTried(c, s, to)) return s;
    const next = spend(c, s, flight.hours);
    if (next.status === "timeout") return next;
    const wrong = c.cities[s.city + 1].id !== to;
    return {
      ...next,
      city: wrong ? s.city : s.city + 1,
      tried: wrong ? [...s.tried, city.id + ":" + to] : s.tried,
      trail: [...s.trail, { name: flight.name, at: next.hours, wrong }],
    };
  }

  // Decoy hours in the case file cover both ways. Showing them would make the right flight the odd one out.
  function oneWayHours(c, s, flight) {
    return flight.to === c.cities[s.city + 1].id ? flight.hours : Math.ceil(flight.hours / 2);
  }

  function setWarrant(c, s, id) {
    if (s.status !== "playing" || !c.suspects.some((p) => p.id === id)) return s;
    return { ...s, warrant: id };
  }

  function canArrest(c, s) {
    return s.status === "playing" && s.city === c.cities.length - 1;
  }

  function arrest(c, s) {
    if (!canArrest(c, s) || !s.warrant) return s;
    return { ...s, status: s.warrant === c.thief ? "won" : "wrongWarrant" };
  }

  // Facts explain the clues about the next city, so a lost case shows only the legs already solved.
  function earnedFacts(c, s) {
    const solved = s.city === c.cities.length - 1 ? c.cities.length : s.city;
    return c.cities.slice(0, solved).flatMap((city) => city.learned);
  }

  globalThis.Game = {
    newGame, clockText, spanText, hoursLeft, isUrgent, wasAsked, wasTried, ask, fly, oneWayHours, setWarrant, canArrest, arrest, earnedFacts,
  };

  if (typeof document === "undefined") return;

  // ---------- Drawing ----------

  const app = document.getElementById("app");
  const files = document.getElementById("files");
  const live = document.getElementById("live");
  const CASES = globalThis.CASES || [globalThis.CASE];
  const FEATURED = "010dc617-74a2-47e5-8e08-9434d75a7df5"; // The Lamplight Harmonium, in present-day Mumbai
  // Shown first, by id or first stop. The second is The Gramophone Lark Affair, in Berlin.
  const FRONT = ["london", "1a44f41d-bb75-4656-9d42-b0a500dae4c0", "prague", FEATURED];
  let C = CASES.find((one) => one?.id === FEATURED) || CASES.at(-1);
  let job; // set once the server answers
  if (!C) {
    app.append(el("p", { class: "paper missing" }, "The case file (case.js) could not be loaded."));
    return;
  }
  let state;

  function el(tag, props, ...kids) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else if (value === true) node.setAttribute(key, "");
      else if (value !== false && value != null) node.setAttribute(key, value);
    }
    node.append(...kids.flat(Infinity).filter((kid) => kid != null && kid !== false));
    return node;
  }

  function picture(file, alt, className) {
    const img = el("img", { src: "assets/" + file + ".jpg", alt });
    const frame = el("div", { class: "picture " + (className || "") }, img);
    img.addEventListener("error", () => {
      img.remove();
      if (alt) {
        frame.setAttribute("role", "img");
        frame.setAttribute("aria-label", alt);
      }
    });
    return frame;
  }

  const hoursText = (n) => spanText(C, n);
  const suspect = (id) => C.suspects.find((p) => p.id === id);

  function show(name, ...nodes) {
    document.body.dataset.screen = name;
    live.textContent = "";
    app.replaceChildren(...nodes);
    window.scrollTo(0, 0);
    const heading = app.querySelector("h1");
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
    globalThis.Score?.scene(name, state?.status, state && isUrgent(C, state));
  }

  function titleScreen() {
    document.title = C.title + " | On the Fly";
    const watch = job?.watch;
    const generate = job && el("a", { class: "button", href: "story" }, "Generate your own");
    const front = FRONT.map((id) => CASES.find((one) => one.id === id || one.cities[0].id === id)).filter(Boolean);
    const more = CASES.filter((one) => !front.includes(one));
    const card = (one) => el("li", {},
      el("button", { "aria-pressed": String(one === C), onclick: () => { C = one; titleScreen(); } },
        picture("card-" + one.cities[0].id, ""),
        el("b", {}, one.title),
        el("span", {}, "Starts in " + one.cities[0].name + (unit(one) === 60 ? "" : ", " + one.cities[0].country)),
        one.order?.who === "link" && el("span", {}, "Only people with the link see this")));
    show("title",
      el("div", { class: "home" },
        el("header", { class: "masthead" },
          el("p", { class: "brand" }, "On the Fly"),
          el("p", {}, "A detective chase through real places")),
        el("section", { class: "poster title-poster" },
          picture("title", "A detective, seen from behind, looks up at a departures board"),
          el("div", { class: "title-words" },
            el("h1", {}, C.title),
            el("p", { class: "stolen" }, "Stolen: " + C.stolen),
            el("p", {}, C.briefing),
            el("p", { class: "deadline" },
              "It is " + clockText(C, 0) + ". The trail goes cold on " + clockText(C, C.hoursAllowed) + "."),
            el("div", { class: "buttons" },
              el("button", { class: "primary", onclick: () => { state = newGame(C); cityScreen(); } }, "Take the case"),
              generate))),
        el("section", {},
          el("h2", {}, "How to play"),
          el("ol", { class: "howto" },
            el("li", {}, el("b", {}, "Ask around"), "Question witnesses. Some know where the thief went, some saw who it was."),
            el("li", {}, el("b", {}, "Follow the trail"), C.words?.pick || "Pick the right flight. A wrong turn costs you the trip there and back."),
            el("li", {}, el("b", {}, "Name the thief"), "Name your suspect on the warrant before you make the arrest."))),
        el("section", {},
          el("h2", {}, "Select a case, or generate one"),
          el("ul", { class: "wall" }, front.map(card),
            job && el("li", {}, el("a", { class: "make", href: watch ? "story?case=" + watch : "story" },
              el("b", {}, watch ? "nod is writing a case" : "Generate your own"),
              el("span", {}, watch ? "Watch how it is going." : "Pick a place, a theft and a mood. Share it with everyone, or only by link."))))),
        more.length > 0 && el("section", {},
          el("h2", {}, "More cases"),
          el("ul", { class: "wall" }, more.map(card))),
        el("p", { class: "credit" }, "New cases are researched and written by ",
          creditLink("https://github.com/n8n-io/nod", "nod"), ", the open source personal agent from ",
          creditLink("https://n8n.io", "n8n"), ".")));
  }

  function creditLink(href, name) {
    return el("a", { href, target: "_blank", rel: "noopener" }, name, el("span", { class: "sr" }, " (opens in a new tab)"));
  }

  function timeBar() {
    const left = hoursLeft(C, state);
    const urgent = isUrgent(C, state);
    const percent = (h) => (100 * h) / C.hoursAllowed + "%";
    const days = [];
    for (let from = 0; from < C.hoursAllowed;) {
      const local = unit(C) !== 60; // a one-day chase marks every second hour instead of each day
      const to = Math.min(C.hoursAllowed, from + (local ? 120 / unit(C) : 24 - ((C.startHour + from) % 24)));
      days.push(el("span", { style: "width:" + percent(to - from) }, local ? clockText(C, from).slice(-5) : clockText(C, from).slice(0, 3)));
      from = to;
    }
    return el("header", { class: "clock" + (urgent ? " urgent" : "") },
      el("p", { class: "now" }, clockText(C, state.hours)),
      el("p", { class: "left" },
        el("strong", {}, unit(C) === 60 ? String(left) : hoursText(left)), unit(C) !== 60 ? " left" : left === 1 ? " hour left" : " hours left",
        urgent && el("span", { class: "warning" }, unit(C) === 60 ? " Last day!" : " Hurry!")),
      el("div", { class: "bar", "aria-hidden": "true" },
        el("div", { class: "track" },
          el("i", { class: "used", style: "width:" + percent(state.hours) }),
          el("i", { class: "ghost", style: "left:" + percent(state.hours) })),
        el("div", { class: "days" }, days)));
  }

  // Hovering or focusing a choice shows its cost on the time bar.
  function costPreview(hours) {
    const set = (h) => () => {
      const ghost = app.querySelector(".ghost");
      if (ghost) ghost.style.width = (100 * Math.min(h, hoursLeft(C, state))) / C.hoursAllowed + "%";
    };
    return { onpointerenter: set(hours), onfocus: set(hours), onpointerleave: set(0), onblur: set(0) };
  }

  function costLabel(hours) {
    return el("span", { class: "cost" }, hoursText(hours),
      hours >= hoursLeft(C, state) && el("em", {}, " Past the deadline"));
  }

  function trailList() {
    return el("ol", { class: "trail" },
      state.trail.map((stop) => el("li", { class: stop.wrong ? "wrong" : "" },
        el("b", {}, stop.name),
        el("small", {}, (stop.wrong ? "Wrong turn, back " : "") + clockText(C, stop.at).replace(/^(...)\S*/, "$1")))),
      state.status === "playing" && !canArrest(C, state) &&
        el("li", { class: "next" }, el("b", {}, "?"), el("small", {}, "Where next?")));
  }

  function noteList() {
    if (!state.notes.length) return el("p", { class: "empty" }, "No clues yet. Ask a witness.");
    const cities = [...new Set(state.notes.map((n) => n.city))];
    return el("div", { class: "notes" }, cities.map((city) => [
      el("h3", {}, city),
      el("ul", {}, state.notes.filter((n) => n.city === city).map((n) =>
        el("li", {}, el("b", {}, n.role + ": "), n.says))),
    ]));
  }

  function witnessCard(witness, index) {
    if (wasAsked(C, state, index)) {
      return el("li", { class: "witness asked", id: "witness-" + index, tabindex: "-1" },
        el("b", {}, witness.role), el("blockquote", {}, witness.says));
    }
    return el("li", { class: "witness" },
      el("button", { ...costPreview(witness.hours), onclick: () => onAsk(index) },
        el("span", {}, el("small", {}, "Question the"), el("b", {}, witness.role)),
        costLabel(witness.hours)));
  }

  function flightRow(flight) {
    const tried = wasTried(C, state, flight.to);
    const hours = oneWayHours(C, state, flight);
    return el("li", {},
      el("button", { ...costPreview(hours), disabled: tried, onclick: () => onFly(flight) },
        el("b", {}, flight.name, flight.hint && el("small", {}, flight.hint)),
        tried ? el("span", { class: "cost" }, "Ruled out") : costLabel(hours)));
  }

  function cityScreen() {
    const city = C.cities[state.city];
    const chosen = suspect(state.warrant);
    const last = canArrest(C, state);
    show("city",
      timeBar(),
      el("nav", { class: "trail-strip", "aria-label": "Trail so far" }, trailList()),
      el("main", { class: "desk" },
        el("section", { class: "poster" },
          picture("city-" + city.id, city.name + ", " + city.country),
          el("h1", {}, city.name, " ", el("small", {}, city.country)),
          el("p", {}, city.arrival)),
        el("div", { class: "actions" },
          el("section", {},
            el("h2", {}, "Witnesses"),
            el("ul", { class: "witnesses" }, city.witnesses.map(witnessCard))),
          last
            ? el("section", { class: "board" },
              el("h2", {}, "The thief is in town"),
              el("p", {}, chosen
                ? "Your warrant names " + chosen.name + ". You get one chance."
                : "You need a name on the warrant first."),
              el("button", { class: "primary", id: "arrest", onclick: onArrest },
                chosen ? "Arrest " + chosen.name : "Make the arrest"))
            : el("section", { class: "board" },
              el("h2", {}, C.words?.departures || "Departures"),
              el("p", {}, C.words?.oneWay || "Times are one way. A wrong turn costs the flight back too."),
              el("ul", {}, city.flights.map(flightRow)))),
        el("section", { class: "notebook" },
          el("div", { class: "warrant" },
            el("p", {}, "Warrant: ", el("b", {}, chosen ? chosen.name : "no name yet")),
            el("button", { id: "open-files", onclick: () => openFiles("open-files") },
              chosen ? "Change suspect" : "Suspect files")),
          el("h2", {}, "Notebook"),
          noteList())));
  }

  function onAsk(index) {
    state = ask(C, state, index);
    const note = state.notes[state.notes.length - 1];
    if (state.status === "timeout") return endScreen(note);
    const scroll = window.scrollY;
    cityScreen();
    window.scrollTo(0, scroll);
    document.getElementById("witness-" + index).focus({ preventScroll: true });
    // Filled after the redraw so screen readers see a change.
    setTimeout(() => {
      live.textContent = "New clue. " + note.role + " says: " + note.says + " It is " +
        clockText(C, state.hours) + ", " + hoursText(hoursLeft(C, state)) + " left.";
    }, 100);
  }

  function onFly(flight) {
    const before = state;
    state = fly(C, state, flight.to);
    travelScreen(before, flight, () => {
      if (state.status === "timeout") endScreen();
      else if (state.city === before.city) wrongScreen(flight);
      else cityScreen();
    });
  }

  function travelScreen(before, flight, done) {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return done();
    const length = 2600;
    const clock = el("p", { class: "now", "aria-hidden": "true" }, clockText(C, before.hours));
    const start = performance.now();
    let over = false;
    const finish = () => {
      if (over) return;
      over = true;
      clearInterval(ticker);
      done();
    };
    const ticker = setInterval(() => {
      const part = Math.min(1, (performance.now() - start) / length);
      clock.textContent = clockText(C, before.hours + Math.round((state.hours - before.hours) * part));
      if (part === 1) finish();
    }, 60);
    show("travel",
      el("main", { class: "travel" },
        el("h1", {}, C.cities[before.city].name + " to " + flight.name),
        el("div", { class: "flightpath" + (unit(C) === 60 ? "" : " local"), "aria-hidden": "true" }, el("i", {})),
        clock,
        el("button", { onclick: finish }, "Skip")));
  }

  function wrongScreen(flight) {
    const home = C.cities[state.city].name;
    show("wrong",
      timeBar(),
      el("main", { class: "poster single" },
        picture(C.words?.wrongPicture || "city-wrong", C.words?.wrongAlt || "A busy airport arrivals hall"),
        el("h1", {}, flight.name, " ", el("small", {}, "Wrong turn")),
        el("p", {}, flight.wrongLine),
        el("p", {}, "There and back cost you " + hoursText(flight.hours) + ". You are back in " + home + " on " +
          clockText(C, state.hours) + " with " + hoursText(hoursLeft(C, state)) + " left."),
        el("button", { class: "primary", onclick: cityScreen }, "Pick up the trail in " + home)));
  }

  function openFiles(returnTo, message) {
    const pick = (id) => { state = setWarrant(C, state, id); };
    files.replaceChildren(
      el("form", { method: "dialog" },
        el("div", { class: "files-head" },
          el("h2", { id: "files-title" }, "Suspect files"),
          el("button", { class: "primary" }, "Done")),
        el("p", {}, message || "Pick the name for your warrant. You can change it at any time."),
        el("fieldset", {},
          el("legend", { class: "sr" }, "Name on the warrant"),
          // By name, so the order in the case file gives nothing away.
          [...C.suspects].sort((a, b) => a.name.localeCompare(b.name)).map((p) => el("label", { class: "suspect" },
            picture("thief-" + p.id, ""),
            el("span", { class: "pick" },
              el("input", { type: "radio", name: "warrant", value: p.id, checked: state.warrant === p.id,
                onchange: () => pick(p.id) }),
              el("b", {}, p.name)),
            el("span", { class: "traits" },
              ["hair", "hobby", "food", "accessory"].map((t) => el("span", {}, el("i", {}, t + " "), p[t]))),
            el("small", {}, p.blurb)))),
        el("h2", {}, "Your clues"),
        noteList()));
    files.onclose = () => {
      const scroll = window.scrollY;
      cityScreen();
      window.scrollTo(0, scroll);
      document.getElementById(returnTo).focus({ preventScroll: true });
    };
    files.showModal();
  }

  function onArrest() {
    if (!state.warrant) return openFiles("arrest", "Choose a name for the warrant first, then make the arrest.");
    state = arrest(C, state);
    endScreen();
  }

  function endScreen(lastNote) {
    const [heading, text] = {
      won: ["Case closed", C.win],
      wrongWarrant: ["Wrong name on the warrant", C.wrongWarrant],
      timeout: ["Out of time", C.lose],
    }[state.status];
    const person = state.status !== "timeout" && suspect(state.warrant);
    const facts = earnedFacts(C, state);
    show("end",
      el("main", { class: "poster single ending " + state.status },
        el("div", { class: "verdict" },
          person && picture("thief-" + person.id, "Portrait of " + person.name, "portrait"),
          el("div", {},
            el("h1", {}, heading),
            el("p", {}, text),
            lastNote && el("p", {}, "The last thing you heard, from the " + lastNote.role + ": " + lastNote.says),
            el("p", { class: "deadline" }, state.status === "timeout"
              ? "It is " + clockText(C, state.hours) + ". No time left."
              : clockText(C, state.hours) + ", with " + hoursText(hoursLeft(C, state)) + " to spare."),
            el("button", { class: "primary", onclick: titleScreen }, "Play again"))),
        el("h2", {}, "Your route"),
        trailList(),
        el("h2", {}, "What the clues were built on"),
        facts.length
          ? el("ul", { class: "facts" }, facts.map((f) => el("li", {}, f.fact + " ",
            el("a", { href: f.url, target: "_blank", rel: "noopener" },
              "Source: " + new URL(f.url).hostname.replace(/^www\./, ""),
              el("span", { class: "sr" }, " (opens in a new tab)")))))
          : el("p", {}, "Solve a leg of the chase to unlock the facts behind its clues."),
        C.note && el("aside", { class: "note" }, el("h2", {}, "A note from nod"), el("p", {}, C.note))));
  }

  // Generated cases, only when the server is behind the page.
  if (location.protocol.startsWith("http")) {
    const api = (path) => fetch("api/" + path).then((response) => response.json());
    const wanted = new URLSearchParams(location.search).get("case");
    // Link-only cases: the one in the address, and those this browser ordered. One still being written is skipped.
    const linked = new Set([wanted, ...Object.values(JSON.parse(localStorage.getItem("ordered") || "{}"))].filter((id) => /^[0-9a-f-]{36}$/.test(id)));
    Promise.all([api("cases"), api("job"), ...[...linked].map((id) => api("case/" + id))]).then(([made, now, ...found]) => {
      CASES.push(...made, ...found.filter((one) => one.cities && !made.some((other) => other.id === one.id)));
      job = now;
      C = CASES.find((one) => String(one.id) === wanted) || CASES.find((one) => one.id === FEATURED) || C;
    }).catch(() => {}).then(titleScreen); // without the server, the two built-in cases still play
  } else titleScreen();
})();
