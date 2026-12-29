// Preview only, runs after admin/web/app.js: performs the ?do= action once the dashboard is ready
// (clicks and typing on the real controls), so each state can be opened from a link.
// Served from the same origin, so the dashboard's strict CSP (script-src 'self') allows it.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  // The menu's button for a page, in the order of SECTIONS in admin/web/app.js (which leaves Photos
  // out when they are off).
  function menuItem(page) {
    const items = document.querySelectorAll("#sections .navitem");
    const pages = ["status", "family", "photos", "tablet", "settings"];
    if (items.length < pages.length) pages.splice(pages.indexOf("photos"), 1);
    return items[pages.indexOf(page)];
  }
  // The dashboard reads the hash only at start: follow later changes (a menu link that only
  // differs by its #page, back/forward) through its own menu.
  window.addEventListener("hashchange", () => {
    const item = menuItem(location.hash.slice(1));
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
    await until(() => visible("app") && menuItem(page));
    if (!visible("page-" + page)) menuItem(page).click();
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

  // Most of a card's actions are in its three-dot menu (data-do on each).
  function choose(li, what) {
    if (li.querySelector(".menu").hidden) li.querySelector(".menu-wrap button[aria-expanded]").click();
    li.querySelector('.menu [data-do="' + what + '"]').click();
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
    menu: async () => { (await row("Luca Rossi")).querySelector(".menu-wrap button").click(); },
    password: async () => choose(await row("Luca Rossi"), "password"),
    role: async () => choose(await row("Luca Rossi"), "role"),
    "password-done": async () => {
      const li = await row("Luca Rossi");
      choose(li, "password");
      const input = await until(() => { const i = li.querySelector(".actbox input"); return i && i.value && i; });
      li.querySelector(".actbox .buttons button:not(.ghost)").click();
      return input;
    },
    remove: async () => choose(await row("Luca Rossi"), "remove"),
    removed: async () => {
      const li = await row("Luca Rossi");
      choose(li, "remove");
      const box = await until(() => !li.querySelector(".actbox").hidden && li.querySelector(".actbox"));
      box.querySelector("button.solid-danger").click();
    },
    test: async () => {
      await familyPage();
      document.querySelectorAll("#people [data-do=test]").forEach((b) => b.click());
    },
    pair: async () => {
      await show("tablet");
      await until(() => $("tablet-sub").textContent && !$("pair-show").disabled); // once its data is there
      $("pair-show").click();
    },
    "login-error": () => login("marie", "wrong"),
  };

  until(() => !$("app").hidden || !$("login").hidden)
    .then(() => (ACTIONS[action] || (async () => console.warn("preview: unknown action " + action)))())
    .catch((e) => console.warn(e.message));
})();
