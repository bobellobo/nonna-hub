// Service worker of the family's app (/family/): shows notifications, even with the app closed.
// The message is made by admin/push.py: {title, body, id, at}. No offline cache: the page needs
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
    tag: m.id || "nonnahub"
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
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((all) => {
    const open = all.find((c) => new URL(c.url).pathname.startsWith("/family/"));
    return open ? open.focus() : self.clients.openWindow("/family/");
  }));
});
