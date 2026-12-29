// Preview only: builds the list of every state (index.html) from /__preview/states.json.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);

  // The combinations worth opening, per page: [scenario, action, hash].
  const TABLET = [
    ["default"], ["nonote"], ["stalenote"], ["longnote"], ["noteseen"], ["longnote", "note"], ["default", "messages"],
    ["default", "picker"], ["nofaces", "picker"], ["manycontacts", "picker"], ["nocontacts", "picker"],
    ["default", "call"], ["callslow", "call"], ["callfail", "call-everyone"],
    ["ringing"], ["ringinglong"], ["ringingnoname"],
    ["default", "photos"], ["nophotos", "photos"],
    ["photosarrows", "photos"], ["photosarrowsslide", "photos"], ["photosarrowssmall", "photos"], ["photosarrowslarge", "photos"], ["photosboth", "photos"], ["photosframe", "photos"], ["photosrandom", "photos"], ["photosarrowsrandom", "photos"],
    ["slideserror", "photos"],
    ["nomeet", "picker"], ["noservices"], ["offline"], ["unpaired"],
  ];
  const ADMIN = [
    ["login"], ["login", "login-error"],
    ["default", "", "status"], ["fresh", "", "status"], ["tabletoff", "", "status"],
    ["nophotos", "", "status"], ["ringing", "", "status"],
    ["default", "", "family"], ["fresh", "", "family"], ["nophotos", "", "family"],
    ["default", "menu"], ["default", "add"], ["default", "add-errors"], ["default", "added"], ["nophotos", "added"],
    ["default", "test"], ["default", "password"], ["default", "password-done"],
    ["default", "role"], ["default", "remove"], ["default", "removed"],
    ["default", "", "photos"], ["fresh", "", "photos"],
    ["default", "", "tablet"], ["ringing", "", "tablet"], ["nophotos", "", "tablet"], ["nolink", "", "tablet"],
    ["default", "pair"], ["default", "", "settings"],
  ];
  const FAMILY = [
    ["login"], ["default"], ["default", "", "call"], ["ringing"], ["answers"], ["nomeet"], ["down"], ["quiet"],
    ["default", "", "note"], ["noteseen", "", "note"], ["mynote", "", "note"], ["noteseen"], ["down", "", "note"],
    ["default", "", "photos"], ["manyphotos", "", "photos"], ["empty", "", "photos"], ["nophotos"], ["full", "", "photos"], ["offline", "", "photos"],
    ["default", "", "settings"],
  ];

  let help = null;

  function href(base, s, act, hash) {
    const q = new URLSearchParams({ s });
    if (act) q.set("do", act);
    if ($("lang").value !== "en") q.set("lang", $("lang").value);
    if ($("name").value && $("name").value !== "Nonna") q.set("name", $("name").value);
    const url = base + "?" + q.toString() + (hash ? "#" + hash : "");
    if (!$("size").value) return url;
    return "/__preview/frame.html?" + new URLSearchParams({ size: $("size").value, src: url }).toString();
  }

  function render(id, base, rows, kind) {
    const table = $(id);
    table.replaceChildren();
    rows.forEach(([s, act, hash]) => {
      const tr = document.createElement("tr");
      const a = document.createElement("a");
      a.href = href(base, s, act, hash);
      if ($("newtab").checked) a.target = "_blank";
      a.textContent = s + (act ? " + " + act : "") + (hash ? " #" + hash : "");
      const what = document.createElement("td");
      what.textContent = [help.help[kind][s], act ? help.actions[kind][act] : ""].filter(Boolean).join(". ");
      const cell = document.createElement("td");
      cell.append(a);
      tr.append(cell, what);
      table.append(tr);
    });
  }

  function all() {
    render("tablet", "/", TABLET, "tablet");
    render("admin", "/admin/", ADMIN, "admin");
    render("family", "/family/", FAMILY, "family");
  }

  fetch("/__preview/states.json").then((r) => r.json()).then((d) => { help = d; all(); });
  $("opts").addEventListener("change", all);
  $("opts").addEventListener("input", all);
  $("opts").addEventListener("submit", (e) => e.preventDefault());
})();
