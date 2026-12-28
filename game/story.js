// The story page: order a new case, then follow it through the real stages.
(() => {
  const $ = (id) => document.getElementById(id);
  const form = $("order");
  const buttons = [$("surprise"), $("send")];
  const STAGES = [
    ["research", "Research five places", "nod reads real pages about each stop"],
    ["check", "Check the clues", "Twelve rules, so the chase can be won and lost"],
    ["solve", "Try to solve it", "A second AI plays the route without the answer"],
    ["paint", "Paint the stops", "One poster for every place"],
  ];
  let drawn;

  async function api(path, options) {
    const response = await fetch("api/" + path, options);
    const body = await response.json();
    if (!response.ok) throw Object.assign(new Error(body.error), body, { gone: response.status === 404 });
    return body;
  }

  // Light or dark, shared with the home page. story.html sets the first one before anything is drawn.
  const look = document.documentElement.dataset;
  const showMode = () => $("dark").setAttribute("aria-pressed", String(look.mode === "dark"));
  $("dark").addEventListener("click", () => {
    look.mode = look.mode === "dark" ? "light" : "dark";
    try { localStorage.setItem("mode", look.mode); } catch { /* not remembered */ }
    showMode();
  });
  showMode();

  const NO_CREDIT = "nod is out of credit and can't write new cases for now.";

  const allow = (yes) => buttons.forEach((one) => { one.disabled = !yes; });

  /** No new cases for now. The reason is at the top, and in short next to the lower button. */
  function close(reason, short) {
    allow(false);
    $("intro").textContent = reason;
    $("why").textContent = short;
    $("usual").hidden = true;
    $("finished").hidden = false;
  }
  function closeUntil(again, reason = "nod has reached its limit of new cases for today.") {
    const time = new Date(again).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    close(`${reason} New ones are possible from ${time}.`, `New cases are possible from ${time}.`);
  }

  // The case this page follows. Its address brings people back to it.
  let following = new URLSearchParams(location.search).get("case");
  // The cases this browser ordered. game.js reads this list too.
  const ordered = () => JSON.parse(localStorage.getItem("ordered") || "{}");
  const busy = (job) => job.status === "running" || job.status === "queued";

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
    $("take").hidden = waiting;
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
      const { players, occasion, place, loot, subject, mood } = job;
      $("result").textContent = noCredit ? NO_CREDIT
        : job.reason === "unfair" ? "A clue was still unfair after two repairs, so the case was thrown away." : "The case could not be written.";
      $("take").textContent = noCredit ? "Play a finished case" : "Try again";
      $("take").href = noCredit ? "mysteries" : "story?" + new URLSearchParams({ players, occasion, place, loot, subject, mood });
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

  async function order(button, choices) {
    allow(false); // at once, so a double click orders one case
    $("problem").textContent = "";
    button.after($("sending"));
    $("sending").textContent = "Sending your order.";
    try {
      const job = await api("new", {
        method: "POST", headers: { "X-New-Case": "1", "Content-Type": "application/json" },
        body: JSON.stringify(choices),
      });
      following = job.id;
      history.replaceState(null, "", "story?case=" + job.id); // the only key to the case, so it comes first
      try {
        localStorage.setItem("following", job.id);
        localStorage.setItem("waiting-" + job.id, "1"); // game.js says when it is finished
        localStorage.setItem("ordered", JSON.stringify({ ...ordered(), [job.id]: job.id }));
      } catch { /* storage blocked: the address still brings people back */ }
      draw(job);
      watch();
    } catch (error) {
      if (error.outOfCredit || error.again) {
        if (error.again) closeUntil(error.again, error.message); else close(NO_CREDIT, "nod is out of credit.");
        return $("finished").focus();
      }
      button.after($("problem"));
      $("problem").textContent = "gone" in error ? error.message // the server said no
        : "The connection dropped, so nod may already be writing your case. Sending again could order a second one.";
      allow(true);
      button.focus();
    } finally { $("sending").textContent = ""; }
  }

  const pick = (name) => form.elements[name][Math.floor(Math.random() * form.elements[name].length)].value;
  // The second half of a double click on a link to this page must not order anything.
  for (const one of buttons) one.addEventListener("click", (event) => { if (event.detail > 1) { event.preventDefault(); event.stopImmediatePropagation(); } });
  // Not a submit button: Enter in the form must send the player's own choices.
  // The story is the surprise, not who plays it: a family still gets one for children.
  $("surprise").addEventListener("click", () => order($("surprise"), {
    ...Object.fromEntries(new FormData(form)), place: pick("place"), loot: "any", subject: "any", mood: pick("mood"),
  }));
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    order($("send"), Object.fromEntries(new FormData(form)));
  });

  // "Try again" brings the choices of the failed case along.
  const choices = new URLSearchParams(location.search);
  for (const input of form.querySelectorAll("input")) if (choices.get(input.name) === input.value) input.checked = true;
  for (const option of $("place").options) if (choices.get("place") === option.value) option.selected = true;
  if (choices.has("place")) { $("choose").scrollIntoView(); $("choose").focus({ preventScroll: true }); }
  if (following) return void watch();
  let last;
  try { last = localStorage.getItem("following"); } catch { /* storage blocked */ }
  if (last) api("job/" + last).then((job) => {
    $("going").hidden = !busy(job);
    $("going").querySelector("a").href = "story?case=" + last;
  }, () => {}); // finished long ago, or forgotten
  api("job").then(async ({ again }) => {
    const { outOfCredit } = await api("credit").catch(() => ({})); // the server checks again on every order
    if (outOfCredit) close(NO_CREDIT, "nod is out of credit.");
    else if (again) closeUntil(again);
    else allow(true);
  }, () => close("nod can't be reached right now.", "nod can't be reached right now."));
})();
