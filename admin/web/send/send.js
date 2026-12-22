// The family's "Send a photo" page (admin/server.py, /send/). Each photo is resized here, on the
// phone (1920 px JPEG + a 320 px thumbnail), so uploads are small and the server needs no image
// library; re-encoding also drops the photo's metadata (GPS location included).
(function () {
  "use strict";

  const TEXTS = {
    en: {
      title: "Send a photo to {senior}", brand_sub: "Family photos", login_intro: "Log in with the username and password from your invitation message.",
      username: "Username", password: "Password", mfa_code: "Two-factor code", login: "Log in", logout: "Log out",
      invalid_auth: "Wrong username or password.", invalid_code: "Wrong two-factor code.",
      mfa_required: "This account uses two-factor authentication: enter the code from your app.",
      throttled: "Too many attempts. Try again in {s} seconds.", login_failed: "Home Assistant could not log you in right now.",
      choose: "Choose photos", choose_help: "They appear in {senior}'s slideshow. You can choose several at once.",
      recent: "Recent photos", none_yet: "No photos yet. Yours will be the first!",
      sending: "Sending…", sent: "Sent", preparing: "Preparing…",
      unreadable: "This photo can't be read on this phone. Try another one, or a screenshot of it.",
      not_jpeg: "This photo can't be read on this phone. Try another one, or a screenshot of it.",
      too_big: "This photo is too large.", disk_full: "The server is full: tell the person who set up NonnaHub.",
      too_many: "There are too many photos: delete some old ones first.", photos_off: "Photos are not turned on for this tablet.",
      offline: "Not sent: check your connection and try again.", error: "Something went wrong ({e}).",
      from_you: "From you", from: "From {name}", remove: "Delete", remove_confirm: "Delete this photo from {senior}'s slideshow?",
      logged_as: "Logged in as {name}", language: "Language",
      ago_now: "just now", ago_m: "{n} min ago", ago_h: "{n} h ago", ago_d: "{n} d ago"
    },
    fr: {
      title: "Envoyer une photo à {senior}", brand_sub: "Photos de famille", login_intro: "Connectez-vous avec le nom d'utilisateur et le mot de passe de votre message d'invitation.",
      username: "Nom d'utilisateur", password: "Mot de passe", mfa_code: "Code à deux facteurs", login: "Se connecter", logout: "Se déconnecter",
      invalid_auth: "Nom d'utilisateur ou mot de passe incorrect.", invalid_code: "Code à deux facteurs incorrect.",
      mfa_required: "Ce compte utilise l'authentification à deux facteurs : saisissez le code de votre application.",
      throttled: "Trop de tentatives. Réessayez dans {s} secondes.", login_failed: "Home Assistant ne peut pas vous connecter pour le moment.",
      choose: "Choisir des photos", choose_help: "Elles apparaissent dans le diaporama de {senior}. Vous pouvez en choisir plusieurs.",
      recent: "Photos récentes", none_yet: "Pas encore de photos. La vôtre sera la première !",
      sending: "Envoi…", sent: "Envoyée", preparing: "Préparation…",
      unreadable: "Cette photo ne peut pas être lue sur ce téléphone. Essayez-en une autre, ou une capture d'écran.",
      not_jpeg: "Cette photo ne peut pas être lue sur ce téléphone. Essayez-en une autre, ou une capture d'écran.",
      too_big: "Cette photo est trop grande.", disk_full: "Le serveur est plein : prévenez la personne qui a installé NonnaHub.",
      too_many: "Il y a trop de photos : supprimez-en d'anciennes d'abord.", photos_off: "Les photos ne sont pas activées pour cette tablette.",
      offline: "Non envoyée : vérifiez votre connexion et réessayez.", error: "Une erreur s'est produite ({e}).",
      from_you: "De vous", from: "De {name}", remove: "Supprimer", remove_confirm: "Supprimer cette photo du diaporama de {senior} ?",
      logged_as: "Connecté : {name}", language: "Langue",
      ago_now: "à l'instant", ago_m: "il y a {n} min", ago_h: "il y a {n} h", ago_d: "il y a {n} j"
    }
  };
  const LANG_NAMES = { en: "English", fr: "Français" };
  const LANG_KEY = "nonnahub_send_lang"; // this browser's choice; the setup language otherwise
  const PHOTO_SIDE = 1920, THUMB_SIDE = 320;

  const $ = (id) => document.getElementById(id);
  let t = TEXTS.en;
  let info = {};

  function fmt(s, vals) {
    return String(s).replace(/\{(\w+)\}/g, (m, k) => (vals && k in vals ? vals[k] : m));
  }

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }

  function ago(at) {
    const s = Math.max(0, Date.now() / 1000 - at);
    if (s < 60) return t.ago_now;
    if (s < 3600) return fmt(t.ago_m, { n: Math.round(s / 60) });
    if (s < 86400) return fmt(t.ago_h, { n: Math.round(s / 3600) });
    return fmt(t.ago_d, { n: Math.round(s / 86400) });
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
  function savedLang() {
    try { return localStorage.getItem(LANG_KEY); } catch (e) { return null; }
  }

  function setLang(lang) {
    t = TEXTS[lang] || TEXTS.en;
    document.documentElement.lang = TEXTS[lang] ? lang : "en";
    const vals = { senior: info.senior || "Nonna" };
    document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = fmt(t[e.dataset.t] || "", vals); });
    $("title").textContent = fmt(t.title, vals);
    $("choose-help").textContent = fmt(t.choose_help, vals);
    $("send-head").dataset.sheet = t.brand_sub;
    document.title = fmt(t.title, vals);
    $("who").textContent = info.user ? fmt(t.logged_as, { name: info.user }) : "";
  }

  // The same menu on the login box and in the brand bar.
  function langMenu(current) {
    ["lg-lang", "nav-lang"].forEach((id) => {
      const sel = $(id);
      sel.replaceChildren();
      Object.entries(LANG_NAMES).forEach(([code, name]) => {
        const o = el("option", null, name);
        o.value = code;
        o.lang = code;
        o.selected = code === current;
        sel.append(o);
      });
      sel.onchange = () => {
        try { localStorage.setItem(LANG_KEY, sel.value); } catch (e) { /* private mode: this visit only */ }
        ["lg-lang", "nav-lang"].forEach((other) => { $(other).value = sel.value; });
        setLang(sel.value);
        if (!$("app").hidden) loadList();
      };
    });
  }

  // ------------------------------------------------------------------ login
  function showLogin() {
    $("app").hidden = true;
    $("login-wrap").hidden = false;
    info.user = null;
    setLang(document.documentElement.lang);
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
    await api("POST", "logout", {}).catch(() => null);
    showLogin();
  }

  // ------------------------------------------------------------------ resizing
  async function decode(file) {
    if (window.createImageBitmap) {
      try { return await createImageBitmap(file, { imageOrientation: "from-image" }); } catch (e) { /* try <img> */ }
    }
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      return img;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  function encode(src, side, quality) {
    const w = src.naturalWidth || src.width, h = src.naturalHeight || src.height;
    const scale = Math.min(1, side / Math.max(w, h));
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(w * scale));
    c.height = Math.max(1, Math.round(h * scale));
    const g = c.getContext("2d");
    g.fillStyle = "#fff"; // transparent PNGs: white, not black
    g.fillRect(0, 0, c.width, c.height);
    g.drawImage(src, 0, 0, c.width, c.height);
    return new Promise((ok, fail) => c.toBlob((b) => (b ? ok(b) : fail(new Error("encode"))), "image/jpeg", quality));
  }

  function base64(blob) {
    return new Promise((ok, fail) => {
      const r = new FileReader();
      r.onload = () => ok(String(r.result).split(",", 2)[1]);
      r.onerror = () => fail(r.error);
      r.readAsDataURL(blob);
    });
  }

  // ------------------------------------------------------------------ sending
  async function sendFiles(files) {
    const queue = $("queue");
    queue.replaceChildren();
    const rows = Array.from(files).map((file) => {
      const li = el("li");
      const img = el("img");
      img.alt = "";
      const state = el("span", "state", t.preparing);
      li.append(img, state);
      queue.append(li);
      return { file, img, state };
    });
    $("files").disabled = true;
    let sent = 0;
    for (const row of rows) {
      try {
        let photo, thumb;
        try {
          const src = await decode(row.file);
          photo = await encode(src, PHOTO_SIDE, 0.85);
          thumb = await encode(src, THUMB_SIDE, 0.8);
          if (src.close) src.close();
        } catch (e) {
          row.state.textContent = t.unreadable;
          row.state.className = "state badline";
          continue;
        }
        row.img.src = URL.createObjectURL(thumb);
        row.state.textContent = t.sending;
        const r = await api("POST", "photos", { photo: await base64(photo), thumb: await base64(thumb) });
        row.state.textContent = r.ok ? t.sent : errorText(r.data, r.status);
        row.state.className = "state " + (r.ok ? "okline" : "badline");
        if (r.ok) sent++;
      } catch (e) {
        if (e.message === "login") return;
        row.state.textContent = t.offline;
        row.state.className = "state badline";
      }
    }
    $("files").disabled = false;
    $("files").value = "";
    if (sent) loadList();
  }

  // ------------------------------------------------------------------ list
  async function loadList() {
    let r;
    try {
      r = await api("GET", "photos");
    } catch (e) {
      return;
    }
    const grid = $("grid");
    grid.replaceChildren();
    const items = r.ok && Array.isArray(r.data) ? r.data : [];
    $("empty").hidden = items.length > 0 || !r.ok;
    items.forEach((p) => {
      const li = el("li");
      const img = el("img");
      img.alt = "";
      img.loading = "lazy";
      img.src = "api/photos/" + encodeURIComponent(p.id) + "/thumb";
      const meta = el("div", "meta");
      meta.append(el("strong", null, p.mine ? t.from_you : fmt(t.from, { name: p.name })), el("span", "muted", ago(p.at)));
      if (p.mine) {
        const b = el("button", "btn danger small", t.remove);
        b.type = "button";
        b.onclick = async () => {
          if (!confirm(fmt(t.remove_confirm, { senior: info.senior || "Nonna" }))) return;
          b.disabled = true;
          const res = await api("POST", "photos/" + encodeURIComponent(p.id) + "/delete", {}).catch(() => null);
          if (res && res.ok) li.remove(); else b.disabled = false;
          $("empty").hidden = grid.children.length > 0;
        };
        meta.append(b);
      }
      li.append(img, meta);
      grid.append(li);
    });
  }

  function startApp() {
    $("app").hidden = false;
    setLang(document.documentElement.lang);
    loadList();
  }

  // ------------------------------------------------------------------ start
  async function init() {
    $("login").addEventListener("submit", submitLogin);
    $("logout").onclick = logout;
    $("files").onchange = (ev) => { if (ev.target.files.length) sendFiles(ev.target.files); };
    try {
      const r = await fetch("api/session", { credentials: "same-origin", cache: "no-store" });
      info = await r.json();
    } catch (e) {
      info = {};
    }
    const lang = TEXTS[savedLang()] ? savedLang() : (TEXTS[info.lang] ? info.lang : "en");
    langMenu(lang);
    setLang(lang);
    if (info.photos === false) {
      $("off-wrap").hidden = false;
      return;
    }
    if (info.user) startApp(); else showLogin();
  }

  init();
})();
