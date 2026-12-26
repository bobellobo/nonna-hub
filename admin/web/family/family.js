// The family's app (admin/server.py, /family/): a web page the phone can install. It rings the
// tablet, changes the family note, and turns on this phone's notifications: the tablet's calls
// (admin/alerts.py) and tests (admin/push.py). sw.js shows them.
(function () {
  "use strict";

  const TEXTS = {
    en: {
      brand_sub: "Family", title: "{senior}'s tablet", sub: "Ring the tablet, change the note it shows, get notifications.",
      ring_title: "Ring the tablet", ring_help: "The tablet rings with a big Answer button, for up to {min} min. Then join the video call: {senior} arrives there after pressing Answer.",
      ring_on: "Ring now", ring_off: "Stop ringing", ringing: "The tablet is ringing…", join: "Join the video call",
      ring_ended: "The tablet stopped ringing. If {senior} answered, the video call has started: join it. If not, you can ring again.",
      note_title: "Family note", note_help: "Shown on the tablet's home screen, within a minute. The whole family can change it.",
      note_label: "Note", note_save: "Show on the tablet", note_clear: "Remove the note", note_count: "{n} / {max} characters",
      note_saved: "Saved: the tablet shows it within a minute.", note_cleared: "Removed: the tablet stops showing it within a minute.",
      note_long: "The note is too long (255 characters at most).",
      ha_down: "Home Assistant doesn't answer right now. Try again in a moment.", meet_off: "Video calls are turned off.",
      notif_title: "Notifications", notif_help: "{senior}'s calls arrive on this phone. For now they also come through the Home Assistant app: keep it.",
      call_now: "{senior} is in the video call.",
      login_intro: "Log in with your HomeAssistant username and password.",
      username: "Username", password: "Password", mfa_code: "Two-factor code", login: "Log in", logout: "Log out",
      invalid_auth: "Wrong username or password.", invalid_code: "Wrong two-factor code.",
      mfa_required: "This account uses two-factor authentication: enter the code from your app.",
      throttled: "Too many attempts. Try again in {s} seconds.", login_failed: "Home Assistant could not log you in right now.",
      offline: "No answer from the server: check your connection and try again.", error: "Something went wrong ({e}).",
      language: "Language", logged_as: "Logged in as {name}",
      ios_title: "Put NonnaHub on your home screen",
      ios_intro: "On an iPhone or iPad, notifications only work from the home screen.",
      ios_1: "Press the Share button (a square with an arrow pointing up). It may be behind the ••• button.",
      ios_2: "Choose “Add to Home Screen”, then “Add”. If there is an “Open as Web App” switch, leave it on.",
      ios_3: "Open NonnaHub from the home screen and log in there.",
      install: "Install the app on this phone",
      turn_on: "Turn on notifications", turn_off: "Turn off on this phone", working: "One moment…",
      on: "✓ Notifications are on for this phone.",
      off: "Notifications are off on this phone.",
      denied: "This phone blocks NonnaHub's notifications. Allow them in the phone's settings (Notifications, then NonnaHub or your browser), then open this page again.",
      unsupported: "This browser can't receive notifications. On Android, open this page in Chrome. On an iPhone, iOS 16.4 or later is needed.",
      subscribe_failed: "The phone could not turn on notifications ({e}). Check its connection and try again.",
      bad_subscription: "This browser's notification service isn't supported. Try Chrome or Safari.",
      test_title: "Send a test", test_help: "Choose a delay, then lock the phone and leave it. The list shows how long each notification took to arrive.",
      d0: "Now", d60: "In 1 minute", d600: "In 10 minutes", d1800: "In 30 minutes", too_many: "Several tests are already waiting.",
      waiting: "Planned", sent: "Sent, not arrived yet", took: "Arrived in {n} s", gone: "This phone no longer accepts notifications",
      refused: "Refused by the notification service", unreachable: "Notification service unreachable"
    },
    fr: {
      brand_sub: "Famille", title: "La tablette de {senior}", sub: "Faites sonner la tablette, changez le message affiché, recevez des notifications.",
      ring_title: "Faire sonner la tablette", ring_help: "La tablette sonne avec un grand bouton Répondre, pendant {min} min au plus. Rejoignez ensuite l'appel vidéo : {senior} y arrive en touchant Répondre.",
      ring_on: "Sonner maintenant", ring_off: "Arrêter la sonnerie", ringing: "La tablette sonne…", join: "Rejoindre l'appel vidéo",
      ring_ended: "La tablette ne sonne plus. Si {senior} a répondu, l'appel vidéo a commencé : rejoignez-le. Sinon, vous pouvez refaire sonner.",
      note_title: "Message de la famille", note_help: "Affiché sur l'écran d'accueil de la tablette, d'ici une minute. Toute la famille peut le changer.",
      note_label: "Message", note_save: "Afficher sur la tablette", note_clear: "Retirer le message", note_count: "{n} / {max} caractères",
      note_saved: "Enregistré : la tablette l'affiche d'ici une minute.", note_cleared: "Retiré : la tablette ne l'affichera plus d'ici une minute.",
      note_long: "Le message est trop long (255 caractères au plus).",
      ha_down: "Home Assistant ne répond pas pour le moment. Réessayez dans un instant.", meet_off: "Les appels vidéo sont désactivés.",
      notif_title: "Notifications", notif_help: "Les appels de {senior} arrivent sur ce téléphone. Pour l'instant, ils passent aussi par l'application Home Assistant : gardez-la.",
      call_now: "{senior} est dans l'appel vidéo.",
      login_intro: "Connectez-vous avec le nom d'utilisateur et le mot de passe HomeAssistant.",
      username: "Nom d'utilisateur", password: "Mot de passe", mfa_code: "Code à deux facteurs", login: "Se connecter", logout: "Se déconnecter",
      invalid_auth: "Nom d'utilisateur ou mot de passe incorrect.", invalid_code: "Code à deux facteurs incorrect.",
      mfa_required: "Ce compte utilise l'authentification à deux facteurs : saisissez le code de votre application.",
      throttled: "Trop de tentatives. Réessayez dans {s} secondes.", login_failed: "Home Assistant ne peut pas vous connecter pour le moment.",
      offline: "Le serveur ne répond pas : vérifiez votre connexion et réessayez.", error: "Une erreur s'est produite ({e}).",
      language: "Langue", logged_as: "Connecté : {name}",
      ios_title: "Ajoutez NonnaHub à l'écran d'accueil",
      ios_intro: "Sur iPhone et iPad, les notifications ne marchent que depuis l'écran d'accueil.",
      ios_1: "Touchez le bouton Partager (un carré avec une flèche vers le haut). Il peut être derrière le bouton •••.",
      ios_2: "Choisissez « Sur l'écran d'accueil », puis « Ajouter ». S'il y a un réglage « Ouvrir comme app web », laissez-le activé.",
      ios_3: "Ouvrez NonnaHub depuis l'écran d'accueil et connectez-vous.",
      install: "Installer l'application sur ce téléphone",
      turn_on: "Activer les notifications", turn_off: "Désactiver sur ce téléphone", working: "Un instant…",
      on: "✓ Les notifications sont activées sur ce téléphone.",
      off: "Les notifications sont désactivées sur ce téléphone.",
      denied: "Ce téléphone bloque les notifications de NonnaHub. Autorisez-les dans les réglages du téléphone (Notifications, puis NonnaHub ou votre navigateur), puis rouvrez cette page.",
      unsupported: "Ce navigateur ne peut pas recevoir de notifications. Sur Android, ouvrez cette page dans Chrome. Sur iPhone, il faut iOS 16.4 ou plus récent.",
      subscribe_failed: "Le téléphone n'a pas pu activer les notifications ({e}). Vérifiez sa connexion et réessayez.",
      bad_subscription: "Le service de notifications de ce navigateur n'est pas pris en charge. Essayez Chrome ou Safari.",
      test_title: "Envoyer un test", test_help: "Choisissez un délai, puis verrouillez le téléphone et laissez-le. La liste indique le temps mis par chaque notification.",
      d0: "Maintenant", d60: "Dans 1 minute", d600: "Dans 10 minutes", d1800: "Dans 30 minutes", too_many: "Plusieurs tests sont déjà en attente.",
      waiting: "Prévu", sent: "Envoyé, pas encore arrivé", took: "Arrivé en {n} s", gone: "Ce téléphone n'accepte plus les notifications",
      refused: "Refusé par le service de notifications", unreachable: "Service de notifications injoignable"
    }
  };
  const LANG_NAMES = { en: "English", fr: "Français" };
  const LANG_KEY = "nonnahub_send_lang"; // shared with the "Send a photo" page
  const DELAYS = [0, 60, 600, 1800]; // the same as push.py's Tests.DELAYS

  const $ = (id) => document.getElementById(id);
  let t = TEXTS.en, lang = "en";
  let info = {};
  let worker = null;  // the service worker's registration
  let sub = null;     // this phone's push subscription
  let stateLine = ["", ""]; // text key + class, or a ready text
  let installPrompt = null;
  let poll = null;
  let tablet = null;       // the last answer of api/tablet
  let tabletPoll = null;
  let tabletTurn = 0;      // an answer asked for before the last ring or note change is ignored
  let ringState = "";      // "", "ringing" or "ring_ended"
  let called = false;      // opened from a call's notification: Join comes first
  let noteTouched = false; // being written: a refresh must not replace it

  const IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1); // iPads say they are Macs
  const INSTALLED = navigator.standalone === true || window.matchMedia("(display-mode: standalone)").matches;

  function fmt(s, vals) {
    return String(s).replace(/\{(\w+)\}/g, (m, k) => (vals && k in vals ? vals[k] : m));
  }

  async function api(method, path, body) {
    const opts = { method, credentials: "same-origin", cache: "no-store", headers: {} };
    if (method !== "GET") opts.headers["X-NonnaHub"] = "1";
    if (body !== undefined) {
      opts.body = JSON.stringify(body);
      opts.headers["Content-Type"] = "application/json";
    }
    const res = await fetch("api/" + path, opts);
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 && data.error === "login") {
      showLogin();
      throw new Error("login");
    }
    return { ok: res.ok, status: res.status, data };
  }

  function errorText(data, status) {
    const code = (data && data.error) || "HTTP " + status;
    return t[code] || fmt(t.error, { e: code });
  }

  // ------------------------------------------------------------------ language
  function setLang(code) {
    lang = TEXTS[code] ? code : "en";
    t = TEXTS[lang];
    document.documentElement.lang = lang;
    const vals = { senior: info.senior || "Nonna" };
    document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = fmt(t[e.dataset.t] || "", vals); });
    document.querySelectorAll(".lang-select").forEach((s) => { s.value = lang; });
    $("who").textContent = info.user ? fmt(t.logged_as, { name: info.user }) : "";
    showState(...stateLine);
    drawDelays();
    drawTablet();
    $("note-state").textContent = $("tablet-error").textContent = "";
  }

  function langMenus() {
    document.querySelectorAll(".lang-select").forEach((sel) => {
      Object.entries(LANG_NAMES).forEach(([code, name]) => {
        const o = document.createElement("option");
        o.value = code;
        o.lang = code;
        o.textContent = name;
        sel.append(o);
      });
      sel.onchange = () => {
        try { localStorage.setItem(LANG_KEY, sel.value); } catch (e) { /* this visit only */ }
        setLang(sel.value);
        if (sub && !$("tests").hidden) register(); // its notifications change language too
      };
    });
  }

  // ------------------------------------------------------------------ login
  function showLogin() {
    clearTimeout(poll);
    clearTimeout(tabletPoll);
    tabletTurn++;
    tablet = null;
    ringState = "";
    noteTouched = false;
    $("app").hidden = true;
    $("login-wrap").hidden = false;
    info.user = null;
    $("lg-user").focus();
  }

  async function submitLogin(ev) {
    ev.preventDefault();
    const btn = $("lg-submit");
    btn.disabled = true;
    $("lg-error").textContent = "";
    try {
      const r = await api("POST", "login", {
        username: $("lg-user").value, password: $("lg-pass").value, code: $("lg-code").value
      });
      if (r.ok) {
        info.user = r.data.user;
        $("lg-pass").value = "";
        $("lg-code").value = "";
        $("login-wrap").hidden = true;
        startApp();
        return;
      }
      if (r.data.error === "mfa_required") {
        $("lg-code-wrap").hidden = false;
        $("lg-code").focus();
      }
      $("lg-error").textContent = r.data.error === "throttled"
        ? fmt(t.throttled, { s: r.data.wait }) : errorText(r.data, r.status);
    } catch (e) {
      $("lg-error").textContent = t.offline;
    } finally {
      btn.disabled = false;
    }
  }

  async function logout() {
    await turnOff().catch(() => null); // no more notifications for someone who left this phone
    await api("POST", "logout", {}).catch(() => null);
    showLogin();
  }

  // ------------------------------------------------------------------ the tablet: ringing and note
  function tabletError(data, status) {
    return status === 503 ? t.ha_down : errorText(data, status);
  }

  function noteCount() {
    const box = $("note-input");
    $("note-count").textContent = fmt(t.note_count, { n: box.value.length, max: box.maxLength });
  }

  function drawTablet() {
    const known = !!tablet && tablet.note !== null;
    $("note-input").disabled = $("note-save").disabled = $("note-clear").disabled = !known;
    if (tablet) {
      $("note-input").maxLength = tablet.note_max;
      if (!noteTouched) $("note-input").value = tablet.note || "";
    }
    noteCount();
    $("ring-box").hidden = !(tablet && tablet.meet);
    $("call-box").hidden = !(called && tablet && tablet.meet_url);
    if (tablet && tablet.meet_url) $("call-join").href = tablet.meet_url;
    if ($("ring-box").hidden) return;
    const vals = { senior: info.senior || "Nonna", min: tablet.ring_minutes };
    const ringing = tablet.ringing === "on";
    $("ring-help").textContent = fmt(t.ring_help, vals);
    $("ring-on").hidden = ringing;
    $("ring-off").hidden = !ringing;
    $("ring-on").disabled = tablet.ringing === null;
    $("ring-off").disabled = false;
    $("ring-state").textContent = ringState ? fmt(t[ringState], vals) : "";
    $("ring-state").className = ringState === "ringing" ? "okline" : "";
    $("join").hidden = !tablet.meet_url;
    if (tablet.meet_url) $("join").href = tablet.meet_url;
  }

  function showCall() {
    called = true;
    drawTablet();
    window.scrollTo(0, 0);
  }

  function setRinging(value, byMe) {
    if (value === "on") ringState = "ringing";
    else if (byMe) ringState = "";
    else if (value === "off" && ringState === "ringing") ringState = "ring_ended"; // answered, or nobody came
    tablet.ringing = value;
  }

  // Again every 3 seconds while it rings, 20 otherwise (someone else may ring it), never in the background.
  async function loadTablet() {
    clearTimeout(tabletPoll);
    const turn = ++tabletTurn;
    let error = "";
    try {
      const r = await api("GET", "tablet");
      if (turn !== tabletTurn) return;
      if (r.ok) {
        tablet = r.data;
        setRinging(tablet.ringing, false);
        if (tablet.note === null) error = t.ha_down;
      } else error = tabletError(r.data, r.status);
    } catch (e) {
      if (e.message === "login" || turn !== tabletTurn) return;
      error = t.offline;
    }
    $("tablet-error").textContent = error;
    drawTablet();
    if (!document.hidden) tabletPoll = setTimeout(loadTablet, tablet && tablet.ringing === "on" ? 3000 : 20000);
  }

  async function ring(on) {
    tabletTurn++;
    $("tablet-error").textContent = "";
    $("ring-on").disabled = $("ring-off").disabled = true;
    let error = "";
    try {
      const r = await api("POST", "tablet/ring", { on });
      if (r.ok) setRinging(r.data.ringing, true);
      else error = tabletError(r.data, r.status);
    } catch (e) {
      if (e.message === "login") return;
      error = t.offline;
    }
    tabletTurn++;
    drawTablet();
    $("tablet-error").textContent = error;
    clearTimeout(tabletPoll);
    tabletPoll = setTimeout(loadTablet, 3000);
  }

  async function saveNote(text) {
    tabletTurn++;
    const line = $("note-state");
    line.textContent = "";
    $("note-input").disabled = $("note-save").disabled = $("note-clear").disabled = true;
    let done = "", error = "";
    try {
      const r = await api("POST", "tablet/note", { note: text });
      if (r.ok) {
        noteTouched = false;
        tablet.note = r.data.note;
        done = r.data.note ? t.note_saved : t.note_cleared;
      } else error = tabletError(r.data, r.status);
    } catch (e) {
      if (e.message === "login") return;
      error = t.offline;
    }
    tabletTurn++;
    drawTablet();
    line.className = error ? "badline" : "okline";
    line.textContent = error || done;
    clearTimeout(tabletPoll);
    tabletPoll = setTimeout(loadTablet, 3000);
  }

  // ------------------------------------------------------------------ notifications
  function showState(key, cls, vals) {
    stateLine = [key, cls, vals];
    $("state").textContent = key ? fmt(t[key] || key, vals) : "";
    $("state").className = cls || "";
  }

  // The server's key as the browser wants it.
  function keyBytes(text) {
    const raw = atob(text.replace(/-/g, "+").replace(/_/g, "/"));
    return Uint8Array.from(raw, (c) => c.charCodeAt(0));
  }

  function sameKey(s) {
    const used = s.options && s.options.applicationServerKey;
    if (!used) return true; // the browser doesn't say
    const a = new Uint8Array(used), b = keyBytes(info.push_key);
    return a.length === b.length && a.every((x, i) => x === b[i]);
  }

  function deviceName() {
    const ua = navigator.userAgent;
    const what = IOS ? (/iPhone/.test(ua) ? "iPhone" : "iPad") : /Android/.test(ua) ? "Android"
      : /Windows/.test(ua) ? "Windows" : /Mac/.test(ua) ? "Mac" : "Linux";
    const how = /Firefox/.test(ua) ? "Firefox" : /Edg/.test(ua) ? "Edge" : /SamsungBrowser/.test(ua) ? "Samsung"
      : /Chrome|CriOS/.test(ua) ? "Chrome" : "Safari";
    return what + ", " + how;
  }

  // What the phone allows now, and whether the server knows this phone.
  async function refresh() {
    const supported = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
    $("turn-on").hidden = true;
    $("tests").hidden = true;
    if (!supported || !info.push_key) return showState("unsupported", "badline");
    if (Notification.permission === "denied") return showState("denied", "badline");
    try {
      worker = await navigator.serviceWorker.register("sw.js");
      sub = Notification.permission === "granted" ? await worker.pushManager.getSubscription() : null;
      if (sub && !sameKey(sub)) {
        await sub.unsubscribe();
        sub = null;
      }
    } catch (e) {
      return showState("subscribe_failed", "badline", { e: e.name || e });
    }
    if (sub) return register(); // tell the server again: it may have lost this phone
    showState("off", "warnline");
    $("turn-on").hidden = false;
  }

  async function register() {
    try {
      const r = await api("POST", "push/subscribe", { subscription: sub.toJSON(), device: deviceName(), lang });
      if (!r.ok) {
        $("turn-on").hidden = false;
        return showState(errorText(r.data, r.status), "badline");
      }
    } catch (e) {
      if (e.message === "login") return;
      $("turn-on").hidden = false;
      return showState("offline", "badline");
    }
    showState("on", "okline");
    $("turn-on").hidden = true;
    $("tests").hidden = false;
    loadResults();
  }

  async function turnOn() {
    $("turn-on").disabled = true;
    try {
      // First thing after the touch: iPhones only ask then.
      const answer = await Notification.requestPermission();
      if (answer !== "granted") return refresh();
      showState("working");
      const ready = await navigator.serviceWorker.ready;
      sub = await ready.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(info.push_key) });
      await register();
    } catch (e) {
      showState("subscribe_failed", "badline", { e: e.name || e });
    } finally {
      $("turn-on").disabled = false;
    }
  }

  async function turnOff() {
    if (!sub) return;
    const endpoint = sub.endpoint;
    await sub.unsubscribe().catch(() => null);
    sub = null;
    await api("POST", "push/unsubscribe", { endpoint });
  }

  // ------------------------------------------------------------------ tests
  function drawDelays() {
    $("delays").replaceChildren(...DELAYS.map((s) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn ghost";
      b.textContent = t["d" + s];
      b.onclick = () => sendTest(s, b);
      return b;
    }));
  }

  async function sendTest(delay, button) {
    $("test-error").textContent = "";
    button.disabled = true;
    try {
      const r = await api("POST", "push/test", { endpoint: sub.endpoint, delay, lang });
      if (r.data.error === "gone") await refresh();
      else if (!r.ok) $("test-error").textContent = errorText(r.data, r.status);
      loadResults();
    } catch (e) {
      if (e.message !== "login") $("test-error").textContent = t.offline;
    } finally {
      button.disabled = false;
    }
  }

  // Refreshed while a test is on its way (and when the app comes back on screen).
  async function loadResults() {
    clearTimeout(poll);
    let r;
    try { r = await api("GET", "push/tests"); } catch (e) { return; }
    const items = r.ok && Array.isArray(r.data) ? r.data : [];
    $("results").replaceChildren(...items.map((x) => {
      const li = document.createElement("li");
      const when = document.createElement("span");
      when.textContent = new Date(x.at * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", second: "2-digit" })
        + (x.delay ? " (" + t["d" + x.delay].toLowerCase() + ")" : "");
      const what = document.createElement("span");
      what.textContent = x.took !== null ? fmt(t.took, { n: x.took }) : t[x.state] || x.state;
      what.className = x.took !== null ? "okline" : x.state === "waiting" || x.state === "sent" ? "warnline" : "badline";
      li.append(when, what);
      return li;
    }));
    if (!document.hidden && items.some((x) => x.took === null && (x.state === "waiting" || x.state === "sent"))) {
      poll = setTimeout(loadResults, 3000);
    }
  }

  // ------------------------------------------------------------------ start
  function startApp() {
    $("app").hidden = false;
    setLang(lang);
    loadTablet();
    refresh();
  }

  window.addEventListener("beforeinstallprompt", (e) => { // Android and desktop Chrome
    e.preventDefault();
    installPrompt = e;
    $("install").hidden = false;
  });

  async function init() {
    $("login").addEventListener("submit", submitLogin);
    $("logout").onclick = logout;
    if (location.hash === "#call") {
      called = true;
      history.replaceState(null, "", location.pathname + location.search); // not again when reopened
    }
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.addEventListener("message", (e) => { if (e.data === "call") showCall(); });
    }
    $("call-join").addEventListener("click", () => {
      called = false;
      $("call-box").hidden = true;
    });
    $("ring-on").onclick = () => ring(true);
    $("ring-off").onclick = () => ring(false);
    $("note-form").addEventListener("submit", (ev) => { ev.preventDefault(); saveNote($("note-input").value); });
    $("note-clear").onclick = () => saveNote("");
    $("note-input").addEventListener("input", () => {
      noteTouched = true;
      $("note-state").textContent = "";
      noteCount();
    });
    $("turn-on").onclick = turnOn;
    $("turn-off").onclick = async () => {
      await turnOff().catch(() => null);
      refresh();
    };
    $("install").onclick = async () => {
      $("install").hidden = true;
      if (installPrompt) await installPrompt.prompt();
      installPrompt = null;
    };
    document.addEventListener("visibilitychange", () => {
      if (document.hidden || $("app").hidden) return;
      loadTablet();
      if (!$("tests").hidden) loadResults();
    });
    langMenus();
    try {
      const r = await fetch("api/session", { credentials: "same-origin", cache: "no-store" });
      info = await r.json();
    } catch (e) {
      info = {};
    }
    let saved = null;
    try { saved = localStorage.getItem(LANG_KEY); } catch (e) { /* private mode */ }
    setLang(TEXTS[saved] ? saved : info.lang);
    if (IOS && !INSTALLED) $("install-wrap").hidden = false;
    else if (info.user) startApp();
    else showLogin();
  }

  init();
})();
