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

  // Easier to read: a plain font and more space. The page sets it before anything is drawn.
  const easy = document.getElementById("easy");
  const showEasy = () => easy.setAttribute("aria-pressed", String("easy" in look));
  easy.addEventListener("click", () => {
    if ("easy" in look) delete look.easy; else look.easy = "";
    try { localStorage.setItem("easy", "easy" in look ? "on" : "off"); } catch { /* not remembered */ }
    showEasy();
  });
  showEasy();
  easy.hidden = false;
  dark.hidden = false; // without this script it would do nothing
})();
