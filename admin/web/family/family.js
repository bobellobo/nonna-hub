// The family's app (admin/server.py, /family/): a web page the phone can install. One page per
// thing to do: call the tablet, change its message, send photos, and the settings (this phone's
// notifications: admin/alerts.py and admin/push.py send them, sw.js shows them).
(function () {
  "use strict";

  const TEXTS = {
    en: {
      brand_sub: "Family", menu: "Menu", nav_ring: "Call", nav_note: "Message", nav_photos: "Photos", nav_settings: "Settings",
      login_intro: "Log in with your username and password.",
      username: "Username", password: "Password", login: "Log in", logout: "Log out",
      invalid_auth: "Wrong username or password.",
      throttled: "Too many attempts. Try again in {s} seconds.",
      offline: "No answer from the server: check your connection and try again.", error: "Something went wrong ({e}).",

      ring_on: "Call", ring_again: "Call again", ring_off: "Stop", join_key: "Join", join: "Join the video call",
      ring_help: "The tablet rings for up to {min} min. Join the video call to talk as soon as {senior} answers.",
      ringing: "The tablet is ringing…", answered: "{senior} answered: join the call.", no_answer: "No answer",
      call_now: "{senior} is in the video call.", meet_off: "Video calls are turned off.",
      activity: "Recent activity", act_call: "{senior} called the family", act_call_to: "{senior} called {to}",
      act_ring: "{by} rang the tablet", act_ring_stopped: "{by} stopped the ringing", act_answered: "{senior} answered",
      act_no_answer: "No answer", act_note: "{by} changed the message",
      callout: "This phone doesn't ring yet when {senior} calls.",

      note_title: "Message on the tablet", note_help: "{senior} sees it on the home screen, within a minute.",
      note_save: "Show on the tablet", note_clear: "Remove the message", note_count: "{n} / {max}",
      note_saved: "Saved.", note_cleared: "Removed.", note_long: "The message is too long (255 characters at most).",

      photos_title: "Photos for {senior}", choose: "Send photos", recent: "On the tablet", none_yet: "No photos yet. Yours will be the first!",
      preparing: "Preparing…", sending: "Sending…", sent: "Sent",
      not_jpeg: "This photo can't be read on this phone. Try another one, or a screenshot of it.",
      too_big: "This photo is too large.", disk_full: "The server is full: tell the person who set up NonnaHub.",
      too_many: "There are too many photos: delete some old ones first.", photos_off: "Photos are turned off.",
      not_sent: "Not sent: check your connection and try again.",
      from_you: "From you", from: "From {name}", remove: "Delete", remove_confirm: "Delete this photo from {senior}'s tablet?",
      ago_now: "just now", ago_m: "{n} min ago", ago_h: "{n} h ago", ago_d: "{n} d ago",

      notif_title: "Notifications",
      turn_on: "Turn on notifications", turn_off: "Turn off on this phone", working: "One moment…",
      on: "✓ This phone gets {senior}'s calls.", off: "This phone doesn't get {senior}'s calls yet.",
      ios: "On an iPhone or iPad, notifications only work from the home screen:",
      ios_1: "Press the Share button (a square with an arrow pointing up). It may be behind the ••• button.",
      ios_2: "Choose “Add to Home Screen”, then “Add”. If there is an “Open as Web App” switch, leave it on.",
      ios_3: "Open NonnaHub from the home screen, log in, and turn on notifications.",
      denied: "This phone blocks NonnaHub's notifications. Allow them in the phone's settings (Notifications, then NonnaHub or your browser), then open this page again.",
      unsupported: "This browser can't receive notifications. On Android, use Chrome. On an iPhone, iOS 16.4 or later is needed.",
      subscribe_failed: "The phone could not turn on notifications ({e}). Check its connection and try again.",
      bad_subscription: "This browser's notification service isn't supported. Try Chrome or Safari.",
      test_title: "Send a test", test_help: "To try it on a sleeping phone, choose 30 minutes and lock it.",
      d0: "Now", d1800: "In 30 minutes", too_many_tests: "Several tests are already waiting.",
      waiting: "Planned", took: "Arrived in {n} s", sent_wait: "Sent, not arrived yet", gone: "This phone no longer accepts notifications",
      refused: "Refused by the notification service", unreachable: "Notification service unreachable",
      install_title: "App", install: "Install on this device", language: "Language", account: "Account", logged_as: "Logged in as {name}.",
      password_change: "Change my password", password_old: "Current password", password_new: "New password",
      password_help: "At least 8 characters, no spaces.",
      password_save: "Change", password_saved: "✓ Password changed. Your other devices must log in again.",
      password_wrong: "Wrong current password.", password_invalid: "The new password needs at least 8 characters and no spaces."
    },
    fr: {
      brand_sub: "Famille", menu: "Menu", nav_ring: "Appel", nav_note: "Message", nav_photos: "Photos", nav_settings: "Réglages",
      login_intro: "Connectez-vous avec votre nom d'utilisateur et votre mot de passe.",
      username: "Nom d'utilisateur", password: "Mot de passe", login: "Se connecter", logout: "Se déconnecter",
      invalid_auth: "Nom d'utilisateur ou mot de passe incorrect.",
      throttled: "Trop de tentatives. Réessayez dans {s} secondes.",
      offline: "Le serveur ne répond pas : vérifiez votre connexion et réessayez.", error: "Une erreur s'est produite ({e}).",

      ring_on: "Appeler", ring_again: "Rappeler", ring_off: "Arrêter", join_key: "Rejoindre", join: "Rejoindre l'appel vidéo",
      ring_help: "La tablette sonne pendant {min} min au plus. Rejoignez l'appel vidéo pour parler dès que {senior} répond.",
      ringing: "La tablette sonne…", answered: "{senior} a répondu : rejoignez l'appel.", no_answer: "Pas de réponse",
      call_now: "{senior} est dans l'appel vidéo.", meet_off: "Les appels vidéo sont désactivés.",
      activity: "Activité récente", act_call: "{senior} a appelé la famille", act_call_to: "{senior} a appelé {to}",
      act_ring: "{by} a fait sonner la tablette", act_ring_stopped: "{by} a arrêté la sonnerie", act_answered: "{senior} a répondu",
      act_no_answer: "Pas de réponse", act_note: "{by} a changé le message",
      callout: "Ce téléphone ne sonne pas encore quand {senior} appelle.",

      note_title: "Message sur la tablette", note_help: "{senior} le voit sur l'écran d'accueil, d'ici une minute.",
      note_save: "Afficher sur la tablette", note_clear: "Retirer le message", note_count: "{n} / {max}",
      note_saved: "Enregistré.", note_cleared: "Retiré.", note_long: "Le message est trop long (255 caractères au plus).",

      photos_title: "Photos pour {senior}", choose: "Envoyer des photos", recent: "Sur la tablette", none_yet: "Pas encore de photos. La vôtre sera la première !",
      preparing: "Préparation…", sending: "Envoi…", sent: "Envoyée",
      not_jpeg: "Cette photo ne peut pas être lue sur ce téléphone. Essayez-en une autre, ou une capture d'écran.",
      too_big: "Cette photo est trop grande.", disk_full: "Le serveur est plein : prévenez la personne qui a installé NonnaHub.",
      too_many: "Il y a trop de photos : supprimez-en d'anciennes d'abord.", photos_off: "Les photos sont désactivées.",
      not_sent: "Non envoyée : vérifiez votre connexion et réessayez.",
      from_you: "De vous", from: "De {name}", remove: "Supprimer", remove_confirm: "Supprimer cette photo de la tablette de {senior} ?",
      ago_now: "à l'instant", ago_m: "il y a {n} min", ago_h: "il y a {n} h", ago_d: "il y a {n} j",

      notif_title: "Notifications",
      turn_on: "Activer les notifications", turn_off: "Désactiver sur ce téléphone", working: "Un instant…",
      on: "✓ Ce téléphone reçoit les appels de {senior}.", off: "Ce téléphone ne reçoit pas encore les appels de {senior}.",
      ios: "Sur iPhone et iPad, les notifications ne marchent que depuis l'écran d'accueil :",
      ios_1: "Touchez le bouton Partager (un carré avec une flèche vers le haut). Il peut être derrière le bouton •••.",
      ios_2: "Choisissez « Sur l'écran d'accueil », puis « Ajouter ». S'il y a un réglage « Ouvrir comme app web », laissez-le activé.",
      ios_3: "Ouvrez NonnaHub depuis l'écran d'accueil, connectez-vous et activez les notifications.",
      denied: "Ce téléphone bloque les notifications de NonnaHub. Autorisez-les dans les réglages du téléphone (Notifications, puis NonnaHub ou votre navigateur), puis rouvrez cette page.",
      unsupported: "Ce navigateur ne peut pas recevoir de notifications. Sur Android, utilisez Chrome. Sur iPhone, il faut iOS 16.4 ou plus récent.",
      subscribe_failed: "Le téléphone n'a pas pu activer les notifications ({e}). Vérifiez sa connexion et réessayez.",
      bad_subscription: "Le service de notifications de ce navigateur n'est pas pris en charge. Essayez Chrome ou Safari.",
      test_title: "Envoyer un test", test_help: "Pour essayer sur un téléphone en veille, choisissez 30 minutes et verrouillez-le.",
      d0: "Maintenant", d1800: "Dans 30 minutes", too_many_tests: "Plusieurs tests sont déjà en attente.",
      waiting: "Prévu", took: "Arrivé en {n} s", sent_wait: "Envoyé, pas encore arrivé", gone: "Ce téléphone n'accepte plus les notifications",
      refused: "Refusé par le service de notifications", unreachable: "Service de notifications injoignable",
      install_title: "Application", install: "Installer sur cet appareil", language: "Langue", account: "Compte", logged_as: "Connecté : {name}.",
      password_change: "Changer mon mot de passe", password_old: "Mot de passe actuel", password_new: "Nouveau mot de passe",
      password_help: "Au moins 8 caractères, sans espace.",
      password_save: "Changer", password_saved: "✓ Mot de passe changé. Vos autres appareils devront se reconnecter.",
      password_wrong: "Mot de passe actuel incorrect.", password_invalid: "Le nouveau mot de passe doit avoir au moins 8 caractères, sans espace."
    }
  };
  const LANG_NAMES = { en: "English", fr: "Français" };
  const LANG_KEY = "nonnahub_send_lang"; // this browser's choice; the setup language otherwise
  const DELAYS = [0, 1800]; // among push.py's Tests.DELAYS
  const PAGES = ["ring", "note", "photos", "settings"];

  const $ = (id) => document.getElementById(id);
  let t = TEXTS.en, lang = "en";
  let info = {};
  let page = "";
  let worker = null;  // the service worker's registration
  let sub = null;     // this phone's push subscription
  let notif = ["", {}]; // this phone's notifications: text key and its values
  let installPrompt = null;
  let poll = null;
  let tablet = null;       // the last answer of api/tablet
  let tabletPoll = null;
  let tabletTurn = 0;      // an answer asked for before the last ring or note change is ignored
  let ringState = "";      // "", "ringing", "answered", "no_answer" or "call_now" (opened from a call's notification)
  let ringSince = 0;       // when it started ringing (ms)
  let ringTimer = null;    // shows for how long
  let settleUntil = 0;     // a ring just ended: the tablet may still have answered it (ms)
  let noteTouched = false; // being written: a refresh must not replace it

  const IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1); // iPads say they are Macs
  const INSTALLED = navigator.standalone === true || window.matchMedia("(display-mode: standalone)").matches;

  function fmt(s, vals) {
    const all = Object.assign({ senior: info.senior || "Nonna" }, vals);
    return String(s).replace(/\{(\w+)\}/g, (m, k) => (k in all ? all[k] : m));
  }

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function button(cls, text, onclick) {
    const b = el("button", cls, text);
    b.type = "button";
    b.onclick = () => onclick(b);
    return b;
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
    if (status >= 502) return t.offline; // the server is restarting
    const code = (data && data.error) || "HTTP " + status;
    return t[code] ? fmt(t[code]) : fmt(t.error, { e: code });
  }

  // ------------------------------------------------------------------ language
  function setLang(code) {
    lang = TEXTS[code] ? code : "en";
    t = TEXTS[lang];
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = fmt(t[e.dataset.t] || ""); });
    document.querySelectorAll("[data-t-label]").forEach((e) => { e.setAttribute("aria-label", t[e.dataset.tLabel]); });
    document.querySelectorAll(".lang-select").forEach((s) => { s.value = lang; });
    $("who").textContent = info.user ? fmt(t.logged_as, { name: info.user }) : "";
    ["ring-error", "note-state", "photos-error", "test-error", "password-state"].forEach((id) => { $(id).textContent = ""; });
    drawNotif();
    drawDelays();
    drawTablet();
  }

  function langMenus() {
    document.querySelectorAll(".lang-select").forEach((sel) => {
      Object.entries(LANG_NAMES).forEach(([code, name]) => {
        const o = el("option", "", name);
        o.value = code;
        o.lang = code;
        sel.append(o);
      });
      sel.onchange = () => {
        try { localStorage.setItem(LANG_KEY, sel.value); } catch (e) { /* this visit only */ }
        setLang(sel.value);
        if (sub && info.user) register(); // its notifications change language too
      };
    });
  }

  // ------------------------------------------------------------------ login
  function showLogin() {
    clearTimeout(poll);
    clearTimeout(tabletPoll);
    clearInterval(ringTimer);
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
        username: $("lg-user").value, password: $("lg-pass").value
      });
      if (r.ok) {
        info.user = r.data.user;
        $("lg-pass").value = "";
        $("login-wrap").hidden = true;
        startApp();
        return;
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

  // ------------------------------------------------------------------ pages (the menu's links: #ring…)
  const usable = (name) => (name === "ring" ? info.meet !== false : name === "photos" ? info.photos !== false : true);

  function showPage() {
    const asked = location.hash.slice(1);
    if (asked === "call") { // a call's notification (sw.js); not again when reopened
      ringState = "call_now";
      history.replaceState(null, "", "#ring");
    }
    const wanted = asked === "call" ? "ring" : asked;
    const next = PAGES.includes(wanted) && usable(wanted) ? wanted : PAGES.find(usable);
    if (next !== page) window.scrollTo(0, 0);
    page = next;
    PAGES.forEach((p) => {
      $("page-" + p).hidden = p !== page;
      const link = document.querySelector('.navitem[href="#' + p + '"]');
      link.parentElement.hidden = !usable(p);
      if (p === page) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
    drawTablet();
    if (page === "photos") loadPhotos();
    if (page === "settings") loadResults();
  }

  // ------------------------------------------------------------------ the tablet: ringing and message
  const oneLine = (s) => s.split(/\s+/).filter(Boolean).join(" "); // as the server keeps it

  function drawNote() {
    const box = $("note-input");
    const known = !!tablet;
    box.disabled = !known;
    if (known) {
      box.maxLength = tablet.note_max;
      if (!noteTouched) box.value = tablet.note;
    }
    $("note-count").textContent = fmt(t.note_count, { n: box.value.length, max: box.maxLength });
    $("note-save").disabled = !known || oneLine(box.value) === tablet.note;
    $("note-clear").hidden = !(known && tablet.note);
    $("note-clear").disabled = false;
  }

  function drawTablet() {
    drawNote();
    const ringing = !!tablet && tablet.ringing;
    const joining = ["ringing", "answered", "call_now"].includes(ringState); // joining is then the thing to do
    const link = (tablet && tablet.meet_url) || "";
    const name = fmt("{senior}");
    $("call").dataset.state = ringState;
    $("call-face").textContent = Array.from(name)[0].toUpperCase();
    $("call-name").textContent = name;
    $("ring-state").textContent = ringState ? fmt(t[ringState]) : "";
    $("ring-help").textContent = tablet && !["answered", "call_now"].includes(ringState) ? fmt(t.ring_help, { min: tablet.ring_minutes }) : "";
    $("ring-on").hidden = ringing;
    $("ring-on").disabled = !tablet;
    $("ring-on").className = "key " + (joining ? "again" : "go");
    $("ring-on-text").textContent = ringState ? t.ring_again : t.ring_on;
    $("ring-off").hidden = !ringing;
    $("ring-off").disabled = false;
    [["join", joining], ["join-quiet", !joining]].forEach(([id, shown]) => {
      $(id).hidden = !(link && shown);
      if (link) $(id).href = link;
    });
    clearInterval(ringTimer);
    ringTimer = ringing ? setInterval(drawRingTime, 1000) : null;
    drawRingTime();
    drawActivity();
  }

  function drawRingTime() {
    const s = Math.max(0, Math.floor((Date.now() - ringSince) / 1000));
    $("ring-time").textContent = ringTimer ? Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") : "";
  }

  // Calls, rings and messages, newest first.
  function drawActivity() {
    const items = (tablet && tablet.activity) || [];
    $("activity-title").hidden = !items.length;
    $("activity").replaceChildren(...items.map((x) => {
      const text = t["act_" + x.kind + (x.kind === "call" && x.to ? "_to" : "")];
      const li = el("li");
      li.append(el("span", "", text ? fmt(text, { by: x.by, to: x.to }) : x.kind), el("span", "muted", ago(x.at)));
      return li;
    }));
  }

  // How the last ring ended, from the recent activity. "No answer" is only recorded there a few
  // seconds after the ring: until then, a ring that is over counts as not answered.
  function ringOutcome() {
    const last = (tablet.activity || []).find((x) => ["ring", "ring_stopped", "answered", "no_answer"].includes(x.kind));
    return last && last.kind === "answered" ? "answered" : last && last.kind === "ring_stopped" ? "" : "no_answer";
  }

  function setRinging(value, byMe) {
    if (value) {
      if (ringState !== "ringing") {
        const last = byMe ? null : (tablet.activity || []).find((x) => x.kind === "ring");
        ringSince = last ? last.at * 1000 : Date.now();
      }
      ringState = "ringing";
    } else if (byMe) ringState = "";
    else if (ringState === "ringing") {
      ringState = ringOutcome();
      settleUntil = Date.now() + 15000;
    } else if (ringState === "no_answer" && ringOutcome() === "answered") ringState = "answered"; // just in time
    tablet.ringing = value;
  }

  // Again every 3 seconds while it rings and just after, 20 otherwise (someone else may ring it), never in the background.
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
      } else error = errorText(r.data, r.status);
    } catch (e) {
      if (e.message === "login" || turn !== tabletTurn) return;
      error = t.offline;
    }
    drawTablet();
    $("ring-error").textContent = error;
    if (error) showNoteState(error, false);
    else if ($("note-state").classList.contains("badline")) showNoteState("", true);
    if (!document.hidden) tabletPoll = setTimeout(loadTablet, (tablet && tablet.ringing) || Date.now() < settleUntil ? 3000 : 20000);
  }

  function showNoteState(text, ok) {
    $("note-state").textContent = text;
    $("note-state").className = "state " + (ok ? "okline" : "badline");
  }

  // Sends a change to the tablet. Returns the error to show, "" when done, null when logged out.
  async function change(path, body, done) {
    tabletTurn++;
    let error = "";
    try {
      const r = await api("POST", path, body);
      if (r.ok) done(r.data);
      else error = errorText(r.data, r.status);
    } catch (e) {
      if (e.message === "login") return null;
      error = t.offline;
    }
    tabletTurn++;
    drawTablet();
    clearTimeout(tabletPoll);
    tabletPoll = setTimeout(loadTablet, 3000);
    return error;
  }

  async function ring(on) {
    $("ring-error").textContent = "";
    $("ring-on").disabled = $("ring-off").disabled = true;
    const error = await change("tablet/ring", { on }, (d) => setRinging(d.ringing, true));
    if (error) $("ring-error").textContent = error;
  }

  async function saveNote(text) {
    showNoteState("", true);
    $("note-input").disabled = $("note-save").disabled = $("note-clear").disabled = true;
    const error = await change("tablet/note", { note: text }, (d) => {
      noteTouched = false;
      tablet.note = d.note;
    });
    if (error !== null) showNoteState(error || (tablet.note ? t.note_saved : t.note_cleared), !error);
  }

  // ------------------------------------------------------------------ photos
  function ago(at) {
    const s = Math.max(0, Date.now() / 1000 - at);
    if (s < 60) return t.ago_now;
    if (s < 3600) return fmt(t.ago_m, { n: Math.round(s / 60) });
    if (s < 86400) return fmt(t.ago_h, { n: Math.round(s / 3600) });
    return fmt(t.ago_d, { n: Math.round(s / 86400) });
  }

  async function sendPhotos(files) {
    const rows = Array.from(files).map((file) => {
      const img = el("img");
      img.alt = "";
      const what = el("span", "what", t.preparing), li = el("li");
      li.append(img, what);
      return { file, img, li, say: (text, cls) => { what.textContent = text; what.className = "what " + (cls || ""); } };
    });
    $("queue").replaceChildren(...rows.map((r) => r.li));
    $("files").disabled = true;
    let sent = 0;
    for (const row of rows) {
      let ready;
      try {
        ready = await window.preparePhoto(row.file);
      } catch (e) {
        row.say(t.not_jpeg, "badline");
        continue;
      }
      row.img.src = ready.preview;
      row.say(t.sending);
      try {
        const r = await api("POST", "photos", { photo: ready.photo, thumb: ready.thumb });
        if (r.ok) sent++;
        row.say(r.ok ? t.sent : errorText(r.data, r.status), r.ok ? "okline" : "badline");
      } catch (e) {
        if (e.message === "login") break;
        row.say(t.not_sent, "badline");
      }
    }
    $("files").disabled = false;
    $("files").value = "";
    if (sent) loadPhotos();
  }

  function photoCard(p) {
    const li = el("li"), img = el("img"), meta = el("div", "meta");
    img.alt = "";
    img.loading = "lazy";
    img.src = "api/photos/" + encodeURIComponent(p.id) + "/thumb";
    meta.append(el("strong", "", p.mine ? t.from_you : fmt(t.from, { name: p.name })), el("span", "muted", ago(p.at)));
    if (p.mine) meta.append(button("btn danger small", t.remove, async (b) => {
      if (!confirm(fmt(t.remove_confirm))) return;
      b.disabled = true;
      $("photos-error").textContent = "";
      try {
        const r = await api("POST", "photos/" + encodeURIComponent(p.id) + "/delete", {});
        if (r.ok || r.status === 404) return loadPhotos(); // 404: already gone
        $("photos-error").textContent = errorText(r.data, r.status);
      } catch (e) {
        if (e.message !== "login") $("photos-error").textContent = t.offline;
      }
      b.disabled = false;
    }));
    li.append(img, meta);
    return li;
  }

  async function loadPhotos() {
    let error = "";
    try {
      const r = await api("GET", "photos");
      if (r.ok) {
        $("grid").replaceChildren(...r.data.map(photoCard));
        $("photos-empty").hidden = r.data.length > 0;
      } else error = errorText(r.data, r.status);
    } catch (e) {
      if (e.message === "login") return;
      error = t.offline;
    }
    $("photos-error").textContent = error;
  }

  // ------------------------------------------------------------------ notifications
  function setNotif(key, vals) {
    notif = [key, vals || {}];
    drawNotif();
  }

  function drawNotif() {
    const [key, vals] = notif;
    $("notif-state").textContent = key ? fmt(t[key] || key, vals) : "";
    $("notif-state").className = "state " + (key === "on" ? "okline" : ["", "off", "ios", "working", "unsupported"].includes(key) ? "" : "badline");
    $("ios-steps").hidden = key !== "ios";
    $("notif-on").hidden = key !== "on";
    // Not when this browser simply can't (a computer, for example), nor while it isn't known yet.
    const todo = !["", "on", "working", "unsupported"].includes(key);
    $("turn-on").hidden = !todo || key === "ios" || key === "denied";
    $("callout").hidden = !todo;
    document.querySelector('.navitem[href="#settings"]').classList.toggle("todo", todo);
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
    if (IOS && !INSTALLED) return setNotif("ios");
    if (!supported || !info.push_key) return setNotif("unsupported");
    if (Notification.permission === "denied") return setNotif("denied");
    try {
      worker = await navigator.serviceWorker.register("sw.js");
      sub = Notification.permission === "granted" ? await worker.pushManager.getSubscription() : null;
      if (sub && !sameKey(sub)) {
        await sub.unsubscribe();
        sub = null;
      }
    } catch (e) {
      return setNotif("subscribe_failed", { e: e.name || e });
    }
    if (sub) return register(); // tell the server again: it may have lost this phone
    setNotif("off");
  }

  async function register() {
    try {
      const r = await api("POST", "push/subscribe", { subscription: sub.toJSON(), device: deviceName(), lang });
      if (!r.ok) return setNotif(r.data.error === "bad_subscription" ? "bad_subscription" : errorText(r.data, r.status));
    } catch (e) {
      if (e.message !== "login") setNotif("offline");
      return;
    }
    setNotif("on");
    if (page === "settings") loadResults();
  }

  async function turnOn() {
    if (IOS && !INSTALLED || Notification.permission === "denied") { // explained there
      location.hash = "#settings";
      return;
    }
    try {
      // First thing after the touch: iPhones only ask then.
      const answer = await Notification.requestPermission();
      if (answer !== "granted") return refresh();
      setNotif("working");
      const ready = await navigator.serviceWorker.ready;
      sub = await ready.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(info.push_key) });
      await register();
    } catch (e) {
      setNotif("subscribe_failed", { e: e.name || e });
    }
  }

  async function turnOff() {
    if (!sub) return;
    const endpoint = sub.endpoint;
    await sub.unsubscribe().catch(() => null);
    sub = null;
    await api("POST", "push/unsubscribe", { endpoint });
  }

  // ------------------------------------------------------------------ own password
  async function sendPassword(body, done) {
    const line = $("password-state");
    line.textContent = "";
    let error = "";
    try {
      const r = await api("POST", "password", body);
      if (!r.ok) error = r.data.error === "throttled" ? fmt(t.throttled, { s: r.data.wait }) : errorText(r.data, r.status);
    } catch (e) {
      if (e.message === "login") return false;
      error = t.offline;
    }
    line.className = "state " + (error ? "badline" : "okline");
    line.textContent = error || done;
    return !error;
  }

  async function changePassword(ev) {
    ev.preventDefault();
    $("pw-save").disabled = true;
    if (await sendPassword({ password: $("pw-old").value, new: $("pw-new").value }, t.password_saved)) {
      $("pw-old").value = $("pw-new").value = "";
      $("password-box").open = false;
      if (sub) register(); // the server forgot this account's phones: only this one comes back
    }
    $("pw-save").disabled = false;
  }

  // ------------------------------------------------------------------ test notifications
  function drawDelays() {
    $("delays").replaceChildren(...DELAYS.map((s) => button("btn ghost", t["d" + s], (b) => sendTest(s, b))));
  }

  async function sendTest(delay, b) {
    $("test-error").textContent = "";
    if (!sub) return refresh();
    b.disabled = true;
    try {
      const r = await api("POST", "push/test", { endpoint: sub.endpoint, delay, lang });
      if (r.data.error === "gone") await refresh();
      else if (!r.ok) $("test-error").textContent = r.data.error === "too_many" ? t.too_many_tests : errorText(r.data, r.status);
      loadResults();
    } catch (e) {
      if (e.message !== "login") $("test-error").textContent = t.offline;
    } finally {
      b.disabled = false;
    }
  }

  // Refreshed while a test is on its way (and when the app comes back on screen).
  async function loadResults() {
    clearTimeout(poll);
    if (notif[0] !== "on") return;
    let r;
    try { r = await api("GET", "push/tests"); } catch (e) { return; }
    const items = r.ok && Array.isArray(r.data) ? r.data : [];
    const coming = (x) => x.took === null && (x.state === "waiting" || x.state === "sent");
    $("results").replaceChildren(...items.map((x) => {
      const li = el("li");
      li.append(el("span", "", new Date(x.at * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" })),
        x.took !== null ? el("span", "okline", fmt(t.took, { n: x.took }))
          : el("span", coming(x) ? "warnline" : "badline", x.state === "sent" ? t.sent_wait : t[x.state] || x.state));
      return li;
    }));
    if (!document.hidden && page === "settings" && items.some(coming)) poll = setTimeout(loadResults, 3000);
  }

  // ------------------------------------------------------------------ start
  function startApp() {
    $("app").hidden = false;
    page = "";
    setLang(lang);
    showPage();
    loadTablet();
    refresh();
  }

  window.addEventListener("beforeinstallprompt", (e) => { // Android and desktop Chrome
    e.preventDefault();
    installPrompt = e;
    $("install-box").hidden = false;
  });

  function listen() {
    $("login").addEventListener("submit", submitLogin);
    $("logout").onclick = logout;
    window.addEventListener("hashchange", () => { if (!$("app").hidden) showPage(); });
    if ("serviceWorker" in navigator) { // a notification tapped while the app is open (sw.js)
      navigator.serviceWorker.addEventListener("message", (e) => {
        if (e.data === "call" || e.data === "ring") location.hash = "#" + e.data;
      });
    }
    $("ring-on").onclick = () => ring(true);
    $("ring-off").onclick = () => ring(false);
    ["join", "join-quiet"].forEach((id) => $(id).addEventListener("click", () => {
      if (ringState === "ringing") return; // still ringing: keep following it
      ringState = "";
      setTimeout(drawTablet, 0); // once the link has opened
    }));
    $("note-form").addEventListener("submit", (ev) => { ev.preventDefault(); saveNote($("note-input").value); });
    $("note-clear").onclick = () => saveNote("");
    $("note-input").addEventListener("input", () => {
      noteTouched = true;
      showNoteState("", true);
      drawNote();
    });
    $("files").onchange = (ev) => { if (ev.target.files.length) sendPhotos(ev.target.files); };
    $("callout-on").onclick = turnOn;
    $("turn-on").onclick = turnOn;
    $("password-form").addEventListener("submit", changePassword);
    $("turn-off").onclick = async () => {
      await turnOff().catch(() => null);
      refresh();
    };
    $("install").onclick = async () => {
      $("install-box").hidden = true;
      if (installPrompt) await installPrompt.prompt();
      installPrompt = null;
    };
    document.addEventListener("visibilitychange", () => {
      if (document.hidden || $("app").hidden) return;
      loadTablet();
      if (page === "settings") loadResults();
    });
  }

  async function init() {
    listen();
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
    if (info.user) startApp();
    else showLogin();
  }

  init();
})();
