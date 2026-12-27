// The story page: a form for a new case, then a board that follows the real stages.
(() => {
  const $ = (id) => document.getElementById(id);
  const form = $("order");
  const button = form.querySelector("button");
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

  const NO_CREDIT = "nod is out of credit and can't write new cases for now. There are finished ones ready to play.";

  const fullUntil = (again) => "nod has reached its limit of new cases for today. New ones are possible from "
    + new Date(again).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) + ". There are finished ones ready to play.";

  /** The word on the board for one stage. */
  function stateOf(index, job) {
    const now = STAGES.findIndex(([step]) => step === (job.step === "repair" ? "check" : job.step));
    if (job.status === "done" || index < now) return ["done", "Done"];
    if (index > now) return ["", job.status === "failed" ? "Cancelled" : "Waiting"];
    if (job.status === "failed") return ["failed", "Failed"];
    return ["now", job.step === "repair" ? "Fixing" : "Now"];
  }

  // The case this page follows. Its address brings people back to it.
  let following = new URLSearchParams(location.search).get("case");
  // The cases this browser ordered. game.js reads this list too.
  const ordered = () => JSON.parse(localStorage.getItem("ordered") || "{}");
  const busy = (job) => job.status === "running" || job.status === "queued";

  function draw(job) {
    if (JSON.stringify(job) === drawn) return; // a repeated line would be read out again
    drawn = JSON.stringify(job);
    const first = $("wait").hidden;
    form.hidden = true;
    $("wait").hidden = false;
    $("heading").textContent = { queued: "Your case is in the queue", running: "Your case is being written", done: "Your case is ready", failed: "No case this time" }[job.status];
    document.title = $("heading").textContent + " | On the Fly";
    $("says").textContent = job.says;
    $("fact").textContent = job.status === "queued"
      ? (job.ahead ? `${job.ahead} ahead of yours in the queue.` : "Yours is next.") + " You can close this page and come back to the same address."
      : job.status === "done" ? job.title + " passed every check. Share this link to let others play. The browser that ordered it also shows it under \"All mysteries\"."
      : job.status === "running" ? "You can close this page and come back: the work carries on."
      : job.reason === "credit" ? NO_CREDIT
      : job.reason === "unfair" ? "A clue was still unfair after two repairs, so the case was thrown away." : "The case could not be written.";
    $("board").replaceChildren(...STAGES.map(([, name, line], index) => {
      const [kind, word] = stateOf(index, job);
      const item = document.createElement("li");
      item.innerHTML = "<span><b></b><small></small></span><b></b>";
      const [title, state] = item.querySelectorAll("b");
      title.textContent = name;
      state.textContent = word;
      item.querySelector("small").textContent = line;
      title.className = kind;
      state.className = "state " + kind;
      return item;
    }));
    const id = job.status === "done" && job.id;
    const failed = job.status === "failed";
    $("take").hidden = !id && !failed;
    $("take").textContent = failed ? "Play a finished case" : "Take the case";
    $("take").href = id ? "./?case=" + id : "./";
    $("link").hidden = !id;
    $("link").textContent = $("take").href;
    $("meanwhile").hidden = !busy(job);
    $("again").hidden = job.reason === "credit";
    if (first) { scrollTo(0, 0); $("heading").focus({ preventScroll: true }); }
  }

  let stream;
  /** Follows nod live while a case is being written. The board does not depend on it. */
  function listen(job) {
    const running = job.status === "running";
    $("live").hidden = !running;
    if (!running) return stream?.close();
    if (stream && stream.readyState !== EventSource.CLOSED) return; // a restart can close it for good
    stream = new EventSource("api/live/" + following);
    stream.onopen = () => $("thoughts").replaceChildren(); // every connection starts from the first line
    stream.onmessage = ({ data }) => {
      const { doing, thinking } = JSON.parse(data);
      if (doing) $("doing").textContent = doing;
      if (thinking) {
        const item = document.createElement("li");
        item.textContent = thinking;
        $("thoughts").prepend(item);
      }
    };
  }

  $("peek").addEventListener("click", () => {
    const show = $("thoughts").hidden;
    $("thoughts").hidden = !show;
    $("peek").setAttribute("aria-expanded", show);
    $("peek").textContent = show ? "Hide nod's thoughts" : "Show nod's thoughts (spoils the case)";
  });

  async function watch() {
    let job;
    try { job = await api("job/" + following); } catch (error) {
      if (error.gone) return location.replace("story"); // a very old case
      // A short network gap must not end the wait.
      $("fact").textContent = "Lost touch with nod. Trying again.";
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

  function ticket() {
    for (const input of form.querySelectorAll(":checked")) $(input.name).textContent = input.closest("label").querySelector("b").textContent;
  }

  form.addEventListener("change", ticket);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    button.disabled = true;
    $("problem").textContent = "";
    try {
      const job = await api("new", {
        method: "POST", headers: { "X-New-Case": "1", "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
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
      $("problem").textContent = error.outOfCredit ? NO_CREDIT : error.again ? fullUntil(error.again) : error.message;
      button.disabled = !!(error.outOfCredit || error.again);
    }
  });

  // "Try again" brings the choices of the failed case along.
  const choices = new URLSearchParams(location.search);
  for (const input of form.querySelectorAll("input")) if (choices.get(input.name) === input.value) input.checked = true;
  ticket();
  if (following) return void watch();
  let last;
  try { last = localStorage.getItem("following"); } catch { /* storage blocked */ }
  if (last) api("job/" + last).then((job) => {
    $("going").hidden = !busy(job);
    $("going").querySelector("a").href = "story?case=" + last;
  }, () => {}); // finished long ago, or forgotten
  api("job").then(async ({ again }) => {
    const { outOfCredit } = await api("credit").catch(() => ({})); // the server checks again on every order
    const closed = outOfCredit ? NO_CREDIT : again && fullUntil(again);
    button.disabled = !!closed;
    // At the top as well, so nobody fills in the form first.
    if (closed) $("intro").textContent = $("problem").textContent = closed;
  }, () => { $("problem").textContent = "nod can't be reached right now."; });
})();
