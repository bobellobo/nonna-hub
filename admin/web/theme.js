// The look of the dashboard and the family's app: light (the default), dark, or the system's choice. Loaded in
// the <head>, before the page is drawn, so it never shows the wrong one first. <html data-theme>
// always says which one is on (light or dark): style.css and /nonna.css only look at that.
// This browser's choice, one for both pages.
(function () {
  "use strict";
  const KEY = "nonnahub_theme";
  const CHOICES = ["light", "dark", "system"];
  const dark = window.matchMedia("(prefers-color-scheme: dark)");
  let choice = "light";

  function read() {
    let saved = null;
    try { saved = localStorage.getItem(KEY); } catch (e) { /* private mode */ }
    choice = CHOICES.includes(saved) ? saved : "light";
  }

  function apply() {
    document.documentElement.dataset.theme = choice === "system" ? (dark.matches ? "dark" : "light") : choice;
    document.querySelectorAll(".theme-select").forEach((sel) => { sel.value = choice; });
  }

  // Fills the page's theme menus; names: the choices in the page's language.
  function menus(names) {
    document.querySelectorAll(".theme-select").forEach((sel) => {
      sel.replaceChildren(...CHOICES.map((c) => new Option(names[c], c)));
      sel.onchange = () => {
        choice = sel.value;
        try { localStorage.setItem(KEY, choice); } catch (e) { /* this visit only */ }
        apply();
      };
    });
    apply();
  }

  read();
  apply();
  if (dark.addEventListener) dark.addEventListener("change", apply);
  else dark.addListener(apply); // Safari before 14
  window.addEventListener("storage", (e) => { // chosen in another tab
    if (e.key === KEY || e.key === null) { read(); apply(); }
  });
  window.NonnaTheme = { menus };
})();
