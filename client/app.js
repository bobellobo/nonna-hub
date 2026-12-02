(function () {
  "use strict";

  const NOTE_REFRESH_MS = 60 * 1000;
  const NOTE_CACHE_KEY = "nonna.latestNote";
  const CALL_LOAD_TIMEOUT_MS = 20 * 1000;
  const CALL_MAX_MS = 2 * 60 * 60 * 1000;
  const RING_POLL_MS = 5 * 1000;
  const PHOTOS_CHECK_TIMEOUT_MS = 4 * 1000;
  const CONTACTS_TIMEOUT_MS = 2500;
  const CONTACTS_FRESH_MS = 60 * 1000;
  const CONTACTS_REFRESH_MS = 10 * 60 * 1000;
  const PICK_IDLE_MS = 60 * 1000;
  const HELLO_MS = 60 * 1000;

  let config = { lang: "en", seniorName: "", meetUrl: "", photosUrl: "", cookieDomain: "" };
  let t = window.NONNA_I18N.en;

  const $ = (id) => document.getElementById(id);

  function storage(fn) {
    try { return fn(window.localStorage); } catch (e) { return null; }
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
  function format(str) {
    return str.replace("{name}", config.seniorName ? " " + config.seniorName : "");
  }

  function applyTranslations() {
    document.documentElement.lang = config.lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t[el.dataset.i18n] || "";
    });
  }

  function updateClock() {
    const now = new Date();
    const h = now.getHours();
    $("clock").textContent = now.toLocaleTimeString(t.locale, { hour: "2-digit", minute: "2-digit" });
    $("date").textContent = now.toLocaleDateString(t.locale, { weekday: "long", day: "numeric", month: "long" });
    $("greeting").textContent = format(h < 12 ? t.morning : h < 18 ? t.afternoon : t.evening);
  }

  function setStatus(text) {
    $("status").textContent = text || "";
    $("status").hidden = !text;
  }

  // --- Modal ---------------------------------------------------------------
  function openModal(title, body, buttons) {
    $("modal-title").textContent = title;
    $("modal-body").textContent = body;
    const actions = $("modal-actions");
    actions.replaceChildren();
    buttons.forEach((btn) => {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "modal-btn " + (btn.variant || "secondary");
      el.textContent = btn.label;
      el.onclick = () => btn.onClick(el);
      actions.appendChild(el);
    });
    $("modal").classList.add("open");
  }

  function closeModal() {
    $("modal").classList.remove("open");
  }

  // --- Family note (Home Assistant input_text via the hub) -----------------
  async function refreshNote() {
    try {
      const res = await fetch("api/note", { cache: "no-store", credentials: "same-origin" });
      if (res.status === 401) {
        const body = await res.json().catch(() => ({}));
        setStatus(body.error === "unpaired" ? t.unpaired : t.noteOffline);
        return;
      }
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      const note = (data.state || "").trim();
      if (note && note !== "unknown" && note !== "unavailable") {
        $("latest-message").textContent = note;
        storage((s) => s.setItem(NOTE_CACHE_KEY, note));
      }
      setStatus("");
    } catch (e) {
      setStatus(t.noteOffline);
    }
  }

  // --- Incoming calls (the family "rings" the tablet from Home Assistant) ---
  // The hub exposes input_boolean.nonnahub_incoming_call. While it is on, a full-screen
  // "Answer" screen rings. Answering opens the call; the call-started webhook then clears the
  // flag in Home Assistant. "Not now" only hides this ring (identified by last_changed).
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
      if (!res.ok) return; // unpaired or offline: the note banner already says so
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
    closePicker();
    openVideoCall();
  }

  function dismissRing() {
    dismissedRing = ringing;
    stopRinging();
  }

  // --- Tiles ---------------------------------------------------------------
  function notAvailable() {
    openModal(t.unavailableTitle, t.unavailableBody, [{ label: t.ok, onClick: closeModal }]);
  }

  // --- Video call (Jitsi embedded in this page) ----------------------------
  // The call runs in a full-screen frame through Jitsi's IFrame API, so the tablet never leaves
  // the hub: when the call ends (our Hang up button, Jitsi's own, or the time limit) the home
  // screen is simply shown again.
  let call = null; // { api, timer } while the call screen is open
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

  function endCall() {
    if (!call) return;
    const c = call;
    call = null;
    clearTimeout(c.timer);
    if (c.api) {
      try { c.api.dispose(); } catch (e) { /* frame already gone */ }
    }
    $("call-frame").replaceChildren();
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

  function pickTile(label, photo, onPick, extraClass) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "pick-tile" + (extraClass ? " " + extraClass : "");
    const face = document.createElement("span");
    face.className = "pick-face";
    if (photo) {
      const img = document.createElement("img");
      img.alt = "";
      img.src = photo;
      img.onerror = () => { img.remove(); face.textContent = initials(label); };
      face.appendChild(img);
    } else {
      face.textContent = extraClass === "everyone" ? "👪" : initials(label);
    }
    const name = document.createElement("span");
    name.className = "pick-name";
    name.textContent = label;
    b.append(face, name);
    b.onclick = onPick;
    return b;
  }

  function closePicker() {
    clearTimeout(pickTimer);
    $("pick-screen").hidden = true;
  }

  function openPicker(list) {
    const grid = $("pick-grid");
    grid.replaceChildren();
    grid.appendChild(pickTile(t.everyone, null, () => { closePicker(); openVideoCall(); }, "everyone"));
    list.forEach((c) => {
      grid.appendChild(pickTile(c.name, c.photo, () => { closePicker(); openVideoCall(c.entity_id); }));
    });
    grid.dataset.count = String(list.length + 1);
    $("pick-screen").hidden = false;
    // Forgotten open: back to the home screen.
    clearTimeout(pickTimer);
    pickTimer = setTimeout(closePicker, PICK_IDLE_MS);
  }

  async function onCallTile() {
    if (!config.meetUrl) return notAvailable();
    const fresh = Date.now() - contacts.at < CONTACTS_FRESH_MS;
    const list = fresh ? contacts.list : await loadContacts(CONTACTS_TIMEOUT_MS);
    if (!list.length) return openVideoCall();
    openPicker(list);
  }

  async function openVideoCall(person) {
    if (!config.meetUrl) return notAvailable();
    if (call) return; // already on the call screen
    let meet;
    try { meet = new URL(config.meetUrl); } catch (e) { return notAvailable(); }
    const room = decodeURIComponent(meet.pathname.replace(/^\/+/, ""));

    // Let the family know: everyone, or only the person picked (fire-and-forget; must not
    // delay the call).
    fetch("api/call-started", {
      method: "POST",
      keepalive: true,
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(typeof person === "string" ? { person } : {})
    }).catch(() => {});

    const c = { api: null, timer: null };
    call = c;
    $("call-connecting").hidden = false;
    $("call-hangup").disabled = false;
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
        toolbarButtons: ["microphone", "camera", "hangup"]
      }
    });
    c.api.addListener("videoConferenceJoined", () => { $("call-connecting").hidden = true; });
    c.api.addListener("videoConferenceLeft", endCall);
    c.api.addListener("readyToClose", endCall);
    // Never leave a forgotten call running (camera and microphone on) for hours.
    c.timer = setTimeout(hangUp, CALL_MAX_MS);
  }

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

  async function openPhotos() {
    if (!config.photosUrl) return notAvailable();
    if (await albumIsEmpty()) {
      openModal(t.noPhotosTitle, t.noPhotosBody, [{ label: t.ok, onClick: closeModal }]);
      return;
    }
    window.location.href = config.photosUrl;
  }

  function openMessages() {
    openModal(t.messagesModalTitle, $("latest-message").textContent, [{ label: t.close, onClick: closeModal }]);
  }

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
      openModal(t.emergencySentTitle, t.emergencySentBody, [{ label: t.ok, onClick: closeModal }]);
    } catch (e) {
      // Never pretend the alert went out. If the tablet isn't paired, say so: retrying won't help.
      const reason = e.message === "unpaired" ? "\n\n" + t.unpaired : "";
      openModal(t.emergencyFailedTitle, t.emergencyFailedBody + reason, [
        { label: t.retry, variant: "primary", onClick: sendEmergency },
        { label: t.close, onClick: closeModal }
      ]);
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
    t = window.NONNA_I18N[config.lang] || window.NONNA_I18N.en;
  }

  async function init() {
    await loadConfig();
    pairFromUrl();
    applyTranslations();

    $("latest-message").textContent = storage((s) => s.getItem(NOTE_CACHE_KEY)) || t.noteDefault;
    $("tile-call").onclick = onCallTile;
    $("pick-back").onclick = closePicker;
    $("tile-photos").onclick = openPhotos;
    $("tile-messages").onclick = openMessages;
    $("tile-emergency").onclick = openEmergency;
    $("call-hangup").onclick = hangUp;
    $("ring-answer").onclick = answerRing;
    $("ring-dismiss").onclick = dismissRing;
    document.addEventListener("pointerdown", unlockAudio, { capture: true });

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
    // "This tablet is on": shown on the admin dashboard's status page.
    const hello = () => fetch("api/hello", { method: "POST", credentials: "same-origin" }).catch(() => {});
    hello();
    setInterval(hello, HELLO_MS);
  }

  init();
})();
