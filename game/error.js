// Light or dark, shared with the other pages. error.html sets the first one before anything is drawn.
(() => {
  const look = document.documentElement.dataset;
  const dark = document.getElementById("dark");
  const showMode = () => dark.setAttribute("aria-pressed", String(look.mode === "dark"));
  dark.addEventListener("click", () => {
    look.mode = look.mode === "dark" ? "light" : "dark";
    try { localStorage.setItem("mode", look.mode); } catch { /* not remembered */ }
    showMode();
  });
  showMode();
  dark.hidden = false; // without this script it would do nothing
})();
