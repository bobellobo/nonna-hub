# Roadmap

Tracks what is done, what is deferred, and known limitations. Keep it current when you finish or postpone something.

## Start here (next session)
State on 2026-11-30: the maintainer's personal deployment (VPS, public-domain mode, existing host Caddy) is **fully working end to end**. That covers install, tablet pairing, family note, emergency alert to a phone, video call from outside (mobile data) and the photo slideshow. Pick up with, in this order:
1. **Immich tablet album:** code done (2026-12-01): the installer finds or creates a "Photos for <name>" / "Photos pour <name>" album (`SENIOR_NAME`; "Tablet"/"Tablette" if empty) through the Immich API (`wizard.py immich-album`, run after `immich-key` and on `update`) and sets `KIOSK_ALBUMS` to its ID. **To verify on the VPS:** run `./INSTALL.sh update`, check `IMMICH_ALBUM_ID` in `.env` and that the slideshow shows only the album. Also check what immich-kiosk shows while the album is **empty** (not documented), and that the `container:nonna-immich` network trick works when the wizard runs in a container (no host Python 3.9+).
2. **Pin image versions** to the combination now validated on the VPS. `docker compose images` only shows the floating tags; get the real versions with `docker image inspect --format '{{.RepoTags}} {{index .Config.Labels "org.opencontainers.image.version"}}' $(docker compose images -q)`. Note immich-kiosk needs Immich v3.2.0 or later.
3. **Waiting for the real tablet — return to the home screen after a call:** code done (Jitsi embedded in the hub page). Verified on the VPS (2026-12-01) from a PC browser through the hub: the frame loads, and video and audio work both ways with a phone. **Still to verify on the real tablet:** camera and microphone inside the frame in Fully Kiosk, Hang up and Jitsi's own hang-up both return home, and a long call isn't cut by Fully's idle timer. A device on a network that blocks UDP (e.g. corporate Wi-Fi) gets no media at all; see the Jitsi TURN item under Next.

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
- [x] Tablet: return to the home screen after a call. Jitsi runs in a full-screen frame on the hub page (IFrame API) with a large Hang up button and a 2 h limit. Verified on the VPS from a PC browser; not yet verified on the tablet.
- [ ] Tablet: offline banner, screen dimming at night.
- [x] Incoming calls: the family turns on `input_boolean.nonnahub_incoming_call` in HA, the tablet polls it through the hub and rings with a full-screen Answer button. Missed rings notify the family with a **Ring again** button. Verified on the VPS (2026-12-01).
- [x] Immich: create the tablet album ("Photos for <name>") automatically and point the slideshow at it (`KIOSK_ALBUMS`, album IDs only). Not yet verified on the VPS.
- [ ] Immich: share the tablet album with family accounts automatically (today: by hand in Immich).
- [ ] Pin exact image versions (`*_VERSION` in `.env.example`) to the combination validated on the VPS, and document how to upgrade.
- [ ] **Automate Home Assistant's reverse-proxy setting.** Since HA 2026.8 it is UI-only with a 5-minute confirm-or-revert, so today every install needs a manual step over a direct connection (an SSH tunnel on a VPS, which is too hard for non-technical users). Look for a supported API (websocket command) the installer could call with the long-lived token, or a first-run page served by the hub.
- [x] Phone notifications without hand-editing the script: the seeded `NonnaHub – Alert family` script notifies every `mobile_app` device (phones logged in to the HA app). Discovery template checked on the VPS (2026-12-01); the full script is to verify on the fresh install. Existing installs keep their old script (seeded only if missing).
- [ ] Caregiver dashboard in Home Assistant (note editor card, emergency history), shipped as a YAML dashboard.
- [ ] **Jitsi: TURN server (coturn) over TLS/443** for families behind strict NATs or corporate networks. Today only direct UDP 10000 is used: it works from mobile data, but a corporate Wi-Fi gets no audio or video at all (seen 2026-12-01). On the VPS, 443 is taken by the host Caddy, so this needs either a dedicated IP/port or SNI routing (Caddy layer4); check what the Jitsi images support (`TURN_*` / `TURNS_*` env).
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
