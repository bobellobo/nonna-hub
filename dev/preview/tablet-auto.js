// Preview only, runs after client/app.js: performs the ?do= action once the page is ready, the
// way a finger would (clicks on the real buttons), so each state can be opened from a link.
(function () {
  "use strict";
  const action = new URLSearchParams(location.search).get("do");
  if (!action) return;
  const $ = (id) => document.getElementById(id);

  function until(test, ms) {
    return new Promise((resolve, reject) => {
      const t0 = Date.now();
      (function poll() {
        let v = null;
        try { v = test(); } catch (e) { /* not yet */ }
        if (v) return resolve(v);
        if (Date.now() - t0 > (ms || 8000)) return reject(new Error("preview: timed out on " + action));
        setTimeout(poll, 50);
      })();
    });
  }
  const shown = (id) => !$(id).hidden;
  const modalOpen = () => $("modal").classList.contains("open");

  async function call(which) {
    $("tile-call").click();
    await until(() => shown("pick-screen") || shown("call-screen"));
    if (shown("pick-screen")) {
      const tiles = document.querySelectorAll("#pick-grid .pick-tile");
      (tiles[which] || tiles[0]).click();
    }
  }

  const ACTIONS = {
    picker: async () => { $("tile-call").click(); },
    call: () => call(1),
    "call-everyone": () => call(0),
    note: async () => { await until(() => !$("note-more").hidden); $("note-more").click(); },
    photos: async () => { $("tile-photos").click(); },
    emergency: async () => { $("tile-emergency").click(); },
    "emergency-send": async () => {
      $("tile-emergency").click();
      await until(modalOpen);
      document.querySelector("#modal-actions .primary").click();
    },
  };

  // app.js sets the buttons' handlers once /config.json has answered; then let its first API
  // calls (note, contacts) answer, as they would have before a finger reaches the screen.
  until(() => $("tile-call").onclick)
    .then(() => new Promise((r) => setTimeout(r, 700)))
    .then(() => (ACTIONS[action] || (async () => console.warn("preview: unknown action " + action)))())
    .catch((e) => console.warn(e.message));
})();
