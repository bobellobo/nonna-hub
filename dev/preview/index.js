// Preview only: builds the list of every state (index.html) from /__preview/states.json.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);

  // The combinations worth opening, per page: [scenario, action, hash].
  const TABLET = [
    ["default"], ["nonote"], ["stalenote"], ["longnote"], ["default", "messages"],
    ["default", "picker"], ["nofaces", "picker"], ["manycontacts", "picker"], ["nocontacts", "picker"],
    ["default", "call"], ["callslow", "call"], ["callfail", "call-everyone"], ["ringing"],
    ["default", "emergency"], ["default", "emergency-send"], ["alertfail", "emergency-send"],
    ["unpaired", "emergency-send"], ["default", "photos"], ["immichonly", "photos"], ["emptyalbum", "photos"],
    ["slideserror", "photos"],
    ["nomeet", "picker"], ["noservices"], ["offline"], ["offline", "emergency-send"], ["unpaired"],
  ];
  const ADMIN = [
    ["login"], ["login", "login-mfa"], ["login", "login-error"],
    ["default", "", "status"], ["fresh", "", "status"], ["immichdown", "", "status"], ["tabletoff", "", "status"],
    ["tokens", "", "status"], ["nophotos", "", "status"], ["ringing", "", "status"],
    ["default", "", "family"], ["fresh", "", "family"], ["immichdown", "", "family"], ["nophotos", "", "family"],
    ["tokens", "", "family"],
    ["default", "add"], ["default", "add-errors"], ["default", "added"], ["nophotos", "added"], ["immichdown", "added"],
    ["default", "test"], ["default", "password"], ["default", "password-done"],
    ["default", "remove"], ["default", "removed"], ["immichdown", "removed"],
    ["default", "", "tablet"], ["ringing", "", "tablet"], ["nophotos", "", "tablet"], ["nolink", "", "tablet"],
    ["default", "pair"],
  ];
  const SEND = [["default"], ["login"], ["empty"], ["off"], ["full"], ["offline"]];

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
    render("send", "/send/", SEND, "send");
  }

  fetch("/__preview/states.json").then((r) => r.json()).then((d) => { help = d; all(); });
  $("opts").addEventListener("change", all);
  $("opts").addEventListener("input", all);
  $("opts").addEventListener("submit", (e) => e.preventDefault());
})();
