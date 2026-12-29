(function () {
  "use strict";

  const NOTE_REFRESH_MS = 60 * 1000;
  const OFFLINE_RETRY_MS = 15 * 1000;
  const NOTE_CACHE_KEY = "nonna.latestNote";
  const NOTE_BY_CACHE_KEY = "nonna.latestNoteBy";
  const CALL_NO_ANSWER_MS = 60 * 1000;
  const RING_POLL_MS = 5 * 1000;
  const CALL_POLL_MS = 1500;          // while the family's phones ring
  const CALL_LOST_MS = 20 * 1000;     // no answer from the server for that long: give up
  const CALL_RESULT_MS = 60 * 1000;   // "nobody answered" stays that long, then the home screen
  const PHOTOS_CHECK_TIMEOUT_MS = 4 * 1000;
  const SLIDE_MS = 8 * 1000; // each of the family's photos stays this long
  const SLIDE_HELD_MS = 60 * 1000;  // reached with an arrow while they play by themselves
  const SLIDE_FRAME_MS = 30 * 1000; // photo frame
  const SLIDE_FADE_MS = 1200;       // the two transitions
  const SLIDE_MOVE_MS = 700;
  const SLIDES_REFRESH_MS = 5 * 60 * 1000; // photos sent while the slideshow runs join it
  const CONTACTS_TIMEOUT_MS = 2500;
  const CONTACTS_FRESH_MS = 60 * 1000;
  const CONTACTS_REFRESH_MS = 10 * 60 * 1000;
  const PICK_IDLE_MS = 60 * 1000;
  const HELLO_MS = 60 * 1000;
  const SETTINGS_TIMEOUT_MS = 3000;
  const SETTINGS_REFRESH_MS = 2 * 60 * 1000;
  const UPDATE_CHECK_MS = 2 * 60 * 1000;
  const PAGE_FILES = ["./", "app.js", "meetcall.js", "i18n.js", "nonna.css", "styles.css"]; // what an update may change
  const SETTINGS_CACHE_KEY = "nonna.settings";

  let config = { lang: "en", seniorName: "", meetUrl: "", ownPhotos: "", cookieDomain: "", showCall: true, showPhotos: true,
    photoMode: "auto", photoTransition: "fade", photoWait: 5, photoRandom: false, photoArrows: "normal" };
  let settingsApplied = ""; // the dashboard's settings this page was drawn with (JSON)
  let t = window.NONNA_I18N.en;

  const $ = (id) => document.getElementById(id);
  const SVG = "http://www.w3.org/2000/svg";

  function storage(fn) {
    try { return fn(window.localStorage); } catch (e) { return null; }
  }

  // An icon from the sprite in index.html.
  function icon(name) {
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("class", "icon-svg");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(SVG, "use");
    use.setAttribute("href", "#i-" + name);
    svg.appendChild(use);
    return svg;
  }

  // --- Pairing -------------------------------------------------------------
  // The installer gives a start URL like https://hub/?key=XXXX. The key is stored as a cookie
  // so the hub can check that requests come from the tablet (scoped to COOKIE_DOMAIN in public
  // mode: sub-domains used to need it too, and an old cookie must keep working).
  function pairFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const key = params.get("key");
    if (!key) return;
    const parts = [
      "nonna_key=" + encodeURIComponent(key),
      "path=/",
      "max-age=" + 60 * 60 * 24 * 365 * 10,
      "SameSite=Lax"
    ];
    if (config.cookieDomain) parts.push("domain=" + config.cookieDomain);
    if (window.location.protocol === "https:") parts.push("Secure");
    document.cookie = parts.join("; ");
    params.delete("key");
    const qs = params.toString();
    window.history.replaceState(null, "", window.location.pathname + (qs ? "?" + qs : ""));
  }

  // --- Rendering -----------------------------------------------------------
  function format(str, vals) {
    return str
      .replace("{name}", config.seniorName ? " " + config.seniorName : "")
      .replace(/\{(\w+)\}/g, (m, k) => (vals && k in vals ? vals[k] : m));
  }

  function applyTranslations() {
    document.documentElement.lang = config.lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t[el.dataset.i18n] || "";
    });
  }

  function timeNow() {
    return new Date().toLocaleTimeString(t.locale, { hour: "2-digit", minute: "2-digit" });
  }

  function updateClock() {
    const now = new Date();
    const h = now.getHours();
    $("clock").textContent = timeNow();
    $("date").textContent = now.toLocaleDateString(t.locale, { weekday: "long", day: "numeric", month: "long" });
    $("photos-time").textContent = $("clock").textContent;
    $("photos-date").textContent = $("date").textContent;
    $("greeting").textContent = format(h < 12 ? t.morning : h < 18 ? t.afternoon : t.evening);
  }

  // Only the buttons for what is set up and not hidden in the dashboard's settings.
  // A hidden Video call button still lets the family ring the tablet.
  function showTiles() {
    const callOn = !!config.meetUrl && config.showCall;
    const photosOn = photosSetUp() && config.showPhotos;
    $("tile-call").hidden = !callOn;
    $("tile-photos").hidden = !photosOn;
    $("grid").dataset.main = String((callOn ? 1 : 0) + (photosOn ? 1 : 0));
  }

  // --- Connection state ----------------------------------------------------
  // Unpaired: a full screen saying so (nothing here can work). Offline: a red line saying to
  // use the telephone, checked again every 15 s until the hub answers.
  let offlineTimer = null;

  function setConnection(state) {
    $("unpaired-screen").hidden = state !== "unpaired";
    if (state === "unpaired") showFamilyHint();
    $("offline").hidden = state !== "offline";
    clearTimeout(offlineTimer);
    if (state === "offline") offlineTimer = setTimeout(refreshNote, OFFLINE_RETRY_MS);
  }

  // A family member landing here by mistake (their app's address without "/family/", say) sees
  // where that app is. Nothing secret: the same address is in their invitation.
  function showFamilyHint() {
    const el = $("unpaired-family");
    const n = config.seniorName;
    el.textContent = format(t.unpairedFamily, { whose: n ? n + "'s" : "the", of: n ? " de " + n : "" }) + " ";
    const link = document.createElement("a");
    link.href = "/family/";
    link.textContent = location.host + "/family/";
    el.append(link);
    el.hidden = false;
  }

  // --- Modal ---------------------------------------------------------------
  function openModal(title, body, buttons) {
    $("modal-title").textContent = title;
    $("modal-body").textContent = body;
    $("modal").className = "modal-backdrop open";
    const actions = $("modal-actions");
    actions.replaceChildren();
    buttons.forEach((btn) => {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "btn big modal-btn " + (btn.go ? "go" : "quiet");
      if (btn.icon) el.append(icon(btn.icon));
      el.append(btn.label);
      el.onclick = () => btn.onClick(el);
      actions.appendChild(el);
    });
  }

  function closeModal() {
    $("modal").className = "modal-backdrop";
  }

  // --- Family note ---------------------------------------------------------
  // The note and who wrote it. No note: the default text, from the whole family.
  let note = { id: "", seen: false }; // the note on the screen; no id: none, or not known yet (offline)
  let noteTurn = 0;                   // an answer asked for before OK was pressed is ignored

  function showNote(text, by) {
    $("note-title").textContent = text && by ? format(t.noteFrom, { who: by }) : t.noteTitle;
    $("latest-message").textContent = text || t.noteDefault;
    fitNote();
  }

  function fitNote() {
    const el = $("latest-message");
    const toConfirm = !!note.id && !note.seen;
    // Measured with OK or "Seen" in place: beside the note, they take some of its width.
    $("note-more").hidden = true;
    $("note-ok").hidden = !toConfirm;
    $("note-seen").hidden = !note.id || !note.seen;
    $("note-actions").hidden = !note.id;
    // Three lines at most on the home screen; the whole note from "Read more".
    const cut = el.scrollHeight > el.clientHeight + 2;
    $("note-more").hidden = !cut;
    // OK is for a note read in full: when it is cut, it waits behind "Read more".
    $("note-ok").hidden = cut || !toConfirm;
    $("note-actions").hidden = !note.id && !cut;
  }

  // "OK, I've seen it": tells the family. button: the one pressed, here or in "Read more"; id: the note it was for.
  async function confirmNote(button, id) {
    button.disabled = true;
    let ok = false;
    try {
      const res = await fetch("api/note-seen", {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id })
      });
      ok = res.ok;
    } catch (e) { /* offline: refreshNote says so */ }
    button.disabled = false;
    noteTurn++;
    if (ok && note.id === id) {
      note.seen = true;
      fitNote();
    }
    if ($("modal").classList.contains("is-note")) closeModal();
    if (!ok) refreshNote(); // no connection, or the family has just changed the note
  }

  async function refreshNote() {
    const turn = ++noteTurn;
    try {
      const res = await fetch("api/note", { cache: "no-store", credentials: "same-origin" });
      if (res.status === 401) {
        const body = await res.json().catch(() => ({}));
        setConnection(body.error === "unpaired" ? "unpaired" : "offline");
        return;
      }
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      if (turn !== noteTurn) return;
      const text = (data.note || "").trim(), by = data.by || "";
      note = { id: (text && data.id) || "", seen: !!data.seen };
      showNote(text, by);
      storage((s) => {
        if (text) {
          s.setItem(NOTE_CACHE_KEY, text);
          s.setItem(NOTE_BY_CACHE_KEY, by);
        } else { // the family removed it
          s.removeItem(NOTE_CACHE_KEY);
          s.removeItem(NOTE_BY_CACHE_KEY);
        }
      });
      setConnection("ok");
    } catch (e) {
      setConnection("offline");
    }
  }

  function openNote() {
    const id = note.id;
    const buttons = [{ label: t.close, onClick: closeModal }];
    if (id && !note.seen) buttons.push({ label: t.noteOk, icon: "check", go: true, onClick: (b) => confirmNote(b, id) });
    openModal($("note-title").textContent, $("latest-message").textContent, buttons);
    $("modal").classList.add("is-note"); // its text follows the note size; closeModal resets it
  }

  // --- Incoming calls (the family "rings" the tablet from their app) --------
  // While api/incoming says so, a full-screen "Answer" screen rings, on top of whatever is shown
  // (photos, a dialog). Answering opens the call, which stops the ring on the server.
  // "Not now" only hides this ring (identified by its id).
  let ringing = null;      // id of the ring being shown
  let dismissedRing = null;
  let ringBy = "";         // who rings
  let ringAudio = null;
  let toneAudio = null;    // what the senior hears while the family's phones ring
  let audioUnlocked = false;

  function inFully() {
    return typeof window.fully !== "undefined" && typeof window.fully.playSound === "function";
  }

  // Outside Fully Kiosk, browsers only play sound after a touch (or with autoplay allowed).
  // Prime the audio element on the first touch so a later ring can be heard.
  function unlockAudio() {
    if (audioUnlocked || inFully()) return;
    audioUnlocked = true;
    ringAudio = ringAudio || new Audio("ring.wav");
    ringAudio.loop = true;
    ringAudio.muted = true;
    ringAudio.play().then(() => {
      if (!ringing) ringAudio.pause();
      ringAudio.muted = false;
    }).catch(() => { audioUnlocked = false; ringAudio.muted = false; });
  }

  // tone: the family's phones are ringing, instead of this tablet.
  function startSound(tone) {
    const file = tone ? "ringback.wav" : "ring.wav";
    try {
      if (inFully()) {
        window.fully.playSound(new URL(file, window.location.href).href, true);
        return;
      }
    } catch (e) { /* fall back to the audio element */ }
    let audio;
    if (tone) audio = toneAudio = toneAudio || new Audio(file);
    else audio = ringAudio = ringAudio || new Audio(file);
    audio.loop = true;
    audio.muted = false;
    audio.currentTime = 0;
    audio.play().catch(() => { /* blocked until a touch: the screen still shows the ring */ });
  }

  function stopSound() {
    try { if (inFully() && window.fully.stopSound) window.fully.stopSound(); } catch (e) { /* ignore */ }
    if (ringAudio) ringAudio.pause();
    if (toneAudio) toneAudio.pause();
  }

  function startRinging(id, by) {
    ringing = id;
    ringBy = by || "";
    $("ring-title").textContent = by ? format(t.ringTitleOne, { who: by }) : t.ringTitle;
    $("ring-screen").hidden = false;
    prepareCall();
    // Fully Kiosk (with its JavaScript interface on) can wake the screen.
    try {
      const f = window.fully;
      if (f) {
        if (f.turnScreenOn) f.turnScreenOn();
        if (f.stopScreensaver) f.stopScreensaver();
      }
    } catch (e) { /* not in Fully */ }
    startSound();
  }

  function stopRinging() {
    ringing = null;
    stopSound();
    $("ring-screen").hidden = true;
  }

  async function checkIncoming() {
    try {
      const res = await fetch("api/incoming", { cache: "no-store", credentials: "same-origin" });
      if (!res.ok) return; // unpaired or offline: the note check already says so
      const data = await res.json();
      const id = data.id || 1;
      if (data.ringing && !call && !(calling && calling.on) && id !== dismissedRing) {
        if (ringing !== id) startRinging(id, data.by);
      } else if (ringing) {
        stopRinging();
      }
    } catch (e) {
      // Keep the current screen; next poll will tell.
    }
  }

  function answerRing() {
    dismissedRing = ringing; // don't ring again after hanging up if the server still says so
    stopRinging();
    closeModal(); // e.g. the family note: the call takes the whole screen
    closePicker();
    closePhotos();
    closeCalling(); // "nobody answered", still shown
    // Stops the ring and tells the family (fire-and-forget; must not delay the call).
    fetch("api/call-started", {
      method: "POST",
      keepalive: true,
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answered: true })
    }).catch(() => {});
    openVideoCall(ringBy);
  }

  function dismissRing() {
    dismissedRing = ringing;
    stopRinging();
  }

  // --- Calling the family ---------------------------------------------------
  // The family's phones ring (admin/alerts.py) while this screen says who is being called. The
  // video call opens once someone answered, never before; otherwise the same screen says how it
  // ended, with Try again.
  let calling = null; // { person, id, on, timer, heard } while that screen is open; on: still ringing

  async function callApi(path, body) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 8000);
    try {
      const res = await fetch("api/call" + path, {
        method: "POST", credentials: "same-origin", signal: ctrl.signal, keepalive: true,
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
      });
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.status === 204 ? {} : await res.json();
    } finally {
      clearTimeout(timer);
    }
  }

  function setFace(face, name, photo) {
    face.classList.toggle("everyone", !name);
    if (!name) face.replaceChildren(icon("family"));
    else if (photo) {
      const img = document.createElement("img");
      img.alt = "";
      img.onerror = () => { face.textContent = initials(name); };
      img.src = photo;
      face.replaceChildren(img);
    } else face.textContent = initials(name);
  }

  // person: a contact ({id, name, photo}) or nothing (everyone).
  async function startCalling(person) {
    if (!config.meetUrl || call || (calling && calling.on)) return;
    closeCalling();
    const c = calling = { person: person || null, id: "", on: true, timer: null, heard: Date.now() };
    setFace($("calling-face"), person ? person.name : "", person && person.photo);
    $("calling-title").textContent = person ? format(t.callCallingOne, { who: person.name }) : t.callCallingAll;
    $("calling-screen").dataset.state = "calling";
    $("calling-retry").hidden = $("calling-home").hidden = true;
    $("calling-cancel").hidden = false;
    $("calling-screen").hidden = false;
    prepareCall();
    startSound(true);
    try {
      const d = await callApi("", { person: person ? person.id : null });
      if (calling !== c) { // cancelled before the server answered
        if (d.id) callApi("/cancel", { id: d.id }).catch(() => {});
        return;
      }
      c.id = d.id;
      c.heard = Date.now();
      if (person && !d.to) { // no phone of theirs has notifications: everyone's ring
        setFace($("calling-face"), "");
        $("calling-title").textContent = t.callCallingAll;
        c.all = true;
      }
      followCall(c, d);
    } catch (e) {
      if (calling === c) callResult(c, "failed");
    }
  }

  function followCall(c, d) {
    if (d.state === "answered") {
      closeCalling();
      openVideoCall(d.by);
    } else if (d.state === "calling") {
      c.timer = setTimeout(() => pollCall(c), CALL_POLL_MS);
    } else callResult(c, d.state, d.by);
  }

  async function pollCall(c) {
    let d;
    try {
      d = await callApi("/state", { id: c.id });
      c.heard = Date.now();
    } catch (e) { // a short cut in the Wi-Fi: keep asking for a while
      d = { state: Date.now() - c.heard > CALL_LOST_MS ? "failed" : "calling" };
    }
    if (calling === c) followCall(c, d);
  }

  function callResult(c, state, by) {
    c.on = false;
    clearTimeout(c.timer);
    stopSound();
    const who = c.person && !c.all ? c.person.name : "";
    $("calling-title").textContent = state === "failed" ? t.callFailedTitle + "\n" + t.callFailedBody
      : state === "no_phone" ? t.callNoPhone
      : state === "declined" ? (by ? format(t.callDeclinedOne, { who: by }) : t.callDeclinedAll)
      : who ? format(t.callNobodyOne, { who }) : t.callNobodyAll;
    $("calling-screen").dataset.state = "over";
    $("calling-cancel").hidden = true;
    $("calling-retry").hidden = $("calling-home").hidden = false;
    c.timer = setTimeout(() => { if (calling === c) closeCalling(); }, CALL_RESULT_MS);
  }

  function closeCalling() {
    if (!calling) return;
    clearTimeout(calling.timer);
    if (calling.on) stopSound();
    calling = null;
    $("calling-screen").hidden = true;
  }

  function cancelCalling() {
    const id = calling && calling.id;
    closeCalling();
    if (id) callApi("/cancel", { id }).catch(() => {}); // lost: the server stops by itself without news from here
  }

  // --- Video call (Jitsi embedded in this page, see meetcall.js) ------------
  // The tablet never leaves the hub: when the call ends (our Hang up button, Jitsi closing, the
  // others gone for 30 seconds, or the time limit) the home screen is simply shown again. Jitsi's own
  // toolbar has no hang-up: ours is the only one.
  // Under the call, a line says who is expected until someone joins.
  let call = null; // { run, others, waitTimer, who } while the call screen is open

  function callStatus(text) {
    $("call-status").textContent = text || "";
  }

  // Nobody else in the call yet: "Joining Luca…", then after a minute "not there yet".
  function waitForOthers(c) {
    clearTimeout(c.waitTimer);
    callStatus(c.who ? format(t.callJoiningOne, { who: c.who }) : t.callJoining);
    c.waitTimer = setTimeout(() => {
      callStatus(c.who ? format(t.callNoAnswerOne, { who: c.who }) : t.callNoAnswerAll);
    }, CALL_NO_ANSWER_MS);
  }

  function callEnded(c, failed) {
    if (call !== c) return;
    call = null;
    clearTimeout(c.waitTimer);
    callStatus("");
    $("call-screen").hidden = true;
    if (failed) openModal(t.callFailedTitle, t.callFailedBody, [{ label: t.ok, onClick: closeModal }]);
  }

  function hangUp() {
    if (!call) return;
    $("call-hangup").disabled = true;
    call.run.hangUp();
  }

  // Fetched while a call rings, so that it opens faster; a failure is told when it opens.
  function prepareCall() {
    if (config.meetUrl) window.NonnaCall.load(config.meetUrl).catch(() => {});
  }

  // --- Who to call ----------------------------------------------------------
  // The family members the admin dashboard puts on the tablet (name, photo), from the hub.
  // With nobody listed, or on any error, the Call button calls everyone at once, as before.
  let contacts = { at: 0, list: [] };
  let pickTimer = null;

  async function loadContacts(timeoutMs) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
      const res = await fetch("api/contacts", { cache: "no-store", credentials: "same-origin", signal: ctrl.signal });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const list = await res.json();
      if (Array.isArray(list)) contacts = { at: Date.now(), list: list.filter((c) => c && c.id && c.name) };
    } catch (e) {
      // Keep the last list (or none): never block the call on this.
    } finally {
      clearTimeout(timer);
    }
    return contacts.list;
  }

  function initials(name) {
    return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
  }

  function pickTile(label, photo, onPick, everyone) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pick-tile" + (everyone ? " everyone" : "");
    const face = document.createElement("span");
    face.className = "face pick-face" + (everyone ? " everyone" : "");
    if (everyone) {
      face.appendChild(icon("family"));
    } else if (photo) {
      const img = document.createElement("img");
      img.alt = "";
      img.src = photo;
      img.onerror = () => { img.remove(); face.textContent = initials(label); };
      face.appendChild(img);
    } else {
      face.textContent = initials(label);
    }
    const name = document.createElement("span");
    name.className = "pick-name";
    name.textContent = label;
    b.append(face, name);
    b.onclick = onPick;
    return b;
  }

  // Size the tiles so they all fit under the title, as large as possible; only a very long list
  // (tiles smaller than ~9 rem) scrolls.
  function layoutPicker() {
    const grid = $("pick-grid");
    const n = grid.children.length;
    if (!n || $("pick-screen").hidden) return;
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const gap = parseFloat(getComputedStyle(grid).rowGap) || rem;
    // Measured without a scrollbar: one shown while the tiles still had their natural size
    // stayed there, narrowing every tile, although they then fitted.
    grid.style.overflowY = "hidden";
    const W = grid.clientWidth;
    const H = grid.clientHeight;
    const maxSide = 22 * rem;
    let best = null;
    for (let cols = 1; cols <= n; cols++) {
      const rows = Math.ceil(n / cols);
      const w = Math.min(maxSide, (W - gap * (cols - 1)) / cols);
      const h = Math.min(maxSide, (H - gap * (rows - 1)) / rows);
      const score = Math.min(w, h * 1.15);
      if (!best || score > best.score + 0.5) best = { cols, rows, w, h, score };
    }
    const minSide = 9 * rem;
    const scroll = best.h < minSide;
    const h = scroll ? minSide : best.h;
    grid.style.overflowY = scroll ? "scroll" : "hidden"; // "scroll": its width is known now
    if (scroll) { // the scrollbar takes some width: the columns must fit beside it
      best.w = Math.min(best.w, (grid.clientWidth - gap * (best.cols - 1)) / best.cols);
    }
    grid.style.gridTemplateColumns = "repeat(" + best.cols + ", " + Math.floor(best.w) + "px)";
    grid.style.gridTemplateRows = scroll ? "" : "repeat(" + best.rows + ", " + Math.floor(h) + "px)";
    grid.style.gridAutoRows = scroll ? Math.floor(h) + "px" : "";
    grid.style.alignContent = scroll ? "start" : ""; // centred, the first row would be cut off
    grid.style.setProperty("--face", Math.floor(Math.min(best.w * 0.62, h * 0.58)) + "px");
    grid.style.setProperty("--name", Math.max(1.05, Math.min(1.9, h / rem * 0.12, best.w / rem * 0.13)).toFixed(2) + "rem");
  }

  function closePicker() {
    clearTimeout(pickTimer);
    $("pick-screen").hidden = true;
  }

  function openPicker(list) {
    const grid = $("pick-grid");
    grid.replaceChildren();
    grid.appendChild(pickTile(t.everyone, null, () => { closePicker(); startCalling(); }, true));
    list.forEach((c) => {
      grid.appendChild(pickTile(c.name, c.photo, () => { closePicker(); startCalling(c); }));
    });
    $("pick-screen").hidden = false;
    layoutPicker();
    // Forgotten open: back to the home screen.
    clearTimeout(pickTimer);
    pickTimer = setTimeout(closePicker, PICK_IDLE_MS);
  }

  async function onCallTile() {
    if (!config.meetUrl || !config.showCall) return;
    const fresh = Date.now() - contacts.at < CONTACTS_FRESH_MS;
    const list = fresh ? contacts.list : await loadContacts(CONTACTS_TIMEOUT_MS);
    if (!list.length) return startCalling();
    openPicker(list);
  }

  // who: the name of who is in the call or about to join it ("": not known).
  function openVideoCall(who) {
    if (!config.meetUrl || call) return;
    const c = call = { run: null, others: 0, waitTimer: null, who: who || "" };
    $("call-connecting").hidden = false;
    $("call-hangup").disabled = false;
    $("call-screen").hidden = false;
    waitForOthers(c);
    c.run = window.NonnaCall.open({
      url: config.meetUrl,
      parent: $("call-frame"),
      name: config.seniorName || "Nonna",
      lang: config.lang,
      buttons: ["microphone", "camera"],
      onJoined: () => {
        $("call-connecting").hidden = true;
        if (!c.others) waitForOthers(c); // the minute counts from here
      },
      onOthers: (n, left) => {
        c.others = n;
        clearTimeout(c.waitTimer);
        callStatus(left ? t.callAllLeft : "");
      },
      onEnd: (failed) => callEnded(c, failed)
    });
  }

  // --- Photos: the family's own (sent from <hub>/family/), drawn by this page, with a Home button.
  function photosSetUp() {
    return config.ownPhotos === "1";
  }

  // The family's photos, newest first: an array, or null when they can't be fetched.
  async function loadSlides() {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), PHOTOS_CHECK_TIMEOUT_MS);
    try {
      const res = await fetch("api/slides", { cache: "no-store", credentials: "same-origin", signal: ctrl.signal });
      if (!res.ok) return null;
      const data = await res.json();
      return Array.isArray(data && data.photos) ? data.photos : null;
    } catch (e) {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function openPhotos() {
    if (!photosSetUp() || !config.showPhotos) return;
    const own = await loadSlides();
    if (own && own.length) {
      startSlides(own);
      return;
    }
    if (own === null) openModal(t.photosErrorTitle, t.photosErrorBody, [{ label: t.ok, onClick: closeModal }]);
    else openModal(t.noPhotosTitle, t.noPhotosBody, [{ label: t.ok, onClick: closeModal }]);
  }

  // --- The family's photos, played as chosen in the dashboard (photoMode):
  //   auto    newest first, then round again; a touch shows the next one
  //   arrows  previous / next buttons; without a press for photoWait minutes, the next one
  //   both    plays like auto, with the arrows; the photo reached with one stays longer
  //   frame   slowly, in random order, with the time and date; a touch shows the next one
  // photoRandom: the others in random order too, instead of the newest first. Each round is in
  // another order, except with the arrows: "previous" must bring back the photo just seen.
  let slides = null; // { list, mode, random, reshuffle, i, shown, front, timer, refresh, busy, queued }

  function startSlides(list) {
    const mode = config.photoMode;
    const random = mode === "frame" || config.photoRandom;
    const reshuffle = random && mode !== "arrows" && mode !== "both";
    slides = { list, mode, random, reshuffle, i: -1, shown: null, front: $("slide-a"), timer: null, busy: false, queued: 0,
      refresh: setInterval(refreshSlides, SLIDES_REFRESH_MS) };
    if (random) shuffle(list);
    $("photos-clock").hidden = mode !== "frame";
    showArrows();
    $("slides").hidden = false;
    $("photos-screen").hidden = false;
    showSlide(1);
  }

  function showArrows() {
    const on = (slides.mode === "arrows" || slides.mode === "both") && slides.list.length > 1;
    $("photos-prev").hidden = $("photos-next").hidden = !on;
    if (on) $("photos-screen").dataset.arrows = config.photoArrows; // the photo leaves them room
    else delete $("photos-screen").dataset.arrows;
  }

  function shuffle(list) {
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
  }

  // How long the photo stays; pressed: it was asked for with a touch.
  function slideStay(s, pressed) {
    if (s.mode === "arrows") return config.photoWait * 60 * 1000;
    if (s.mode === "both" && pressed) return SLIDE_HELD_MS;
    return s.mode === "frame" ? SLIDE_FRAME_MS : SLIDE_MS;
  }

  // One photo replaces the other; dir: 1 forwards, -1 back. Returns how long it takes.
  function animateSlide(front, back, dir, first) {
    back.classList.add("on");
    front.classList.remove("on");
    if (!back.animate || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return 0;
    if (config.photoTransition === "slide" && !first) {
      const opts = { duration: SLIDE_MOVE_MS, easing: "ease-in-out" };
      const at = (x) => ({ opacity: 1, transform: "translateX(" + x * 100 + "%)" });
      back.animate([at(dir), at(0)], opts);
      front.animate([at(0), at(-dir)], opts);
      return SLIDE_MOVE_MS;
    }
    const opts = { duration: SLIDE_FADE_MS, easing: "ease" };
    back.animate([{ opacity: 0 }, { opacity: 1 }], opts);
    if (!first) front.animate([{ opacity: 1 }, { opacity: 0 }], opts);
    return SLIDE_FADE_MS;
  }

  // dir: 1 the next photo, -1 the previous one; pressed: asked for with a touch.
  async function showSlide(dir, pressed) {
    const s = slides;
    if (!s) return;
    if (s.busy) { // a photo is loading or moving: a touch counts once it is there
      if (pressed) s.queued = dir;
      return;
    }
    clearTimeout(s.timer);
    s.busy = true;
    let moving = 0;
    // The next photo that loads; a broken one is skipped (at most one round of tries).
    for (let tries = 0; tries < s.list.length; tries++) {
      if (s.reshuffle && s.i === s.list.length - 1) { // a new round, in another order
        shuffle(s.list);
        if (s.list[0].id === s.shown) s.list.push(s.list.shift());
      }
      s.i = (s.i + dir + s.list.length) % s.list.length;
      const p = s.list[s.i];
      if (p.id === s.shown) break; // the only one: it stays
      const back = s.front === $("slide-a") ? $("slide-b") : $("slide-a");
      back.src = "api/slides/" + encodeURIComponent(p.id) + ".jpg";
      try {
        await back.decode();
      } catch (e) {
        if (slides !== s) return;
        continue;
      }
      if (slides !== s) return; // closed meanwhile
      moving = animateSlide(s.front, back, dir, s.shown === null);
      s.front = back;
      s.shown = p.id;
      // The sender's note on the photo; without one, who sent it.
      $("slide-from").textContent = p.note ? p.note : p.name ? format(t.photoFrom, { who: p.name }) : "";
      break;
    }
    s.timer = setTimeout(() => {
      s.busy = false;
      const queued = s.queued;
      s.queued = 0;
      if (queued) showSlide(queued, true);
      else s.timer = setTimeout(() => showSlide(1), slideStay(s, pressed) - moving);
    }, moving);
  }

  async function refreshSlides() {
    const s = slides;
    const list = await loadSlides();
    if (!s || slides !== s || !list || !list.length) return;
    const current = s.list[s.i] && s.list[s.i].id;
    const known = new Set(s.list.map((p) => p.id));
    const fresh = list.filter((p) => !known.has(p.id));
    // New photos come next; the rest keep their place (or their random order).
    const still = new Map(list.map((p) => [p.id, p]));
    s.list = s.random ? s.list.filter((p) => still.has(p.id)).map((p) => still.get(p.id))
      : list.filter((p) => known.has(p.id));
    const at = Math.max(0, s.list.findIndex((p) => p.id === current));
    s.list.splice(at + 1, 0, ...fresh);
    s.i = at;
    showArrows();
  }

  function stopSlides() {
    if (!slides) return;
    clearTimeout(slides.timer);
    clearInterval(slides.refresh);
    slides = null;
    ["slide-a", "slide-b"].forEach((id) => {
      if ($(id).getAnimations) $(id).getAnimations().forEach((a) => a.cancel());
      $(id).classList.remove("on");
      $(id).removeAttribute("src");
    });
    $("slide-from").textContent = "";
    $("slides").hidden = true;
  }

  function closePhotos() {
    stopSlides();
    $("photos-screen").hidden = true;
  }

  // --- Startup -------------------------------------------------------------
  async function loadConfig() {
    try {
      const res = await fetch("config.json", { cache: "no-store" });
      if (res.ok) config = Object.assign(config, await res.json());
    } catch (e) {
      // Opened as a plain file or hub unreachable: keep defaults.
    }
  }

  // --- Settings from the admin dashboard -----------------------------------
  // On top of /config.json (the setup's values): name, language, buttons, note size, how
  // the photos play. The last
  // answer is kept, so a tablet that starts offline still looks the same.
  async function fetchSettings() {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), SETTINGS_TIMEOUT_MS);
    try {
      const res = await fetch("api/settings", { cache: "no-store", credentials: "same-origin", signal: ctrl.signal });
      if (!res.ok) return null;
      const s = await res.json();
      return s && typeof s === "object" ? s : null;
    } catch (e) {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function loadSettings() {
    let s = await fetchSettings();
    if (s) storage((st) => st.setItem(SETTINGS_CACHE_KEY, JSON.stringify(s)));
    else {
      try { s = JSON.parse(storage((st) => st.getItem(SETTINGS_CACHE_KEY)) || "null"); } catch (e) { s = null; }
    }
    if (!s) return;
    settingsApplied = JSON.stringify(s);
    if (s.seniorName) config.seniorName = s.seniorName;
    if (s.lang && window.NONNA_I18N[s.lang]) config.lang = s.lang;
    config.showCall = s.showCall !== false;
    config.showPhotos = s.showPhotos !== false;
    if (["auto", "arrows", "both", "frame"].includes(s.photoMode)) config.photoMode = s.photoMode;
    if (["fade", "slide"].includes(s.photoTransition)) config.photoTransition = s.photoTransition;
    if (["small", "normal", "large"].includes(s.photoArrows)) config.photoArrows = s.photoArrows;
    config.photoRandom = s.photoRandom === true;
    if (s.photoWait > 0) config.photoWait = s.photoWait;
    if (["large", "larger"].includes(s.noteSize)) document.documentElement.dataset.noteSize = s.noteSize;
  }

  // The page is only ever reloaded on the home screen with nothing open: never during a call, a
  // ring, the photos or a dialog.
  function busy() {
    return !!(call || calling || ringing || !$("photos-screen").hidden || !$("pick-screen").hidden ||
      $("modal").classList.contains("open"));
  }

  // Changed in the dashboard? Redraw the page by reloading it.
  async function checkSettings() {
    const s = await fetchSettings();
    if (!s) return;
    const changed = JSON.stringify(s) !== settingsApplied;
    if (changed && !busy()) {
      storage((st) => st.setItem(SETTINGS_CACHE_KEY, JSON.stringify(s)));
      window.location.reload();
    }
  }

  // --- Updates -------------------------------------------------------------
  // The tablet shows this page for months: after an update of NonnaHub it reloads itself, or it
  // would keep running the old one. The version is the files' ETags (the hub's file server) and
  // /config.json; null when anything is missing (offline, hub restarting).
  let pageVersion = null; // the version this page runs
  let newVersion = null;  // another one, seen at the last check

  async function fetchVersion() {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), SETTINGS_TIMEOUT_MS);
    const opts = { cache: "no-store", credentials: "same-origin", signal: ctrl.signal };
    try {
      const parts = await Promise.all(PAGE_FILES.map(async (f) => {
        const res = await fetch(f, Object.assign({ method: "HEAD" }, opts));
        return res.ok ? res.headers.get("ETag") : null;
      }));
      const res = await fetch("config.json", opts);
      parts.push(res.ok ? await res.text() : null);
      return parts.every(Boolean) ? parts.join("\n") : null;
    } catch (e) {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  // Reloads once the same new version is seen twice in a row: not in the middle of an update.
  async function checkUpdate() {
    const v = await fetchVersion();
    if (!v) return;
    if (!pageVersion) pageVersion = v;
    if (v !== pageVersion && v === newVersion && !busy()) window.location.reload();
    newVersion = v;
  }

  async function init() {
    await loadConfig();
    pairFromUrl();
    await loadSettings();
    t = window.NONNA_I18N[config.lang] || window.NONNA_I18N.en;
    applyTranslations();
    showTiles();

    showNote(storage((s) => s.getItem(NOTE_CACHE_KEY)), storage((s) => s.getItem(NOTE_BY_CACHE_KEY)));
    $("note-more").onclick = openNote;
    $("note-ok").onclick = () => confirmNote($("note-ok"), note.id);
    $("tile-call").onclick = onCallTile;
    $("pick-back").onclick = closePicker;
    $("tile-photos").onclick = openPhotos;
    $("photos-home").onclick = closePhotos;
    // With the arrows, a touch on the photo itself does nothing: a missed arrow must not move on.
    $("slides").onclick = () => { if (slides && $("photos-next").hidden) showSlide(1, true); };
    [["photos-prev", -1, t.photoPrev], ["photos-next", 1, t.photoNext]].forEach(([id, dir, label]) => {
      $(id).onclick = () => showSlide(dir, true);
      $(id).setAttribute("aria-label", label);
    });
    $("call-hangup").onclick = hangUp;
    $("calling-cancel").onclick = cancelCalling;
    $("calling-home").onclick = closeCalling;
    $("calling-retry").onclick = () => startCalling(calling && calling.person);
    $("ring-answer").onclick = answerRing;
    $("ring-dismiss").onclick = dismissRing;
    document.addEventListener("pointerdown", unlockAudio, { capture: true });
    window.addEventListener("resize", () => {
      fitNote();
      layoutPicker();
    });

    updateClock();
    setInterval(updateClock, 15 * 1000);
    refreshNote();
    setInterval(refreshNote, NOTE_REFRESH_MS);
    if (config.meetUrl) {
      checkIncoming();
      setInterval(checkIncoming, RING_POLL_MS);
      loadContacts(10 * 1000); // so the first press opens the picker at once
      setInterval(() => loadContacts(10 * 1000), CONTACTS_REFRESH_MS);
    }
    setInterval(checkSettings, SETTINGS_REFRESH_MS);
    checkUpdate();
    setInterval(checkUpdate, UPDATE_CHECK_MS);
    // "This tablet is on": shown on the admin dashboard's status page.
    const hello = () => fetch("api/hello", { method: "POST", credentials: "same-origin" }).catch(() => {});
    hello();
    setInterval(hello, HELLO_MS);
  }

  init();
})();
