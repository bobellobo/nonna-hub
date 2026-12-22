(function () {
  "use strict";

  const NOTE_REFRESH_MS = 60 * 1000;
  const OFFLINE_RETRY_MS = 15 * 1000;
  const NOTE_CACHE_KEY = "nonna.latestNote";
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
  const SETTINGS_CACHE_KEY = "nonna.settings";

  let config = { lang: "en", seniorName: "", meetUrl: "", photosUrl: "", ownPhotos: "", cookieDomain: "", careUrl: "", showCall: true, showPhotos: true };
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
  // so the hub (and the slideshow, on a sub-domain) can check that requests come from the tablet.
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

  // Only the buttons for what is set up and not hidden in the dashboard's settings; Emergency is
  // always there. A hidden Video call button still lets the family ring the tablet.
  function showTiles() {
    const callOn = !!config.meetUrl && config.showCall;
    const photosOn = photosSetUp() && config.showPhotos;
    $("tile-call").hidden = !callOn;
    $("tile-photos").hidden = !photosOn;
    $("grid").dataset.main = String((callOn ? 1 : 0) + (photosOn ? 1 : 0));
  }

  // --- Connection state ----------------------------------------------------
  // Unpaired: a full screen saying so (nothing here can work). Offline: a red line saying the
  // emergency button may not get through, checked again every 15 s until the hub answers.
  let offlineTimer = null;

  function setConnection(state) {
    $("unpaired-screen").hidden = state !== "unpaired";
    if (state === "unpaired") showFamilyHint();
    $("offline").hidden = state !== "offline";
    clearTimeout(offlineTimer);
    if (state === "offline") offlineTimer = setTimeout(refreshNote, OFFLINE_RETRY_MS);
  }

  // A family member landing here by mistake (Home Assistant's address without its port, say)
  // sees where Home Assistant is. Nothing secret: the same address is in their invitation.
  function showFamilyHint() {
    const el = $("unpaired-family");
    el.textContent = "";
    el.hidden = !config.careUrl;
    if (!config.careUrl) return;
    const n = config.seniorName;
    el.append(format(t.unpairedFamily, { whose: n ? n + "'s" : "the", of: n ? " de " + n : "" }) + " ");
    const code = document.createElement("strong");
    code.textContent = config.careUrl;
    el.append(code);
  }

  // --- Modal ---------------------------------------------------------------
  // tone: undefined (a dialog), "ok" or "bad" (fills the screen: the emergency result).
  function openModal(title, body, buttons, tone) {
    $("modal-title").textContent = title;
    $("modal-body").textContent = body;
    $("modal").className = "modal-backdrop open" + (tone ? " full " + tone : "");
    $("modal-icon").firstElementChild.setAttribute("href", tone === "bad" ? "#i-warn" : "#i-check");
    const actions = $("modal-actions");
    actions.replaceChildren();
    buttons.forEach((btn) => {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "btn big modal-btn " + (btn.variant === "primary" ? "primary solid-danger" : "quiet");
      el.textContent = btn.label;
      el.onclick = () => btn.onClick(el);
      actions.appendChild(el);
    });
  }

  function closeModal() {
    $("modal").className = "modal-backdrop";
  }

  // --- Family note (Home Assistant input_text via the hub) -----------------
  function showNote(text) {
    const el = $("latest-message");
    el.textContent = text;
    // Three lines at most on the home screen; the whole note from "Read more".
    $("note-more").hidden = true;
    $("note-more").hidden = el.scrollHeight <= el.clientHeight + 2;
  }

  async function refreshNote() {
    try {
      const res = await fetch("api/note", { cache: "no-store", credentials: "same-origin" });
      if (res.status === 401) {
        const body = await res.json().catch(() => ({}));
        setConnection(body.error === "unpaired" ? "unpaired" : "offline");
        return;
      }
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      const note = (data.state || "").trim();
      if (note === "unknown" || note === "unavailable") {
        // Home Assistant is starting: keep what is shown.
      } else if (note) {
        showNote(note);
        storage((s) => s.setItem(NOTE_CACHE_KEY, note));
      } else {
        // The family removed the note.
        showNote(t.noteDefault);
        storage((s) => s.removeItem(NOTE_CACHE_KEY));
      }
      setConnection("ok");
    } catch (e) {
      setConnection("offline");
    }
  }

  function openNote() {
    openModal(t.noteTitle, $("latest-message").textContent, [{ label: t.close, onClick: closeModal }]);
    $("modal").classList.add("is-note"); // its text follows the note size; closeModal resets it
  }

  // --- Incoming calls (the family "rings" the tablet from Home Assistant) ---
  // The hub exposes input_boolean.nonnahub_incoming_call. While it is on, a full-screen
  // "Answer" screen rings, on top of whatever is shown (photos, a dialog, the emergency result).
  // Answering opens the call; the call-started webhook then clears the flag in Home Assistant.
  // "Not now" only hides this ring (identified by last_changed).
  let ringing = null;      // last_changed of the ring being shown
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

  function startRinging(id) {
    ringing = id;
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
      const id = data.last_changed || "on";
      if (data.state === "on" && !call && id !== dismissedRing) {
        if (ringing !== id) startRinging(id);
      } else if (ringing) {
        stopRinging();
      }
    } catch (e) {
      // Keep the current screen; next poll will tell.
    }
  }

  function answerRing() {
    dismissedRing = ringing; // don't ring again after hanging up if HA hasn't cleared it yet
    stopRinging();
    closeModal(); // e.g. the emergency result: the call takes the whole screen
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
      if (Array.isArray(list)) contacts = { at: Date.now(), list: list.filter((c) => c && c.entity_id && c.name) };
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

  // person: a contact ({entity_id, name}) or nothing (everyone); answering: the family rang.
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
      body: JSON.stringify(person ? { person: person.entity_id } : {})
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

  // --- Photos (the slideshow in a frame, with a Home button) ---------------
  // Ask the hub how many photos the tablet album holds, so an empty album shows a friendly
  // message instead of the slideshow's "Error retrieving asset". Any doubt (error, timeout,
  // album not set up yet) opens the slideshow as before: never block photos on this check.
  async function albumIsEmpty() {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), PHOTOS_CHECK_TIMEOUT_MS);
    try {
      const res = await fetch("api/photos", { cache: "no-store", credentials: "same-origin", signal: ctrl.signal });
      if (!res.ok) return false;
      // Immich timeline buckets: [{ timeBucket, count }, ...]; an empty album gives [].
      const buckets = await res.json();
      return Array.isArray(buckets) && buckets.every((b) => !(b && b.count > 0));
    } catch (e) {
      return false;
    } finally {
      clearTimeout(timer);
    }
  }

  // The family's own photos (sent from <hub>/send/) come first; the Immich slideshow is the
  // fallback while an install still has it and no photo of its own yet.
  function photosSetUp() {
    return config.ownPhotos === "1" || !!config.photosUrl;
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
    const own = config.ownPhotos === "1" ? await loadSlides() : [];
    if (own && own.length) {
      startSlides(own);
      return;
    }
    if (config.photosUrl) {
      if (await albumIsEmpty()) {
        openModal(t.noPhotosTitle, t.noPhotosBody, [{ label: t.ok, onClick: closeModal }]);
        return;
      }
      $("photos-frame").src = config.photosUrl;
      $("photos-frame").hidden = false;
      $("photos-screen").hidden = false;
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
      $("slide-from").textContent = p.name ? format(t.photoFrom, { who: p.name }) : "";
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
    $("photos-frame").hidden = true;
    $("photos-frame").removeAttribute("src");
    $("photos-frame").src = "about:blank"; // stops the slideshow
  }

  // --- Emergency ------------------------------------------------------------
  async function sendEmergency(button) {
    button.disabled = true;
    button.textContent = t.sending;
    try {
      const res = await fetch("api/emergency", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ source: "tablet", at: new Date().toISOString() })
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.error === "unpaired" ? "unpaired" : "HTTP " + res.status);
      }
      openModal(t.emergencySentTitle, format(t.emergencySentBody, { time: timeNow() }),
        [{ label: t.backHome, onClick: closeModal }], "ok");
    } catch (e) {
      // Never pretend the alert went out. If the tablet isn't paired, say so: retrying won't help.
      const reason = e.message === "unpaired" ? "\n\n" + t.unpairedBody : "";
      openModal(t.emergencyFailedTitle, t.emergencyFailedBody + reason, [
        { label: t.retry, variant: "primary", onClick: sendEmergency },
        { label: t.backHome, onClick: closeModal }
      ], "bad");
    }
  }

  function openEmergency() {
    openModal(t.emergencyConfirmTitle, t.emergencyConfirmBody, [
      { label: t.emergencyConfirm, variant: "primary", onClick: sendEmergency },
      { label: t.cancel, onClick: closeModal }
    ]);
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

  // Changed in the dashboard? Redraw the page by reloading it, but only on the home screen with
  // nothing open (never during a call, a ring, the photos or a dialog).
  async function checkSettings() {
    const s = await fetchSettings();
    if (!s) return;
    const changed = JSON.stringify(s) !== settingsApplied;
    const busy = call || ringing || !$("photos-screen").hidden || !$("pick-screen").hidden ||
      $("modal").classList.contains("open");
    if (changed && !busy) {
      storage((st) => st.setItem(SETTINGS_CACHE_KEY, JSON.stringify(s)));
      window.location.reload();
    }
  }

  async function init() {
    await loadConfig();
    pairFromUrl();
    await loadSettings();
    t = window.NONNA_I18N[config.lang] || window.NONNA_I18N.en;
    applyTranslations();
    showTiles();

    showNote(storage((s) => s.getItem(NOTE_CACHE_KEY)) || t.noteDefault);
    $("note-more").onclick = openNote;
    $("tile-call").onclick = onCallTile;
    $("pick-back").onclick = closePicker;
    $("tile-photos").onclick = openPhotos;
    $("photos-home").onclick = closePhotos;
    $("slides").onclick = () => { if (slides) nextSlide(); };
    $("tile-emergency").onclick = openEmergency;
    $("call-hangup").onclick = hangUp;
    $("ring-answer").onclick = answerRing;
    $("ring-dismiss").onclick = dismissRing;
    document.addEventListener("pointerdown", unlockAudio, { capture: true });
    window.addEventListener("resize", () => {
      showNote($("latest-message").textContent);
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
    // "This tablet is on": shown on the admin dashboard's status page.
    const hello = () => fetch("api/hello", { method: "POST", credentials: "same-origin" }).catch(() => {});
    hello();
    setInterval(hello, HELLO_MS);
  }

  init();
})();
