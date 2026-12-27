// Service worker of the family's app (/family/): shows notifications, even with the app closed.
// The message is made by admin/push.py: {title, body, id, at, kind}
// (kind, for the real alerts: call, answered, no_answer, note_seen). No offline cache: the page needs
// the server anyway, and an old copy must never outlive an update.
"use strict";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (e) => {
  let m = {};
  try { m = e.data.json(); } catch (err) { /* shown without details: iPhones require a notification */ }
  const time = m.at ? new Date(m.at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "";
  const shown = self.registration.showNotification(m.title || "NonnaHub", {
    body: String(m.body || "").replace("{time}", time),
    icon: "icon-192.png",
    badge: "badge.png",
    tag: m.id || "nonnahub",
    data: { kind: m.kind || "" }
  });
  // Tells the server it arrived, so the page can show how long it took.
  const told = m.id ? fetch("api/push/received", {
    method: "POST", credentials: "same-origin",
    headers: { "X-NonnaHub": "1", "Content-Type": "application/json" },
    body: JSON.stringify({ id: m.id })
  }).catch(() => null) : null;
  e.waitUntil(Promise.all([shown, told]));
});

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  // A call opens the app on its Join button. Not the call itself: a home-screen app on an iPhone
  // can't be relied on to open another site from a notification.
  const kind = (e.notification.data || {}).kind;
  const call = kind === "call" || kind === "answered";
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((all) => {
    const open = all.find((c) => new URL(c.url).pathname.startsWith("/family/"));
    const page = call ? "call" : kind === "no_answer" ? "ring" : kind === "note_seen" ? "note" : "";
    if (!open) return self.clients.openWindow("/family/" + (page ? "#" + page : ""));
    if (page) open.postMessage(page);
    return open.focus();
  }));
});
