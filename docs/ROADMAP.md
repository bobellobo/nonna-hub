# Roadmap

Tracks what is done, what is deferred, and known limitations. Keep it current when you finish or postpone something.

## Done (v0.1 – packaging)
- Single compose stack: hub (Caddy), Home Assistant, Immich + slideshow, Jitsi, optional edge Caddy.
- Setup wizard (`installer/wizard.py`) with three modes: public domain, Tailscale, home LAN. Bilingual (fr/en).
- Tablet page with fr/en, family note from Home Assistant, emergency and "call started" alerts through the hub. The Home Assistant token stays on the server.
- Tablet pairing key (cookie) protecting the hub API and the slideshow.

## Next
- [ ] **First real deployment** on the maintainer's VPS (public mode, host Caddy). Working: install, Caddy import, Home Assistant behind the proxy, Immich, tablet pairing, emergency alert. Still to test: video call media, slideshow, phone notifications.
- [ ] Pin exact image versions (`*_VERSION` in `.env.example`) once a combination is validated, and document how to upgrade.
- [ ] **Automate Home Assistant's reverse-proxy setting.** Since HA 2026.8 it is UI-only with a 5-minute confirm-or-revert, so today every install needs a manual step over a direct connection (an SSH tunnel on a VPS, which is too hard for non-technical users). Look for a supported API (websocket command) the installer could call with the long-lived token, or a first-run page served by the hub.
- [ ] Caregiver dashboard in Home Assistant (note editor card, emergency history), shipped as a YAML dashboard.
- [ ] Immich: create a "Tablet" album automatically and point the slideshow at it (immich-kiosk album setting).
- [ ] Jitsi: TURN server (coturn) for families behind strict NATs or corporate networks; today only direct UDP 10000 is used.
- [ ] Jitsi: optional room authentication (`ENABLE_AUTH`) so strangers cannot use the server. Today the room name is random but the server is open.
- [ ] Incoming calls: the family "rings" the tablet (Home Assistant flag polled by the hub → full-screen "Answer" button).
- [ ] Tablet: return to the home screen after a call ends (Jitsi close page → redirect), offline banner, screen dimming at night.
- [ ] Backup / restore command (`INSTALL.sh backup`): `data/`, the Immich DB dump, and Home Assistant.

## Deferred: Windows as a server
Works today: public-domain mode and home-LAN mode with Docker Desktop (`INSTALL.bat` → `installer/install.ps1`).
- [ ] **Tailscale mode on Windows.** The edge Caddy gets `*.ts.net` certificates through the Linux `tailscaled` socket. Windows needs another route (`tailscale cert` + mounted files, or Tailscale Serve).
- [ ] Test `install.ps1` end to end on a real Windows + Docker Desktop machine. Only syntax checks so far.
- [ ] Docker Desktop has to start at login and the PC must not sleep: document in the server guide.

## Before public release
- [ ] End-to-end tests of the three modes on fresh machines (Debian/Ubuntu, Raspberry Pi 5? (ARM64 images), Windows).
- [ ] Screenshots in the docs, and a short video.
- [ ] A web setup wizard (first-run page) instead of the terminal, for less technical users.
- [ ] Translations beyond fr/en (Italian is an obvious one): `client/i18n.js`, `installer/wizard.py` TEXTS, docs.
- [ ] Remove the maintainer's GitHub path from the README clone URL if the repo moves to an organization.
