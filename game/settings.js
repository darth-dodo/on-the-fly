/* The settings panel, for the game and the story page: light or dark, the voices, the music and the soundtrack. */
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
  const option = (input, name, about) => el("label", {}, input, el("span", {}, el("b", {}, name), about && el("small", {}, about)));

  const music = el("input", { type: "checkbox", onchange: () => score.setMusic(music.checked) });
  const voices = el("input", { type: "checkbox", onchange: () => score.setVoices(voices.checked) });
  const dark = el("input", { type: "checkbox", onchange: () => {
    look.mode = dark.checked ? "dark" : "light"; // the page sets the first one before anything is drawn
    try { localStorage.setItem("mode", look.mode); } catch { /* not remembered */ }
  } });
  const choices = (score?.moods || []).map(([mood, tracks]) =>
    el("details", {}, el("summary", {}, el("h3", {}, mood)), ...tracks.map(([id, { name, about }]) =>
      option(el("input", { type: "radio", name: "track", value: id, onchange: () => score.choose(id) }), name, about))));
  // Not during a chase, because one misplaced tap must not end it
  const home = choices.length > 1 && el("p", {}, el("a", { href: "take-home", onclick: () => panel.close("left") }, "Download the music"));
  const problem = el("p", {});
  problem.setAttribute("role", "status");

  const title = el("h2", { id: "panel-title" }, "Settings");
  const panel = el("dialog", { id: "panel" },
    el("form", { method: "dialog" },
      el("div", { className: "panel-head" }, title, el("button", { className: "primary" }, "Done")),
      option(dark, "Dark mode"), // above the music, because that is a long list
      score?.speaks && option(voices, "Play voices", "Flynn and Vesper speak. A computer made the voices."), // the offline file has none
      score && option(music, "Play music"), // right above the soundtracks
      choices.length > 1 && el("fieldset", {}, el("legend", {}, "Soundtrack"), ...choices),
      home,
      problem));
  panel.setAttribute("aria-labelledby", title.id);
  document.body.append(panel);

  function show() {
    dark.checked = look.mode === "dark";
    if (home) home.hidden = ["city", "travel", "wrong", "liar"].includes(document.body.dataset.screen);
    if (!score) return;
    music.checked = score.music;
    voices.checked = score.voices;
    for (const radio of panel.querySelectorAll("[name=track]")) radio.checked = radio.value === score.track;
    const words = score.failed ? "This soundtrack could not be loaded, so the jazz trio plays. Choose it again to try once more." : "";
    if (problem.textContent !== words) problem.textContent = words;
  }
  if (score) score.onchange = show;

  button.addEventListener("click", () => {
    show();
    for (const group of choices) group.open = Boolean(group.querySelector(":checked")); // the others stay closed, so that the panel fits a phone
    panel.returnValue = ""; panel.showModal();
  });
  panel.addEventListener("close", () => panel.returnValue || button.focus({ preventScroll: true })); // Safari does not do it after a click
  addEventListener("popstate", () => panel.close());
})();
