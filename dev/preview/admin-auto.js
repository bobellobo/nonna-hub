// Preview only, runs after admin/web/app.js: performs the ?do= action once the dashboard is ready
// (clicks and typing on the real controls), so each state can be opened from a link.
// Served from the same origin, so the dashboard's strict CSP (script-src 'self') allows it.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  // The dashboard reads the hash only at start: follow later changes (a menu link that only
  // differs by its #page, back/forward) through its own menu.
  window.addEventListener("hashchange", () => {
    const i = ["status", "family", "tablet"].indexOf(location.hash.slice(1));
    const item = document.querySelectorAll("#sections .navitem")[i];
    if (item && $("page-" + location.hash.slice(1)).hidden) item.click();
  });
  const action = new URLSearchParams(location.search).get("do");
  if (!action) return;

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
  function type(id, value) {
    const input = $(id);
    input.value = value;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
  }
  const pause = (ms) => new Promise((r) => setTimeout(r, ms));
  const visible = (id) => !$(id).hidden;

  // The dashboard reads the hash once at start: switch pages with its own menu.
  async function show(page) {
    const i = ["status", "family", "tablet"].indexOf(page);
    await until(() => visible("app") && document.querySelectorAll("#sections .navitem")[i]);
    if (!visible("page-" + page)) document.querySelectorAll("#sections .navitem")[i].click();
    await until(() => visible("page-" + page));
  }

  async function familyPage() {
    await show("family");
    return until(() => document.querySelector("#people .person"));
  }
  // The person row of a sample family member (rows carry no ID: found by name).
  async function row(name) {
    await familyPage();
    return until(() => Array.from(document.querySelectorAll("#people .person"))
      .find((li) => li.querySelector(".ptitle strong").textContent === name));
  }

  // New password and Remove sit behind the card's "More" button.
  function more(li) {
    const row = li.querySelector(".more-row");
    if (row.hidden) li.querySelector(".pactions button[aria-expanded]").click();
    return row;
  }

  async function addForm() {
    await familyPage();
    $("add-open").click();
    await until(() => visible("add-form") && $("f-password").value);
  }

  async function login(user, password) {
    await until(() => visible("login"));
    type("lg-user", user);
    type("lg-pass", password);
    $("lg-submit").click();
  }

  const ACTIONS = {
    add: addForm,
    "add-errors": async () => {
      await addForm();
      type("f-name", "Emma {Rossi}");
      await pause(500);
      type("f-username", "luca");
      type("f-password", "short");
      await pause(400);
      $("add-submit").click();
    },
    added: async () => {
      await addForm();
      type("f-name", "Emma Rossi");
      await pause(500);
      $("add-submit").click();
    },
    // The buttons behind More: rename, new password, administrator, remove.
    password: async () => { more(await row("Luca Rossi")).querySelectorAll("button")[1].click(); },
    role: async () => { more(await row("Luca Rossi")).querySelectorAll("button")[2].click(); },
    "password-done": async () => {
      const li = await row("Luca Rossi");
      more(li).querySelectorAll("button")[1].click();
      const input = await until(() => { const i = li.querySelector(".actbox input"); return i && i.value && i; });
      li.querySelector(".actbox .buttons button:not(.ghost)").click();
      return input;
    },
    remove: async () => { more(await row("Luca Rossi")).querySelector(".danger").click(); },
    removed: async () => {
      const li = await row("Luca Rossi");
      more(li).querySelector(".danger").click();
      const box = await until(() => !li.querySelector(".actbox").hidden && li.querySelector(".actbox"));
      const cb = box.querySelector("input[type=checkbox]");
      if (cb) cb.checked = true;
      box.querySelector("button.solid-danger").click();
    },
    test: async () => {
      await familyPage();
      document.querySelectorAll(".phonelist button").forEach((b) => b.click());
    },
    pair: async () => {
      await show("tablet");
      await until(() => !$("pair-show").disabled);
      $("pair-show").click();
    },
    "login-mfa": () => login("mfa", "anything"),
    "login-error": () => login("marie", "wrong"),
  };

  until(() => !$("app").hidden || !$("login").hidden)
    .then(() => (ACTIONS[action] || (async () => console.warn("preview: unknown action " + action)))())
    .catch((e) => console.warn(e.message));
})();
