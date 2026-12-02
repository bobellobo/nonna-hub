// NonnaHub setup page (installer/setup_web.py). Steps on the left; the selected step's form on
// the right, with a live check next to each field. Relative URLs: the page lives at
// /setup/<one-time key>/. All text comes from the server, in the setup language.
"use strict";

const $ = (sel) => document.querySelector(sel);
let T = {};
let st = null;               // last api/state
let selected = null;         // step shown on the right
let form = null;             // its form (api/form)
let since = 0;               // last log line received
let timer = null;
let inFlight = false;
let failures = 0;
let closed = false;
let questionId = null;
const logs = {};             // step -> { run, entries: [] }
const seenResult = {};       // step -> run id already handled
let resultsReady = false;    // results that existed when the page opened are not replayed
const validateSeq = {};      // field -> request counter (ignore stale answers)
const debounce = {};

// ------------------------------------------------------------------ helpers
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}

async function api(path, body) {
  const opts = body === undefined
    ? { cache: "no-store" }
    : { method: "POST", headers: { "Content-Type": "application/json", "X-NonnaHub": "1" }, body: JSON.stringify(body) };
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const e = new Error(data.error || String(r.status));
    e.status = r.status;
    e.data = data;
    throw e;
  }
  return data;
}

function slugify(x) {
  return x.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().trim()
    .replace(/ /g, ".").replace(/[^a-z0-9._-]/g, "");
}

function stepRow(name) { return st && st.steps.find((s) => s.name === name); }

function stepState(s) { return st.running === s.name ? "running" : s.state; }

const ICONS = { done: "✓", todo: "!", checking: "…", running: "▶", unused: "–" };

// ------------------------------------------------------------------ navigation
function renderNav() {
  const ol = $("#steps");
  st.steps.forEach((s, i) => {
    let li = ol.querySelector(`li[data-name="${s.name}"]`);
    if (!li) {
      li = el("li");
      li.dataset.name = s.name;
      const b = el("button", "navitem");
      b.type = "button";
      b.addEventListener("click", () => select(s.name));
      b.icon = el("span", "icon");
      b.icon.setAttribute("aria-hidden", "true");
      const txt = el("span");
      b.num = el("span", "num");
      b.label = el("span", "name");
      txt.append(b.num, b.label);
      b.append(b.icon, txt);
      li.append(b);
      ol.append(li);
    }
    const b = li.firstChild;
    const state = stepState(s);
    li.className = state;
    b.icon.textContent = ICONS[state] || "";
    b.num.textContent = T.step_n.replace("{n}", i + 1).replace("{m}", st.steps.length);
    b.label.textContent = s.title;
    b.title = s.subtitle;
    b.setAttribute("aria-current", s.name === selected ? "step" : "false");
    b.setAttribute("aria-label", `${s.title}: ${T["pill_" + state] || ""}`);
  });
}

function firstToDo() {
  const s = st.steps.find((x) => x.used && x.state !== "done");
  return (s || st.steps[0]).name;
}

async function select(name) {
  if (!stepRow(name)) return;
  selected = name;
  history.replaceState(null, "", "#" + name);
  form = null;
  $("#fields").replaceChildren();
  $("#form-error").textContent = "";
  renderNav();
  renderHead();
  renderConsole();
  await loadForm({});
}

// ------------------------------------------------------------------ step header
function renderHead() {
  const s = stepRow(selected);
  if (!s) return;
  $("#loading").hidden = true;
  $("#panel").hidden = false;
  const i = st.steps.indexOf(s);
  const state = stepState(s);
  $("#crumb").textContent = T.step_n.replace("{n}", i + 1).replace("{m}", st.steps.length);
  $("#title").textContent = s.title;
  $("#subtitle").textContent = s.subtitle;
  const pill = $("#pill");
  pill.className = "pill " + state;
  pill.textContent = (state === "done" ? "✓ " : "") + (T["pill_" + state] || "");
  const reasons = state === "todo" || state === "unused" ? s.reasons : [];
  $("#reasons").replaceChildren(...reasons.map((r) => el("li", null, r)));
  const next = nextStep();
  $("#next").textContent = T.next_step + " →";
  $("#next").hidden = !(state === "done" && next);
  const busy = !!st.running || submitting;
  $("#submit").disabled = busy;
  $("#form").setAttribute("aria-busy", busy ? "true" : "false");
  if (busy && st.running !== selected) formError(T.other_running);
  else if ($("#form-error").textContent === T.other_running) formError("");
}

function nextStep() {
  const i = st.steps.findIndex((s) => s.name === selected);
  const rest = st.steps.slice(i + 1).filter((s) => s.used);
  return rest.length ? rest[0].name : null;
}

function formError(text) { $("#form-error").textContent = text || ""; }

// ------------------------------------------------------------------ the form
async function loadForm(values) {
  const name = selected;
  let data;
  try {
    data = await api("api/form", { step: name, values });
  } catch (e) {
    return;
  }
  if (selected !== name) return;
  form = data;
  renderForm();
}

function renderForm() {
  $("#intro").textContent = form.intro;
  const box = $("#fields");
  box.replaceChildren(...form.fields.map(fieldEl));
  const submit = $("#submit");
  submit.textContent = form.submit;
  submit.hidden = !form.submit;
  updateVisibility();
  // Show the checks for what is already filled in (not secrets).
  for (const w of wraps()) {
    if (w.f.kind !== "password" && w.f.kind !== "info" && !w.hidden && getValue(w) !== "") validate(w);
  }
}

function wraps() { return Array.from($("#fields").children); }
function wrapOf(name) { return wraps().find((w) => w.f.name === name); }

function fieldEl(f) {
  const wrap = el("div", "field kind-" + f.kind);
  wrap.f = f;
  if (f.kind === "info") {
    wrap.append(el("p", "info", f.label));
    return wrap;
  }
  const id = "f-" + f.name;
  let label;
  let control;
  if (f.kind === "choice" || f.kind === "yesno") {
    label = el("p", "flabel", f.label);
    label.id = id + "-label";
    control = el("div", f.kind === "choice" ? "choices" : "segmented");
    control.setAttribute("role", "radiogroup");
    control.setAttribute("aria-labelledby", label.id);
    const opts = f.kind === "yesno"
      ? [{ value: "1", label: T.yes }, { value: "0", label: T.no }]
      : f.options;
    for (const o of opts) {
      const lab = el("label", f.kind === "choice" ? "choice" + (o.unavailable ? " unavailable" : "") : "");
      const r = el("input");
      r.type = "radio";
      r.name = id;
      r.value = o.value;
      r.checked = o.value === f.value;
      r.disabled = !!o.unavailable;
      const span = el("span", null, o.label);
      if (o.unavailable) span.append(el("small", null, o.unavailable));
      lab.append(r, span);
      control.append(lab);
    }
  } else {
    label = el("label", "flabel", f.label + (f.optional ? "" : ""));
    label.htmlFor = id;
    if (f.kind === "select") {
      control = el("select");
      for (const o of f.options) {
        const opt = el("option", null, o.label);
        opt.value = o.value;
        opt.disabled = !!o.unavailable;
        control.append(opt);
      }
      control.value = f.value;
    } else {
      control = el("input");
      control.type = f.kind === "password" ? "password" : f.kind === "email" ? "email" : "text";
      control.value = f.value || "";
      control.autocomplete = f.kind === "password" ? "new-password" : "off";
      control.spellcheck = false;
      control.setAttribute("autocapitalize", "off");
      if (f.placeholder) control.placeholder = f.placeholder;
      if (f.suggestions && f.suggestions.length) {
        const list = el("datalist");
        list.id = id + "-list";
        for (const s of f.suggestions) {
          const o = el("option");
          o.value = s;
          list.append(o);
        }
        wrap.append(list);
        control.setAttribute("list", list.id);
      }
    }
    control.id = id;
  }
  const status = el("span", "status");
  status.setAttribute("aria-hidden", "true");
  const row = el("div", "control");
  row.append(control, status);
  const msg = el("p", "msg");
  msg.id = id + "-msg";
  msg.setAttribute("aria-live", "polite");
  if (control.tagName !== "DIV") control.setAttribute("aria-describedby", msg.id);
  wrap.append(label, row, msg);
  if (f.help) wrap.append(el("p", "help", f.help));
  wrap.status = status;
  wrap.msg = msg;
  wrap.control = control;

  const changed = (ev) => onChange(wrap, ev.type);
  control.addEventListener("input", changed);
  control.addEventListener("change", changed);
  return wrap;
}

function getValue(w) {
  const f = w.f;
  if (f.kind === "choice" || f.kind === "yesno") {
    const r = w.control.querySelector("input:checked");
    return r ? r.value : "";
  }
  return w.control.value;
}

function setValue(w, value) {
  if (w.f.kind === "choice" || w.f.kind === "yesno") {
    for (const r of w.control.querySelectorAll("input")) r.checked = r.value === value;
  } else {
    w.control.value = value;
  }
}

function values(includeSecrets) {
  const out = {};
  for (const w of wraps()) {
    if (w.f.kind === "info" || w.hidden) continue;
    if (w.f.kind === "password" && !includeSecrets) continue;
    out[w.f.name] = getValue(w);
  }
  return out;
}

function updateVisibility() {
  const current = {};
  for (const w of wraps()) if (w.f.kind !== "info") current[w.f.name] = getValue(w);
  for (const w of wraps()) {
    let show = true;
    for (const [other, allowed] of Object.entries(w.f.show_if || {})) {
      const val = current[other] || "";
      if (allowed === "*" ? !val.trim() : !allowed.includes(val)) show = false;
    }
    const appeared = w.hidden && show;
    w.hidden = !show;
    // A field revealed by another answer (e.g. the domain mode): check what it already holds.
    if (appeared && w.status && w.f.kind !== "password" && getValue(w) !== "") schedule_validate(w, 50);
  }
}

function setStatus(w, state, message) {
  w.classList.remove("ok", "warn", "bad", "checking");
  if (state) w.classList.add(state);
  w.status.textContent = { ok: "✓", warn: "!", bad: "✕" }[state] || "";
  w.msg.textContent = message || "";
  if (w.control.tagName !== "DIV") w.control.setAttribute("aria-invalid", state === "bad" ? "true" : "false");
}

function onChange(w, type) {
  const f = w.f;
  w.touched = true;
  updateVisibility();
  // Usernames follow the name typed above them until edited by hand.
  for (const other of wraps()) {
    if (other.f.derive === f.name && !other.touched) {
      setValue(other, slugify(getValue(w)));
      schedule_validate(other, 600);
    }
  }
  if (f.reload && type === "change") {
    loadForm(values(false));
    return;
  }
  if (f.kind === "password") {
    checkPassword(w);
    for (const other of wraps()) if (other.f.match === f.name && getValue(other)) checkPassword(other);
    return;
  }
  if (f.kind === "choice" || f.kind === "yesno" || f.kind === "select") {
    if (type === "change") validate(w);
    return;
  }
  if (type === "input") {
    setStatus(w, "", "");
    if (f.live) schedule_validate(w, 700);
  } else {
    schedule_validate(w, 0);
  }
}

function schedule_validate(w, ms) {
  clearTimeout(debounce[w.f.name]);
  debounce[w.f.name] = setTimeout(() => validate(w), ms);
}

function checkPassword(w) {
  const f = w.f;
  const val = getValue(w);
  if (!val) return setStatus(w, "", "");
  if (f.min_length && val.length < f.min_length) return setStatus(w, "bad", f.invalid);
  if (f.match) {
    const other = wrapOf(f.match);
    if (other && getValue(other) !== val) return setStatus(w, "bad", f.invalid);
  }
  setStatus(w, "ok", "");
}

async function validate(w) {
  const f = w.f;
  if (w.hidden || f.kind === "info" || f.kind === "password") return;
  const value = getValue(w);
  if (value.trim() === "" && f.optional) return setStatus(w, "", "");
  const seq = (validateSeq[f.name] = (validateSeq[f.name] || 0) + 1);
  if (f.live) setStatus(w, "checking", "");
  let r;
  try {
    r = await api("api/validate", { step: selected, field: f.name, values: values(false) });
  } catch (e) {
    return setStatus(w, "", "");
  }
  if (seq !== validateSeq[f.name] || !w.isConnected) return;
  setStatus(w, r.state, r.message);
  // e.g. the address a domain points to, for an empty "public IP" field
  for (const [name, val] of Object.entries(r.fill || {})) {
    const other = wrapOf(name);
    if (other && !getValue(other) && val) {
      setValue(other, val);
      validate(other);
    }
  }
}

function showErrors(errors) {
  let first = null;
  let general = "";
  for (const [name, message] of Object.entries(errors || {})) {
    const w = name && name !== "*" ? wrapOf(name) : null;
    if (w && !w.hidden) {
      setStatus(w, "bad", message);
      first = first || w;
    } else {
      general = general || message;
    }
  }
  formError(general || (first ? T.form_errors : ""));
  if (first) {
    const target = first.control.querySelector ? first.control.querySelector("input") || first.control : first.control;
    target.focus();
  }
}

let submitting = false;
$("#form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  if (!st || st.running || !form || submitting) return;
  formError("");
  for (const w of wraps()) if (w.f.kind === "password" && !w.hidden) checkPassword(w);
  const bad = wraps().filter((w) => !w.hidden && w.classList.contains("bad"));
  if (bad.length) return showErrors({});
  // The server checks every answer first (a few seconds when it asks Home Assistant or Immich).
  const button = $("#submit");
  submitting = true;
  button.disabled = true;
  button.textContent = T.working;
  try {
    await api("api/submit", { step: selected, values: values(true) });
  } catch (e) {
    if (e.status === 422) showErrors(e.data.errors);
    else formError(T.other_running);
  } finally {
    submitting = false;
    button.textContent = form ? form.submit : "";
    pollSoon();
  }
});

$("#next").addEventListener("click", () => {
  const n = nextStep();
  if (n) select(n);
});

// ------------------------------------------------------------------ results of a run
function handleResults() {
  for (const [name, res] of Object.entries(st.results || {})) {
    if (seenResult[name] === res.run) continue;
    seenResult[name] = res.run;
    if (!resultsReady || name !== selected) continue;
    const errors = res.errors || {};
    const fieldErrors = Object.keys(errors).filter((k) => k && k !== "*");
    if (res.ok || "*" in errors || !fieldErrors.length) {
      loadForm({});       // the situation changed: e.g. the account now exists
      if (!res.ok && Object.keys(errors).length) showErrors(errors);
    } else {
      showErrors(errors);
    }
  }
}

// ------------------------------------------------------------------ console (output of a run)
function addLog(e) {
  let L = logs[e.step];
  if (!L || L.run !== e.run) L = logs[e.step] = { run: e.run, entries: [] };
  L.entries.push(e);
  return e.step === selected;
}

function lineEl(e) {
  if (e.kind === "message") {
    const box = el("div", "message", e.text);
    const b = el("button", "ghost small", T.copy);
    b.type = "button";
    b.addEventListener("click", () => {
      navigator.clipboard.writeText(e.text).then(() => { b.textContent = T.copied; }, () => {});
    });
    box.append(b);
    return box;
  }
  return el("div", "line " + e.kind, e.text);
}

function renderConsole() {
  const L = logs[selected];
  const running = st && st.running === selected;
  $("#console").hidden = !(running || (L && L.entries.length));
  $("#console-title").textContent = T.console;
  $("#stop").textContent = T.stop;
  $("#stop").hidden = !running;
  const log = $("#log");
  log.replaceChildren(...(L ? L.entries.map(lineEl) : []));
  log.scrollTop = log.scrollHeight;
}

$("#stop").addEventListener("click", () => api("api/cancel", {}).catch(() => {}));

// A step that still asks something while running (rare: the forms cover the questions).
function renderQuestion() {
  const q = st.question;
  if ((q && q.id) === questionId) return;
  questionId = q ? q.id : null;
  const box = $("#question");
  box.replaceChildren();
  if (!q || st.running !== selected) return;
  const f = el("form");
  const send = (value) => {
    for (const b of f.querySelectorAll("button, input")) b.disabled = true;
    api("api/answer", { id: q.id, value }).then(pollSoon, pollSoon);
  };
  if (q.error) f.append(el("p", "form-error", q.error));
  f.append(el("p", "flabel", q.label));
  if (q.kind === "yes") {
    const row = el("div", "row");
    for (const [value, label, isDefault] of [["y", T.yes, q.default], ["n", T.no, !q.default]]) {
      const b = el("button", isDefault ? "" : "ghost", label);
      b.type = "button";
      b.addEventListener("click", () => send(value));
      row.append(b);
    }
    f.append(row);
  } else {
    const input = el("input");
    input.type = q.kind === "secret" ? "password" : "text";
    input.value = q.kind === "choice" ? q.default : q.default || "";
    const ok = el("button", "", T.ok);
    ok.type = "submit";
    const row = el("div", "control");
    row.append(input, ok);
    f.append(row);
    f.addEventListener("submit", (ev) => { ev.preventDefault(); send(input.value); });
  }
  box.append(f);
}

// ------------------------------------------------------------------ polling
function renderStatic() {
  document.documentElement.lang = st.lang;
  document.title = T.title;
  $("#brand-sub").textContent = T.brand_sub;
  $("#recheck").textContent = T.recheck;
  $("#finish").textContent = T.finish;
  $("#recheck").disabled = !!st.running || st.checking;
  $("#finish").disabled = !!st.running;
}

async function poll() {
  if (closed || inFlight) return;
  inFlight = true;
  let next = 4000;
  try {
    const data = await api("api/state?since=" + since);
    failures = 0;
    const langChanged = st && st.lang !== data.lang;
    st = data;
    T = st.texts;
    renderStatic();
    let touched = false;
    for (const e of st.log) {
      since = Math.max(since, e.n);
      if (addLog(e)) touched = true;
    }
    if (!selected) await select(location.hash.slice(1) && stepRow(location.hash.slice(1)) ? location.hash.slice(1) : firstToDo());
    renderNav();
    renderHead();
    if (touched || st.running === selected || !$("#console").hidden) renderConsole();
    renderQuestion();
    handleResults();
    resultsReady = true;
    if (langChanged && !st.running) loadForm({});
    if (st.running || st.checking) next = 1000;
  } catch (e) {
    failures += 1;
    if (e.status === 404 || failures >= 4) return showClosed();
    next = 3000;
  } finally {
    inFlight = false;
  }
  schedule(next);
}

function schedule(ms) {
  clearTimeout(timer);
  if (!closed) timer = setTimeout(poll, ms);
}

function pollSoon() { schedule(150); }

$("#recheck").addEventListener("click", () => api("api/recheck", {}).then(pollSoon, pollSoon));

$("#finish").addEventListener("click", async () => {
  if (!window.confirm(T.finish_confirm)) return;
  try {
    const r = await api("api/finish", {});
    showClosed(r.links);
  } catch (e) {
    formError(T.other_running);
  }
});

function showClosed(links) {
  closed = true;
  clearTimeout(timer);
  const box = el("div", "closed");
  box.append(el("h1", null, links ? T.finished_title : T.title || "NonnaHub"));
  if (!links) {
    box.append(el("p", null, T.closed || "The setup page is closed."));
  } else {
    box.append(el("h2", null, T.links));
    const ul = el("ul", "links");
    for (const l of links) {
      const li = el("li");
      const code = el("code");
      if (/^https?:\/\//.test(l.url)) {
        const a = el("a", null, l.url);
        a.href = l.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        code.append(a);
      } else {
        code.textContent = l.url;
      }
      li.append(el("strong", null, l.label), code);
      ul.append(li);
    }
    box.append(ul, el("p", "muted", T.links_private), el("p", null, T.next));
  }
  document.body.replaceChildren(box);
}

poll();
