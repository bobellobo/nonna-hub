// NonnaHub admin dashboard (admin/server.py). Plain JS, no build step, no inline script (strict CSP).
(function () {
  "use strict";

  const TEXTS = {
    en: {
      admin: "Admin", login_intro: "Log in with a Home Assistant administrator account (the one created during setup).",
      username: "Username", password: "Password", mfa_code: "Two-factor code", login: "Log in", logout: "Log out",
      invalid_auth: "Wrong username or password.", invalid_code: "Wrong two-factor code.",
      mfa_required: "This account uses two-factor authentication: enter the code from your app.",
      not_admin: "This account is not a Home Assistant administrator.",
      throttled: "Too many attempts. Try again in {s} seconds.", login_failed: "Home Assistant could not log you in right now.",
      unreachable: "Home Assistant or Immich did not answer. Is the server running? (./INSTALL.sh status)",
      ha_token: "The installer's Home Assistant token was refused: run ./INSTALL.sh step homeassistant on the server.",
      error: "Something went wrong ({e}).",
      logged_as: "Logged in as {name}", login_ok: "Logged in. Opening the dashboard…",
      status: "Status", family: "Family", refresh: "Refresh",
      status_sub: "Checked {time}", services: "Services", overview: "At a glance",
      svc_hub: "Tablet page and API", svc_homeassistant: "Home Assistant (alerts, notes, family app)",
      svc_photos: "Immich (family photos)", svc_slideshow: "Slideshow", svc_meet: "Video calls (Jitsi)",
      svc_ok: "Running", svc_down: "Not answering", svc_code: "Answered {code}",
      tablet: "Tablet", tablet_seen: "Tablet online (last seen {ago})", tablet_never: "Tablet not seen since the dashboard started (the tablet checks in every minute)",
      tablet_old: "Tablet last seen {ago}: is it on, and connected?",
      ha_version: "Home Assistant {v}", ha_token_missing: "The dashboard has no Home Assistant token. On the server, run: ./INSTALL.sh step homeassistant (it also restarts the dashboard).",
      ha_token_refused: "The Home Assistant token was refused: redo the Home Assistant setup step.",
      people_line: "{n} family member(s), {t} on the tablet ({p} with a photo)", phones_line: "{n} phone(s) receive alerts",
      no_phones: "No phone receives alerts yet: family members must log in to the Home Assistant app.",
      note: "Family note: “{n}”", no_note: "No family note yet.", ringing: "The tablet is ringing right now.",
      photos_line: "Immich {v}: {n} photo(s) in the tablet album", photos_off: "Photos are turned off.",
      photos_key_missing: "The dashboard has no Immich key. On the server, run: ./INSTALL.sh step photos (it also restarts the dashboard).", photos_key_refused: "The Immich key was refused: redo the photos setup step.",
      ago_s: "{n} s ago", ago_m: "{n} min ago", ago_h: "{n} h ago", ago_d: "{n} days ago",
      family_sub: "The people Nonna can call. A photo makes them easy to recognise on the tablet.",
      add_person: "Add a family member", add_intro_photos: "Creates their Home Assistant account (alerts and calls on their phone) and their Immich account (photos), and gives them the tablet album.",
      add_intro_ha: "Creates their Home Assistant account (alerts and calls on their phone).",
      f_name: "Name (as shown on the tablet)", f_username: "Home Assistant username", f_email: "Email (Immich login)",
      f_password: "Initial password (both apps)", f_password_help: "Suggested: easy to type on a phone. They can change it in each app.",
      add_submit: "Create the accounts", cancel: "Cancel", close: "Close", copy: "Copy", copied: "Copied",
      name_invalid: "Enter a name (40 characters at most, no quotes or braces).",
      username_invalid: "Lower-case letters, digits and . _ - @ only.", username_taken: "Already used in Home Assistant.",
      email_invalid: "Not a valid email address.", email_taken: "Already used in Immich.",
      password_invalid: "At least 8 characters, no spaces.", photos_down: "Immich did not answer: try again in a moment.",
      ha_failed: "Home Assistant refused to create the account.",
      added_title: "{name} is added", added_ha: "Home Assistant account and person created",
      added_ha_noperson: "Home Assistant account created (but not the person: add one in Home Assistant > Settings > People)",
      added_immich: "Immich account created, with the tablet album", added_immich_failed: "Immich account NOT created ({d})",
      send_this: "Send this to {name} (by message, or read it to them):",
      message: "Hello {name}! Here is how to help {senior} with NonnaHub.\n1. Install the \"Home Assistant\" app. Server: {care}\n   Username: {username}   Password: {password}\n   Allow notifications: that is how you get {senior}'s alerts and calls.\n{photos}You can change your password in each app (your profile).",
      message_photos: "2. Install the \"Immich\" app. Server: {photos}\n   Email: {email}   Password: {password}\n   Add photos to the album \"{album}\": they appear on {senior}'s tablet.\n",
      nobody: "Nobody yet: add the first family member.",
      preview_title: "What the tablet shows",
      preview_help: "When Nonna presses Video call, the tablet asks who to call: everyone, or one of the people ticked \u201cCan be called from the tablet\u201d below. Calling one person alerts only their phones (or everyone, if they have no phone yet). Unticking someone only removes their tile: they still get the calls to everyone and the emergency alerts.",
      preview_none: "Nobody is ticked: the Video call button calls the whole family straight away.",
      everyone: "Everyone",
      owner: "Owner", admin_badge: "Administrator", no_account: "No login: can't be called",
      phones: "Phones: {list}", no_phone: "No phone yet: they must log in to the Home Assistant app and allow notifications. Until then, a call to them alerts everyone.",
      on_tablet: "Can be called from the tablet", on_tablet_title: "Nonna can call this person on their own, from the tablet's call screen", add_photo: "Add a photo", change_photo: "Change photo", uploading: "Sending…",
      photo_failed: "The photo could not be saved ({e}).", photo_type: "Use a JPEG or PNG picture.",
      loose_title: "Phones not linked to anyone", loose_help: "They get alerts for everyone, but not calls to one person.",
      immich_title: "Photo accounts (Immich)", immich_down: "Immich did not answer.",
      in_album: "Can add photos to the tablet album", not_in_album: "Not in the tablet album",
      share_all: "Give everyone the tablet album", shared: "Done: {n} account(s) added to the album.",
      immich_none: "No family account in Immich yet.",
      tablet_sub: "What Nonna's tablet shows, and how to pair a tablet.",
      note_title: "Family note", note_help: "Shown at the top of the tablet's home screen. The tablet looks for a new note every minute.",
      note_label: "Note (one line)", note_save: "Show on the tablet", note_clear: "Remove the note",
      note_saved: "Saved: the tablet shows it within a minute.", note_cleared: "Removed: the tablet stops showing it within a minute.",
      note_count: "{n} / {max} characters", note_long: "The note is too long (255 characters at most).",
      ring_title: "Ring the tablet", ring_help: "The tablet rings and shows a big Answer button, for up to 3 minutes. When Nonna answers, the whole family is alerted to join the video call; without an answer, everyone is told.",
      ring_on: "Ring now", ring_off: "Stop ringing", ring_is_on: "The tablet is ringing.", ring_is_off: "The tablet is not ringing.",
      pair_title: "Pair a tablet", pair_help: "A tablet works once it has opened its start link. Use this to set up a new tablet, or one that was reset.",
      pair_show: "Show the start link and QR code", pair_hide: "Hide",
      pair_steps: "On the tablet, scan this QR code with the camera, or enter the link as Fully Kiosk's Start URL. Opening it once pairs the tablet.",
      pair_secret: "This link lets anyone use the tablet page (send alerts, see the note and photos): only put it on Nonna's tablet.",
      no_link: "No start link: the dashboard does not know the hub address or the tablet key. On the server, run: ./INSTALL.sh update",
      test_phone: "Send a test", test_sent: "Sent: check the phone.", phone_unknown: "Home Assistant could not reach this phone (is the app still logged in?).",
      move_up: "Move up", move_down: "Move down", remove: "Remove", new_password: "New password",
      remove_title: "Remove {name}?", remove_help: "Their Home Assistant account and person are deleted, and their phones ({n}) stop getting alerts. Nonna can no longer call them.",
      remove_immich: "Also delete their photo account ({email}) and the photos they added. Immich waits a few days before deleting it for good (Administration > Users can restore it until then).",
      remove_confirm: "Remove {name}", removed: "{name} is removed.",
      removed_immich_failed: "{name} is removed from Home Assistant, but Immich did not delete their photo account: delete it in Immich (Administration > Users).",
      remove_admin: "Administrators are managed in Home Assistant (Settings > People).",
      password_title: "New password for {name}", password_help: "Replaces their password in Home Assistant{immich}. Phones already logged in stay logged in.",
      password_help_immich: " and in Immich ({email})", password_set: "Set this password", password_done: "New password set for {name}",
      password_immich_failed: "Immich did not take the new password: change it in Immich (Administration > Users).",
      password_admin: "Administrators change their own password in Home Assistant (their profile).",
    },
    fr: {
      admin: "Administration", login_intro: "Connectez-vous avec un compte administrateur de Home Assistant (celui créé pendant l'installation).",
      username: "Nom d'utilisateur", password: "Mot de passe", mfa_code: "Code à deux facteurs", login: "Se connecter", logout: "Se déconnecter",
      invalid_auth: "Nom d'utilisateur ou mot de passe incorrect.", invalid_code: "Code à deux facteurs incorrect.",
      mfa_required: "Ce compte utilise l'authentification à deux facteurs : saisissez le code de votre application.",
      not_admin: "Ce compte n'est pas administrateur de Home Assistant.",
      throttled: "Trop de tentatives. Réessayez dans {s} secondes.", login_failed: "Home Assistant ne peut pas vous connecter pour le moment.",
      unreachable: "Home Assistant ou Immich n'a pas répondu. Le serveur tourne-t-il ? (./INSTALL.sh status)",
      ha_token: "Le jeton Home Assistant de l'installateur a été refusé : lancez ./INSTALL.sh step homeassistant sur le serveur.",
      error: "Un problème est survenu ({e}).",
      logged_as: "Connecté : {name}", login_ok: "Connecté. Ouverture du tableau de bord…",
      status: "État", family: "Famille", refresh: "Actualiser",
      status_sub: "Vérifié à {time}", services: "Services", overview: "En bref",
      svc_hub: "Page et API de la tablette", svc_homeassistant: "Home Assistant (alertes, mots, appli de la famille)",
      svc_photos: "Immich (photos de famille)", svc_slideshow: "Diaporama", svc_meet: "Appels vidéo (Jitsi)",
      svc_ok: "En marche", svc_down: "Ne répond pas", svc_code: "Réponse {code}",
      tablet: "Tablette", tablet_seen: "Tablette en ligne (vue {ago})", tablet_never: "Tablette pas vue depuis le démarrage du tableau de bord (la tablette se signale chaque minute)",
      tablet_old: "Tablette vue pour la dernière fois {ago} : est-elle allumée et connectée ?",
      ha_version: "Home Assistant {v}", ha_token_missing: "Le tableau de bord n'a pas de jeton Home Assistant. Sur le serveur, lancez : ./INSTALL.sh step homeassistant (cela redémarre aussi le tableau de bord).",
      ha_token_refused: "Le jeton Home Assistant a été refusé : refaites l'étape Home Assistant de l'installation.",
      people_line: "{n} membre(s) de la famille, {t} sur la tablette ({p} avec une photo)", phones_line: "{n} téléphone(s) reçoivent les alertes",
      no_phones: "Aucun téléphone ne reçoit encore les alertes : la famille doit se connecter à l'appli Home Assistant.",
      note: "Mot de la famille : « {n} »", no_note: "Pas encore de mot de la famille.", ringing: "La tablette sonne en ce moment.",
      photos_line: "Immich {v} : {n} photo(s) dans l'album de la tablette", photos_off: "Les photos sont désactivées.",
      photos_key_missing: "Le tableau de bord n'a pas de clé Immich. Sur le serveur, lancez : ./INSTALL.sh step photos (cela redémarre aussi le tableau de bord).", photos_key_refused: "La clé Immich a été refusée : refaites l'étape photos de l'installation.",
      ago_s: "il y a {n} s", ago_m: "il y a {n} min", ago_h: "il y a {n} h", ago_d: "il y a {n} jours",
      family_sub: "Les personnes que Nonna peut appeler. Une photo permet de les reconnaître facilement sur la tablette.",
      add_person: "Ajouter un membre de la famille", add_intro_photos: "Crée son compte Home Assistant (alertes et appels sur son téléphone) et son compte Immich (photos), et lui donne l'album de la tablette.",
      add_intro_ha: "Crée son compte Home Assistant (alertes et appels sur son téléphone).",
      f_name: "Prénom (affiché sur la tablette)", f_username: "Nom d'utilisateur Home Assistant", f_email: "E-mail (connexion Immich)",
      f_password: "Mot de passe initial (les deux applis)", f_password_help: "Suggéré : facile à taper sur un téléphone. Il pourra le changer dans chaque appli.",
      add_submit: "Créer les comptes", cancel: "Annuler", close: "Fermer", copy: "Copier", copied: "Copié",
      name_invalid: "Saisissez un prénom (40 caractères au plus, sans guillemets ni accolades).",
      username_invalid: "Minuscules, chiffres et . _ - @ uniquement.", username_taken: "Déjà utilisé dans Home Assistant.",
      email_invalid: "Adresse e-mail invalide.", email_taken: "Déjà utilisée dans Immich.",
      password_invalid: "Au moins 8 caractères, sans espace.", photos_down: "Immich n'a pas répondu : réessayez dans un instant.",
      ha_failed: "Home Assistant a refusé de créer le compte.",
      added_title: "{name} est ajouté(e)", added_ha: "Compte et personne Home Assistant créés",
      added_ha_noperson: "Compte Home Assistant créé (mais pas la personne : ajoutez-la dans Home Assistant > Paramètres > Personnes)",
      added_immich: "Compte Immich créé, avec l'album de la tablette", added_immich_failed: "Compte Immich NON créé ({d})",
      send_this: "Envoyez ceci à {name} (par message, ou lisez-le-lui) :",
      message: "Bonjour {name} ! Voici comment aider {senior} avec NonnaHub.\n1. Installez l'application « Home Assistant ». Serveur : {care}\n   Nom d'utilisateur : {username}   Mot de passe : {password}\n   Autorisez les notifications : c'est ainsi que vous recevez les alertes et appels de {senior}.\n{photos}Vous pouvez changer votre mot de passe dans chaque application (votre profil).",
      message_photos: "2. Installez l'application « Immich ». Serveur : {photos}\n   E-mail : {email}   Mot de passe : {password}\n   Ajoutez des photos à l'album « {album} » : elles s'affichent sur la tablette de {senior}.\n",
      nobody: "Personne pour l'instant : ajoutez le premier membre de la famille.",
      preview_title: "Ce que montre la tablette",
      preview_help: "Quand Nonna appuie sur Appel vidéo, la tablette demande qui appeler : toute la famille, ou l'une des personnes cochées « Appelable depuis la tablette » ci-dessous. Appeler une personne ne prévient que ses téléphones (ou tout le monde, si elle n'a pas encore de téléphone). Décocher quelqu'un retire seulement sa vignette : il reçoit toujours les appels à toute la famille et les alertes d'urgence.",
      preview_none: "Personne n'est coché : le bouton Appel vidéo appelle directement toute la famille.",
      everyone: "Toute la famille",
      owner: "Propriétaire", admin_badge: "Administrateur", no_account: "Sans compte : ne peut pas être appelé(e)",
      phones: "Téléphones : {list}", no_phone: "Pas encore de téléphone : il faut se connecter à l'appli Home Assistant et autoriser les notifications. D'ici là, un appel à cette personne prévient tout le monde.",
      on_tablet: "Appelable depuis la tablette", on_tablet_title: "Nonna peut appeler cette personne seule, depuis l'écran d'appel de la tablette", add_photo: "Ajouter une photo", change_photo: "Changer la photo", uploading: "Envoi…",
      photo_failed: "La photo n'a pas pu être enregistrée ({e}).", photo_type: "Utilisez une image JPEG ou PNG.",
      loose_title: "Téléphones liés à personne", loose_help: "Ils reçoivent les alertes pour tous, mais pas les appels à une personne.",
      immich_title: "Comptes photos (Immich)", immich_down: "Immich n'a pas répondu.",
      in_album: "Peut ajouter des photos à l'album de la tablette", not_in_album: "Pas dans l'album de la tablette",
      share_all: "Donner l'album de la tablette à tous", shared: "C'est fait : {n} compte(s) ajouté(s) à l'album.",
      immich_none: "Pas encore de compte famille dans Immich.",
      tablet_sub: "Ce que montre la tablette de Nonna, et comment associer une tablette.",
      note_title: "Mot de la famille", note_help: "Affiché en haut de l'écran d'accueil de la tablette. La tablette cherche un nouveau mot chaque minute.",
      note_label: "Mot (une ligne)", note_save: "Afficher sur la tablette", note_clear: "Retirer le mot",
      note_saved: "Enregistré : la tablette l'affiche d'ici une minute.", note_cleared: "Retiré : la tablette ne l'affiche plus d'ici une minute.",
      note_count: "{n} / {max} caractères", note_long: "Le mot est trop long (255 caractères au plus).",
      ring_title: "Faire sonner la tablette", ring_help: "La tablette sonne et affiche un grand bouton Répondre, pendant 3 minutes au plus. Quand Nonna répond, toute la famille est prévenue pour rejoindre l'appel vidéo ; sans réponse, tout le monde est averti.",
      ring_on: "Sonner maintenant", ring_off: "Arrêter la sonnerie", ring_is_on: "La tablette sonne.", ring_is_off: "La tablette ne sonne pas.",
      pair_title: "Associer une tablette", pair_help: "Une tablette fonctionne dès qu'elle a ouvert son lien de démarrage. Utilisez-le pour une nouvelle tablette, ou une tablette réinitialisée.",
      pair_show: "Afficher le lien de démarrage et le QR code", pair_hide: "Masquer",
      pair_steps: "Sur la tablette, scannez ce QR code avec l'appareil photo, ou saisissez le lien comme Start URL de Fully Kiosk. L'ouvrir une fois associe la tablette.",
      pair_secret: "Ce lien permet à n'importe qui d'utiliser la page de la tablette (envoyer des alertes, voir le mot et les photos) : ne le mettez que sur la tablette de Nonna.",
      no_link: "Pas de lien de démarrage : le tableau de bord ne connaît pas l'adresse du hub ou la clé de la tablette. Sur le serveur, lancez : ./INSTALL.sh update",
      test_phone: "Envoyer un test", test_sent: "Envoyé : regardez le téléphone.", phone_unknown: "Home Assistant n'a pas pu joindre ce téléphone (l'appli est-elle toujours connectée ?).",
      move_up: "Monter", move_down: "Descendre", remove: "Retirer", new_password: "Nouveau mot de passe",
      remove_title: "Retirer {name} ?", remove_help: "Son compte et sa personne Home Assistant sont supprimés, et ses téléphones ({n}) ne reçoivent plus les alertes. Nonna ne peut plus l'appeler.",
      remove_immich: "Supprimer aussi son compte photos ({email}) et les photos qu'il ou elle a ajoutées. Immich attend quelques jours avant de le supprimer définitivement (Administration > Utilisateurs permet de le restaurer d'ici là).",
      remove_confirm: "Retirer {name}", removed: "{name} est retiré(e).",
      removed_immich_failed: "{name} est retiré(e) de Home Assistant, mais Immich n'a pas supprimé son compte photos : supprimez-le dans Immich (Administration > Utilisateurs).",
      remove_admin: "Les administrateurs se gèrent dans Home Assistant (Paramètres > Personnes).",
      password_title: "Nouveau mot de passe pour {name}", password_help: "Remplace son mot de passe dans Home Assistant{immich}. Les téléphones déjà connectés le restent.",
      password_help_immich: " et dans Immich ({email})", password_set: "Utiliser ce mot de passe", password_done: "Nouveau mot de passe pour {name}",
      password_immich_failed: "Immich n'a pas pris le nouveau mot de passe : changez-le dans Immich (Administration > Utilisateurs).",
      password_admin: "Les administrateurs changent leur mot de passe dans Home Assistant (leur profil).",
    }
  };

  const $ = (id) => document.getElementById(id);
  let t = TEXTS.en;
  let info = {};
  let page = "status";
  let familyData = null;
  let photoTarget = null;

  function fmt(s, vals) {
    return String(s).replace(/\{(\w+)\}/g, (m, k) => (vals && k in vals ? vals[k] : m));
  }

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }

  function ago(seconds) {
    if (seconds < 60) return fmt(t.ago_s, { n: seconds });
    if (seconds < 3600) return fmt(t.ago_m, { n: Math.round(seconds / 60) });
    if (seconds < 86400) return fmt(t.ago_h, { n: Math.round(seconds / 3600) });
    return fmt(t.ago_d, { n: Math.round(seconds / 86400) });
  }

  async function api(method, path, body, raw) {
    const opts = { method, credentials: "same-origin", cache: "no-store", headers: {} };
    if (method !== "GET") opts.headers["X-NonnaHub"] = "1";
    if (raw) {
      opts.body = raw;
      opts.headers["Content-Type"] = raw.type || "image/jpeg";
    } else if (body !== undefined) {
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

  function translate() {
    document.documentElement.lang = info.lang || "en";
    document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = t[e.dataset.t] || ""; });
  }

  // ------------------------------------------------------------------ login
  function showLogin() {
    $("app").hidden = true;
    $("lg-ok").hidden = true;
    $("login").hidden = false;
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
        // Say it worked, then open the dashboard (the login box is replaced, not left above it).
        info.user = r.data.user;
        $("lg-pass").value = "";
        $("lg-code").value = "";
        $("lg-ok").textContent = t.login_ok;
        $("lg-ok").hidden = false;
        setTimeout(() => {
          $("login").hidden = true;
          $("lg-ok").hidden = true;
          startApp();
          window.scrollTo(0, 0);
        }, 700);
        return;
      }
      if (r.data.error === "mfa_required") {
        $("lg-code-wrap").hidden = false;
        $("lg-code").focus();
      }
      $("lg-error").textContent = r.data.error === "throttled"
        ? fmt(t.throttled, { s: r.data.wait }) : errorText(r.data, r.status);
    } catch (e) {
      $("lg-error").textContent = fmt(t.error, { e: e.message });
    } finally {
      btn.disabled = false;
    }
  }

  // ------------------------------------------------------------------ navigation
  const SECTIONS = [["status", "◉"], ["family", "♥"], ["tablet", "▣"]];

  function renderNav() {
    const ol = $("sections");
    ol.replaceChildren();
    SECTIONS.forEach(([name, icon]) => {
      const li = el("li");
      const b = el("button", "navitem");
      b.type = "button";
      if (name === page) b.setAttribute("aria-current", "page");
      b.append(el("span", "icon", icon), el("span", "name", t[name]));
      b.onclick = () => go(name);
      li.append(b);
      ol.append(li);
    });
  }

  function go(name) {
    page = name;
    if (location.hash !== "#" + name) history.replaceState(null, "", "#" + name);
    SECTIONS.forEach(([n]) => { $("page-" + n).hidden = n !== name; });
    renderNav();
    if (name === "status") loadStatus();
    if (name === "family") loadFamily();
    if (name === "tablet") loadTablet();
  }

  function startApp() {
    $("app").hidden = false;
    $("who").textContent = fmt(t.logged_as, { name: info.user });
    $("brand-sub").textContent = t.admin + (info.senior ? " · " + info.senior : "");
    const wanted = location.hash.slice(1);
    go(SECTIONS.some(([n]) => n === wanted) ? wanted : "status");
  }

  // ------------------------------------------------------------------ status
  async function loadStatus() {
    $("status-refresh").disabled = true;
    try {
      const r = await api("GET", "status");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      renderStatus(r.data);
    } catch (e) {
      if (e.message !== "login") $("status-sub").textContent = e.message;
    } finally {
      $("status-refresh").disabled = false;
    }
  }

  function fact(state, text) {
    const li = el("li", "fact " + state);
    li.append(el("span", "dot", state === "ok" ? "✔" : state === "bad" ? "✕" : "!"), el("span", "", text));
    return li;
  }

  function renderStatus(s) {
    $("status-sub").textContent = fmt(t.status_sub, { time: new Date().toLocaleTimeString() });
    const ul = $("services");
    ul.replaceChildren();
    s.services.forEach((svc) => {
      const li = el("li", "tile " + (svc.ok ? "ok" : "bad"));
      li.append(el("span", "dot", svc.ok ? "✔" : "✕"));
      const body = el("div");
      body.append(el("strong", "", t["svc_" + svc.name] || svc.name),
        el("small", "", svc.ok ? t.svc_ok + " · " + svc.ms + " ms"
          : svc.code ? fmt(t.svc_code, { code: svc.code }) : t.svc_down));
      li.append(body);
      ul.append(li);
    });

    const facts = $("facts");
    facts.replaceChildren();
    const tab = s.tablet || {};
    if (tab.ago === null || tab.ago === undefined) facts.append(fact("warn", t.tablet_never));
    else if (tab.ago < 180) facts.append(fact("ok", fmt(t.tablet_seen, { ago: ago(tab.ago) })));
    else facts.append(fact("bad", fmt(t.tablet_old, { ago: ago(tab.ago) })));

    const h = s.ha || {};
    if (h.token === "missing") facts.append(fact("bad", t.ha_token_missing));
    else if (h.token === "refused") facts.append(fact("bad", t.ha_token_refused));
    else {
      if (h.version) facts.append(fact("ok", fmt(t.ha_version, { v: h.version })));
      if (h.people !== undefined) {
        facts.append(fact(h.on_tablet ? "ok" : "warn",
          fmt(t.people_line, { n: h.people, t: h.on_tablet, p: h.with_photo })));
        facts.append(h.phones ? fact("ok", fmt(t.phones_line, { n: h.phones })) : fact("bad", t.no_phones));
      }
      if (h.ringing === "on") facts.append(fact("warn", t.ringing));
      const note = (h.note || "").trim();
      facts.append(note && note !== "unknown" && note !== "unavailable"
        ? fact("ok", fmt(t.note, { n: note })) : fact("warn", t.no_note));
      if (h.error) facts.append(fact("bad", t.unreachable));
    }
    const p = s.photos || {};
    if (!p.enabled) facts.append(fact("warn", t.photos_off));
    else if (p.key === "missing") facts.append(fact("bad", t.photos_key_missing));
    else if (p.key === "refused") facts.append(fact("bad", t.photos_key_refused));
    else facts.append(fact(p.album_photos ? "ok" : "warn",
      fmt(t.photos_line, { v: p.version || "?", n: p.album_photos === undefined ? "?" : p.album_photos })));
  }

  // ------------------------------------------------------------------ family
  async function loadFamily() {
    $("family-error").textContent = "";
    $("family-notice").textContent = "";
    try {
      const r = await api("GET", "family");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      familyData = r.data;
      renderFamily();
    } catch (e) {
      if (e.message !== "login") $("family-error").textContent = e.message;
    }
  }

  function initials(name) {
    return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
  }

  // A miniature of the tablet's "Who do you want to call?" screen, from the ticked people.
  function renderPreview() {
    const box = $("preview");
    box.replaceChildren(el("h2", "", t.preview_title), el("p", "muted", t.preview_help));
    const shown = (familyData.people || []).filter((p) => p.on_tablet);
    if (!shown.length) {
      box.append(el("p", "warnline", t.preview_none));
      return;
    }
    const row = el("div", "mini-tablet");
    const tile = (name, face) => {
      const d = el("div", "mini-tile");
      d.append(face, el("span", "", name));
      return d;
    };
    const fam = el("div", "mini-face everyone", "👪");
    row.append(tile(t.everyone, fam));
    shown.forEach((p) => {
      const face = el("div", "mini-face");
      if (p.photo) {
        const img = el("img");
        img.alt = "";
        img.src = "api/family/" + encodeURIComponent(p.id) + "/photo?v=" + p.photo;
        face.append(img);
      } else {
        face.textContent = initials(p.name);
      }
      row.append(tile(p.name, face));
    });
    box.append(row);
  }

  function renderFamily() {
    renderPreview();
    const ul = $("people");
    ul.replaceChildren();
    const people = familyData.people || [];
    if (!people.length) ul.append(el("li", "muted", t.nobody));
    people.forEach((p, i) => {
      const li = el("li", "person" + (p.on_tablet ? "" : " off"));
      const pic = el("div", "avatar");
      if (p.photo) {
        const img = el("img");
        img.alt = "";
        img.src = "api/family/" + encodeURIComponent(p.id) + "/photo?v=" + p.photo;
        pic.append(img);
      } else {
        pic.textContent = initials(p.name);
      }
      const main = el("div", "pmain");
      const title = el("div", "ptitle");
      title.append(el("strong", "", p.name));
      if (p.owner) title.append(el("span", "badge", t.owner));
      else if (p.admin) title.append(el("span", "badge", t.admin_badge));
      main.append(title);
      if (p.username) main.append(el("small", "muted", p.username));
      if (!p.account) main.append(el("p", "warnline", t.no_account));
      else if (p.phones.length) main.append(phoneList(p.phones));
      else main.append(el("p", "warnline", t.no_phone));

      const actions = el("div", "pactions");
      const photoBtn = el("button", "ghost small", p.photo ? t.change_photo : t.add_photo);
      photoBtn.type = "button";
      photoBtn.onclick = () => { photoTarget = { id: p.id, button: photoBtn }; $("photo-input").value = ""; $("photo-input").click(); };
      actions.append(photoBtn);
      if (p.account) {
        const lab = el("label", "switch");
        const cb = el("input");
        cb.type = "checkbox";
        cb.checked = p.on_tablet;
        cb.onchange = async () => {
          cb.disabled = true;
          try {
            const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/tablet", { show: cb.checked });
            if (!r.ok) throw new Error(errorText(r.data, r.status));
            p.on_tablet = cb.checked;
            li.classList.toggle("off", !cb.checked);
            renderPreview();
          } catch (e) {
            cb.checked = !cb.checked;
            if (e.message !== "login") $("family-error").textContent = e.message;
          } finally {
            cb.disabled = false;
          }
        };
        lab.title = t.on_tablet_title;
        lab.append(cb, el("span", "", t.on_tablet));
        actions.append(lab);
      }
      actions.append(orderButtons(people, i));
      const box = el("div", "actbox");
      box.hidden = true;
      if (!p.admin) {
        const more = el("div", "more");
        if (p.account) more.append(smallButton(t.new_password, () => openPassword(p, box)));
        const rm = smallButton(t.remove, () => openRemove(p, box));
        rm.className = "danger small";
        more.append(rm);
        actions.append(more);
      }
      li.append(pic, main, actions, box);
      ul.append(li);
    });

    const loose = $("loose");
    loose.replaceChildren();
    if ((familyData.loose_phones || []).length) {
      loose.append(el("h2", "", t.loose_title), el("p", "muted", t.loose_help));
      loose.append(phoneList(familyData.loose_phones));
    }

    const im = $("immich");
    im.replaceChildren();
    const ph = familyData.photos || {};
    if (ph.enabled) {
      im.append(el("h2", "", t.immich_title));
      if (!ph.reachable) {
        im.append(el("p", "warnline", t.immich_down));
      } else if (!(ph.users || []).length) {
        im.append(el("p", "muted", t.immich_none));
      } else {
        const l = el("ul", "plain");
        ph.users.forEach((u) => {
          const li = el("li");
          li.append(el("strong", "", u.name + " "), el("small", "muted", u.email + " · "),
            el("small", u.in_album ? "okline" : "warnline", u.in_album ? t.in_album : t.not_in_album));
          l.append(li);
        });
        im.append(l);
        if (ph.users.some((u) => !u.in_album)) {
          const b = el("button", "small", t.share_all);
          b.type = "button";
          b.onclick = async () => {
            b.disabled = true;
            const r = await api("POST", "family/share-album", {}).catch(() => null);
            if (r && r.ok) loadFamily();
            else { b.disabled = false; $("family-error").textContent = r ? errorText(r.data, r.status) : ""; }
          };
          im.append(b);
        }
      }
    }
  }

  function smallButton(text, onclick) {
    const b = el("button", "ghost small", text);
    b.type = "button";
    b.onclick = onclick;
    return b;
  }

  // Each phone with a "Send a test" button (a notification to that phone only).
  function phoneList(phones) {
    const ul = el("ul", "phonelist");
    phones.forEach((ph) => {
      const li = el("li");
      const note = el("span", "note");
      const b = smallButton(t.test_phone, async () => {
        b.disabled = true;
        note.className = "note muted";
        note.textContent = t.uploading;
        try {
          const r = await api("POST", "family/phone-test", { entity: ph.entity });
          note.className = "note " + (r.ok ? "okline" : "warnline");
          note.textContent = r.ok ? t.test_sent : errorText(r.data, r.status);
        } catch (e) {
          note.textContent = e.message === "login" ? "" : e.message;
        } finally {
          b.disabled = false;
        }
      });
      li.append(el("span", "", "📱 " + ph.name), b, note);
      ul.append(li);
    });
    return ul;
  }

  // Up / down: the order of the tiles on the tablet's call screen (and of this list).
  function orderButtons(people, i) {
    const box = el("div", "order");
    const move = async (delta) => {
      const ids = people.map((x) => x.id);
      [ids[i], ids[i + delta]] = [ids[i + delta], ids[i]];
      try {
        const r = await api("POST", "family/order", { order: ids });
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        [people[i], people[i + delta]] = [people[i + delta], people[i]];
        renderFamily();
      } catch (e) {
        if (e.message !== "login") $("family-error").textContent = e.message;
      }
    };
    const up = smallButton("↑", () => move(-1));
    const down = smallButton("↓", () => move(1));
    up.title = up.ariaLabel = t.move_up;
    down.title = down.ariaLabel = t.move_down;
    up.disabled = i === 0;
    down.disabled = i === people.length - 1;
    box.append(up, down);
    return box;
  }

  function openRemove(p, box) {
    box.className = "actbox danger";
    box.replaceChildren(el("h3", "", fmt(t.remove_title, { name: p.name })),
      el("p", "", fmt(t.remove_help, { n: p.phones.length })));
    let cb = null;
    if (p.immich) {
      const lab = el("label", "switch");
      cb = el("input");
      cb.type = "checkbox";
      lab.append(cb, el("span", "", fmt(t.remove_immich, { email: p.immich.email })));
      box.append(lab);
    }
    const err = el("p", "form-error");
    const go = el("button", "danger", fmt(t.remove_confirm, { name: p.name }));
    go.type = "button";
    go.onclick = async () => {
      go.disabled = true;
      err.textContent = "";
      try {
        const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/remove", { immich: !!(cb && cb.checked) });
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        $("family-error").textContent = "";
        await loadFamily();
        $("family-notice").textContent = fmt(r.data.immich === false ? t.removed_immich_failed : t.removed, { name: p.name });
      } catch (e) {
        if (e.message !== "login") err.textContent = e.message;
        go.disabled = false;
      }
    };
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.append(err, buttons);
    box.hidden = false;
  }

  async function openPassword(p, box) {
    box.className = "actbox";
    const input = el("input");
    input.type = "text";
    input.autocomplete = "off";
    input.spellcheck = false;
    const extra = p.immich ? fmt(t.password_help_immich, { email: p.immich.email }) : "";
    const err = el("p", "form-error");
    const go = el("button", "", t.password_set);
    go.type = "button";
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.replaceChildren(el("h3", "", fmt(t.password_title, { name: p.name })),
      el("p", "muted", fmt(t.password_help, { immich: extra })), input, err, buttons);
    box.hidden = false;
    const r = await api("POST", "family/suggest", { name: "" }).catch(() => null);
    if (r && r.ok && !input.value) input.value = r.data.password;
    input.focus();
    go.onclick = async () => {
      go.disabled = true;
      err.textContent = "";
      try {
        const res = await api("POST", "family/" + encodeURIComponent(p.id) + "/password", { password: input.value });
        if (!res.ok) throw new Error(errorText(res.data, res.status));
        const d = res.data;
        const msg = el("div", "message");
        const text = el("span", "", messageFor(d));
        const copy = smallButton(t.copy, () => copyText(text, copy));
        msg.append(copy, text);
        const done = el("div", "buttons");
        done.append(smallButton(t.close, () => { box.hidden = true; }));
        const checks = el("ul", "checks");
        checks.append(fact("ok", fmt(t.password_done, { name: d.name })));
        if (d.immich === false) checks.append(fact("bad", t.password_immich_failed));
        box.replaceChildren(el("h3", "", fmt(t.password_title, { name: d.name })), checks,
          el("p", "", fmt(t.send_this, { name: d.name })), msg, done);
      } catch (e) {
        if (e.message !== "login") err.textContent = e.message;
        go.disabled = false;
      }
    };
  }

  // The message to send a family member (new account or new password).
  function messageFor(d) {
    const vals = {
      name: d.name.split(/\s+/)[0], senior: d.senior, care: d.care || "", username: d.username,
      password: d.password, email: d.email || "", photos: d.photos || "", album: d.album || ""
    };
    vals.photos = d.immich ? fmt(t.message_photos, vals) : "";
    return fmt(t.message, vals);
  }

  async function copyText(node, button) {
    try {
      await navigator.clipboard.writeText(node.textContent);
    } catch (e) {
      const range = document.createRange();
      range.selectNodeContents(node);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      document.execCommand("copy");
    }
    const label = button.textContent;
    button.textContent = t.copied;
    setTimeout(() => { button.textContent = label; }, 2000);
  }

  // Square-crop to 512 px JPEG in the browser: small upload, same look on every tablet tile.
  function cropToSquare(file) {
    return new Promise((resolve, reject) => {
      const url = URL.createObjectURL(file);
      const img = new Image();
      img.onload = () => {
        const side = Math.min(img.naturalWidth, img.naturalHeight);
        const size = Math.min(512, side);
        const c = document.createElement("canvas");
        c.width = c.height = size;
        const ctx = c.getContext("2d");
        ctx.fillStyle = "#fff";
        ctx.fillRect(0, 0, size, size);
        ctx.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, size, size);
        URL.revokeObjectURL(url);
        c.toBlob((b) => (b ? resolve(b) : reject(new Error("encode"))), "image/jpeg", 0.88);
      };
      img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("photo_type")); };
      img.src = url;
    });
  }

  async function photoChosen() {
    const file = $("photo-input").files[0];
    const target = photoTarget;
    if (!file || !target) return;
    const btn = target.button;
    const label = btn.textContent;
    btn.disabled = true;
    btn.textContent = t.uploading;
    $("family-error").textContent = "";
    try {
      const blob = await cropToSquare(file);
      const r = await api("PUT", "family/" + encodeURIComponent(target.id) + "/photo", undefined, blob);
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      await loadFamily();
    } catch (e) {
      if (e.message !== "login") {
        $("family-error").textContent = fmt(t.photo_failed, { e: t[e.message] || e.message });
        btn.textContent = label;
        btn.disabled = false;
      }
    }
  }

  // ------------------------------------------------------------------ add a person
  const FIELDS = ["name", "username", "email", "password"];
  let usernameTouched = false;

  function fieldState(name, state, code) {
    const f = document.querySelector('.field[data-f="' + name + '"]');
    if (!f) return;
    f.classList.remove("ok", "bad", "checking");
    if (state) f.classList.add(state);
    f.querySelector(".status").textContent = state === "ok" ? "✔" : state === "bad" ? "✕" : "";
    f.querySelector(".msg").textContent = code ? t[code] || code : "";
  }

  async function openAdd() {
    $("add-result").hidden = true;
    $("add-form").hidden = false;
    $("add-open").hidden = true;
    $("f-email-wrap").hidden = !info.photos;
    $("add-intro").textContent = info.photos ? t.add_intro_photos : t.add_intro_ha;
    FIELDS.forEach((n) => { $("f-" + n).value = ""; fieldState(n, null); });
    $("add-error").textContent = "";
    usernameTouched = false;
    const r = await api("POST", "family/suggest", { name: "" }).catch(() => null);
    if (r && r.ok) $("f-password").value = r.data.password;
    $("f-name").focus();
  }

  function closeAdd() {
    $("add-form").hidden = true;
    $("add-open").hidden = false;
  }

  let suggestTimer = null;
  function nameTyped() {
    if (usernameTouched) return;
    clearTimeout(suggestTimer);
    suggestTimer = setTimeout(async () => {
      const r = await api("POST", "family/suggest", { name: $("f-name").value }).catch(() => null);
      if (r && r.ok && !usernameTouched) {
        $("f-username").value = r.data.username;
        if (r.data.username) check("username");
      }
    }, 300);
  }

  async function check(name) {
    const value = $("f-" + name).value;
    if (name === "name") return fieldState("name", value.trim() ? "ok" : null);
    if (name === "password") {
      return fieldState("password", value.length >= 8 && !/\s/.test(value) ? "ok" : "bad",
        value.length >= 8 && !/\s/.test(value) ? null : "password_invalid");
    }
    if (!value.trim()) return fieldState(name, null);
    fieldState(name, "checking");
    const r = await api("POST", "family/check", { field: name, value }).catch(() => null);
    if ($("f-" + name).value !== value) return; // typed on meanwhile
    if (!r || !r.ok) return fieldState(name, null);
    fieldState(name, r.data.state, r.data.code);
  }

  async function submitAdd(ev) {
    ev.preventDefault();
    const btn = $("add-submit");
    btn.disabled = true;
    btn.textContent = t.uploading;
    $("add-error").textContent = "";
    const body = {};
    FIELDS.forEach((n) => { body[n] = $("f-" + n).value; });
    try {
      const r = await api("POST", "family", body);
      if (r.status === 422) {
        const errs = r.data.errors || {};
        Object.keys(errs).forEach((k) => {
          if (k) fieldState(k, "bad", errs[k]);
          else $("add-error").textContent = t[errs[k]] || errs[k];
        });
        return;
      }
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      showAdded(r.data);
      loadFamily();
    } catch (e) {
      if (e.message !== "login") $("add-error").textContent = e.message;
    } finally {
      btn.disabled = false;
      btn.textContent = t.add_submit;
    }
  }

  function showAdded(d) {
    closeAdd();
    $("add-open").hidden = true;
    $("add-result").hidden = false;
    $("add-result-title").textContent = fmt(t.added_title, { name: d.name });
    const checks = $("add-result-checks");
    checks.replaceChildren();
    checks.append(fact(d.person ? "ok" : "warn", d.person ? t.added_ha : t.added_ha_noperson));
    if ("immich" in d) {
      checks.append(d.immich ? fact("ok", t.added_immich) : fact("bad", fmt(t.added_immich_failed, { d: d.immich_detail || "?" })));
    }
    $("add-result-send").textContent = fmt(t.send_this, { name: d.name });
    $("add-message").textContent = messageFor(d);
  }

  // ------------------------------------------------------------------ tablet
  let tabletData = null;

  async function loadTablet() {
    $("tablet-error").textContent = "";
    $("tablet-refresh").disabled = true;
    try {
      const r = await api("GET", "tablet");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      tabletData = r.data;
      renderTablet();
    } catch (e) {
      if (e.message !== "login") $("tablet-error").textContent = e.message;
    } finally {
      $("tablet-refresh").disabled = false;
    }
  }

  function renderTablet() {
    const d = tabletData;
    $("tablet-sub").textContent = d.ago === null || d.ago === undefined ? t.tablet_never
      : d.ago < 180 ? fmt(t.tablet_seen, { ago: ago(d.ago) }) : fmt(t.tablet_old, { ago: ago(d.ago) });
    if (document.activeElement !== $("note-input")) $("note-input").value = d.note || "";
    $("note-input").maxLength = d.note_max || 255;
    noteCount();
    $("ring-box").hidden = !info.meet;
    const ringing = d.ringing === "on";
    $("ring-state").className = ringing ? "warnline" : "muted";
    $("ring-state").textContent = ringing ? t.ring_is_on : t.ring_is_off;
    $("ring-on").disabled = ringing;
    $("ring-off").disabled = !ringing;
    $("pair-show").disabled = !d.link;
    if (!d.link) $("tablet-error").textContent = t.no_link;
  }

  function noteCount() {
    $("note-count").textContent = fmt(t.note_count, { n: $("note-input").value.length, max: $("note-input").maxLength });
  }

  async function saveNote(text) {
    $("note-ok").textContent = "";
    $("tablet-error").textContent = "";
    $("note-save").disabled = $("note-clear").disabled = true;
    try {
      const r = await api("POST", "tablet/note", { note: text });
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      $("note-input").value = r.data.note;
      noteCount();
      $("note-ok").textContent = r.data.note ? t.note_saved : t.note_cleared;
    } catch (e) {
      if (e.message !== "login") $("tablet-error").textContent = e.message;
    } finally {
      $("note-save").disabled = $("note-clear").disabled = false;
    }
  }

  async function ring(on) {
    $("tablet-error").textContent = "";
    $("ring-on").disabled = $("ring-off").disabled = true;
    try {
      const r = await api("POST", "tablet/ring", { on });
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      tabletData.ringing = r.data.ringing;
    } catch (e) {
      if (e.message !== "login") $("tablet-error").textContent = e.message;
    }
    renderTablet();
  }

  function showPairing(show) {
    $("pair-box").hidden = !show;
    $("pair-show").hidden = show;
    if (show) {
      $("pair-link").textContent = tabletData.link;
      $("pair-qr").src = "api/tablet/qr.svg?t=" + Date.now();
    } else {
      $("pair-link").textContent = "";
      $("pair-qr").removeAttribute("src");
    }
  }

  // ------------------------------------------------------------------ start
  async function init() {
    let r = null;
    try { r = await api("GET", "session"); } catch (e) { /* shown below */ }
    info = (r && r.data) || {};
    t = TEXTS[info.lang] || TEXTS.en;
    translate();
    $("login-form").addEventListener("submit", submitLogin);
    $("logout").onclick = async () => { await api("POST", "logout", {}).catch(() => {}); location.reload(); };
    $("status-refresh").onclick = loadStatus;
    $("add-open").onclick = openAdd;
    $("add-cancel").onclick = closeAdd;
    $("add-form").addEventListener("submit", submitAdd);
    $("add-result-close").onclick = () => { $("add-result").hidden = true; $("add-open").hidden = false; };
    $("copy-message").onclick = () => copyText($("add-message"), $("copy-message"));
    $("photo-input").addEventListener("change", photoChosen);
    $("tablet-refresh").onclick = loadTablet;
    $("note-form").addEventListener("submit", (ev) => { ev.preventDefault(); saveNote($("note-input").value); });
    $("note-clear").onclick = () => saveNote("");
    $("note-input").addEventListener("input", noteCount);
    $("ring-on").onclick = () => ring(true);
    $("ring-off").onclick = () => ring(false);
    $("pair-show").onclick = () => showPairing(true);
    $("pair-hide").onclick = () => showPairing(false);
    $("pair-copy").onclick = () => copyText($("pair-link"), $("pair-copy"));
    $("f-name").addEventListener("input", nameTyped);
    $("f-username").addEventListener("input", () => { usernameTouched = true; });
    FIELDS.forEach((n) => $("f-" + n).addEventListener("change", () => check(n)));
    if (info.user) startApp(); else showLogin();
    // Keep the status fresh while it is shown.
    setInterval(() => {
      if ($("app").hidden || document.hidden) return;
      if (page === "status") loadStatus();
      if (page === "tablet") loadTablet();
    }, 30000);
  }

  init();
})();
