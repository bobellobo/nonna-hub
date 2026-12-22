#!/usr/bin/env bash
# NonnaHub installer for Linux / macOS.
#
#   ./INSTALL.sh             first install, or re-configure + restart
#   ./INSTALL.sh caddy       (existing Caddy) copy NonnaHub's config to /etc/caddy and reload (= step proxy)
#   ./INSTALL.sh step NAME   do or redo one setup step: basics, access, features, services, proxy,
#                            homeassistant, photos, family
#   ./INSTALL.sh ha-token    same as: step homeassistant
#   ./INSTALL.sh immich-key  same as: step photos
#   ./INSTALL.sh status      show containers, health and the setup checklist
#   ./INSTALL.sh update      pull new images and restart
#   ./INSTALL.sh links       print the access links again
#   ./INSTALL.sh logs [svc]  follow logs
#   ./INSTALL.sh stop        stop everything (data is kept)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCKER_DIR="$ROOT/docker"
ENV_FILE="$DOCKER_DIR/.env"

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m✔\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
die()  { printf '\n\033[31m✘ %s\033[0m\n' "$*" >&2; exit 1; }

# ------------------------------------------------------------------ prerequisites
check_prereqs() {
  bold "Checking prerequisites / Vérification des prérequis"
  command -v docker >/dev/null 2>&1 || die "Docker is not installed. Install it with:
    curl -fsSL https://get.docker.com | sh
  then log out and back in. See docs/en/01-server-installation.md"
  ok "docker $(docker --version | sed 's/Docker version //; s/,.*//')"

  docker compose version >/dev/null 2>&1 || die "Docker Compose v2 is missing (the 'docker compose' command).
  Install the docker-compose-plugin package, or reinstall Docker with get.docker.com."
  ok "$(docker compose version)"

  if ! out=$(docker info 2>&1); then
    if grep -qi "permission denied" <<<"$out"; then
      die "Your user cannot talk to Docker. Run:
    sudo usermod -aG docker \$USER
  then log out and back in (or run this script with sudo)."
    fi
    die "Docker is installed but not running. Start it (sudo systemctl start docker) and retry."
  fi
  ok "Docker daemon is running"
}

# ------------------------------------------------------------------ wizard runner
host_python() { command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; }

wizard() {
  if host_python; then
    NONNA_HOST_OS="$(uname -s | tr '[:upper:]' '[:lower:]')" python3 "$ROOT/installer/wizard.py" "$@"
  else
    # immich-album talks to the Immich API: join the Immich container's network to reach it.
    local net=()
    [[ "${1:-}" == immich-album ]] && net=(--network container:nonna-immich -e NONNA_IMMICH_URL=http://127.0.0.1:2283)
    docker run --rm -it ${net[@]+"${net[@]}"} \
      --user "$(id -u):$(id -g)" \
      -e NONNA_HOST_OS="$(uname -s | tr '[:upper:]' '[:lower:]')" \
      -e NONNA_IN_CONTAINER=1 \
      -v "$ROOT:/repo" -w /repo \
      python:3.12-alpine python -I installer/wizard.py "$@"
  fi
}

env_get() { sed -n "s/^$1=//p" "$ENV_FILE" 2>/dev/null | tail -n 1; }

compose() { (cd "$DOCKER_DIR" && docker compose "$@"); }

# ------------------------------------------------------------------ health
http_code() {
  if command -v curl >/dev/null 2>&1; then
    curl -s -o /dev/null -m 5 -w '%{http_code}' "$1" || true
  else
    wget -q -S -O /dev/null -T 5 "$1" 2>&1 | awk '/HTTP\//{c=$2} END{print c+0}' || true
  fi
}

wait_for() { # name url seconds
  local name=$1 url=$2 timeout=$3 waited=0 code
  printf '  … %s ' "$name"
  while (( waited < timeout )); do
    code=$(http_code "$url")
    if [[ "$code" =~ ^[2-4][0-9][0-9]$ ]]; then printf '\r'; ok "$name ($url)"; return 0; fi
    sleep 3; waited=$((waited + 3)); printf '.'
  done
  printf '\r'; warn "$name did not answer at $url after ${timeout}s. Check: ./INSTALL.sh logs"
  return 1
}

health() {
  bold "Checking services / Vérification des services"
  local profiles; profiles=$(env_get COMPOSE_PROFILES)
  wait_for "Tablet hub" "http://127.0.0.1:$(env_get HUB_PORT)/config.json" 60 || true
  wait_for "Home Assistant" "http://127.0.0.1:$(env_get HA_PORT)/" 180 || true
  if [[ ",$profiles," == *",photos,"* ]]; then
    wait_for "Immich (photos)" "http://127.0.0.1:$(env_get PHOTOS_PORT)/api/server/ping" 240 || true
  fi
  if [[ ",$profiles," == *",meet,"* ]]; then
    wait_for "Jitsi (video)" "http://127.0.0.1:$(env_get MEET_PORT)/" 120 || true
  fi
}

# ------------------------------------------------------------------ actions
start_stack() {
  bold "Downloading images (first time can take several minutes)"
  compose pull
  # The admin container used to run as root: hand its files to NONNA_UID once (Docker, no sudo).
  local uid; uid=$(env_get NONNA_UID)
  if [[ "$uid" =~ ^[1-9][0-9]*$ ]]; then
    local data; data="$DOCKER_DIR/$(env_get DATA_DIR)"
    mkdir -p "$data/admin" "$data/photos"
    if [[ -n "$(find "$data/admin" "$data/photos" ! -uid "$uid" -print -quit 2>/dev/null)" ]]; then
      compose run --rm --no-deps --user 0:0 --entrypoint chown admin -R "$uid:$(env_get NONNA_GID)" /data /photos >/dev/null 2>&1 || true
    fi
  fi
  bold "Starting NonnaHub"
  local out
  if ! out=$(compose up -d --remove-orphans 2>&1); then
    echo "$out"
    if grep -qiE "port is already allocated|address already in use" <<<"$out"; then
      die "A port is already used by another program. Edit the *_PORT values in docker/.env, or stop the other program, then re-run ./INSTALL.sh"
    fi
    die "Docker could not start the stack (see above)."
  fi
  echo "$out" | tail -n 5
  # Immich machine learning is opt-in (ENABLE_PHOTOS_ML=1); `up --remove-orphans` keeps a container
  # whose profile was turned off, so remove it.
  [[ ",$(env_get COMPOSE_PROFILES)," == *",photos-ml,"* ]] || compose rm -sf immich-machine-learning >/dev/null 2>&1 || true
}

# After a git pull: the hub mounts its Caddyfile as a single file, which keeps pointing at the
# old copy, and `up -d` doesn't recreate an unchanged container. Home Assistant only reads its
# packages at start-up. So recreate the (stateless) hub and restart Home Assistant.
apply_repo_changes() {
  bold "Applying the new NonnaHub files (hub page/API, Caddy config, Home Assistant package)"
  compose up -d --force-recreate --no-deps hub admin >/dev/null
  compose restart homeassistant >/dev/null
  # The edge Caddyfile was regenerated (wizard upgrade-env): give it to whichever Caddy serves it.
  if [[ ",$(env_get COMPOSE_PROFILES)," == *",edge,"* ]]; then
    compose up -d --force-recreate --no-deps edge >/dev/null
  elif [[ "$(env_get PROXY_MODE)" == "host" ]] && ! cmp -s "$DOCKER_DIR/caddy/generated/edge.Caddyfile" "$HOST_CADDY_COPY"; then
    host_caddy
  fi
}

# Admin calls to Home Assistant (installer/ha_api.py runs inside its container, with HA's own
# aiohttp). The token is passed by name (-e HA_TOKEN), so it never shows on a command line.
ha_api() {
  [[ -n "$(env_get HA_TOKEN)" ]] || return 0
  HA_TOKEN="$(env_get HA_TOKEN)" docker exec -i -e HA_TOKEN nonna-homeassistant \
    python3 - "$@" < "$ROOT/installer/ha_api.py" || true
}

# Home Assistant's reverse-proxy setting (UI-only since HA 2026.8), done over its API: stored,
# checked through the care link, then confirmed. A no-op when it is already in place.
ha_proxy() { ha_api reverse-proxy "$(wizard url care | tr -d '\r')"; }

paste_ha_token() {
  echo
  bold "Home Assistant token"
  echo "  The caregiver link answers '400: Bad Request' until this is done: the installer then allows it."
  echo "  1. Open Home Assistant DIRECTLY, not through the link:"
  echo "       from your computer: ssh -L 8123:127.0.0.1:$(env_get HA_PORT) $(id -un)@<this-server>"
  echo "       then browse to http://localhost:8123 (or open that address on this machine if it has a screen)."
  echo "  2. Create the owner account."
  echo "  3. Click your name (bottom-left) > Security > Long-lived access tokens > Create token."
  echo "  4. Paste it here (or press Enter to do it later with ./INSTALL.sh ha-token)."
  read -r -p "  Token: " token || true
  if [[ -n "${token:-}" ]]; then
    wizard set HA_TOKEN "$token"
    compose up -d hub admin >/dev/null
    ok "Token saved, the tablet will now show the family note."
  fi
}

# The Home Assistant step (installer/steps.py): creates the owner account through HA's
# onboarding API, or logs in to an existing one, to get the token; then the reverse-proxy
# setting and the dashboard. Steps talk to Docker, so they need the host's Python; without it,
# fall back to pasting a token by hand.
ha_step() {
  if host_python; then
    wizard step homeassistant || true
  else
    [[ -z "$(env_get HA_TOKEN)" ]] && paste_ha_token
    ha_proxy; ha_api default-dashboard; ha_api entity-names "$(env_get NONNA_LANG)"
  fi
}

# The photos step (installer/steps.py): creates the Immich admin account, or logs in to it, to
# get the API key; then the tablet album. Without the host's Python, paste the key by hand.
photos_step() {
  [[ ",$(env_get COMPOSE_PROFILES)," == *",photos,"* ]] || return 0
  if host_python; then
    wizard step photos || true
  elif [[ -z "$(env_get IMMICH_API_KEY)" ]]; then
    paste_immich_key
  else
    tablet_album
  fi
}

# The family step (installer/steps.py): a Home Assistant and an Immich account per person, the
# tablet album shared with them, and a message to send them. Redo it to add people later.
family_step() {
  if host_python; then
    wizard step family || true
  else
    warn "Add the family's accounts by hand in Home Assistant and Immich (docs/*/03-*)."
  fi
}

need_host_python() {
  host_python || die "This needs Python 3.9 or newer on this machine: sudo apt install python3"
}

paste_immich_key() {
  echo
  bold "Immich API key (tablet slideshow)"
  echo "  1. Open $(wizard url photos | tr -d '\r') and create the Immich admin account."
  echo "  2. Account settings > API Keys > New API Key (keep all permissions selected)."
  echo "  3. Paste it here (or press Enter to do it later with ./INSTALL.sh immich-key)."
  read -r -p "  API key: " key || true
  if [[ -n "${key:-}" ]]; then
    wizard set IMMICH_API_KEY "$key"
    ok "Key saved."
    tablet_album
  fi
}

# Create (or find) the "Tablet" album and point the slideshow at it. Safe to re-run.
tablet_album() {
  wizard immich-album
  compose up -d slideshow hub admin >/dev/null
}

# Existing Caddy on the host (PROXY_MODE=host): it runs as the `caddy` user, which usually
# cannot read files in a home folder, so the generated file is copied into /etc/caddy.
HOST_CADDY_COPY=/etc/caddy/nonnahub.Caddyfile
host_caddy() {
  local main=/etc/caddy/Caddyfile
  echo
  bold "Caddy (already installed on this server)"
  if [[ ! -f "$main" ]] || ! command -v caddy >/dev/null 2>&1; then
    warn "No /etc/caddy/Caddyfile found: copy $DOCKER_DIR/caddy/generated/edge.Caddyfile into your proxy's config yourself."
    read -r -p "  Press Enter when your proxy is reloaded... " _ || true
    return 0
  fi
  read -r -p "  Copy the NonnaHub config to $HOST_CADDY_COPY and reload Caddy now (uses sudo)? [Y/n] " go || true
  [[ "${go:-y}" =~ ^[nN] ]] && return 0
  sudo install -m 644 "$DOCKER_DIR/caddy/generated/edge.Caddyfile" "$HOST_CADDY_COPY"
  ok "Copied to $HOST_CADDY_COPY"
  while ! grep -qE "^[[:space:]]*import[[:space:]]+$HOST_CADDY_COPY" "$main"; do
    warn "Add this line to $main, and delete older blocks for the same domain names:"
    echo "    import $HOST_CADDY_COPY"
    read -r -p "  Press Enter when done (or type 'skip') " ans || true
    [[ "${ans:-}" == "skip" ]] && return 0
  done
  # Validate as the caddy user so permission problems show up here, not on reload.
  if sudo -u caddy caddy validate --config "$main" --adapter caddyfile >/dev/null 2>&1 \
     || sudo caddy validate --config "$main" --adapter caddyfile >/dev/null 2>&1; then
    if sudo systemctl reload caddy; then
      ok "Caddy reloaded"
    else
      warn "Reload failed. See: sudo journalctl -u caddy --since '5 min ago'"
    fi
  else
    warn "Caddy rejected the configuration (often a duplicate site block). Details:"
    sudo caddy validate --config "$main" --adapter caddyfile 2>&1 | grep -iE "error|ambiguous" | tail -5
  fi
}

install() {
  check_prereqs
  echo
  # With the host's Python, the whole installation runs as steps (installer/steps.py).
  if host_python; then
    wizard install
    return
  fi
  # Fallback: the questions in a container, the rest here.
  warn "Python 3.9+ was not found: some steps will ask you to do things by hand (sudo apt install python3 avoids that)."
  wizard configure
  read -r -p "Start NonnaHub now? / Démarrer maintenant ? [Y/n] " go || true
  [[ "${go:-y}" =~ ^[nN] ]] && { echo "Run ./INSTALL.sh again when ready."; exit 0; }
  start_stack
  health
  wizard summary
  # The links above only work once the host's Caddy serves the generated file.
  [[ "$(env_get PROXY_MODE)" == "host" ]] && host_caddy
  ha_step
  photos_step
  family_step
  echo
  bold "Done. Next: set up the tablet (docs/*/02-*). Add family members later with: ./INSTALL.sh step family"
}

[[ -f "$ENV_FILE" || "${1:-install}" == "install" ]] || die "Not configured yet. Run ./INSTALL.sh first."

case "${1:-install}" in
  install)    install ;;
  caddy)      if host_python; then wizard step proxy; else host_caddy; fi ;;
  step)       need_host_python; shift; wizard step "$@" ;;
  ha-token)   ha_step ;;
  immich-key) photos_step ;;
  status)     compose ps; if host_python; then wizard status || true; else health; fi ;;
  update)     check_prereqs; wizard upgrade-env; wizard ha-bootstrap
              if host_python; then wizard step services || true; else start_stack; fi
              apply_repo_changes; host_python || health
              ha_step; photos_step ;;
  links)      wizard summary ;;
  logs)       shift; compose logs -f --tail 100 "$@" ;;
  stop)       compose down ;;
  *)          sed -n '2,16p' "$0"; exit 2 ;;
esac
