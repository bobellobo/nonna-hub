# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

NonnaHub is a self-hosted, subscription-free senior tablet hub. An ordinary tablet (typically Android + Fully Kiosk Browser) shows a simple full-screen page with four buttons: video call, photo slideshow, family messages and emergency. Home Assistant is the caregiver/automation backend; the senior never sees its UI.

Two audiences, in order:
1. **The maintainer's personal deployment** on a Hetzner VPS in public-domain mode, using the host's Caddy (`PROXY_MODE=host`). That VPS also runs Jellyfin/*arr on loopback ports 3001, 3002, 5055, 6767, 7878, 8096, 8686, 8989, 9696 and 12340, so NonnaHub binds `127.0.0.1` only and must never clash with those ports.
2. **Free public distribution on GitHub** for non-technical users. Keep everything personal (domains, IPs, the maintainer's hostnames) out of tracked files; it lives only in the untracked `docker/.env`.

`docs/ROADMAP.md` tracks done, next and **deferred** work (Windows-as-server gaps live there). Update it when finishing or postponing something.

## Commands

There is no build, lint or test suite. Python is stdlib-only.

```sh
./INSTALL.sh                    # wizard + pull + up + health checks (Windows: INSTALL.bat → installer/install.ps1)
./INSTALL.sh status|update|links|logs [svc]|stop|step NAME|ha-token|immich-key
python installer/wizard.py install|configure|summary|get KEY|set KEY VALUE|url NAME|ha-bootstrap|upgrade-env|immich-album|step NAME|status [--json]
# steps: basics access features services proxy homeassistant photos family
# `update` runs `wizard.py upgrade-env` (old .env values, regenerated edge Caddyfile, copied to a
# host Caddy if it changed), also force-recreates `hub` (its Caddyfile is a single-file bind mount, which keeps the
# old inode after a git pull) and restarts Home Assistant (packages are read at start-up only).
cd docker && docker compose config   # validate compose after edits
```

Test the wizard without Docker by piping answers into a scratch copy of the repo, e.g.
`printf 'en\nNonna\nEurope/Paris\n3\n192.168.1.50\ny\n\n' | NONNA_HOST_OS=linux python installer/wizard.py configure`.
Prompt order: lang, name, tz, mode (1 public / 2 tailscale / 3 lan), mode-specific answers, photos, meet (not asked in lan), data dir.

Syntax checks: `bash -n INSTALL.sh`; parse `installer/install.ps1` with `[System.Management.Automation.Language.Parser]::ParseFile`. The ps1 must stay **Windows PowerShell 5.1** compatible: no `&&`, ternaries or `??`.

## Architecture

**Configuration flow.** `installer/wizard.py` (questions, files) and `installer/steps.py` (the steps) hold the setup logic. With the host's Python ≥3.9, `INSTALL.sh` only checks Docker and runs `wizard.py install`, which goes through every step. On Windows, `install.ps1` downloads python.org's embeddable Python into `installer/.python/` (SHA-256 pinned in the script; runs with `-X utf8`, isolated by its `._pth`, so `wizard.py` puts its own folder on `sys.path`) and does the same. Without any Python, the questions run in a `python:3.12-alpine` container (`NONNA_IN_CONTAINER=1`) and the launcher's old bash/PowerShell flow does the rest. `configure` asks the basics/access/features questions (`ask_basics/ask_access/ask_features`, same prompt order as always), then `derive()` + `save()` write:
- `docker/.env`, laid out like `.env.example`. Secrets are generated once and kept on re-runs; `COMPOSE_PROFILES` and `COMPOSE_FILE` are derived here.
- `docker/caddy/generated/edge.Caddyfile` (gitignored). It is used by the bundled `edge` container. With a host Caddy, the `proxy` step (also `./INSTALL.sh caddy`; `host_caddy` in the bash fallback) copies it to `/etc/caddy/nonnahub.Caddyfile` when it changed, because the `caddy` user can't read home folders, then validates it and reloads Caddy. Upstreams are `127.0.0.1:<port>` in host mode and service names in bundled mode.
- `<DATA_DIR>/homeassistant/`: `configuration.yaml` copied on first run only, empty include files, and a `secrets.yaml` whose `nonnahub_*` entries are rewritten on every run.

Any new setting must be added to `.env.example` (which defines the `.env` layout), and to the `hub` service's `environment:` if Caddy needs it.

**Modes.** `NONNA_MODE` is `public` (sub-domains `care.`, `photos.`, `slideshow.` and `meet.` of `BASE_DOMAIN`), `tailscale` (one `*.ts.net` host, services on edge ports 9441–9444, Caddy gets certs via the mounted tailscaled socket, Linux only) or `lan` (plain HTTP on ports 80 and 9441–9444; Jitsi is forced off because getUserMedia needs a secure context).

**Compose (`docker/docker-compose.yml`).** `hub` and `homeassistant` always run. The `photos` profile adds Immich (server, ML, valkey, postgres) and the `slideshow` service (immich-kiosk). The `meet` profile adds Jitsi (web, prosody, jicofo, jvb; JVB publishes UDP 10000 publicly). The `edge` profile adds the bundled Caddy. The Immich DB uses a named volume (bind mounts break on Docker Desktop/NTFS). Image versions are pinned as defaults in the compose file (`${IMMICH_VERSION:-v3.4.2}`…), the set validated on the VPS; the `*_VERSION` keys in `.env` stay empty unless a user overrides one. To bump the pins, take the versions from a tested install (`org.opencontainers.image.version` labels; Jitsi has none: match its digest to a `stable-NNNN` tag on Docker Hub), check each tag's digest against the running image (`docker buildx imagetools inspect`), and update the roadmap.

**Hub = Caddy as a backend-for-frontend (`docker/hub/Caddyfile`).** It serves `client/` and `/config.json` (built from env vars; no secrets). It also proxies a fixed allow-list to Home Assistant:
- `GET /api/note` → `input_text.nonna_latest_note`, with `HA_TOKEN` injected server-side.
- `GET /api/incoming` → `input_boolean.nonnahub_incoming_call` (the family ringing the tablet; polled every 5 s), same token injection.
- `GET /api/photos` → Immich `GET /api/timeline/buckets?albumId=<IMMICH_ALBUM_ID>` (`IMMICH_API_KEY` injected), which returns only `[{timeBucket, count}]` and counts every family member's photos (search statistics only count the key owner's own); the tablet shows "No photos yet" instead of opening an empty slideshow, and opens the slideshow on any error.
- `POST /api/emergency` and `POST /api/call-started` → HA webhooks, whose random IDs come from `.env` and must match HA's `secrets.yaml`.

All `/api/*` calls require the `nonna_key=<TABLET_KEY>` cookie. The tablet gets it by opening the start URL `?key=…` once; `client/app.js` sets the cookie, scoped to `COOKIE_DOMAIN` in public mode so `slideshow.` (also cookie-gated in the edge Caddyfile) receives it. **Never put an HA token or webhook ID in `client/`.**

**Home Assistant (`homeassistant/`).** `packages/nonnahub.yaml` (mounted read-only into `/config/packages`) holds all NonnaHub logic: the note `input_text` (deliberately without `initial:`) the emergency and call-started webhook automations (`local_only: false`; the secret webhook ID is the protection), and ringing: `input_boolean.nonnahub_incoming_call` (`initial: false`), cleared by the call-started automation when the tablet answers or after 3 minutes, plus a `NONNAHUB_RING` notification-action handler. The automations call `script.nonnahub_alert_family`, which deliberately lives in the user's `scripts.yaml`, not the package: package scripts are read-only in the HA UI, so families can still customise it. It notifies every `mobile_app` device automatically (a `repeat: for_each` over `integration_entities('mobile_app')` → device name slug → `notify.mobile_app_<slug>`), so no per-phone editing is needed. The script takes `title`, `message` and an optional `extra` (notification `data`, e.g. action buttons), merged with `ttl: 0` / `priority: high` so Android delivers at once. The wizard seeds it from `homeassistant/seed/scripts.yaml` only if missing (`wizard.py ha-bootstrap`, also run by `INSTALL update`). It uses the modern `triggers:`/`actions:` syntax. The package also declares the **NonnaHub** YAML dashboard (`lovelace: dashboards: nonna-hub`, not admin-only); its file `<DATA_DIR>/homeassistant/nonnahub_dashboard.yaml` is rewritten by the wizard on every run (setup language, no video cards without Jitsi). `installer/ha_api.py` runs inside the HA container (HA's own aiohttp, token passed by env name) for admin websocket calls; today `default-dashboard` makes NonnaHub everyone's landing page (`frontend/set_system_data` `core.default_panel`), run after the token step and on `update`. `configuration.yaml` is a starter template with **no `http:` block**: since HA 2026.8 HTTP settings are UI-only (Settings > System > Network > HTTP server), YAML is imported once then ignored, and every change must be confirmed in the UI within 5 minutes or it reverts. Reverse-proxy access (`care.` link) is therefore set over HA's admin websocket API by `ha_api.py reverse-proxy` (after the token is pasted, and on `update`): `http/config` → `http/config/configure` (HA restarts on the pending config) → check the care link → `http/config/promote`, a no-op when stable already trusts the proxies. Until then HA answers 400 to proxied requests. The owner account and token need no UI either: see the step model below. The hub sidesteps this by stripping `X-Forwarded-For` on its internal calls to HA.

**Step model (`installer/steps.py`).** The installer redesign (see the roadmap) splits setup into eight steps (basics, access, features, services, proxy, homeassistant, photos, family) with `check()` (done + reasons) and `run(v, ui)` (does only what is missing; prompts go through `ui` so the planned web GUI can reuse them), exposed as `wizard.py step NAME` / `status`. Steps run `docker`, so they need the host's Python. Steps whose feature is off (`used(v)`) are skipped. `photos` talks to Immich over HTTP on the loopback `PHOTOS_PORT` (admin-sign-up while no admin exists, else login → API key → logout; then `immich_album()`); the edge Caddyfile refuses `/api/auth/admin-sign-up` from outside, so the public link can't be used to claim the admin first. `family` keeps no list of its own: HA's non-admin users (`ha_api.py family-list` / `family-add`) and Immich's non-admin users are the family; it creates both accounts, shares the tablet album (role `editor`) and prints a message to send. `homeassistant` uses `ha_api.py status` for the check; `ha_api.py token` creates the owner through HA's onboarding API (no owner yet) or logs in through HA's login flow, then makes a long-lived token (secrets passed by env var name to `docker exec`, output on a final `@@result <JSON>` line); then `reverse-proxy` and `default-dashboard`. The proxy setting must never be turned on before the owner exists (the onboarding API is unauthenticated until then). Test HA and Immich changes against throwaway containers (Immich: a separate compose project with tmpfs DB, no ML, port on 127.0.0.1) (`NONNA_HA_CONTAINER` overrides the container name; fake `docker compose` in a scratch repo copy), never the live one.

**Client (`client/`).** Plain HTML/CSS/JS with no build step. Strings live in `i18n.js` (`en`, `fr`); the language comes from `NONNA_LANG` via `/config.json`. The emergency flow must never claim success unless the POST returned OK. Video calls stay on the hub page: `openVideoCall()` loads `external_api.js` from the `meet.` origin (derived from `TABLET_MEET_URL`) and runs Jitsi in a full-screen frame, returning home on `videoConferenceLeft`/`readyToClose`, our Hang up button, or a 2 h limit. The meet site must therefore allow being framed by the hub (no `X-Frame-Options`/`frame-ancestors` blocking it). Ringing shows a full-screen Answer screen and plays `ring.wav` (through `fully.playSound` in Fully Kiosk, otherwise an `<audio>` element primed on the first touch).

## Conventions

- Docs exist in both `docs/en/` and `docs/fr/` (and `README.md` / `README.fr.md`); change both together.
- Line endings are enforced by `.gitattributes` (LF for sh/py/yml/Caddyfile, CRLF for bat/ps1).
- There is no Docker on the dev machine; the stack is tested on the maintainer's VPS (public mode, host Caddy). Verified there end to end (2026-11-30): wizard, host-Caddy import, Home Assistant behind the proxy, tablet pairing, family note, emergency alert to a phone, Jitsi video from mobile data, Immich slideshow. Not yet verified: the bundled `edge`, Tailscale and LAN modes, and Windows. Start each session with the "Start here" section of `docs/ROADMAP.md`.
