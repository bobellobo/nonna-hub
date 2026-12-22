# Roadmap

Current focus: **lighter containers and optimization**. Keep this file current when you finish or postpone something.

Everything earlier (done work, feature plans, deferred items such as Windows as a server, the fresh-install friction log, the installer and dashboard design notes) was cleared on 2026-12-22 to keep this focus. It is in git history: `git show 993d859:docs/ROADMAP.md`.

## Start here (next session)
**2026-12-22:** the maintainer deploys NonnaHub on a VPS to get real measurements. The work starts there, in a new session.
1. Deploy from `main` with every feature on (photos and video calls). Note the VPS (provider, plan, vCPU, RAM, disk, swap, architecture) and the mode (public with the bundled `edge`, or a host Caddy).
2. Take the **baseline** below before changing anything.
3. Then work through **Lighter containers** in order. Measure again after each change and keep only what makes a real difference.

Constraints (see CLAUDE.md): work in a git worktree, test risky changes on a throwaway compose project, never weaken the emergency path (Home Assistant, the hub, the webhooks) to save memory.

## Baseline measurements
Nothing is measured yet. The docs ask for 2 vCPU, 4 GB RAM and 20 GB disk plus photos (`README.md`, docs/*/01-*). Estimated per component, to be replaced by real numbers: Immich machine learning about 1–1.5 GB with models loaded; Jitsi (jvb + jicofo, Java) about 0.5–1 GB; Home Assistant about 300–500 MB; Immich server + Postgres a few hundred MB; hub, admin and edge a few tens of MB each. Images about 7–9 GB in all.

What to record (a table per scenario, kept here):
- **Per container:** `docker stats --no-stream` (memory and CPU), several samples per scenario.
- **Host:** `free -m`, `uptime` (load), swap used.
- **Disk:** `docker system df -v` (images, volumes), `du -sh <DATA_DIR>/*`, the Immich DB volume, Home Assistant's `home-assistant_v2.db`.
- **Time:** how long `./INSTALL.sh update` and a full stack start take until every health check is green.

Scenarios:
- [ ] Idle, 10 minutes after a start, with the tablet page open (polling).
- [ ] Idle after 24 h (Home Assistant history growth, logs, Immich nightly jobs).
- [ ] Video call, 2 people (normally peer-to-peer) and 3 people (through the bridge): server CPU and jvb memory, bandwidth (`ifstat`/`vnstat` or `/proc/net/dev`).
- [ ] Photo import: about 100–200 phone photos and a few videos added to the album from a phone. Peak memory, CPU time, how long the jobs take, disk used by thumbnails and encoded videos.
- [ ] Slideshow running on the tablet for 10 minutes.
- [ ] `./INSTALL.sh update` (pull + recreate): peak disk (old and new images side by side).

## Lighter containers
Goal: the default configuration runs only what the tablet, the dashboard and the family use, so it fits a small VPS or a Raspberry Pi. The setting names below are from memory: check them against the pinned versions first.
1. [ ] **Immich: no machine learning** (probably the biggest gain: one container, its large image and the model cache). Lost: smart search, face recognition, duplicate detection; the slideshow and the album don't use them. Put `immich-machine-learning` behind its own opt-in profile **and** turn machine learning off in Immich's settings, otherwise its jobs keep failing against a missing container.
2. [ ] **Immich: the rest.** Set through the admin API in the `photos` step (a config file would lock Immich's settings page): job concurrency 1, fewer video transcoding threads, reverse geocoding, map and new-version check off. Smaller Postgres memory (`shared_buffers`). *Keep:* thumbnails/previews (the slideshow shows them), Valkey and Postgres (required), the nightly database dumps (the only backup so far). *To decide:* video transcoding off altogether (some phone videos would then not play in browsers).
3. [ ] **Jitsi:** cap the Java memory of `jvb` and `jicofo` (`VIDEOBRIDGE_MAX_MEMORY`, `JICOFO_MAX_MEMORY`; the defaults are sized for big servers), turn off what a family call doesn't use (lobby, breakout rooms, moderation, recording, transcription). *Keep:* peer-to-peer for 2-person calls (the video then bypasses the bridge) and VP8 first (`CODEC_ORDER_JVB*`: AV1 first broke video from the tablet, 2026-12-02). All four containers are needed. Check with a real call, 2 and 3 people.
4. [ ] **Home Assistant:** replace `default_config:` in `homeassistant/configuration.yaml` with an explicit list.
   - *Remove:* voice assistant (`assist_pipeline`, `conversation`), discovery (`bluetooth`, `dhcp`, `ssdp`, `usb`, `zeroconf`), `cloud`, `energy`, `go2rtc`, `stream`, and `history` if nothing shows it.
   - *Keep:* `mobile_app` (every alert to the family), `webhook` (emergency and calls), `logbook` (recent activity on the NonnaHub dashboard), `frontend`, and what the admin dashboard uses (`person`, picture upload, `config`). Check that removed integrations are not pulled back in as dependencies.
   - *Recorder:* record only NonnaHub's entities and automations, with a short history (`purge_keep_days`) and fewer disk writes (SD cards).
   - Existing installs keep their own `configuration.yaml` (copied on first run only): decide whether `update` offers the change. Families who also use Home Assistant for their home need a documented way back to `default_config:`.
   - Test on a throwaway container: onboarding, token, reverse proxy, phone registration, notification, emergency, ring.
5. [ ] **All containers:** log rotation (`max-size`/`max-file`; Docker's default keeps logs forever). Memory limits only once measured, with a wide margin: a limit that kills Home Assistant would break the emergency button.
6. [ ] Then: choose between light by default with opt-ins, or an installer question (preferred: light by default, no extra question); apply it to existing installs on `update` without overriding settings the family changed; update the requirements in the README and docs (en + fr) with the measured numbers.

## Optimization, other
- [ ] **Disk on update:** `update` leaves the old images behind. Offer to remove NonnaHub's own unused images afterwards (only those, never `docker image prune -a`: the server may run other stacks, like the maintainer's VPS).
- [ ] **Swap:** on a 4 GB server, recommend (or have the installer check for) 1–2 GB of swap, so a photo import can't push the kernel into killing Home Assistant.
- [ ] **Video call quality.** Cap what the tablet sends (360p or 480p, `resolution` / `constraints` in `configOverwrite` in `openVideoCall()`; check the names against stable-11031), maybe as a dashboard Settings choice (360p / 720p / 1080p, default 720p) stored in `settings.json` and served by `/api/settings`. Helps an old tablet, a slow connection and a small server. *To solve:* family members who open the `meet.` link directly use the server's own configuration (`RESOLUTION`), which the dashboard can't change: either a fixed 720p server default as the ceiling, or the limit added to the links we send (`#config.…`).
- [ ] **Raspberry Pi / ARM64:** every pinned image exists for arm64 and the installer works there; measure on a Pi 4/5 with 4 GB once the light configuration exists.
- [ ] **Tablet polling:** `/api/incoming` every 5 s, `/api/hello` every minute, `/api/settings` every 2 min, contacts every 10 min. Cheap today; check in the baseline that it doesn't show up in the hub's or Home Assistant's CPU, and leave it alone if it doesn't.
- [ ] **Immich storage:** check thumbnail/preview sizes and quality settings against what the slideshow needs on a 10" tablet; keep the number of nightly database dumps small.
