// Preview only, runs before client/app.js: sets the tablet's cached family note for the scenario,
// so every state looks the same each time it is opened (app.js shows the cache until /api/note answers).
(function () {
  "use strict";
  const q = new URLSearchParams(location.search);
  const s = q.get("s") || "default";
  const fr = q.get("lang") === "fr";
  const KEY = "nonna.latestNote", BY = "nonna.latestNoteBy";
  try {
    localStorage.setItem(BY, "Sophie Martin");
    if (s === "stalenote") {
      localStorage.setItem(KEY, fr ? "Bon anniversaire Nonna ! (mot d'hier, retiré depuis)" : "Happy birthday Nonna! (yesterday's note, since removed)");
    } else if (s === "offline") {
      localStorage.setItem(KEY, fr ? "Luca vient déjeuner dimanche à midi. On t'embrasse !" : "Luca is coming for lunch on Sunday at noon. Love you!");
    } else {
      localStorage.removeItem(KEY);
      localStorage.removeItem(BY);
    }
  } catch (e) { /* storage blocked: app.js copes */ }
})();
