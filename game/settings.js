/* The settings panel, for the game and the story page: the music, its track, and light or dark. */
(() => {
  "use strict";

  const look = document.documentElement.dataset;
  const button = document.getElementById("settings");
  const score = globalThis.Score; // missing in a browser that cannot make music

  function el(tag, props, ...children) {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children.filter(Boolean));
    return node;
  }
  const option = (input, name) => el("label", {}, input, el("b", {}, name));

  const music = el("input", { type: "checkbox", onchange: () => score.setSound(music.checked) });
  const dark = el("input", { type: "checkbox", onchange: () => {
    look.mode = dark.checked ? "dark" : "light"; // the page sets the first one before anything is drawn
    try { localStorage.setItem("mode", look.mode); } catch { /* not remembered */ }
  } });
  const tracks = Object.entries(score?.tracks || {});
  const choices = tracks.map(([id, { name }]) => option(el("input", { type: "radio", name: "track", value: id, onchange: () => score.choose(id) }), name));
  const about = el("p", { id: "about-track" }); // a list of names, and a line about the chosen one
  // Not during a chase, because one misplaced tap must not end it
  const home = choices.length > 1 && el("p", {}, el("a", { href: "take-home", onclick: () => panel.close("left") }, "Download the music"));
  const problem = el("p", {});
  problem.setAttribute("role", "status");

  const title = el("h2", { id: "panel-title" }, "Settings");
  const panel = el("dialog", { id: "panel" },
    el("form", { method: "dialog" },
      el("div", { className: "panel-head" }, title, el("button", { className: "primary" }, "Done")),
      score && option(music, "Play music"),
      choices.length > 1 && el("fieldset", {}, el("legend", {}, "Soundtrack"), el("div", {}, ...choices), about),
      home,
      problem,
      option(dark, "Dark mode")));
  panel.setAttribute("aria-labelledby", title.id);
  document.body.append(panel);

  function show() {
    dark.checked = look.mode === "dark";
    if (home) home.hidden = ["city", "travel", "wrong", "liar"].includes(document.body.dataset.screen);
    if (!score) return;
    music.checked = score.on;
    for (const radio of panel.querySelectorAll("[name=track]")) radio.checked = radio.value === score.track;
    about.textContent = score.tracks[score.track].about;
    const words = score.failed ? "This soundtrack could not be loaded, so the jazz trio plays. Choose it again to try once more." : "";
    if (problem.textContent !== words) problem.textContent = words;
  }
  if (score) score.onchange = show;

  button.addEventListener("click", () => { show(); panel.returnValue = ""; panel.showModal(); });
  panel.addEventListener("close", () => panel.returnValue || button.focus({ preventScroll: true })); // Safari does not do it after a click
  addEventListener("popstate", () => panel.close());
})();
