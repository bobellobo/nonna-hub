# Roadmap

Current focus: **lighter containers and optimization**. Keep this file current when you finish or postpone something.

Everything earlier (done work, feature plans, deferred items such as Windows as a server, the fresh-install friction log, the installer and dashboard design notes) was cleared on 2026-12-22 to keep this focus. It is in git history: `git show 993d859:docs/ROADMAP.md`.

## Start here (next session)
**2026-12-26:** the tablet's **Emergency button is removed**, with its webhook, automation, `.env` key, texts and docs (branch `feature/remove-emergency`). `update` drops the key from `.env` and the leftover automation from Home Assistant's registry; the hub has no `/api/emergency` any more.

**2026-12-22:** deployed on the maintainer's VPS. Done since: Immich machine learning opt-in, housekeeping (log rotation, old images and disabled services removed on update), **Immich replaced by NonnaHub's own photos** (deployed; slideshow looks good on the real tablet), stack re-measured (below: ≈ 0.6 GiB RAM, ≈ 5.9 GB of images, down from ≈ 1.5 GiB + 0.8 GiB swap and 10.7 GB), and Jitsi's Java heaps capped (jvb 512m, jicofo 256m; merged, not yet tried in a call). **The size work is done**: what remains below is small or risky, and is only worth it if the call or 24-hour measurements show a problem. Next: a 2- and 3-person call with the caps (jvb memory and CPU), an iPhone test of `/send/`.

Constraints (see CLAUDE.md): work in a git worktree, test risky changes on a throwaway compose project, never weaken the call and ring path (Home Assistant, the hub, the webhook) to save memory.

## Replace Home Assistant
Why: NonnaHub only uses it for accounts, the note, ringing and phone notifications, and it is the largest part left (3.6 GB image, ≈ 370 MiB RAM of ≈ 630). The family gets one installable page, `<hub>/family/`; `/admin/` stays for the administrator. Decided 2026-12-26.
1. [ ] **Notifications without Home Assistant** (branch `feature/family-push`): Web Push from `admin/push.py`, tested from `/family/` (test now, in 1, 10 or 30 minutes; the page shows how long each took). **Decides the rest**: on a real Android phone and an iPhone (iOS 16.4+, app on the home screen), locked for 30 minutes, on Wi-Fi and mobile data. If it isn't prompt enough: the ntfy app instead. Notifications arrive (maintainer, 2026-12-26); the times on locked phones are still to be noted here.
2. [ ] **Own accounts:** admin and family roles, passwords, sessions, a reset path; no Home Assistant login. Existing people get a new password. To decide: two-factor.
3. [ ] **The family's page:** note, ring the tablet, join the call (done in branch `feature/family-page`, brought forward: still through Home Assistant's entities); then photos (`/send/` moves in), recent activity, notifications.
4. [ ] **Calls and ringing in `admin`:** call-started, one person or everyone, no answer + ring again, ring duration; the tablet's `/api/note`, `/api/incoming`, `/api/call-started` served by `admin`. Before real alerts use the phones in `push.json`: drop those of users who are gone (today only the dashboard's remove / new password does).
5. [ ] **Remove Home Assistant:** container, package, `ha_api.py`, the token, `care.`, the installer step, docs; `update` moves what exists (people, photos, note) and asks before deleting its data.

## Baseline measurements
**VPS:** Hetzner, x86_64, 2 vCPU, 3.7 GiB RAM, 4 GiB swap file, 38 GB disk (94 % used, 2.5 GB free: shared with the Jellyfin/*arr stack). Public mode, host Caddy. Photos and video calls on.

**Idle, 10 min after a start, no photos yet (2026-12-22).** The host was already 2.7 GiB into swap (other stacks too), so RAM + swap is the real footprint. Host load ≈ 1.4–1.8 (mostly the other stacks; every NonnaHub container < 1 % CPU).

| Container | RAM | Swap | Image (unique) |
|---|---|---|---|
| homeassistant | 380 MiB | 24 MiB | 3.57 GB |
| immich (server) | 545 MiB | 196 MiB | 2.44 GB |
| immich-db | 294 MiB | 276 MiB | 0.90 GB (+ 0.35 GB volume, empty library) |
| immich-ml | 26 MiB | 129 MiB | 0.96 GB (models not yet downloaded: +~1 GB disk and ~1 GB RAM once a photo arrives) |
| immich-redis | 4 MiB | 1 MiB | 0.08 GB |
| jitsi-jvb | 85 MiB | 89 MiB | 0.58 GB |
| jitsi-jicofo | 52 MiB | 87 MiB | 0.37 GB (+ 0.63 GB shared with jvb) |
| jitsi-prosody | 32 MiB | 1 MiB | 0.18 GB |
| jitsi-web | 12 MiB | 9 MiB | 0.44 GB (+ 0.13 GB shared with prosody) |
| hub, admin, slideshow | 42 + 19 + 17 MiB | 0 | 0.08 + 0.07 + 0.04 GB |
| **Total** | **≈ 1.5 GiB** | **≈ 0.8 GiB** | **≈ 10.7 GB** |

Data: `data/` 6 MB (HA 5.8 MB), Jitsi volumes a few kB.

**Idle, 10 min after a start, without Immich (2026-12-22, after phase 3 of "Own photos").** Home Assistant, hub and admin restarted by the update; Jitsi up 3 hours. Host: 3.7 GiB RAM, 1.3 GiB available, load ≈ 0.2–0.3 (the other stacks); 9.4 GB of disk free (2.5 GB before this work).

| Container | RAM | Swap | Image (unique) |
|---|---|---|---|
| homeassistant | 367 MiB | 0 | 3.57 GB |
| jitsi-jvb | 117 MiB | 85 MiB | 0.58 GB |
| jitsi-jicofo | 79 MiB | 69 MiB | 0.37 GB |
| jitsi-prosody | 31 MiB | 1 MiB | 0.18 GB |
| jitsi-web | 6 MiB | 10 MiB | 0.44 GB (+ ≈ 0.76 GB of layers shared by the four Jitsi images) |
| hub, admin | 12 + 17 MiB | 0 | 0.09 + 0.07 GB |
| **Total** | **≈ 630 MiB** | **≈ 165 MiB** | **≈ 5.9 GB** |

Every container < 1 % CPU. Volumes: Jitsi's only, a few kB. Data: 9 MB (Home Assistant 6.2 MB, its database 588 KB; 8 photos 2.9 MB, ≈ 360 KB each with the thumbnail).

Still to record (same columns, plus host `free -m`/`uptime`; disk with `docker system df -v`, `du -sh <DATA_DIR>/*`, `home-assistant_v2.db`; time of `./INSTALL.sh update` and of a full start until every check is green):
- [x] Idle, 10 minutes after a start (above; tablet page open not confirmed).
- [x] Idle, 10 minutes after a start, without Immich (above).
- [ ] Idle after 24 h (Home Assistant history growth, logs).
- [ ] Video call, 2 people (normally peer-to-peer) and 3 people (through the bridge): server CPU and jvb memory, bandwidth (`ifstat`/`vnstat` or `/proc/net/dev`).
- [ ] Photos: about 100 phone photos sent from `/send/` at once. Peak memory of `admin`, disk used.
- [ ] Slideshow running on the tablet for 10 minutes.
- [ ] `./INSTALL.sh update` (pull + recreate): peak disk (old and new images side by side).

## Lighter containers
Goal: the default configuration runs only what the tablet, the dashboard and the family use, so it fits a small VPS or a Raspberry Pi. The setting names below are from memory: check them against the pinned versions first.
Items 1–2 are moot since Immich was removed (phase 3 of "Own photos" below); kept for the record.
1. [x] **Immich: no machine learning** (2026-12-22). `immich-machine-learning` is in its own `photos-ml` profile, on only with `ENABLE_PHOTOS_ML=1` in `.env` (no wizard question). The `services` step removes the leftover container, its image and the model cache on existing installs; the `photos` step sets Immich's `machineLearning.enabled` to match. Tested on a throwaway Immich v3.4.2: setting off/on, and a photo uploaded with it off gets its preview, no failed jobs, no errors. Saves ≈ 1 GB of image, ~1 GB of models and up to ~1 GB RAM during imports. Lost: smart search, faces, duplicates, OCR. *Deferred:* the bash/PowerShell fallbacks (no host Python) remove the container but leave the Immich setting on (its jobs then fail quietly); turn it off by hand in Immich's admin settings there.
2. [-] **Immich: the rest** (dropped: Immich removed). Set through the admin API in the `photos` step (a config file would lock Immich's settings page): job concurrency 1, fewer video transcoding threads, reverse geocoding, map and new-version check off. Smaller Postgres memory (`shared_buffers`). *Keep:* thumbnails/previews (the slideshow shows them), Valkey and Postgres (required), the nightly database dumps (the only backup so far). *To decide:* video transcoding off altogether (some phone videos would then not play in browsers).
3. [x] **Jitsi Java memory** (2026-12-22, branch `feature/jitsi-memory`): `jvb` and `jicofo` defaulted to a 3 GB heap each (`-Xmx3072m` in `jvb.sh`/`jicofo.sh` of stable-11031); now `VIDEOBRIDGE_MAX_MEMORY` 512m and `JICOFO_MAX_MEMORY` 256m, overridable with `JVB_MAX_MEMORY`/`JICOFO_MAX_MEMORY` in `.env` (empty = these defaults). Idle use doesn't change (≈ 120 + 80 MiB): the cap bounds a busy call so it can't push Home Assistant into swap. Checked: the flag reaches Java (traced launch, `MaxHeapSize` 512 MiB), `compose config` keeps the shared Jitsi settings. *Not yet:* a real 2- and 3-person call with the caps.
   [ ] **Jitsi, the rest** (low value): turn off what a family call doesn't use (lobby, breakout rooms, moderation, recording, transcription). *Keep:* peer-to-peer for 2-person calls (the video then bypasses the bridge) and VP8 first (`CODEC_ORDER_JVB*`: AV1 first broke video from the tablet, 2026-12-02). All four containers are needed. Check with a real call, 2 and 3 people.
4. [ ] **Home Assistant:** replace `default_config:` in `homeassistant/configuration.yaml` with an explicit list.
   - *Remove:* voice assistant (`assist_pipeline`, `conversation`), discovery (`bluetooth`, `dhcp`, `ssdp`, `usb`, `zeroconf`), `cloud`, `energy`, `go2rtc`, `stream`, and `history` if nothing shows it.
   - *Keep:* `mobile_app` (every alert to the family), `webhook` (calls), `logbook` (recent activity on the NonnaHub dashboard), `frontend`, and what the admin dashboard uses (`person`, picture upload, `config`). Check that removed integrations are not pulled back in as dependencies.
   - *Recorder:* record only NonnaHub's entities and automations, with a short history (`purge_keep_days`) and fewer disk writes (SD cards).
   - Existing installs keep their own `configuration.yaml` (copied on first run only): decide whether `update` offers the change. Families who also use Home Assistant for their home need a documented way back to `default_config:`.
   - Test on a throwaway container: onboarding, token, reverse proxy, phone registration, notification, call, ring.
5. [x] **All containers: log rotation** (2026-12-22): json-file, 3 × 10 MB per container, in the `x-common` anchor (applied on the next `update`, which recreates every container once). *Still open:* memory limits only once measured, with a wide margin: a limit that kills Home Assistant would break calls and ringing.
6. [x] **Requirements** in the README (en + fr) updated to the measured numbers (2 GB RAM, 10 GB disk, 2026-12-22).
7. [-] *Dropped unless a measurement asks for it:* choosing between light by default with opt-ins, or an installer question (preferred: light by default, no extra question); apply it to existing installs on `update` without overriding settings the family changed; update the requirements in the README and docs (en + fr) with the measured numbers.

## Own photos instead of Immich
Why: Immich is the largest part of the stack (≈ 3.5 GB of images with Postgres, valkey and kiosk; ≈ 840 MiB RAM + 470 MiB swap idle here) and NonnaHub uses one album and a slideshow of it. Also: one account per family member instead of two, no Immich admin/API-key step, two fewer DNS names (`photos.`, `slideshow.`), no Immich version bumps. Lost: the Immich app's camera-roll backup, a family photo library, videos (at first). Decided 2026-12-22; no migration needed (Immich held no real photos).
1. [x] **"Send a photo" page** (branch `feature/own-photos`, 2026-12-22). `<hub>/send/`, served by `admin` (hub Caddyfile `@send`, 8 MB body limit). Login with any Home Assistant user (HA login flow, 2FA, shared throttling); cookie `nonna_family` (`Path=/send`), 90-day sliding sessions stored hashed in `<DATA_DIR>/admin/family_sessions.json`, ended on logout, when the HA user is gone (checked every 10 min; HA down = still allowed), and by the dashboard's remove / new password. The phone resizes (1920 px JPEG 0.85 + 320 px thumbnail, white behind transparency); `admin/photos.py` checks the JPEG markers and size, strips APP1–APP15 and comments (EXIF, GPS), refuses below 500 MB free or past 5000 photos, writes atomically to `<DATA_DIR>/photos/` (`<id>.jpg`, `thumbs/<id>.jpg`, `index.json` with sender and date). The page lists the 60 newest with "From Marie", delete for your own. Preview: `/send/?s=` default, login, empty, off, full, offline. Tested: the API on a scratch server (EXIF stripped, non-JPEG and truncated refused, others' photos and path tricks 404, logout, revocation), Caddyfile validates, `node --check`. **Live, Android (2026-12-22):** HA login, 6 photos at once in ≈ 3 s, portrait 1440×1920 and landscape 1920×1440, 170–620 KB each (2.1 MB for 6), no EXIF/GPS left in photos or thumbnails. Files were owned by root: fixed, the `admin` container now runs as the owner of `DATA_DIR` (`NONNA_UID`/`NONNA_GID`, derived by the wizard; root on Windows), and `update` hands existing files back once through `docker compose run … chown` (no sudo). *Not yet tested:* iPhone (HEIC → JPEG on pick), an Android HEIC photo.
2. [x] **Slideshow on the tablet** (2026-12-22, same branch). `admin` serves `GET /api/slides` (newest first) and `/api/slides/<id>.jpg` (cached for good: IDs never change) behind the tablet cookie; the hub only adds them to its allow-list, and `/config.json` gets `ownPhotos` (`ENABLE_PHOTOS`). The tablet shows the family's photos as soon as there is one (two layers fading over 1.2 s, 8 s each, whole photo visible, "From Marie", a touch shows the next, new photos join within 5 min), else the Immich slideshow as before, else "No photos yet"; a fetch error with no Immich says "Photos unavailable". Preview: `default`, `immichonly`, `emptyalbum`, `slideserror` + `photos`. Tested: endpoints on a scratch server with the 6 real photos, cookie refused without/wrong key, `node --check`, Caddyfile. *Not yet seen:* on the real tablet (fade smoothness on an old tablet, caption size).
3. [x] **Dashboard, then remove Immich** (2026-12-22, branch `feature/photos-dashboard`). No import (Immich never held real photos). Dashboard **Photos** page (session only): the `/send/` link to copy, disk used and free, every photo with sender and date, delete any (`GET /admin/api/photos`, `photos/<id>/thumb`, `POST photos/<id>/delete`); the Status page counts the photos. Removed: Immich, valkey, its Postgres, immich-kiosk and the `photos`/`photos-ml` profiles from compose; the `photos` step; Immich in the `family` step and the dashboard (email field, photo-account links, album sharing, Immich parts of add/rename/password/remove, the health fingerprints); `IMMICH_*`, `DB_PASSWORD`, `PHOTOS_PORT`, `SLIDESHOW_PORT`, `PHOTOS_URL`, `TABLET_PHOTOS_URL`, `ENABLE_PHOTOS_ML`, `IMMICH_VERSION`, `KIOSK_VERSION` (dropped from old `.env` files by `upgrade-env`); the `photos.`/`slideshow.` names (edge Caddyfile, DNS checks; Tailscale ports 9441–9442 freed, meet and care keep 9443/9444); `/api/photos` and the Immich frame on the tablet; `immich-key`/`photos` in the bash and PowerShell launchers. `ENABLE_PHOTOS` stays (the `/send/` page and the Photos button). Invitation and new-password messages give the `/send/` link (same login as Home Assistant). On `update`, `up --remove-orphans` removes the Immich containers and the old-image cleanup their images; the `services` step then **asks** before deleting the `nonna-hub_immich-*` volumes and `DATA_DIR/immich` (through a root `docker run` of the admin image: Immich wrote them as root). `COOKIE_DOMAIN` is kept (harmless; tablets already paired have a cookie scoped to it). Preview: `nophotos` and `slideserror` replace `immichonly`/`emptyalbum`; `immichdown` gone. Tested: see the commit; *not yet:* the update on the VPS, the bash/PowerShell fallbacks (no host Python; they don't delete the old volume), Windows.
- *Later:* Android share menu (Web Share Target: needs an installable page and a POST handler), videos (ffmpeg), captions, a per-day upload limit per person.

## Optimization, other
- [x] **Disk on update** (2026-12-22): the `services` step removes NonnaHub's previous images after `pull` + `up` (only images its containers used before and that no container on the server uses now; never `docker image prune -a`), and the containers of features turned off (photos, meet, edge: `up --remove-orphans` keeps them; volumes and data stay). It warns before pulling below 5 GB free for Docker: an update still needs room for the old and new images side by side (Home Assistant alone ≈ 3.5 GB). Tested on a throwaway project. *Deferred:* the bash/PowerShell fallbacks (no host Python) don't remove old images.
- [ ] **Swap:** on a 4 GB server, recommend (or have the installer check for) 1–2 GB of swap, so a memory spike (an update, a 3-person call) can't push the kernel into killing Home Assistant.
- [ ] **Video call quality.** Cap what the tablet sends (360p or 480p, `resolution` / `constraints` in `configOverwrite` in `openVideoCall()`; check the names against stable-11031), maybe as a dashboard Settings choice (360p / 720p / 1080p, default 720p) stored in `settings.json` and served by `/api/settings`. Helps an old tablet, a slow connection and a small server. *To solve:* family members who open the `meet.` link directly use the server's own configuration (`RESOLUTION`), which the dashboard can't change: either a fixed 720p server default as the ceiling, or the limit added to the links we send (`#config.…`).
- [ ] **Raspberry Pi / ARM64:** every pinned image exists for arm64 and the installer works there; measure on a Pi 4/5 with 4 GB once the light configuration exists.
- [ ] **Tablet polling:** `/api/incoming` every 5 s, `/api/hello` every minute, `/api/settings` every 2 min, contacts every 10 min. Cheap today; check in the baseline that it doesn't show up in the hub's or Home Assistant's CPU, and leave it alone if it doesn't.
