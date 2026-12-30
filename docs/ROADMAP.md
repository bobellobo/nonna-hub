# Roadmap

What is left to check, to do, and put off. Keep this file current when you finish or postpone something; remove finished work once it is checked.

Constraints (see CLAUDE.md): work in the `develop` worktree and merge into `main` only once validated, test risky changes on a throwaway compose project, never weaken the call and ring path (the hub, `admin`, Web Push) to save memory.

## Start here: to check on real devices
Released, but so far tested only in a headless browser, the preview or a scratch server.
- [ ] **Phones, alerts:** a phone locked for 30+ minutes (`./INSTALL.sh logs admin`: "alert … received by a phone … after N s"); the "no answer" alert; the repeated call alert on a locked Android phone, with a long ringtone as the app's notification sound; Answer from the notification; the "message seen" notification. If calls are still missed: the ntfy app as an option.
- [ ] **iPhone:** notifications (do the repeated alerts pile up?), sending photos (HEIC → JPEG on pick). Also a HEIC photo from an Android phone.
- [ ] **Video call inside the family app** (checked with a throwaway Jitsi and headless Chromium, then with real calls both ways between a tablet and an iPhone, picture and sound good). On an Android phone and an iPhone, from the home-screen app and the browser: Call opens the call and rings, Answer from the page and from the notification (Android, app closed), the camera and microphone question (an iPhone may ask at each call: WebKit bug 215884), sound both ways, switching cameras, the phone locked or another app opened during a call, Android's Back button. If it fails on iPhones: keep the separate page (`NonnaCall.link`) for them.
- [ ] **Tablet, same change:** a call in Fully Kiosk with `client/meetcall.js`, the call closing by itself 30 seconds after the family left, Jitsi's logo and messages gone.
- [ ] **Real tablet:** the "Calling…" and Answer screens, the ringing tone in Fully Kiosk, "OK, I've seen it" (button size, long note), "Note from <name>", notes on photos, the page reloading itself after an update.
- [ ] **Phone as a tablet**, on an entry-level phone (8 Cortex-A53 cores, 2 GB RAM): the layouts upright and on its side. A call in Chrome: calls in Fully Kiosk there had a long video delay, cause unknown (processor, Wi-Fi or web view).
- [ ] **Tablet requirements for video calls** (Android 10, 4 GB, mid-range processor from 2020) are estimates: a 5-minute call on a mid-range tablet running Fully Kiosk.
- [ ] **Jitsi's Java heap caps** (jvb 512m, jicofo 256m): a 2- and a 3-person call, with the measurements below.
- [ ] **Photos, ways to play them** (checked in the preview with headless Chromium): on the real tablet, the arrows (size, reach), the slide's smoothness, the photo frame left on for a day, and Fully Kiosk's "Go back to Start URL on idle", which closes the photos (longer or off for Arrows and Photo frame).
- [ ] **Light / dark / system theme** in the dashboard and the family app: on a phone, the choice kept by the home-screen app, both looks during a call and while the tablet rings.
- [ ] **Family app, sending many photos:** on an iPhone, 20 photos, then 20 more while the first are being sent. The wait before the photo list closes is iOS's own (WebKit bug 254616: about 1 minute for 60 photos since iOS 16.4, JPEG or HEIC; `accept` doesn't change it).
- [ ] **Photos, one at a time:** on phones, tapping a photo to change its note (keyboard open) or delete it, and a call from the tablet arriving meanwhile.
- [ ] **Dashboard, family cards:** the three-dot menu and the square checkboxes on a phone, with a real photo upload from the menu on an iPhone.

## Next, in this order
1. [ ] **TURN relay over TLS/443**, for networks that block UDP (people connect but don't see each other).
2. [ ] **Measurements during calls** (see Measurements).
3. [ ] **Video call quality.** Cap what the tablet sends (360p or 480p, `resolution` / `constraints` in `CONFIG` in `client/meetcall.js`; check the names against stable-11031), maybe as a dashboard Settings choice (360p / 720p / 1080p, default 720p) stored in `settings.json` and served by `/api/settings`. Helps an old tablet, a slow connection and a small server. *To solve:* the family app now sends its own configuration too (`CONFIG` in `client/meetcall.js`), but family members who open the `meet.` link directly use the server's own configuration (`RESOLUTION`), which the dashboard can't change: either a fixed 720p server default as the ceiling, or the limit added to the links we send (`#config.…`).
4. [ ] **Optional two-factor codes for administrators.**
5. [ ] **Before promoting the public release:** a real Windows install, and one in domain mode with the bundled `edge` Caddy.

## Measurements
Idle, RAM + swap in MiB, on a server with nothing else in Docker, about a day after a start and after several short calls. Every container at about 2 % CPU or less.

| Container | RAM + swap |
|---|---|
| jitsi-jvb | 329 + 0 |
| jitsi-jicofo | 165 + 0 |
| jitsi-prosody | 33 + 0 |
| jitsi-web | 15 + 0 |
| hub, admin | 33 + 0 |
| **Total** | **≈ 575 + 0** |

- Jitsi is almost all of it (≈ 540 of 575 MiB). Right after a start its two Java services probably use less (Java keeps the memory it took during calls): not checked.
- Images ≈ 2.0 GB, data 5.3 MB, Jitsi's volumes 45 kB, container logs 1.7 MB.

Still to record (the same, plus host `free -m`/`uptime`):
- [ ] Idle, 10 minutes after a start (restarts the live services: ask first).
- [ ] Video call, 2 people (normally peer-to-peer) and 3 people (through the bridge): server CPU and jvb memory, bandwidth (`ifstat`/`vnstat` or `/proc/net/dev`).
- [ ] Photos: about 100 phone photos sent from `/family/` at once. Peak memory of `admin`, disk used.
- [ ] Slideshow running on the tablet for 10 minutes.
- [ ] `./INSTALL.sh update` (pull + recreate): duration, peak disk (old and new images side by side).

## Later, or only if a measurement asks for it
- [ ] **Jitsi:** turn off what a family call doesn't use (lobby, breakout rooms, moderation, recording, transcription). *Keep:* peer-to-peer for 2-person calls (the video then bypasses the bridge) and VP8 first (`CODEC_ORDER_JVB*`: AV1 first broke video from the tablet, 2026-12-02). All four containers are needed.
- [ ] **Memory limits** on containers: only once measured, with a wide margin (a limit that kills `admin` would break calls and ringing).
- [ ] **Swap:** on a 4 GB server, recommend (or have the installer check for) 1–2 GB of swap, so a memory spike (an update, a 3-person call) can't push the kernel into killing `admin` or the video bridge.
- [ ] **Raspberry Pi / ARM64:** every pinned image exists for arm64 and the installer works there; measure on a Pi 4/5 with 4 GB.
- [ ] **Photos:** Android share menu (Web Share Target: needs a POST handler), videos (ffmpeg), a per-day upload limit per person.
- [ ] **Small:** phones of removed people are skipped but stay in `push.json`; "ring again" is a tap on the "no answer" notification, not a button in it.
- [ ] **Without the host's Python** (bash/PowerShell fallbacks): an update doesn't remove old images, nor what Immich and Home Assistant left.
- **Tablet polling** (`/api/incoming` every 5 s, `/api/hello` every minute, `/api/settings` every 2 min, contacts every 10 min): leave it alone, it doesn't show in the CPU of the hub or `admin`.
