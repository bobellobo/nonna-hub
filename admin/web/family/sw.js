// Service worker of the family's app (/family/): shows notifications, even with the app closed.
// The message is made by admin/alerts.py: {title, body, id, at, kind, silent}, and for the tablet's
// call {call: its ID, answer, decline: the buttons' texts}
// (kind: call, sent again and again while it rings, then call_answered or call_missed with the same
// id, which replaces it; answered, no_answer, note_seen). No offline cache: the page needs
// the server anyway, and an old copy must never outlive an update.
"use strict";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (e) => {
  let m = {};
  try { m = e.data.json(); } catch (err) { /* shown without details: iPhones require a notification */ }
  const time = m.at ? new Date(m.at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "";
  const ringing = m.kind === "call" && !!m.call;
  const options = {
    body: String(m.body || "").replace("{time}", time),
    icon: "icon-192.png",
    badge: "badge.png",
    tag: m.id || "nonnahub",
    silent: !!m.silent,
    data: { kind: m.kind || "", call: m.call || "" }
  };
  if (ringing) {
    options.renotify = true; // sounds again each time, although it replaces the last one
    options.requireInteraction = true;
    options.vibrate = [800, 400, 800, 400, 800];
    // Android and computers; an iPhone shows no buttons: a tap opens the app.
    options.actions = [{ action: "answer", title: m.answer || "✓" }, { action: "decline", title: m.decline || "✕" }];
  }
  const windows = self.clients.matchAll({ type: "window", includeUncontrolled: true }).catch(() => []);
  // "Answered" makes no sound over the app on screen: whoever rang is already in the video call.
  const shown = windows.then((all) => {
    if (m.kind === "answered" && all.some((c) => c.visibilityState === "visible")) options.silent = true;
    return self.registration.showNotification(m.title || "NonnaHub", options);
  });
  // The app, if it is open: it shows the call at once, or stops showing it.
  const app = windows.then((all) => all.forEach((c) => c.postMessage("refresh")));
  // Tells the server it arrived, so the page can show how long it took.
  const told = m.id ? fetch("api/push/received", {
    method: "POST", credentials: "same-origin",
    headers: { "X-NonnaHub": "1", "Content-Type": "application/json" },
    body: JSON.stringify({ id: m.id })
  }).catch(() => null) : null;
  e.waitUntil(Promise.all([shown, told, app]));
});

// Answer or Decline, pressed on the notification. Tried again: the tablet waits for it.
async function reply(what, id) {
  const sub = await self.registration.pushManager.getSubscription().catch(() => null);
  for (let i = 0; i < 4; i++) {
    try {
      const res = await fetch("api/call/" + what, {
        method: "POST", credentials: "same-origin", keepalive: true,
        headers: { "X-NonnaHub": "1", "Content-Type": "application/json" },
        body: JSON.stringify({ id, endpoint: sub ? sub.endpoint : null })
      });
      if (res.status < 500) return;
    } catch (err) { /* no connection */ }
    await new Promise((r) => setTimeout(r, 1500));
  }
}

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const d = e.notification.data || {};
  if (e.action === "decline") return e.waitUntil(reply("decline", d.call));
  // Answer opens the app straight in the video call. Answered from here too, before the app has
  // loaded: answering twice does nothing more.
  const answer = e.action === "answer" && d.call ? "answer=" + d.call : "";
  if (answer) e.waitUntil(reply("answer", d.call));
  // A tap elsewhere on a ringing call opens the app, which shows it with Answer and Decline; on one
  // already answered, the app on its Join button: nobody's camera starts by surprise.
  const kind = d.kind;
  const call = kind === "call_answered" || kind === "answered";
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((all) => {
    const open = all.find((c) => new URL(c.url).pathname.startsWith("/family/"));
    const page = answer || (call ? "call" : ["call", "call_missed", "no_answer"].includes(kind) ? "ring" : kind === "note_seen" ? "note" : "");
    if (!open) return self.clients.openWindow("/family/" + (page ? "#" + page : ""));
    if (page) open.postMessage(page);
    return open.focus();
  }));
});
