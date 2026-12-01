# Roadmap

Tracks what is done, what is deferred, and known limitations. Keep it current when you finish or postpone something.

## Start here (next session)
State on 2026-11-30: the maintainer's personal deployment (VPS, public-domain mode, existing host Caddy) is **fully working end to end**. That covers install, tablet pairing, family note, emergency alert to a phone, video call from outside (mobile data) and the photo slideshow. Pick up with, in this order:
1. **Return to the home screen after a call:** code done (Jitsi embedded in the hub page), **to verify on the VPS and the real tablet**: the frame loads (no `X-Frame-Options` from the host Caddy), camera and microphone work inside the frame in Fully Kiosk, Hang up and Jitsi's own hang-up both return home, and a long call isn't cut by Fully's idle timer. **Open issue (2026-12-01):** on a laptop + phone test the call connects but neither side sees the other's video. Not diagnosed yet: check audio, the same test with the room link opened directly (no hub), and the JVB/web logs.
2. **Incoming calls:** code done. Verified on the VPS (2026-12-01): phone notifications arrive at once with `ttl: 0`/`priority: high` in the notify action (docs/*/03-*), and ringing from HA shows the Answer screen on the hub page (after recreating the hub; `INSTALL.sh update` now does this). **Still to verify:** the ringtone, answering clears the ring and sends ✅, and 3 min without an answer sends 📵 with a working **Ring again** button.
3. **Immich tablet album:** the slideshow currently shows the API-key user's whole library.
4. **Pin image versions** to the combination now validated on the VPS. `docker compose images` only shows the floating tags; get the real versions with `docker image inspect --format '{{.RepoTags}} {{index .Config.Labels "org.opencontainers.image.version"}}' $(docker compose images -q)`.

Not yet done on the maintainer's deployment (manual, not code): add the family members' Home Assistant/Immich accounts and phones, then set up the real tablet (docs/*/02-*).

## Done
**v0.1 – packaging**
- Single compose stack: hub (Caddy), Home Assistant, Immich + slideshow, Jitsi, optional edge Caddy.
- Setup wizard (`installer/wizard.py`) with three modes: public domain, Tailscale, home LAN. Bilingual (fr/en).
- Tablet page with fr/en, family note from Home Assistant, emergency and "call started" alerts through the hub. The Home Assistant token stays on the server.
- Tablet pairing key (cookie) protecting the hub API and the slideshow.

**v0.2 – first real deployment (VPS, public mode, host Caddy)**, fixes found along the way:
- The host Caddy can't read the home folder: the installer copies the config to `/etc/caddy/nonnahub.Caddyfile`, validates it as the `caddy` user and reloads (`./INSTALL.sh caddy`).
- Home Assistant 2026.8+ ignores YAML `http:` and needs the reverse-proxy setting confirmed in its UI. This is documented as a one-time step over an SSH tunnel; the hub strips `X-Forwarded-For` so its own calls don't depend on it.
- The family alert script moved to HA's `scripts.yaml` (seeded by `wizard.py ha-bootstrap`) so phones can be added in the UI.
- The tablet page says when an emergency failed because the tablet isn't paired.

## Next
- [x] Tablet: return to the home screen after a call. Jitsi runs in a full-screen frame on the hub page (IFrame API) with a large Hang up button and a 2 h limit. Not yet verified on the tablet.
- [ ] Tablet: offline banner, screen dimming at night.
- [x] Incoming calls: the family turns on `input_boolean.nonnahub_incoming_call` in HA, the tablet polls it through the hub and rings with a full-screen Answer button. Missed rings notify the family with a **Ring again** button. Not yet verified on the VPS.
- [ ] Immich: create a "Tablet" album automatically and point the slideshow at it. Check immich-kiosk's real setting name first; `KIOSK_ALBUM` was suggested but never verified.
- [ ] Pin exact image versions (`*_VERSION` in `.env.example`) to the combination validated on the VPS, and document how to upgrade.
- [ ] **Automate Home Assistant's reverse-proxy setting.** Since HA 2026.8 it is UI-only with a 5-minute confirm-or-revert, so today every install needs a manual step over a direct connection (an SSH tunnel on a VPS, which is too hard for non-technical users). Look for a supported API (websocket command) the installer could call with the long-lived token, or a first-run page served by the hub.
- [ ] Phone notifications without hand-editing the script: e.g. a helper listing the family's `mobile_app` devices, or a step in the installer.
- [ ] Caregiver dashboard in Home Assistant (note editor card, emergency history), shipped as a YAML dashboard.
- [ ] Jitsi: TURN server (coturn) for families behind strict NATs or corporate networks; today only direct UDP 10000 is used (works from mobile data on the VPS).
- [ ] Jitsi: optional room authentication (`ENABLE_AUTH`) so strangers cannot use the server. Today the room name is random but the server is open.
- [ ] Backup / restore command (`INSTALL.sh backup`): `data/`, the Immich DB dump, and Home Assistant.

## Deferred: Windows as a server
Works today (untested on real hardware): public-domain mode and home-LAN mode with Docker Desktop (`INSTALL.bat` → `installer/install.ps1`).
- [ ] **Tailscale mode on Windows.** The edge Caddy gets `*.ts.net` certificates through the Linux `tailscaled` socket. Windows needs another route (`tailscale cert` + mounted files, or Tailscale Serve).
- [ ] Test `install.ps1` end to end on a real Windows + Docker Desktop machine. Only syntax checks so far.
- [ ] Docker Desktop has to start at login and the PC must not sleep: document in the server guide.

## Before public release
- [ ] End-to-end tests of the other modes on fresh machines: bundled `edge` Caddy, Tailscale, home LAN (Debian/Ubuntu, Raspberry Pi 5 with ARM64 images?, Windows).
- [ ] Screenshots in the docs, and a short video.
- [ ] A web setup wizard (first-run page) instead of the terminal, for less technical users.
- [ ] Translations beyond fr/en (Italian is an obvious one): `client/i18n.js`, `installer/wizard.py` TEXTS, docs.
- [ ] Remove the maintainer's GitHub path from the README clone URL if the repo moves to an organization.
