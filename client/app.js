(function () {
  "use strict";

  const NOTE_REFRESH_MS = 60 * 1000;
  const OFFLINE_RETRY_MS = 15 * 1000;
  const NOTE_CACHE_KEY = "nonna.latestNote";
  const NOTE_BY_CACHE_KEY = "nonna.latestNoteBy";
  const CALL_LOAD_TIMEOUT_MS = 20 * 1000;
  const CALL_MAX_MS = 2 * 60 * 60 * 1000;
  const CALL_NO_ANSWER_MS = 60 * 1000;
  const RING_POLL_MS = 5 * 1000;
  const PHOTOS_CHECK_TIMEOUT_MS = 4 * 1000;
  const SLIDE_MS = 8 * 1000; // each of the family's photos stays this long
  const SLIDES_REFRESH_MS = 5 * 60 * 1000; // photos sent while the slideshow runs join it
  const CONTACTS_TIMEOUT_MS = 2500;
  const CONTACTS_FRESH_MS = 60 * 1000;
  const CONTACTS_REFRESH_MS = 10 * 60 * 1000;
  const PICK_IDLE_MS = 60 * 1000;
  const HELLO_MS = 60 * 1000;
  const SETTINGS_TIMEOUT_MS = 3000;
  const SETTINGS_REFRESH_MS = 2 * 60 * 1000;
  const UPDATE_CHECK_MS = 2 * 60 * 1000;
  const PAGE_FILES = ["./", "app.js", "i18n.js", "nonna.css", "styles.css"]; // what an update may change
  const SETTINGS_CACHE_KEY = "nonna.settings";

  let config = { lang: "en", seniorName: "", meetUrl: "", ownPhotos: "", cookieDomain: "", showCall: true, showPhotos: true };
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
      el.textContent = btn.label;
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
    // Three lines at most on the home screen; the whole note from "Read more".
    $("note-more").hidden = true;
    const cut = el.scrollHeight > el.clientHeight + 2;
    $("note-more").hidden = !cut;
    // OK is for a note read in full: when it is cut, it waits behind "Read more".
    $("note-ok").hidden = cut || !note.id || note.seen;
    $("note-seen").hidden = !note.id || !note.seen;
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
    if (id && !note.seen) buttons.push({ label: t.noteOk, go: true, onClick: (b) => confirmNote(b, id) });
    openModal($("note-title").textContent, $("latest-message").textContent, buttons);
    $("modal").classList.add("is-note"); // its text follows the note size; closeModal resets it
  }

  // --- Incoming calls (the family "rings" the tablet from their app) --------
  // While api/incoming says so, a full-screen "Answer" screen rings, on top of whatever is shown
  // (photos, a dialog). Answering opens the call, which stops the ring on the server.
  // "Not now" only hides this ring (identified by its id).
  let ringing = null;      // id of the ring being shown
  let dismissedRing = null;
  let ringAudio = null;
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

  function startSound() {
    try {
      if (inFully()) {
        window.fully.playSound(new URL("ring.wav", window.location.href).href, true);
        return;
      }
    } catch (e) { /* fall back to the audio element */ }
    ringAudio = ringAudio || new Audio("ring.wav");
    ringAudio.loop = true;
    ringAudio.muted = false;
    ringAudio.currentTime = 0;
    ringAudio.play().catch(() => { /* blocked until a touch: the screen still shows the ring */ });
  }

  function stopSound() {
    try { if (inFully() && window.fully.stopSound) window.fully.stopSound(); } catch (e) { /* ignore */ }
    if (ringAudio) ringAudio.pause();
  }

  function startRinging(id, by) {
    ringing = id;
    $("ring-title").textContent = by ? format(t.ringTitleOne, { who: by }) : t.ringTitle;
    $("ring-screen").hidden = false;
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
      if (data.ringing && !call && id !== dismissedRing) {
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
    openVideoCall(null, true);
  }

  function dismissRing() {
    dismissedRing = ringing;
    stopRinging();
  }

  // --- Video call (Jitsi embedded in this page) ----------------------------
  // The call runs in a full-screen frame through Jitsi's IFrame API, so the tablet never leaves
  // the hub: when the call ends (our Hang up button, Jitsi closing, or the time limit) the home
  // screen is simply shown again. Jitsi's own toolbar has no hang-up: ours is the only one.
  // Under the call, a line says who is being called until someone joins.
  let call = null; // { api, timer, others, waitTimer, who } while the call screen is open
  let jitsiScript = null;

  function loadJitsiApi(origin) {
    if (window.JitsiMeetExternalAPI) return Promise.resolve();
    if (!jitsiScript) {
      jitsiScript = new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = origin + "/external_api.js";
        s.onload = resolve;
        s.onerror = () => {
          s.remove();
          jitsiScript = null; // allow a retry on the next press
          reject(new Error("load"));
        };
        document.head.appendChild(s);
      });
    }
    const timeout = new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), CALL_LOAD_TIMEOUT_MS));
    return Promise.race([jitsiScript, timeout]);
  }

  function callStatus(text) {
    $("call-status").textContent = text || "";
  }

  // Nobody else in the call: "Calling Luca…", then after a minute "no answer yet".
  function waitForOthers(c, left) {
    clearTimeout(c.waitTimer);
    if (left) {
      callStatus(t.callAllLeft);
      return;
    }
    callStatus(c.who ? format(t.callCallingOne, { who: c.who }) : t.callCallingAll);
    c.waitTimer = setTimeout(() => {
      if (call === c && c.others === 0) callStatus(c.who ? format(t.callNoAnswerOne, { who: c.who }) : t.callNoAnswerAll);
    }, CALL_NO_ANSWER_MS);
  }

  function endCall() {
    if (!call) return;
    const c = call;
    call = null;
    clearTimeout(c.timer);
    clearTimeout(c.waitTimer);
    if (c.api) {
      try { c.api.dispose(); } catch (e) { /* frame already gone */ }
    }
    $("call-frame").replaceChildren();
    callStatus("");
    $("call-screen").hidden = true;
  }

  function hangUp() {
    if (!call) return;
    const c = call;
    $("call-hangup").disabled = true;
    if (!c.api) return endCall();
    try { c.api.executeCommand("hangup"); } catch (e) { /* ignore */ }
    // Jitsi normally answers with videoConferenceLeft; don't wait for it forever.
    setTimeout(() => { if (call === c) endCall(); }, 3000);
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
    grid.style.setProperty("--name", Math.max(1.05, Math.min(1.9, h / rem * 0.12)).toFixed(2) + "rem");
  }

  function closePicker() {
    clearTimeout(pickTimer);
    $("pick-screen").hidden = true;
  }

  function openPicker(list) {
    const grid = $("pick-grid");
    grid.replaceChildren();
    grid.appendChild(pickTile(t.everyone, null, () => { closePicker(); openVideoCall(); }, true));
    list.forEach((c) => {
      grid.appendChild(pickTile(c.name, c.photo, () => { closePicker(); openVideoCall(c); }));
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
    if (!list.length) return openVideoCall();
    openPicker(list);
  }

  // person: a contact ({id, name}) or nothing (everyone); answering: the family rang.
  async function openVideoCall(person, answering) {
    if (!config.meetUrl || call) return;
    let meet;
    try { meet = new URL(config.meetUrl); } catch (e) { return; }
    const room = decodeURIComponent(meet.pathname.replace(/^\/+/, ""));

    // Let the family know: everyone, or only the person picked (fire-and-forget; must not
    // delay the call).
    fetch("api/call-started", {
      method: "POST",
      keepalive: true,
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ person: person ? person.id : null, answered: !!answering })
    }).catch(() => {});

    const c = { api: null, timer: null, waitTimer: null, others: 0, seen: false, who: person ? person.name : "" };
    call = c;
    $("call-connecting").hidden = false;
    $("call-hangup").disabled = false;
    callStatus(answering ? t.callJoining : "");
    $("call-screen").hidden = false;

    try {
      await loadJitsiApi(meet.origin);
    } catch (e) {
      if (call !== c) return; // hung up while loading
      endCall();
      openModal(t.callFailedTitle, t.callFailedBody, [{ label: t.ok, onClick: closeModal }]);
      return;
    }
    if (call !== c) return;

    c.api = new window.JitsiMeetExternalAPI(meet.host, {
      roomName: room,
      parentNode: $("call-frame"),
      width: "100%",
      height: "100%",
      lang: config.lang,
      userInfo: { displayName: config.seniorName || "Nonna" },
      configOverwrite: {
        prejoinConfig: { enabled: false },
        prejoinPageEnabled: false,
        disableDeepLinking: true,
        enableClosePage: false,
        startWithAudioMuted: false,
        startWithVideoMuted: false,
        readOnlyName: true,
        disableInviteFunctions: true,
        toolbarButtons: ["microphone", "camera"]
      }
    });
    c.api.addListener("videoConferenceJoined", () => {
      $("call-connecting").hidden = true;
      let n = 0;
      try { n = Math.max(0, (c.api.getNumberOfParticipants() || 1) - 1); } catch (e) { /* older API */ }
      c.others = Math.max(c.others, n);
      if (c.others === 0) waitForOthers(c);
      else callStatus("");
    });
    c.api.addListener("participantJoined", () => {
      c.others += 1;
      c.seen = true;
      clearTimeout(c.waitTimer);
      callStatus("");
    });
    c.api.addListener("participantLeft", () => {
      c.others = Math.max(0, c.others - 1);
      if (c.others === 0) waitForOthers(c, c.seen);
    });
    c.api.addListener("videoConferenceLeft", endCall);
    c.api.addListener("readyToClose", endCall);
    // Never leave a forgotten call running (camera and microphone on) for hours.
    c.timer = setTimeout(hangUp, CALL_MAX_MS);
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

  // --- The family's photos: newest first, then round again; a touch shows the next one.
  let slides = null; // { list, i, front, timer, refresh }

  function startSlides(list) {
    slides = { list, i: -1, front: $("slide-a"), timer: null, refresh: setInterval(refreshSlides, SLIDES_REFRESH_MS) };
    $("slides").hidden = false;
    $("photos-screen").hidden = false;
    nextSlide();
  }

  async function nextSlide() {
    const s = slides;
    if (!s || s.loading) return; // a touch while the next photo loads: that one is coming
    clearTimeout(s.timer);
    s.loading = true;
    // The next photo that loads; a broken one is skipped (at most one round of tries).
    for (let tries = 0; tries < s.list.length; tries++) {
      s.i = (s.i + 1) % s.list.length;
      const p = s.list[s.i];
      const back = s.front === $("slide-a") ? $("slide-b") : $("slide-a");
      back.src = "api/slides/" + encodeURIComponent(p.id) + ".jpg";
      try {
        await back.decode();
      } catch (e) {
        if (slides !== s) return;
        continue;
      }
      if (slides !== s) return; // closed meanwhile
      back.classList.add("on");
      s.front.classList.remove("on");
      s.front = back;
      // The sender's note on the photo; without one, who sent it.
      $("slide-from").textContent = p.note ? p.note : p.name ? format(t.photoFrom, { who: p.name }) : "";
      break;
    }
    s.loading = false;
    s.timer = setTimeout(nextSlide, SLIDE_MS);
  }

  async function refreshSlides() {
    const s = slides;
    const list = await loadSlides();
    if (!s || slides !== s || !list || !list.length) return;
    const current = s.list[s.i] && s.list[s.i].id;
    const known = new Set(s.list.map((p) => p.id));
    const fresh = list.filter((p) => !known.has(p.id));
    // New photos come next; the rest keep their place.
    s.list = list.filter((p) => known.has(p.id));
    const at = Math.max(0, s.list.findIndex((p) => p.id === current));
    s.list.splice(at + 1, 0, ...fresh);
    s.i = at;
  }

  function stopSlides() {
    if (!slides) return;
    clearTimeout(slides.timer);
    clearInterval(slides.refresh);
    slides = null;
    ["slide-a", "slide-b"].forEach((id) => {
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
  // On top of /config.json (the setup's values): name, language, buttons, note size. The last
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
    if (["large", "larger"].includes(s.noteSize)) document.documentElement.dataset.noteSize = s.noteSize;
  }

  // The page is only ever reloaded on the home screen with nothing open: never during a call, a
  // ring, the photos or a dialog.
  function busy() {
    return !!(call || ringing || !$("photos-screen").hidden || !$("pick-screen").hidden ||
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
    $("slides").onclick = () => { if (slides) nextSlide(); };
    $("call-hangup").onclick = hangUp;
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
