# Roadmap

Tracks what is done, what is deferred, and known limitations. Keep it current when you finish or postpone something.

## Start here (next session)
State on 2026-12-02: the maintainer's personal deployment (VPS, public-domain mode, existing host Caddy) is **fully working end to end**. That covers install, tablet pairing, family note, emergency alert to a phone, video call from outside (mobile data) and the photo slideshow.

**Priority decided 2026-12-01: the installer comes before fine-tuning features.** Pick up with, in this order:
1. **Fresh-install test on the VPS: done (2026-12-02).** Wiped and reinstalled following the docs; every friction point is in the **Fresh-install friction log** below. The tablet guide (docs/*/02-*) is left until a real Android tablet is available.
2. **Installer redesign** (see the section below; access and Python decisions made 2026-12-02): step model first, starting with the Home Assistant step, then the web GUI. Use the friction log to shape the steps. **Progress (2026-12-02):** the step model exists (`installer/steps.py`, `./INSTALL.sh step NAME` and `status`) with its first step, **homeassistant**: owner account or login → token, reverse-proxy setting, dashboard, with no SSH tunnel and no HA UI. Next: move the other steps (see "Step model" below), then the web GUI.
3. **Pin image versions** to the combination validated on the VPS. `docker compose images` only shows the floating tags; get the real versions with `docker image inspect --format '{{.RepoTags}} {{index .Config.Labels "org.opencontainers.image.version"}}' $(docker compose images -q)`. Note immich-kiosk needs Immich v3.2.0 or later.
4. **Waiting for the real tablet — return to the home screen after a call:** code done (Jitsi embedded in the hub page). Verified on the VPS (2026-12-01) from a PC browser through the hub: the frame loads, and video and audio work both ways with a phone. **Still to verify on the real tablet:** camera and microphone inside the frame in Fully Kiosk, Hang up and Jitsi's own hang-up both return home, and a long call isn't cut by Fully's idle timer. A device on a network that blocks UDP (e.g. corporate Wi-Fi) gets no media at all; see the Jitsi TURN item under Next.

Not yet done on the maintainer's deployment (manual, not code): add the family members' Home Assistant/Immich accounts and phones, then set up the real tablet (docs/*/02-*).

## Fresh-install friction log
Filled in by the maintainer during the fresh-install test. Each entry: the step, what went wrong or felt hard, and what would have made it work out of the box.
- **Access / domain (2026-12-02):** a typo in the domain went unnoticed until the links failed. *Fixed:* the wizard looks the domain up, warns when it does not resolve or points to another server, and asks again; the DNS list in the summary marks each name ✔ / ! / ✘.
- **Immich API key (2026-12-02):** the prompt said "open the photos link above", which had scrolled far out of view. *Fixed:* the prompt prints the photos link again (`wizard.py url photos`).
- **Home Assistant reverse-proxy setting (2026-12-02):** the SSH tunnel closed (the maintainer stepped away) before the new HTTP settings were confirmed, so HA reverted them after 5 minutes and the `care.` link answered **400: Bad Request**. Nothing told the user why. *Worked around* from the server, without a tunnel, through HA's admin websocket API. *Fixed (2026-12-02):* the installer does it itself after the token is pasted, and on `update` (`ha_api.py reverse-proxy`). Since the `homeassistant` step (same day), the owner and the token need no tunnel either.
- **Immich first-login password (2026-12-02):** a family member's new password was refused with only "There is an error updating your password". Immich requires at least 8 characters and doesn't say so. *Fixed in the docs* (caregiver guide); the planned family step should set a long enough initial password.
- **Where are the features? (2026-12-02):** a non-admin family member has no Settings, so the guide's "Settings > Helpers" path for the note and the ring switch was unreachable, and the default Overview (by areas) doesn't show them. *Fixed:* a **NonnaHub** dashboard (package-declared YAML dashboard, generated in the setup language by the wizard) is everyone's default landing page, set by `installer/ha_api.py` after the token step and on `update`. Verified on the VPS.
- **No video from Nonna to the family (2026-12-02):** in a 2-person call the family phone got Nonna's audio but not her video (hub on a PC), on Wi-Fi and on cellular data. The bridge showed almost no traffic: Jitsi ran the call peer-to-peer, with its default codec order putting AV1 first on computers and VP8 first on phones. *Fixed:* `CODEC_ORDER_JVB` / `CODEC_ORDER_JVB_MOBILE` set to VP8 first in `docker-compose.yml` (they also drive P2P in the jitsi/web image). Verified on the VPS. Fallback if it ever comes back: `ENABLE_P2P=false`.
- **Empty photo album (2026-12-02):** until a photo is added to the tablet album, the slideshow showed immich-kiosk's "Error retrieving asset": fine for the family, frightening for Nonna. *Fixed:* the Photos button first asks the hub for the album's photo count (`GET /api/photos` → Immich timeline buckets for the album, key injected server-side, only months and counts returned) and shows "No photos yet" when it is 0; on any error it opens the slideshow as before. A first version used Immich's search statistics, which only count the key owner's own photos and stayed at 0 when a family member added 6: switched to timeline buckets. Verified on the VPS (2026-12-02): empty album → message; after a family member added 6 photos → slideshow opens. Known edge: immich-kiosk caches the album's contents for a few minutes, so right after the *first* photos are added to an empty album it can still show its error briefly; it clears by itself.
- **Family accounts (2026-12-02):** the non-admin Immich and HA accounts for the family are created by hand in each app, and each Immich user must also be added to the tablet album. *To fix:* a `family` step (see the installer redesign).

## Installer redesign: steps + web GUI (main priority)
Goal: work out of the box for non-technical users, from the command line **or** a web page, with every step doable or redoable on its own (e.g. re-sync the family phones).

**Steps.** Split `wizard.py` into independent steps. Each one can check whether it is done (`check()`), runs on its own, and is safe to re-run:

| Step | "Done" check |
|---|---|
| basics (language, name, time zone) | values in `.env` |
| access (mode, domain, DNS check) | DNS names resolve to this server |
| features (photos, video) | profiles set |
| services (pull, up, health) | health checks pass |
| proxy (host Caddy import + reload) | links answer over HTTPS |
| homeassistant (owner, reverse-proxy setting, token) | token works on `/api/` |
| photos (Immich key, album) | key works, album exists |
| phones | `mobile_app` devices listed from the HA API, with a "send test alert" per phone |
| tablet (pairing) | start URL shown, ideally as a QR code |
| family (redoable, to add people later) | each person has an HA account, an Immich account, and access to the album |

**Step model (started 2026-12-02).** `installer/steps.py`: a `Step` has `name`, `title(v)`, `check(v)` → (done, reasons) and `run(v, ui)` (does only what is missing, returns done). Prompts go through a `ui` object (`say/ok/warn/ask/secret`), so the web GUI can reuse the steps. `wizard.py step NAME` and `wizard.py status [--json]`; `./INSTALL.sh step NAME`, `status` (after health) and `ha-token` (= `step homeassistant`). Steps need the host's Python (they run `docker`); without it `INSTALL.sh` keeps the old paste-a-token path. Built: **homeassistant**. To move next: basics/access/features (from `configure`), services, proxy, photos; then `install.ps1` (embeddable Python), then the GUI.

**Home Assistant step (built 2026-12-02).** `check()` = `ha_api.py status` (one JSON line: onboarding, token ok, admin, reverse proxy, default dashboard). `run()`: no owner → ask name, username, password (twice, ≥ 8 characters) and create it through the onboarding API; owner exists but no working admin token → log in with username/password (+ two-factor code if asked; 3 tries; empty username → paste a token); then `compose up -d hub`, `reverse-proxy`, `default-dashboard`. The password only travels by environment variable into `docker exec` and is never stored. **Verified:** every path on a throwaway HA 2026.11.3 container (fresh owner, welcome screens finished with time zone and language, wrong password, login, paste refusal, reverse-proxy change → restart → promote in 13 s, re-run no-op); on the VPS, `status` ✔ and `step homeassistant` as no-ops. **Verified on a full fresh install on the VPS (2026-12-02):** wiped and reinstalled from a `develop` clone; the owner was created in the terminal, the care link worked at once and stayed up past 5 minutes, `status` ✔; the maintainer called it "really smooth". **Not verified:** the two-factor path and a non-admin login. Learned: HA keeps serving `/api/onboarding` (all steps done) until its next restart; long-lived token names must be unique per user (we add a timestamp, earlier tokens are left alone); the login session used to create the token is revoked.

**Home Assistant onboarding API (checked 2026-12-02 in the HA 2026.11.3 source, read-only).** Everything the welcome screens do is reachable over HTTP from inside the container, so the owner account and the token need no UI and no tunnel:
1. `GET /api/onboarding` (no auth): the list of steps (`user`, `core_config`, `analytics`, `integration`) with `done`. **404 once onboarding is finished** (the views are no longer registered): that is the "already done" signal.
2. `POST /api/onboarding/users` (**no auth**) `{name, username, password, client_id, language}` → `{auth_code}`. The first user created is the owner (admin group); it also creates the person and the default areas in that language. Refused (403) once the step is done. `client_id` = `http://127.0.0.1:8123/` (loopback client IDs are accepted).
3. `POST /auth/token` (form) `grant_type=authorization_code&code=…&client_id=…` → short-lived `access_token` + `refresh_token`.
4. Websocket `auth/long_lived_access_token` `{client_name: "NonnaHub", lifespan: 3650}` → the long-lived token for `.env`.
5. Finish the welcome screens so HA doesn't show them to the owner: websocket `config/core/update` (`time_zone` from `TZ`, `language`, `country`, `unit_system`), then `POST /api/onboarding/core_config`, `POST /api/onboarding/analytics` (analytics stays off), `POST /api/onboarding/integration` `{client_id, redirect_uri: same origin}` (Bearer = the short-lived token from 3).

**Safety:** step 2 is unauthenticated until done, so whoever reaches HA first becomes owner. Today that is safe: HA listens on `127.0.0.1` only, and proxied requests get 400 until the reverse-proxy setting is on. So the order must be **onboarding first, then the reverse-proxy setting**. The step guarantees it: `reverse-proxy` runs only with a working admin token, which can't exist before the owner.

**Family step (planned, not built):** ask each person's name, username and initial password once, then: create the Immich user with the admin API key (`POST /api/admin/users`) and share the tablet album with them (`PUT /api/albums/{id}/users`); create a non-admin HA user with the owner token over HA's websocket API (the same calls as the HA users screen); print a short message to send them (links, username, "install the Home Assistant and Immich apps"). Their phone gets alerts on its own once they log in to the HA app.

**Command line:** `./INSTALL.sh` runs all steps as today; `./INSTALL.sh step <name>` redoes one; `./INSTALL.sh status` shows a ✔/✘ checklist.

**Web GUI (decided 2026-12-02).** A stdlib-only web page (`http.server`) over the same steps: a checklist with Do/Redo buttons. It runs only while setup is in progress (`./INSTALL.sh gui`, or offered at the end of the terminal part), is protected by a one-time key in its URL, and stops when done or after an idle timeout. It handles tokens and keys, so it is never left running. **How it is reached depends on the connection mode:**
- **Domain mode (public):** through NonnaHub's own HTTPS, at `https://<BASE_DOMAIN>/setup/<one-time key>`. The installer process listens on `127.0.0.1` only; the hub/edge Caddy proxies `/setup/*` to it while it runs (and answers 404 otherwise). HTTPS needs the domain and Caddy first, so the **terminal asks only language, mode, domain (with the DNS check) and proxy**, brings Caddy up (host-Caddy import, or the bundled edge), then prints *"Continue in your browser: https://…/setup/…"*. Everything else (Home Assistant, photos, phones, family, tablet) happens on the page. Works from any browser, a phone included, with a real certificate and no tunnel.
- **Home Wi-Fi and Tailscale modes (no domain):** the installer listens directly on the server's LAN or Tailscale address (`http://<LAN_IP or Tailscale IP>:<port>/setup/<one-time key>`). Tailscale traffic is encrypted; on the home LAN the one-time key and the short lifetime are the protection.
- **Fallback for all modes:** `./INSTALL.sh gui --local` listens on `127.0.0.1` only, for an SSH tunnel (`ssh -L`) or a screen on the server; and every step stays available in the terminal.

Rejected: an SSH tunnel as the normal way (hard for non-technical users, and it drops: see the friction log); a raw public port (plain HTTP or a self-signed certificate, plus a firewall change); a desktop GUI (headless servers, Tkinter often missing); a page *inside* the hub (Caddy can't drive Docker; the hub only proxies to the installer while it runs).

With the Home Assistant step automated (reverse-proxy setting through HA's websocket API, and ideally the owner account and token through its onboarding API), the install has **no direct-connection step left**.

**One Python code base, on the host (decided 2026-12-02).** Move the orchestration (compose up, health checks, token prompts, host Caddy copy) from `INSTALL.sh` and `install.ps1` into Python, so the CLI, the GUI and Windows share one code base. The launchers only check prerequisites and start Python:
- **Linux / macOS:** the system `python3` (3.9+; Debian, Ubuntu and Raspberry Pi OS ship it). If missing, the launcher says how to install it (`sudo apt install python3`). The current `python:3.12-alpine` container fallback stays only for writing the config.
- **Windows:** `INSTALL.bat` downloads python.org's official **embeddable** Python (a zip of about 10 MB, no admin rights, nothing installed system-wide) into the project folder on first run (e.g. `installer/.python/`, gitignored), checks its hash, and uses it. Users install nothing.
- The code stays **stdlib-only**. Websocket calls to Home Assistant keep running inside the HA container (`installer/ha_api.py`, HA's own aiohttp).

Rejected: an installer container with the Docker socket (host and container paths must match for compose bind mounts, which breaks on Windows `C:\` paths); keeping the bash/PowerShell split (everything written twice, and the GUI couldn't drive Docker); a Go rewrite (a release pipeline, and we'd leave "stdlib Python, no build").

**Order:** (1) fresh-install test and friction log (done); (2) step model in Python with `step` and `status` (CLI only), starting with the **Home Assistant step** (no tunnel), and the embeddable Python on Windows; (3) web GUI on top, reached by mode as above; (4) extras: QR code for pairing, test alerts, the family step.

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
- [x] Immich: create the tablet album ("Photos for <name>") automatically and point the slideshow at it (`KIOSK_ALBUMS`, album IDs only). Verified on the VPS (2026-12-02): the album is created and the slideshow shows only its photos. While it is empty, immich-kiosk shows "Error retrieving asset" (see the friction log). Not yet verified: the `container:nonna-immich` network trick when the wizard runs in a container (no host Python 3.9+).
- [ ] Immich: share the tablet album with family accounts automatically (today: by hand in Immich).
- [ ] Pin exact image versions (`*_VERSION` in `.env.example`) to the combination validated on the VPS, and document how to upgrade.
- [x] **Automate Home Assistant's reverse-proxy setting.** Built (2026-12-02): `installer/ha_api.py reverse-proxy <care URL>` (run after the token is pasted and on `update`; `--check` is read-only). It is a no-op when the stable setting already trusts the proxies; otherwise it stores the setting as pending (HA restarts), waits for HA to run on it, checks the care link (or, if that can't be reached from the container, a local request carrying `X-Forwarded-For`), then promotes it. If the check fails, it leaves it unconfirmed so HA reverts by itself. Trusted proxies: `127.0.0.1`, `::1`, `172.16.0.0/12` plus any other network the HA container is on. Verified on the VPS: `--check` passes and the run is a no-op. The change path (configure → restart → promote) is verified on a throwaway HA container and on the fresh VPS install (2026-12-02). History: since HA 2026.8 it is UI-only with a 5-minute confirm-or-revert, so today every install needs a manual step over a direct connection (an SSH tunnel on a VPS, which is too hard for non-technical users). **API found and used on the VPS (2026-12-02):** admin websocket commands `http/config` (read: `stable`, `pending`, `revert_at`), `http/config/configure` with `config` = the stable config plus `use_x_forwarded_for: true` and `trusted_proxies: [127.0.0.1, ::1, 172.16.0.0/12]` (HA restarts), then `http/config/promote` once `care.` answers 200 (cancels the revert). The owner's long-lived token is enough. With no websocket client in the Python stdlib, the simplest route is `docker exec nonna-homeassistant python3` with HA's own `aiohttp`. Going further, HA's onboarding API (create the owner, then a long-lived token) could remove the SSH tunnel from the install entirely: check it before building.
- [x] Phone notifications without hand-editing the script: the seeded `NonnaHub – Alert family` script notifies every `mobile_app` device (phones logged in to the HA app). Discovery template checked on the VPS (2026-12-01); the full script is to verify on the fresh install. Existing installs keep their old script (seeded only if missing).
- [x] Caregiver dashboard in Home Assistant: the **NonnaHub** dashboard (ring, video room link, note, recent activity), for every user and set as everyone's default. Verified on the VPS (2026-12-02): loads, default panel set, not admin-only. Still to check by eye on a non-admin phone.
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
- [ ] Translations beyond fr/en (Italian is an obvious one): `client/i18n.js`, `installer/wizard.py` TEXTS, docs.
- [ ] Remove the maintainer's GitHub path from the README clone URL if the repo moves to an organization.
