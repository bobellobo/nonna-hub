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

      ring_on: "Call {senior}", ring_retry: "Call {senior} again", ring_off: "Stop", join_key: "Join", join: "Join the video call",
      ring_help: "The tablet rings for up to {min} min. The video call opens here, and {senior} appears after answering.",
      ringing: "The tablet is ringing…", answered: "{senior} answered: join the call.", no_answer: "No answer",
      call_now: "{senior} is in the video call.", meet_off: "Video calls are turned off.",
      call_connecting: "Connecting…", call_allow: "If your browser asks, allow the camera and the microphone.", hang_up: "Hang up",
      call_starting: "Calling {senior}…", call_coming: "{senior} is joining…", call_alone: "Nobody else is in the call yet.",
      call_left: "The others have left. The call will end by itself.", call_failed: "The video call didn't open. Check your connection and try again.",
      call_tab: "Trouble with the video call? Open it in a separate page.",
      activity: "Recent activity", act_call: "{senior} called the family", act_call_to: "{senior} called {to}",
      act_ring: "{by} rang the tablet", act_ring_stopped: "{by} stopped the ringing", act_answered: "{senior} answered",
      act_no_answer: "No answer", act_note: "{by} changed the message",
      act_note_text: "Note from {by}: “{text}”", act_note_removed: "{by} removed the message",
      act_note_seen: "{senior} has seen the message", act_note_seen_to: "{senior} has seen {to}'s note",
      act_call_answered: "{by} answered {senior}", act_call_missed: "Nobody answered {senior}",
      act_call_declined: "Nobody could answer {senior}", act_call_declined_by: "{by} couldn't answer {senior}",
      callout: "This phone doesn't ring yet when {senior} calls.",
      in_call: "{senior} is calling you", in_call_all: "{senior} is calling the family", answer: "Answer", decline: "Decline",
      call_over: "The call is over: {senior} is no longer waiting.",
      tone_title: "Make it ring like a call",
      tone_android: "The phone plays its usual notification sound, again and again. With a ringtone instead, it sounds like a real call. The names vary from one phone to another.",
      tone_android_steps: ["Install NonnaHub on the home screen first, if it isn't.",
        "Open the phone's settings, then Apps, NonnaHub (or your browser), Notifications.",
        "Open the category in the list, then Sound, and choose a long ringtone.",
        "To hear it in Do Not Disturb too, allow it there (“Override Do Not Disturb”).",
        "Under Battery, choose “Unrestricted”, so that calls arrive without delay."],
      tone_ios: "An iPhone plays its usual notification sound, again and again: it can't be changed. To be sure to hear it:",
      tone_ios_steps: ["In Settings, Notifications, NonnaHub: turn on Sounds and Lock Screen, and choose persistent banners.",
        "In Settings, Focus: add NonnaHub to the apps allowed in each mode you use.",
        "Leave the phone out of silent mode when you expect a call."],

      note_title: "Message on the tablet", note_help: "{senior} sees it on the home screen with your name, within a minute.",
      note_save: "Show on the tablet", note_clear: "Remove the message", note_count: "{n} / {max}",
      note_saved: "Saved.", note_cleared: "Removed.", note_long: "The message is too long (255 characters at most).",
      note_seen: "✓ {senior} has seen this message ({ago}).", note_unseen: "{senior} hasn't pressed OK on this message yet.",
      note_by: "Note from {by}", note_by_you: "Note from you", note_none: "There is no message on the tablet right now.",
      note_write: "Write a new message", note_edit: "Change your message",

      photos_title: "Photos for {senior}", choose: "Send photos", recent: "On the tablet", none_yet: "No photos yet. Yours will be the first!",
      not_jpeg: "This photo can't be read on this phone. Try another one, or a screenshot of it.",
      too_big: "This photo is too large.", disk_full: "The server is full: tell the person who set up NonnaHub.",
      too_many: "There are too many photos: delete some old ones first.", photos_off: "Photos are turned off.",
      not_sent: "check your connection and try again.",
      pick_help: "Many photos? Choose about 20 at a time. Once you confirm, an iPhone needs a few seconds per photo before it closes its photo list. You can add more while the first ones are being sent.",
      pick_wait: "Waiting for the photos from your phone… With many, it can take a minute or two.",
      up_now: "Sending photo {i} of {n}…", up_sent: { one: "✓ {n} photo sent.", other: "✓ {n} photos sent." },
      up_failed: { one: "{n} photo not sent: {why}", other: "{n} photos not sent: {why}" }, retry: "Try again",
      photo_note: { one: "Add a note to this photo? {senior} sees it instead of your name.",
        other: "Add a note to these {n} photos? {senior} sees it instead of your name." },
      photo_note_save: "Save the note", photo_note_long: "The note is too long (140 characters at most).",
      photo_gone: "This photo is no longer on the tablet.",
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
      install_title: "App", install: "Install on this device", language: "Language", theme: "Theme", theme_system: "Same as this device", theme_light: "Light", theme_dark: "Dark", account: "Account", logged_as: "Logged in as {name}.",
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

      ring_on: "Appeler {senior}", ring_retry: "Rappeler {senior}", ring_off: "Arrêter", join_key: "Rejoindre", join: "Rejoindre l'appel vidéo",
      ring_help: "La tablette sonne pendant {min} min au plus. L'appel vidéo s'ouvre ici, et {senior} y apparaît après avoir répondu.",
      ringing: "La tablette sonne…", answered: "{senior} a répondu : rejoignez l'appel.", no_answer: "Pas de réponse",
      call_now: "{senior} est dans l'appel vidéo.", meet_off: "Les appels vidéo sont désactivés.",
      call_connecting: "Connexion…", call_allow: "Si votre navigateur le demande, autorisez la caméra et le micro.", hang_up: "Raccrocher",
      call_starting: "Appel de {senior}…", call_coming: "{senior} arrive…", call_alone: "Personne d'autre n'est encore dans l'appel.",
      call_left: "Les autres sont partis. L'appel va se terminer tout seul.", call_failed: "L'appel vidéo ne s'est pas ouvert. Vérifiez votre connexion et réessayez.",
      call_tab: "Un problème avec l'appel vidéo ? Ouvrez-le dans une page à part.",
      activity: "Activité récente", act_call: "{senior} a appelé la famille", act_call_to: "{senior} a appelé {to}",
      act_ring: "{by} a fait sonner la tablette", act_ring_stopped: "{by} a arrêté la sonnerie", act_answered: "{senior} a répondu",
      act_no_answer: "Pas de réponse", act_note: "{by} a changé le message",
      act_note_text: "Mot de {by} : « {text} »", act_note_removed: "{by} a retiré le message",
      act_note_seen: "{senior} a vu le message", act_note_seen_to: "{senior} a vu le mot de {to}",
      act_call_answered: "{by} a répondu à {senior}", act_call_missed: "Personne n'a répondu à {senior}",
      act_call_declined: "Personne ne pouvait répondre à {senior}", act_call_declined_by: "{by} ne pouvait pas répondre à {senior}",
      callout: "Ce téléphone ne sonne pas encore quand {senior} appelle.",
      in_call: "{senior} vous appelle", in_call_all: "{senior} appelle la famille", answer: "Répondre", decline: "Refuser",
      call_over: "L'appel est terminé : {senior} n'attend plus.",
      tone_title: "Sonner comme un vrai appel",
      tone_android: "Le téléphone joue son bruit de notification habituel, plusieurs fois de suite. Avec une sonnerie à la place, on croirait un vrai appel. Les noms varient d'un téléphone à l'autre.",
      tone_android_steps: ["Installez d'abord NonnaHub sur l'écran d'accueil, si ce n'est pas fait.",
        "Ouvrez les paramètres du téléphone, puis Applications, NonnaHub (ou votre navigateur), Notifications.",
        "Ouvrez la catégorie de la liste, puis Son, et choisissez une sonnerie longue.",
        "Pour l'entendre aussi en mode Ne pas déranger, autorisez-la à cet endroit (« Ignorer Ne pas déranger »).",
        "Dans Batterie, choisissez « Sans restriction », pour que les appels arrivent sans retard."],
      tone_ios: "Un iPhone joue son bruit de notification habituel, plusieurs fois de suite : on ne peut pas le changer. Pour être sûr de l'entendre :",
      tone_ios_steps: ["Dans Réglages, Notifications, NonnaHub : activez Sons et Écran verrouillé, et choisissez les bannières persistantes.",
        "Dans Réglages, Concentration : ajoutez NonnaHub aux apps autorisées dans chaque mode que vous utilisez.",
        "Ne laissez pas le téléphone en silencieux quand vous attendez un appel."],

      note_title: "Message sur la tablette", note_help: "{senior} le voit sur l'écran d'accueil avec votre nom, d'ici une minute.",
      note_save: "Afficher sur la tablette", note_clear: "Retirer le message", note_count: "{n} / {max}",
      note_saved: "Enregistré.", note_cleared: "Retiré.", note_long: "Le message est trop long (255 caractères au plus).",
      note_seen: "✓ {senior} a vu ce message ({ago}).", note_unseen: "{senior} n'a pas encore appuyé sur OK pour ce message.",
      note_by: "Mot de {by}", note_by_you: "Votre mot", note_none: "Il n'y a pas de message sur la tablette en ce moment.",
      note_write: "Écrire un nouveau message", note_edit: "Modifier votre message",

      photos_title: "Photos pour {senior}", choose: "Envoyer des photos", recent: "Sur la tablette", none_yet: "Pas encore de photos. La vôtre sera la première !",
      not_jpeg: "Cette photo ne peut pas être lue sur ce téléphone. Essayez-en une autre, ou une capture d'écran.",
      too_big: "Cette photo est trop grande.", disk_full: "Le serveur est plein : prévenez la personne qui a installé NonnaHub.",
      too_many: "Il y a trop de photos : supprimez-en d'anciennes d'abord.", photos_off: "Les photos sont désactivées.",
      not_sent: "vérifiez votre connexion et réessayez.",
      pick_help: "Beaucoup de photos ? Choisissez-en une vingtaine à la fois. Une fois votre choix validé, un iPhone a besoin de quelques secondes par photo avant de refermer sa liste. Vous pouvez en ajouter pendant l'envoi des premières.",
      pick_wait: "En attente des photos de votre téléphone… S'il y en a beaucoup, cela peut prendre une minute ou deux.",
      up_now: "Envoi de la photo {i} sur {n}…", up_sent: { one: "✓ {n} photo envoyée.", other: "✓ {n} photos envoyées." },
      up_failed: { one: "{n} photo non envoyée : {why}", other: "{n} photos non envoyées : {why}" }, retry: "Réessayer",
      photo_note: { one: "Ajouter un mot à cette photo ? {senior} le voit à la place de votre nom.",
        other: "Ajouter un mot à ces {n} photos ? {senior} le voit à la place de votre nom." },
      photo_note_save: "Enregistrer le mot", photo_note_long: "Le mot est trop long (140 caractères au plus).",
      photo_gone: "Cette photo n'est plus sur la tablette.",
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
      install_title: "Application", install: "Installer sur cet appareil", language: "Langue", theme: "Thème", theme_system: "Comme cet appareil", theme_light: "Clair", theme_dark: "Sombre", account: "Compte", logged_as: "Connecté : {name}.",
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
  let incoming = "";       // the tablet's call shown over the page (its ID)
  let handled = "";        // the last one answered or declined here: not shown again
  let ringtone = null;     // the sound of that screen
  let call = null;         // the video call on screen: {run, others, left, ring}, ring: "asked", then "on" when this page rang the tablet for it
  let callError = "";      // why it didn't open, until the next try
  let callWanted = false;  // to open once api/tablet has given its address
  let upload = null;       // the photos being sent, or how it went: {files, done, sent, ids, failed: [{file, why}], running}
  let noteTouched = false; // being written: a refresh must not replace it

  const IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1); // iPads say they are Macs
  const INSTALLED = navigator.standalone === true || window.matchMedia("(display-mode: standalone)").matches;

  function fmt(s, vals) {
    const all = Object.assign({ senior: info.senior || "Nonna" }, vals);
    return String(s).replace(/\{(\w+)\}/g, (m, k) => (k in all ? all[k] : m));
  }

  function plural(key, n, vals) {
    let form = n === 1 ? "one" : "other";
    try { form = new Intl.PluralRules(lang).select(n); } catch (e) { /* old browser */ }
    return fmt(t[key][form] || t[key].other, Object.assign({ n }, vals));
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
    if (window.NonnaTheme) NonnaTheme.menus({ system: t.theme_system, light: t.theme_light, dark: t.theme_dark });
    $("who").textContent = info.user ? fmt(t.logged_as, { name: info.user }) : "";
    ["ring-error", "note-state", "photos-error", "upload-note-state", "test-error", "password-state"].forEach((id) => { $(id).textContent = ""; });
    drawNotif();
    drawTone();
    drawDelays();
    drawTablet();
    drawUpload();
    grid.draw();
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
    callWanted = false;
    callError = "";
    drawIncoming();
    ringState = "";
    noteTouched = false;
    upload = null;
    drawUpload();
    pickWaiting(false);
    grid.reset();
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
    const answered = /^answer=([\w-]+)$/.exec(asked); // Answer, pressed on the notification (sw.js)
    if (asked === "call") ringState = "call_now"; // a call's notification
    if (asked === "call" || answered) history.replaceState(null, "", "#ring"); // not again when reopened
    const wanted = asked === "call" || answered ? "ring" : asked;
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
    if (answered) reply("answer", answered[1]);
    else drawTablet();
    if (page === "photos") grid.load();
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
      if (!noteTouched) box.value = tablet.note_mine ? tablet.note : ""; // someone else's is above, not to be edited by mistake
    }
    $("note-count").textContent = fmt(t.note_count, { n: box.value.length, max: box.maxLength });
    const text = oneLine(box.value);
    $("note-save").disabled = !known || !text || text === tablet.note; // removing it has its own button
    $("note-clear").hidden = !(known && tablet.note);
    $("note-now").hidden = !(known && tablet.note);
    $("note-none").hidden = !known || !!tablet.note;
    $("note-write").textContent = known && tablet.note_mine ? t.note_edit : t.note_write;
    if (known && tablet.note) {
      $("note-by").textContent = tablet.note_mine ? t.note_by_you : tablet.note_by ? fmt(t.note_by, { by: tablet.note_by }) : "";
      $("note-text").textContent = tablet.note;
      $("note-seen").textContent = tablet.note_seen ? fmt(t.note_seen, { ago: ago(tablet.note_seen) }) : fmt(t.note_unseen);
      $("note-seen").className = tablet.note_seen ? "okline" : "muted";
    }
    $("note-clear").disabled = false;
  }

  // ------------------------------------------------------------------ the tablet is calling
  function drawIncoming() {
    const c = tablet && tablet.incoming && tablet.incoming.id !== handled ? tablet.incoming : null;
    if (c && call) { // already in the video call, where the tablet arrives once answered
      reply("answer", c.id);
      return;
    }
    if (c) $("incoming-title").textContent = fmt(c.everyone ? t.in_call_all : t.in_call);
    if (incoming === (c ? c.id : "")) return;
    incoming = c ? c.id : "";
    $("incoming").hidden = !c;
    $("app").inert = !!(c || call);
    if (c) {
      if (tablet.meet_url) window.NonnaCall.load(tablet.meet_url).catch(() => null); // it then opens faster
      $("incoming-answer").focus({ preventScroll: true });
      playRingtone();
    } else if (ringtone) ringtone.pause();
  }

  // Phones may refuse it until the screen is touched: tried again then (listen).
  function playRingtone() {
    ringtone = ringtone || new Audio("/ring.wav"); // the tablet's, served by the hub
    ringtone.loop = true;
    ringtone.play().then(() => { if (!incoming) ringtone.pause(); }).catch(() => { /* not yet */ });
  }

  // what: "answer" (the video call opens at once) or "decline"; id: the tablet's call. Tried again
  // without a connection: the tablet waits for the answer.
  async function reply(what, id) {
    if (!id) return;
    handled = id;
    drawIncoming();
    if (what === "answer") {
      if (location.hash !== "#ring") location.hash = "#ring"; // where hanging up leads
      openCall();
      ringState = "call_now";
    }
    drawTablet();
    if (worker) worker.getNotifications().then((all) => all.forEach((n) => { if (n.data && n.data.call === id) n.close(); })).catch(() => null);
    let error = "";
    for (let i = 0; i < 4; i++) {
      try {
        const r = await api("POST", "call/" + what, { id, endpoint: sub ? sub.endpoint : null });
        error = r.ok ? "" : errorText(r.data, r.status);
        if (r.ok || r.status < 500) break;
      } catch (e) {
        if (e.message === "login") return;
        error = t.offline;
      }
      await new Promise((r) => setTimeout(r, 1500));
    }
    if (error && what === "answer" && !(call && call.others)) {
      closeCall();
      ringState = "";
    }
    await loadTablet();
    if (error && what === "answer") $("ring-error").textContent = error;
  }

  // ------------------------------------------------------------------ the video call, in this page
  // ring: this page rings the tablet for it, so it ends if nobody answers there.
  function openCall(ring) {
    if (call) return;
    $("ring-error").textContent = callError = "";
    callWanted = !(tablet && tablet.meet_url);
    if (callWanted) return; // just started: loadTablet opens it
    const c = call = { run: null, others: 0, left: false, ring: ring ? "asked" : "" };
    $("call-connecting").hidden = false;
    $("call-hangup").disabled = false;
    $("call-screen").hidden = false;
    $("app").inert = true;
    $("call-hangup").focus({ preventScroll: true });
    drawCall();
    c.run = window.NonnaCall.open({
      url: tablet.meet_url,
      parent: $("call-frame"),
      name: info.user || "",
      lang,
      buttons: ["microphone", "camera", "toggle-camera"], // the last one: phones only
      onJoined: () => { $("call-connecting").hidden = true; },
      onOthers: (n, left) => {
        c.others = n;
        c.left = left;
        drawCall();
        if (ringState === "ringing") loadTablet(); // probably the tablet: it no longer rings
      },
      onEnd: (failed) => { if (call === c) callEnded(failed); }
    });
  }

  function closeCall() {
    callWanted = false;
    if (!call) return;
    const c = call;
    call = null;
    if (c.run) c.run.close();
    $("call-screen").hidden = true;
    $("app").inert = !!incoming;
  }

  // Hung up, or it couldn't open. Nobody would be there any more to talk to a tablet still ringing.
  async function callEnded(failed) {
    const rang = call.ring, stop = rang && !call.others && ringState === "ringing";
    closeCall();
    if (rang && !stop && tablet) tablet.ringing = false; // answered; still ringing after all: the next refresh says so
    if (rang ? !stop : ringState !== "ringing") ringState = "";
    drawTablet();
    if (failed) $("ring-error").textContent = callError = t.call_failed;
    if (stop) await ring(false);
  }

  function drawCall() {
    if (!call) return;
    $("call-status").textContent = call.others ? "" : fmt(call.left ? t.call_left : ringState === "ringing" ? t.ringing
      : call.ring === "asked" ? t.call_starting : ["answered", "call_now"].includes(ringState) ? t.call_coming : t.call_alone);
    drawRingTime();
  }

  // The tablet rang for the call on screen, and nobody answered there.
  function rangInVain() {
    if (!call || call.ring !== "on" || call.others || call.left || tablet.ringing) return false;
    const last = lastRing();
    if (last && last.kind === "answered") return false;
    return !!last && ["no_answer", "ring_stopped"].includes(last.kind) || Date.now() > settleUntil;
  }

  function drawTablet() {
    drawIncoming();
    drawCall();
    drawNote();
    const ringing = !!tablet && tablet.ringing;
    const joining = ["ringing", "answered", "call_now"].includes(ringState); // joining is then the thing to do
    const link = (tablet && tablet.meet_url) || "";
    $("call").dataset.state = ringState;
    $("ring-state").textContent = ringState ? fmt(t[ringState]) : "";
    $("ring-help").textContent = tablet && !["answered", "call_now"].includes(ringState) ? fmt(t.ring_help, { min: tablet.ring_minutes }) : "";
    $("ring-on").hidden = ringing || (joining && !!link); // back once the call was joined
    $("ring-on").disabled = !tablet;
    $("ring-on-text").textContent = fmt(ringState ? t.ring_retry : t.ring_on);
    $("ring-off").hidden = !ringing;
    $("ring-off").disabled = false;
    [["join", joining], ["join-quiet", !joining]].forEach(([id, shown]) => {
      $(id).hidden = !(link && shown);
    });
    $("call-tab").hidden = !link;
    if (link) $("call-tab-link").href = window.NonnaCall.link(link, info.user);
    clearInterval(ringTimer);
    ringTimer = ringing ? setInterval(drawRingTime, 1000) : null;
    drawRingTime();
    drawActivity();
  }

  function drawRingTime() {
    const s = Math.max(0, Math.floor((Date.now() - ringSince) / 1000));
    const time = ringTimer ? Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") : "";
    $("ring-time").textContent = time;
    $("call-time").textContent = call && !call.others && !call.left ? time : "";
  }

  // Calls, rings and messages, newest first.
  function drawActivity() {
    const items = (tablet && tablet.activity) || [];
    $("activity-title").hidden = !items.length;
    $("activity").replaceChildren(...items.map((x) => {
      const more = x.kind === "call_declined" && x.by ? "_by" : (x.kind === "call" || x.kind === "note_seen") && x.to ? "_to"
        : x.kind === "note" && x.text !== undefined ? (x.text ? "_text" : "_removed") : ""; // no text: an entry from before it was kept
      const text = t["act_" + x.kind + more];
      const li = el("li");
      li.append(el("span", "", text ? fmt(text, { by: x.by, to: x.to, text: x.text }) : x.kind), el("span", "muted", ago(x.at)));
      return li;
    }));
  }

  // How the last ring ended, from the recent activity. "No answer" is only recorded there a few
  // seconds after the ring: until then, a ring that is over counts as not answered.
  const lastRing = () => (tablet.activity || []).find((x) => ["ring", "ring_stopped", "answered", "no_answer"].includes(x.kind));

  function ringOutcome() {
    const last = lastRing();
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
        const was = incoming;
        tablet = r.data;
        setRinging(tablet.ringing, false);
        const last = (tablet.activity || [])[0];
        if (was && !tablet.incoming && was !== handled && last && last.kind === "call_answered") ringState = "call_now"; // by someone else: join them
        if (callWanted) openCall();
        if (rangInVain()) closeCall(); // the page behind says "No answer", with Call again
      } else error = errorText(r.data, r.status);
    } catch (e) {
      if (e.message === "login" || turn !== tabletTurn) return;
      error = t.offline;
    }
    drawTablet();
    $("ring-error").textContent = error || callError;
    if (error) showNoteState(error, false);
    else if ($("note-state").classList.contains("badline")) showNoteState("", true);
    if (!document.hidden) tabletPoll = setTimeout(loadTablet, (tablet && (tablet.ringing || tablet.incoming)) || Date.now() < settleUntil ? 3000 : 20000);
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

  // on: also opens the video call, so that the senior arrives in it by answering.
  async function ring(on) {
    if (on) openCall(true);
    const c = call;
    $("ring-on").disabled = $("ring-off").disabled = true;
    const error = await change("tablet/ring", { on }, (d) => {
      setRinging(d.ringing, true);
      if (d.answered) ringState = "call_now"; // the tablet was calling at the same moment
      if (on && c) c.ring = d.answered ? "" : "on";
    });
    if (on && error && c && c === call && !c.others) closeCall();
    if (error) $("ring-error").textContent = error;
    else if (on && c && c !== call && ringState === "ringing") await ring(false); // hung up before the server answered
    else drawCall();
  }

  async function saveNote(text) {
    showNoteState("", true);
    $("note-input").disabled = $("note-save").disabled = $("note-clear").disabled = true;
    const error = await change("tablet/note", { note: text }, (d) => {
      noteTouched = false;
      if (d.note !== tablet.note) tablet.note_seen = 0;
      tablet.note = d.note;
      tablet.note_by = info.user;
      tablet.note_mine = !!d.note;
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

  // Photos go one after the other. One line and a bar for all of them, then how many arrived, and
  // why the others didn't.
  function drawUpload() {
    $("upload").hidden = !upload;
    if (!upload) return;
    const { files, done, sent, failed, running } = upload;
    $("upload-now").textContent = running ? fmt(t.up_now, { i: Math.min(done + 1, files.length), n: files.length }) : "";
    $("upload-now").hidden = $("upload-bar").hidden = !running;
    $("upload-bar").max = files.length;
    $("upload-bar").value = done;
    $("upload-ok").textContent = !running && sent ? plural("up_sent", sent) : "";
    const why = new Map(); // reason -> files
    if (!running) failed.forEach((f) => why.set(f.why, [...(why.get(f.why) || []), f.file]));
    $("upload-bad").replaceChildren(...Array.from(why, ([key, list]) => {
      const p = el("p", "badline", plural("up_failed", list.length, { why: t[key] || fmt(t.error, { e: key }) }));
      // Which ones: only when picking others is the way out, and a few at most.
      if (key === "not_jpeg" || key === "too_big") {
        p.append(el("small", "", list.slice(0, 5).map((f) => f.name).join(", ") + (list.length > 5 ? "…" : "")));
      }
      return p;
    }));
    $("upload-retry").hidden = running || !failed.some(again);
    $("upload-note").hidden = running || !upload.ids.length;
    $("upload-note-label").textContent = plural("photo_note", upload.ids.length);
  }

  // While the phone's photo list is open. It closes only once the phone has prepared every photo
  // (since iOS 16.4, seconds for each), and the page isn't told that the choice was confirmed:
  // so this is shown from the press on, behind the list, until the photos come.
  function pickWaiting(on) {
    $("pick-wait-text").textContent = on ? t.pick_wait : "";
    $("pick-wait").hidden = !on;
  }

  const again = (f) => f.why !== "not_jpeg" && f.why !== "too_big"; // the same photo would fail the same way

  // Photos chosen while others are being sent join them.
  // earlier: the ones of the same choice already sent, when trying again. A note is for all of them.
  async function sendPhotos(files, earlier) {
    if (upload && upload.running) {
      upload.files.push(...files);
      drawUpload();
      return;
    }
    const u = upload = { files, done: 0, sent: 0, ids: earlier || [], failed: [], running: true };
    if (!earlier) $("upload-note-input").value = "";
    $("upload-note-state").textContent = "";
    drawUpload();
    const prepare = (file) => file && window.preparePhoto(file).catch(() => null);
    let next = null; // the photo after this one, prepared while this one is being sent
    let lost = 0; // times in a row without an answer
    for (const file of files) { // goes on with those added meanwhile
      let why = "";
      try {
        const ready = await (next || prepare(file));
        next = prepare(files[u.done + 1]);
        if (!ready) why = "not_jpeg";
        else {
          const r = await api("POST", "photos", ready);
          if (r.ok) {
            u.sent++;
            u.ids.push(r.data.id);
          } else why = (r.data && r.data.error) || "not_sent"; // no reason given: the server is down
          lost = 0;
        }
      } catch (e) {
        if (upload !== u) return; // logged out (showLogin)
        why = "not_sent";
        lost++;
      }
      if (upload !== u) return;
      if (why) u.failed.push({ file, why });
      u.done++;
      // The rest would fail too: say so now rather than after trying each one.
      if (lost > 1 || ["disk_full", "too_many", "photos_off"].includes(why)) {
        files.slice(u.done).forEach((f) => u.failed.push({ file: f, why }));
        break;
      }
      drawUpload();
    }
    u.running = false;
    drawUpload();
    if (u.sent) grid.load(1);
  }

  // The same note for these photos of mine. Returns the error to show, "" when saved, null when logged out.
  async function savePhotoNote(ids, note) {
    try {
      const r = await api("POST", "photos/note", { ids, note });
      return r.ok ? "" : errorText(r.data, r.status);
    } catch (e) {
      return e.message === "login" ? null : t.offline;
    }
  }

  async function noteUpload(ev) {
    ev.preventDefault();
    const u = upload, line = $("upload-note-state"), text = $("upload-note-input").value;
    line.textContent = "";
    $("upload-note-save").disabled = true;
    const error = await savePhotoNote(u.ids, text);
    $("upload-note-save").disabled = false;
    if (error === null || upload !== u) return; // logged out, or other photos meanwhile
    line.className = "state " + (error ? "badline" : "okline");
    line.textContent = error || (oneLine(text) ? t.note_saved : t.note_cleared);
    if (!error) grid.load();
  }

  const photoError = (text) => { $("photos-error").textContent = text; };

  // Asks the server; returns its answer, or null once the problem is shown.
  async function photoApi(method, path, body) {
    let error = "";
    try {
      const r = await api(method, path, body);
      if (r.ok) {
        photoError("");
        return r.data;
      }
      error = errorText(r.data, r.status);
    } catch (e) {
      if (e.message === "login") return null;
      error = t.offline;
    }
    photoError(error);
    return null;
  }

  const grid = window.photoGrid($("grid"), {
    fetch: async (n) => {
      const d = await photoApi("GET", "photos?page=" + n);
      if (d) $("photos-empty").hidden = d.total > 0;
      return d;
    },
    remove: async (ids) => !!(await photoApi("POST", "photos/delete", { ids })),
    note: savePhotoNote,
    lang: () => lang, senior: () => info.senior || "Nonna", ago
  });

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
  function drawTone() {
    const phone = IOS ? "ios" : /Android/.test(navigator.userAgent) ? "android" : "";
    $("ringtone").hidden = !phone;
    if (!phone) return;
    $("tone-help").textContent = t["tone_" + phone];
    $("tone-steps").replaceChildren(...t["tone_" + phone + "_steps"].map((s) => el("li", "", s)));
  }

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
        const answered = /^answer=([\w-]+)$/.exec(e.data);
        if (answered && !$("app").hidden) return reply("answer", answered[1]);
        // Not under a call: an iPhone may ask for the camera again when the address changes.
        if (!call && (answered || ["call", "ring", "note"].includes(e.data))) location.hash = "#" + e.data;
        if (!$("app").hidden) loadTablet(); // "refresh" too: a call started or ended
      });
    }
    $("incoming-answer").onclick = () => reply("answer", incoming);
    $("incoming-decline").onclick = () => reply("decline", incoming);
    document.addEventListener("pointerdown", () => { if (incoming && ringtone && ringtone.paused) playRingtone(); }, { capture: true });
    $("ring-on").onclick = () => ring(true);
    $("ring-off").onclick = () => ring(false);
    $("join").onclick = $("join-quiet").onclick = () => openCall();
    $("call-hangup").onclick = () => {
      $("call-hangup").disabled = true;
      if (call) call.run.hangUp();
    };
    $("note-form").addEventListener("submit", (ev) => { ev.preventDefault(); saveNote($("note-input").value); });
    $("note-clear").onclick = () => saveNote("");
    $("note-input").addEventListener("input", () => {
      noteTouched = true;
      showNoteState("", true);
      drawNote();
    });
    $("pick-help").hidden = !IOS;
    $("files").onclick = () => pickWaiting(true);
    $("files").oncancel = () => pickWaiting(false);
    // Closed without "cancel" (older browsers): the page can be touched again.
    document.addEventListener("pointerdown", () => pickWaiting(false), { capture: true });
    $("files").onchange = (ev) => {
      pickWaiting(false);
      const files = Array.from(ev.target.files);
      ev.target.value = ""; // so the same photo can be chosen again
      if (files.length) sendPhotos(files);
    };
    $("upload-retry").onclick = () => sendPhotos(upload.failed.filter(again).map((f) => f.file), upload.ids);
    $("upload-note").addEventListener("submit", noteUpload);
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
