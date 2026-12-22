#!/usr/bin/env python3
"""NonnaHub setup wizard.

Pure standard library so it runs either with the host's Python or inside a throwaway
`python:3-alpine` container (INSTALL.sh / INSTALL.bat decide which).

Commands:
  configure            Ask plain-language questions, then write docker/.env, the edge
                       Caddyfile and the Home Assistant starter files. Safe to re-run:
                       previous answers become defaults and secrets are kept.
  set KEY [VALUE]      Set one value in docker/.env (prompts if VALUE is omitted).
  get KEY              Print one value from docker/.env.
  url NAME             Print one access link (hub, care, photos, slideshow, meet).
  summary              Print the access links again.
  upgrade-env          Bring an install up to date after `git pull` (run by INSTALL update):
                       clear the floating image tags that earlier releases wrote to .env, so
                       the tested versions pinned in docker-compose.yml apply, and regenerate
                       the edge Caddyfile from .env.
  ha-bootstrap         Recreate missing Home Assistant starter files from docker/.env
                       (run by INSTALL update; never overwrites existing edits).
  step NAME            Do (or redo) one setup step; each is safe to re-run. Needs the host's
                       Python, since steps talk to Docker (see installer/steps.py).
  status [--json]      Checklist of the setup steps (done / to do, and why).
  install              The whole installation: the questions, then every step in order.
  immich-album         Find or create the "Photos for <SENIOR_NAME>" album with IMMICH_API_KEY and save its
                       ID as IMMICH_ALBUM_ID (the only album the slideshow shows). Never
                       fails the install: problems are printed as warnings.

Environment:
  NONNA_HOST_OS        windows | linux | darwin  (set by the launcher; the container
                       would otherwise always report linux)
  NONNA_IN_CONTAINER   1 when running in a container (host port checks are skipped)
  NONNA_IMMICH_URL     Immich API base URL for immich-album (default
                       http://127.0.0.1:<PHOTOS_PORT>; the container launcher joins the
                       Immich container's network instead)
"""

import ipaddress
import json
import os
import platform
import re
import secrets
import shutil
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCKER_DIR = ROOT / "docker"
ENV_FILE = DOCKER_DIR / ".env"
ENV_EXAMPLE = DOCKER_DIR / ".env.example"
EDGE_CADDYFILE = DOCKER_DIR / "caddy" / "generated" / "edge.Caddyfile"
HA_TEMPLATE = ROOT / "homeassistant" / "configuration.yaml"
HA_SCRIPT_SEED = ROOT / "homeassistant" / "seed" / "scripts.yaml"

HOST_OS = os.environ.get("NONNA_HOST_OS") or platform.system().lower()
IN_CONTAINER = os.environ.get("NONNA_IN_CONTAINER") == "1"
# Where INSTALL.sh copies the edge Caddyfile for a Caddy already installed on the host.
HOST_CADDY_COPY = "/etc/caddy/nonnahub.Caddyfile"

# Ports used by the edge proxy in tailscale mode (one host name, one port per service).
EDGE_PORTS = {"photos": 9441, "slideshow": 9442, "meet": 9443, "care": 9444}

SECRET_KEYS = [
    "TABLET_KEY", "DB_PASSWORD", "JICOFO_AUTH_PASSWORD", "JVB_AUTH_PASSWORD",
    "HA_EMERGENCY_WEBHOOK_ID", "HA_CALL_WEBHOOK_ID", "JITSI_ROOM",
]

# --------------------------------------------------------------------------- texts

TEXTS = {
    "en": {
        "welcome": "NonnaHub setup. Press Enter to keep the value shown in [brackets].",
        "lang": "Language of the tablet (fr/en)",
        "name": "First name or nickname shown on the tablet (e.g. Nonna)",
        "tz": "Time zone (e.g. Europe/Paris)",
        "mode_title": "How will the family reach NonnaHub?",
        "mode_public": "From anywhere, with my own domain name (VPS or home server with open ports)",
        "mode_tailscale": "Through Tailscale, a free private network app (no domain, no open ports)",
        "mode_tailscale_linux": "(Linux servers only for now)",
        "choice": "Your choice",
        "domain": "Main domain for the tablet (e.g. nonna.example.com)",
        "dns_needed": "Point these DNS names to this server's public IP (an A record each, or one wildcard *.{base}):",
        "dns_ok": "{d} points to {ip}.",
        "dns_none": "{d} does not point to any address: a typo, or its DNS record does not exist yet.",
        "dns_other": "{d} points to {ip}, but this server's address is {here}: a typo, or a DNS record pointing elsewhere.",
        "dns_keep": "Keep this domain anyway? (y = keep it, n = type it again)",
        "dns_missing": "not found yet",
        "proxy": "Is a reverse proxy (Caddy) ALREADY running on this server for other sites? (y/n)",
        "public_ip": "Public IP address of this server (used by video calls)",
        "ts_host": "This server's Tailscale name (e.g. nuc.tail1234.ts.net)",
        "ts_ip": "This server's Tailscale IP (100.x.y.z)",
        "photos": "Enable family photos (Immich + slideshow)? (y/n)",
        "meet": "Enable video calls (Jitsi)? (y/n)",
        "data_dir": "Where to keep photos and settings (relative to docker/)",
        "port_busy": "Port {port} ({what}) is already in use on this machine. That is fine if NonnaHub is already running; otherwise change {key} in docker/.env.",
        "port_skip": "Port checks skipped (running in a container); Docker will report conflicts on start.",
        "written": "Configuration written:",
        "links": "Your NonnaHub links",
        "tablet_link": "Tablet start URL (keep it private, it contains the tablet key)",
        "care_link": "Family / caregivers (Home Assistant)",
        "admin_link": "Admin dashboard (status, family, photos; log in with your Home Assistant admin account)",
        "photos_link": "Family photos upload (Immich)",
        "meet_link": "Video room",
        "host_caddy": "Add this line to your existing /etc/caddy/Caddyfile (once), and remove any older blocks for the same names:",
        "host_caddy_perm": "INSTALL.sh copies the generated file there (Caddy cannot read your home folder) and reloads Caddy.",
        "firewall": "Open these ports in your firewall / router: {ports}",
        "invalid": "Invalid value, please try again.",
        "required": "Required.",
        "miss_lang": "no language chosen",
        "miss_tz": "no valid time zone",
        "miss_access": "the connection mode is not set up",
        "miss_ts": "Tailscale is not ready on this server: ./INSTALL.sh step access shows what to do",
        "miss_lan": "the home-Wi-Fi mode no longer exists: choose a domain or Tailscale (./INSTALL.sh step access)",
        "miss_features": "the features (photos, video, data folder) are not chosen",
        "yes": "y",
    },
    "fr": {
        "welcome": "Installation de NonnaHub. Appuyez sur Entrée pour garder la valeur entre [crochets].",
        "lang": "Langue de la tablette (fr/en)",
        "name": "Prénom ou surnom affiché sur la tablette (ex. Nonna)",
        "tz": "Fuseau horaire (ex. Europe/Paris)",
        "mode_title": "Comment la famille accédera-t-elle à NonnaHub ?",
        "mode_public": "De partout, avec mon propre nom de domaine (VPS ou serveur maison avec ports ouverts)",
        "mode_tailscale": "Via Tailscale, une appli de réseau privé gratuite (sans domaine ni ports ouverts)",
        "mode_tailscale_linux": "(serveurs Linux uniquement pour l'instant)",
        "choice": "Votre choix",
        "domain": "Domaine principal de la tablette (ex. nonna.exemple.fr)",
        "dns_needed": "Faites pointer ces noms DNS vers l'IP publique du serveur (un enregistrement A chacun, ou un joker *.{base}) :",
        "dns_ok": "{d} pointe vers {ip}.",
        "dns_none": "{d} ne pointe vers aucune adresse : faute de frappe, ou enregistrement DNS pas encore créé.",
        "dns_other": "{d} pointe vers {ip}, mais l'adresse de ce serveur est {here} : faute de frappe, ou enregistrement DNS qui pointe ailleurs.",
        "dns_keep": "Garder ce domaine quand même ? (o = le garder, n = le retaper)",
        "dns_missing": "introuvable pour l'instant",
        "proxy": "Un reverse proxy (Caddy) tourne-t-il DÉJÀ sur ce serveur pour d'autres sites ? (o/n)",
        "public_ip": "Adresse IP publique du serveur (utilisée par les appels vidéo)",
        "ts_host": "Nom Tailscale du serveur (ex. nuc.tail1234.ts.net)",
        "ts_ip": "IP Tailscale du serveur (100.x.y.z)",
        "photos": "Activer les photos de famille (Immich + diaporama) ? (o/n)",
        "meet": "Activer les appels vidéo (Jitsi) ? (o/n)",
        "data_dir": "Où ranger photos et réglages (relatif à docker/)",
        "port_busy": "Le port {port} ({what}) est déjà utilisé sur cette machine. Normal si NonnaHub tourne déjà ; sinon changez {key} dans docker/.env.",
        "port_skip": "Vérification des ports ignorée (exécution en conteneur) ; Docker signalera les conflits au démarrage.",
        "written": "Configuration écrite :",
        "links": "Vos liens NonnaHub",
        "tablet_link": "Adresse de démarrage de la tablette (à garder privée, elle contient la clé)",
        "care_link": "Famille / aidants (Home Assistant)",
        "admin_link": "Tableau de bord d'administration (état, famille, photos ; connexion avec votre compte administrateur Home Assistant)",
        "photos_link": "Envoi des photos de famille (Immich)",
        "meet_link": "Salle d'appel vidéo",
        "host_caddy": "Ajoutez cette ligne à votre /etc/caddy/Caddyfile (une seule fois), et supprimez les anciens blocs pour les mêmes noms :",
        "host_caddy_perm": "INSTALL.sh y copie le fichier généré (Caddy ne peut pas lire votre dossier personnel) et recharge Caddy.",
        "firewall": "Ouvrez ces ports dans votre pare-feu / box : {ports}",
        "invalid": "Valeur invalide, réessayez.",
        "required": "Requis.",
        "miss_lang": "aucune langue choisie",
        "miss_tz": "pas de fuseau horaire valide",
        "miss_access": "le mode de connexion n'est pas configuré",
        "miss_ts": "Tailscale n'est pas prêt sur ce serveur : ./INSTALL.sh step access indique quoi faire",
        "miss_lan": "le mode Wi-Fi maison n'existe plus : choisissez un domaine ou Tailscale (./INSTALL.sh step access)",
        "miss_features": "les fonctions (photos, vidéo, dossier des données) ne sont pas choisies",
        "yes": "o",
    },
}

T = TEXTS["en"]

# --------------------------------------------------------------------------- .env helpers


def read_env(path):
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def write_env(values):
    """Rewrite docker/.env following the layout of .env.example; extra keys go at the end."""
    lines, seen = [], set()
    template = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines() if ENV_EXAMPLE.exists() else []
    for line in template:
        m = re.match(r"^([A-Z0-9_]+)=", line)
        if m:
            key = m.group(1)
            seen.add(key)
            lines.append(f"{key}={values.get(key, '')}")
        else:
            lines.append(line)
    extra = [k for k in values if k not in seen]
    if extra:
        lines += ["", "# Other"] + [f"{k}={values[k]}" for k in extra]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        os.chmod(ENV_FILE, 0o600)
    except OSError:
        pass


# Image tags that earlier releases wrote into .env. Left there, they would override the versions
# pinned in docker-compose.yml forever; any other value is a deliberate choice and is kept.
OLD_FLOATING_TAGS = {
    "CADDY_VERSION": "2-alpine", "HOMEASSISTANT_VERSION": "stable", "IMMICH_VERSION": "release",
    "KIOSK_VERSION": "latest", "JITSI_VERSION": "stable",
}


def upgrade_env(v):
    """Update values written by earlier releases, in place. Returns True if anything changed."""
    changed = False
    for key, old in OLD_FLOATING_TAGS.items():
        if v.get(key) == old:
            v[key] = ""
            changed = True
    return changed


# --------------------------------------------------------------------------- prompts
# Everything the setup says or asks goes through say() and ask*(). In the terminal they print and
# read stdin; UI can redirect them (None = the terminal).
UI = None


def say(text=""):
    if UI:
        UI.say(text)
    else:
        print(text, flush=True)


def ask(label, default="", validate=None):
    return UI.ask(label, default, validate) if UI else term_ask(label, default, validate)


def ask_yes(label, default=True):
    return UI.ask_yes(label, default) if UI else term_ask_yes(label, default)


def ask_choice(title, options, default):
    """1-based number of the chosen option."""
    return UI.choose(title, options, default) if UI else term_choice(title, options, default)


def term_ask(label, default="", validate=None):
    while True:
        suffix = f" [{default}]" if default else ""
        try:
            answer = input(f"? {label}{suffix}: ").strip()
        except EOFError:
            answer = ""
        value = answer or default
        if validate is None or validate(value):
            return value
        print("  " + T["invalid"])


def term_ask_yes(label, default=True):
    yes = T["yes"]
    default_txt = yes if default else "n"
    if not re.search(r"\((y|o)(/n| =)", label):  # every yes/no question shows how to answer
        label = f"{label} ({yes}/n)"
    value = term_ask(label, default_txt, lambda v: v.lower()[:1] in ("y", "o", "n"))
    return value.lower()[:1] in ("y", "o")


def term_choice(title, options, default):
    print(f"\n{title}")
    for i, text in enumerate(options, 1):
        print(f"  {i}) {text}")
    value = term_ask(T["choice"], str(default), lambda v: v.isdigit() and 1 <= int(v) <= len(options))
    return int(value)


# --------------------------------------------------------------------------- validators / detection

DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def is_domain(v):
    return bool(DOMAIN_RE.match(v.lower()))


def is_ip(v):
    try:
        ipaddress.ip_address(v)
        return True
    except ValueError:
        return False


def is_safe_text(v):
    # Ends up inside a JSON string served by Caddy: keep it simple.
    return len(v) <= 40 and not any(c in v for c in '"\\{}$`\n')


def resolve(host):
    try:
        return socket.gethostbyname(host)
    except OSError:
        return ""


def dns_state(domain):
    """("ok" | "none" | "other", the address found). "other": it points to an address that isn't
    this server's (checked only where the server knows its public address)."""
    ip = resolve(domain)
    if not ip:
        return "none", ""
    # In a container, or behind a home router, the local address says nothing about the public one.
    here = "" if IN_CONTAINER else local_ip()
    if here and ip != here and not ipaddress.ip_address(here).is_private:
        return "other", ip
    return "ok", ip


def local_ip():
    # No packet is sent: connecting a UDP socket only selects the outgoing interface.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return ""


def tailscale_info():
    """What this server's Tailscale says, read only. state: "missing" (no tailscale command),
    "down" (installed, not logged in or stopped), "no_dns" (MagicDNS off), "no_https" (HTTPS
    certificates off) or "ready"; host and ip once known; expiry: when this server's login
    expires (None when key expiry is disabled, as a server should be)."""
    exe = None if IN_CONTAINER or HOST_OS != "linux" else shutil.which("tailscale")
    if not exe:
        return {"state": "missing", "host": "", "ip": "", "expiry": None}
    try:
        p = subprocess.run([exe, "status", "--json"], capture_output=True, text=True, timeout=15)
        data = json.loads(p.stdout) if p.stdout.strip().startswith("{") else {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        data = {}
    me = data.get("Self") or {}
    host = (me.get("DNSName") or "").rstrip(".").lower()
    ips = [ip for ip in me.get("TailscaleIPs") or [] if "." in ip]
    info = {"host": host if is_ts_host(host) else "", "ip": ips[0] if ips else "",
            "expiry": (me.get("KeyExpiry") or "")[:10] or None}
    if data.get("BackendState") != "Running":
        info["state"] = "down"
    elif not info["host"]:
        info["state"] = "no_dns"
    elif not data.get("CertDomains"):
        info["state"] = "no_https"
    else:
        info["state"] = "ready"
    return info


def default_timezone():
    tz = os.environ.get("TZ")
    if tz:
        return tz
    try:
        link = os.readlink("/etc/localtime")
        if "zoneinfo/" in link:
            return link.split("zoneinfo/", 1)[1]
    except OSError:
        pass
    tzfile = Path("/etc/timezone")
    if tzfile.exists():
        return tzfile.read_text().strip()
    return "Europe/Paris"


def port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", int(port))) == 0


def gen_secret(nbytes=24):
    return secrets.token_hex(nbytes)


# --------------------------------------------------------------------------- URL plan


def build_urls(v):
    """Return the public URLs and upstreams for the chosen mode."""
    mode, photos, meet = v["NONNA_MODE"], v["ENABLE_PHOTOS"] == "1", v["ENABLE_MEET"] == "1"
    urls = {}
    if mode == "public":
        base = v["BASE_DOMAIN"]
        urls = {
            "hub": f"https://{base}",
            "care": f"https://care.{base}",
            "photos": f"https://photos.{base}",
            "slideshow": f"https://slideshow.{base}",
            "meet": f"https://meet.{base}",
        }
    else:
        host = v["TAILSCALE_HOST"]
        urls = {"hub": f"https://{host}"}
        for name, port in EDGE_PORTS.items():
            urls[name] = f"https://{host}:{port}"
    if not photos:
        urls.pop("photos"), urls.pop("slideshow")
    if not meet:
        urls.pop("meet")
    return urls


def upstreams(v):
    if v["PROXY_MODE"] == "host":
        return {
            "hub": f"127.0.0.1:{v['HUB_PORT']}",
            "care": f"127.0.0.1:{v['HA_PORT']}",
            "photos": f"127.0.0.1:{v['PHOTOS_PORT']}",
            "slideshow": f"127.0.0.1:{v['SLIDESHOW_PORT']}",
            "meet": f"127.0.0.1:{v['MEET_PORT']}",
        }
    return {
        "hub": "hub:80",
        "care": "homeassistant:8123",
        "photos": "immich-server:2283",
        "slideshow": "slideshow:3000",
        "meet": "jitsi-web:80",
    }


def render_caddyfile(v, urls):
    ups = upstreams(v)
    out = [
        "# Generated by installer/wizard.py - do not edit, re-run the installer instead.",
        f"# Mode: {v['NONNA_MODE']} / proxy: {v['PROXY_MODE']}",
        "",
    ]
    addr = {k: u.replace("https://", "") for k, u in urls.items()}
    if v["NONNA_MODE"] == "tailscale":
        addr = {k: "https://" + a for k, a in addr.items()}
    for name in ("hub", "care", "photos", "slideshow", "meet"):
        if name not in urls:
            continue
        out.append(f"{addr[name]} {{")
        if name == "slideshow":
            # Family photos: only the paired tablet (cookie set by the hub page) may see them.
            out += [
                "\t@unpaired {",
                f"\t\tnot header Cookie *nonna_key={v['TABLET_KEY']}*",
                "\t}",
                '\trespond @unpaired "Forbidden" 403',
            ]
        if name == "photos":
            # Immich's first-admin sign-up needs no login until an admin exists, and this link is
            # public from the moment the stack starts. The installer creates the admin through
            # the loopback port instead, so nobody can claim it from outside. (Immich matches
            # routes regardless of case and repeated slashes, hence the regexp.)
            out += [
                "\t@adminsignup path_regexp (?i)^/+api/+auth/+admin-sign-up",
                '\trespond @adminsignup "Forbidden" 403',
            ]
        out.append(f"\treverse_proxy {ups[name]}")
        out += ["}", ""]
    EDGE_CADDYFILE.parent.mkdir(parents=True, exist_ok=True)
    EDGE_CADDYFILE.write_text("\n".join(out), encoding="utf-8")


# Home Assistant dashboard for the family (declared in packages/nonnahub.yaml as "nonna-hub").
# Rewritten on every run in the setup language, so it follows the settings (e.g. no video).
DASHBOARD_FILE = "nonnahub_dashboard.yaml"
DASHBOARD_TEXTS = {
    "en": {
        "heading": "{name}'s tablet", "plain_heading": "The tablet",
        "intro": "Everything the family can do with the tablet, in one place.",
        "call": "Video call", "ring": "Ring the tablet", "join": "Join the video room",
        "call_help": "To call: open the video room, then turn on **Ring the tablet**. "
                     "It rings with a big Answer button and stops by itself after a few minutes.",
        "note": "Family note (shown on the tablet)", "note_name": "Note (type, then press Enter)",
        "history": "Recent activity (emergencies, calls, rings)",
    },
    "fr": {
        "heading": "La tablette de {name}", "plain_heading": "La tablette",
        "intro": "Tout ce que la famille peut faire avec la tablette, au même endroit.",
        "call": "Appel vidéo", "ring": "Faire sonner la tablette", "join": "Rejoindre la salle vidéo",
        "call_help": "Pour appeler : ouvrez la salle vidéo, puis activez **Faire sonner la tablette**. "
                     "Elle sonne avec un grand bouton Répondre et s'arrête seule au bout de quelques minutes.",
        "note": "Le mot de la famille (affiché sur la tablette)", "note_name": "Mot (tapez, puis Entrée)",
        "history": "Activité récente (urgences, appels, sonneries)",
    },
}


def render_dashboard(v):
    t = DASHBOARD_TEXTS.get(v.get("NONNA_LANG"), DASHBOARD_TEXTS["en"])
    name = v.get("SENIOR_NAME", "")
    heading = t["heading"].format(name=name) if name else t["plain_heading"]
    meet = v.get("ENABLE_MEET") == "1"
    lines = [
        "# Generated by the NonnaHub installer on every run: edits here are overwritten.",
        "# To customise, create your own dashboard in Home Assistant and copy the cards you need.",
        "title: NonnaHub",
        "views:",
        "  - title: NonnaHub",
        "    path: home",
        "    icon: mdi:tablet-dashboard",
        "    cards:",
        "      - type: markdown",
        "        content: |",
        f"          ## {heading}",
        f"          {t['intro']}",
    ]
    if meet:
        lines += [
            "      - type: entities",
            f'        title: "{t["call"]}"',
            "        show_header_toggle: false",
            "        entities:",
            "          - entity: input_boolean.nonnahub_incoming_call",
            f'            name: "{t["ring"]}"',
            "      - type: markdown",
            "        content: |",
            f"          ### [{t['join']}]({{{{ states('input_text.nonnahub_meet_url') }}}})",
            f"          {t['call_help']}",
        ]
    lines += [
        "      - type: entities",
        f'        title: "{t["note"]}"',
        "        entities:",
        "          - entity: input_text.nonna_latest_note",
        f'            name: "{t["note_name"]}"',
        "      - type: logbook",
        f'        title: "{t["history"]}"',
        "        hours_to_show: 168",
        "        target:",
        "          entity_id:",
        "            - automation.nonnahub_emergency_button",
        "            - automation.nonnahub_video_call_started",
        "            - automation.nonnahub_ring_not_answered",
        "            - input_boolean.nonnahub_incoming_call",
    ]
    return "\n".join(lines) + "\n"


def bootstrap_homeassistant(v, urls):
    data_dir = (DOCKER_DIR / v["DATA_DIR"]).resolve()
    ha = data_dir / "homeassistant"
    ha.mkdir(parents=True, exist_ok=True)
    (data_dir / "immich" / "library").mkdir(parents=True, exist_ok=True)
    # The admin dashboard's few files (contacts.json: people hidden from the tablet). Made
    # here so it belongs to the user, not to root (Docker creates missing bind mounts as root).
    (data_dir / "admin").mkdir(parents=True, exist_ok=True)
    (data_dir / "photos").mkdir(parents=True, exist_ok=True)  # the family's photos (<hub>/send/)
    cfg = ha / "configuration.yaml"
    if not cfg.exists():
        cfg.write_text(HA_TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    for name, content in (("automations.yaml", "[]\n"), ("scripts.yaml", ""), ("scenes.yaml", "[]\n")):
        f = ha / name
        if not f.exists():
            f.write_text(content, encoding="utf-8")
    # The alert script must live in scripts.yaml (package scripts are read-only in the UI).
    # Add it once; never overwrite the family's edits.
    scripts = ha / "scripts.yaml"
    current = scripts.read_text(encoding="utf-8")
    if not re.search(r"^nonnahub_alert_family:", current, re.M):
        seed = HA_SCRIPT_SEED.read_text(encoding="utf-8")
        if current.strip() in ("", "{}"):
            scripts.write_text(seed, encoding="utf-8")
        else:
            scripts.write_text(current.rstrip("\n") + "\n\n" + seed, encoding="utf-8")
    (ha / DASHBOARD_FILE).write_text(render_dashboard(v), encoding="utf-8")
    # Keep any user secrets, refresh ours.
    secrets_file = ha / "secrets.yaml"
    existing = []
    if secrets_file.exists():
        existing = [
            line for line in secrets_file.read_text(encoding="utf-8").splitlines()
            if not line.startswith("nonnahub_")
        ]
    meet_link = urls.get("meet", "") + ("/" + v["JITSI_ROOM"] if "meet" in urls else "")
    ours = [
        f"nonnahub_emergency_webhook_id: {v['HA_EMERGENCY_WEBHOOK_ID']}",
        f"nonnahub_call_webhook_id: {v['HA_CALL_WEBHOOK_ID']}",
        f'nonnahub_meet_url: "{meet_link or "-"}"',
    ]
    secrets_file.write_text("\n".join(existing + ours) + "\n", encoding="utf-8")
    return ha


# --------------------------------------------------------------------------- commands


def load_values():
    """Current answers: docker/.env over the .env.example defaults, brought up to date."""
    old = read_env(ENV_FILE)
    v = {**read_env(ENV_EXAMPLE), **old}
    upgrade_env(v)
    # Migrate pre-wizard .env files (HUB_DOMAIN=nonna.example.com).
    if not v.get("BASE_DOMAIN") and is_domain(old.get("HUB_DOMAIN", "")):
        v["BASE_DOMAIN"] = old["HUB_DOMAIN"]
    return v


def use_language(v):
    global T
    T = TEXTS.get(v.get("NONNA_LANG"), TEXTS["en"])


MODES = ["public", "tailscale"]


# What is missing in each group (read only, for the steps' check()). ---------------------------
def is_timezone(x):
    return bool(re.match(r"^[A-Za-z_+\-/0-9]+$", x))


def is_ts_host(x):
    return x.endswith(".ts.net") and is_domain(x)


def basics_missing(v):
    t = TEXTS.get(v.get("NONNA_LANG"), TEXTS["en"])
    out = []
    if v.get("NONNA_LANG") not in TEXTS:
        out.append(t["miss_lang"])
    if not is_timezone(v.get("TZ", "")):
        out.append(t["miss_tz"])
    return out


def access_complete(v):
    """The answers the links are built from (DNS aside)."""
    mode = v.get("NONNA_MODE")
    if mode == "public":
        return is_domain(v.get("BASE_DOMAIN", "")) and v.get("PROXY_MODE") in ("host", "bundled") \
            and is_ip(v.get("JVB_ADVERTISE_IPS", ""))
    if mode == "tailscale":
        return is_ts_host(v.get("TAILSCALE_HOST", "")) and is_ip(v.get("JVB_ADVERTISE_IPS", ""))
    return False


def access_missing(v):
    """Missing answers, or DNS names that don't lead to this server."""
    t = TEXTS.get(v.get("NONNA_LANG"), TEXTS["en"])
    if v.get("NONNA_MODE") == "lan":  # removed on 2026-12-15
        return [t["miss_lan"]]
    if not access_complete(v):
        return [t["miss_access"]]
    out = []
    want = v.get("JVB_ADVERTISE_IPS", "")
    if v["NONNA_MODE"] == "public":
        for url in build_urls(v).values():
            name = url.replace("https://", "")
            ip = resolve(name)
            if not ip:
                out.append(t["dns_none"].format(d=name))
            elif want and ip != want:
                out.append(t["dns_other"].format(d=name, ip=ip, here=want))
    elif v["NONNA_MODE"] == "tailscale":
        if not IN_CONTAINER and HOST_OS == "linux" and tailscale_info()["state"] != "ready":
            out.append(t["miss_ts"])
        elif not resolve(v["TAILSCALE_HOST"]):
            out.append(t["dns_none"].format(d=v["TAILSCALE_HOST"]))
    return out


def features_missing(v):
    t = TEXTS.get(v.get("NONNA_LANG"), TEXTS["en"])
    if v.get("ENABLE_PHOTOS") not in ("0", "1") or v.get("ENABLE_MEET") not in ("0", "1") or not v.get("DATA_DIR"):
        return [t["miss_features"]]
    return []


# Derived values and files. -------------------------------------------------------------------
def data_owner(v):
    """(uid, gid) as text for the admin container: the owner of DATA_DIR (so a one-off `sudo
    ./INSTALL.sh` doesn't hand it to root), else whoever runs this. ("", "") on Windows."""
    if not hasattr(os, "getuid"):
        return "", ""
    try:
        st = (DOCKER_DIR / (v.get("DATA_DIR") or "../data")).stat()
        return str(st.st_uid), str(st.st_gid)
    except OSError:
        return str(os.getuid()), str(os.getgid())


def derive(v):
    """Secrets (generated once, kept forever: changing them breaks data and pairing), compose
    profiles and the values computed from the answers. Changes v only."""
    for key in SECRET_KEYS:
        if not v.get(key) or v[key].startswith("change-me"):
            v[key] = gen_secret(8) if key == "JITSI_ROOM" else gen_secret()
    v["NONNA_UID"], v["NONNA_GID"] = data_owner(v)
    profiles = [p for p, on in (("photos", v.get("ENABLE_PHOTOS")), ("meet", v.get("ENABLE_MEET"))) if on == "1"]
    if "photos" in profiles and v.get("ENABLE_PHOTOS_ML") == "1":
        profiles.insert(1, "photos-ml")
    if v.get("PROXY_MODE") == "bundled":
        profiles.append("edge")
    v["COMPOSE_PROFILES"] = ",".join(profiles)
    if v.get("NONNA_MODE") == "tailscale":
        v["COMPOSE_FILE"] = "docker-compose.yml:docker-compose.tailscale.yml"
    else:
        v.pop("COMPOSE_FILE", None)  # an empty COMPOSE_FILE confuses docker compose
    for key in ("HUB_DOMAIN", "PHOTOS_DOMAIN", "MEET_DOMAIN", "HUB_SECRET_KEY", "SETUP_PORT", "LAN_IP"):
        v.pop(key, None)  # obsolete keys (pre-wizard; SETUP_PORT: the setup page; LAN_IP: lan mode)
    if not access_complete(v):
        return
    urls = build_urls(v)
    v["HUB_URL"], v["CARE_URL"], v["PHOTOS_URL"] = urls["hub"], urls["care"], urls.get("photos", "")
    v["COOKIE_DOMAIN"] = v["BASE_DOMAIN"] if v["NONNA_MODE"] == "public" else ""
    v["TABLET_PHOTOS_URL"] = urls.get("slideshow", "")
    v["TABLET_MEET_URL"] = urls["meet"] + "/" + v["JITSI_ROOM"] if "meet" in urls else ""
    v["JITSI_PUBLIC_URL"] = urls.get("meet", "")


def save(v):
    """derive(), then write docker/.env and, once the access answers exist, the edge Caddyfile and
    the Home Assistant files. Returns the paths written."""
    derive(v)
    write_env(v)
    written = [ENV_FILE]
    if access_complete(v):
        urls = build_urls(v)
        render_caddyfile(v, urls)
        written += [EDGE_CADDYFILE, bootstrap_homeassistant(v, urls)]
    return written


def port_checks(v):
    say()
    if IN_CONTAINER:
        say("  " + T["port_skip"])
        return
    profiles = v.get("COMPOSE_PROFILES", "").split(",")
    checks = [("HUB_PORT", "hub"), ("HA_PORT", "Home Assistant")]
    if "photos" in profiles:
        checks += [("PHOTOS_PORT", "Immich"), ("SLIDESHOW_PORT", "slideshow")]
    if "meet" in profiles:
        checks += [("MEET_PORT", "Jitsi")]
    if "edge" in profiles:
        checks += [("", "80"), ("", "443")]
    for key, what in checks:
        port = v[key] if key else what
        if port_in_use(port):
            say("  ! " + T["port_busy"].format(port=port, what=what, key=key or "PROXY_MODE"))


def configure():
    """All the questions (the forms of the basics, access and features steps), then the files."""
    import forms
    import steps
    v = load_values()
    ui = steps.TerminalUI()
    for name in ("basics", "access", "features"):
        step = steps.BY_NAME[name]
        step.store(v, forms.fill_terminal(step, v, ui))
        use_language(v)
    derive(v)
    port_checks(v)
    written = save(v)
    say("\n" + T["written"])
    for p in written:
        say("  - " + str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p))
    summary(v)


def links(v):
    """The links recap: printed by `summary` (and `INSTALL links`) and at the end of the install."""
    global T
    T = TEXTS.get(v.get("NONNA_LANG", "en"), TEXTS["en"])
    urls = build_urls(v)
    say(f"\n=== {T['links']} ===")
    say(f"  {T['tablet_link']}:\n    {urls['hub']}/?key={v['TABLET_KEY']}")
    say(f"  {T['admin_link']}:\n    {urls['hub']}/admin/")
    say(f"  {T['care_link']}:\n    {urls['care']}")
    if "photos" in urls:
        say(f"  {T['photos_link']}:\n    {urls['photos']}")
    if "meet" in urls:
        say(f"  {T['meet_link']}:\n    {urls['meet']}/{v['JITSI_ROOM']}")


def summary(v=None):
    global T
    v = v or read_env(ENV_FILE)
    T = TEXTS.get(v.get("NONNA_LANG", "en"), TEXTS["en"])
    urls = build_urls(v)
    links(v)

    if v["NONNA_MODE"] == "public":
        names = [u.replace("https://", "") for u in urls.values()]
        say("\n" + T["dns_needed"].format(base=v["BASE_DOMAIN"]))
        for n in names:
            ip, want = resolve(n), v.get("JVB_ADVERTISE_IPS", "")
            mark = "✘ " + T["dns_missing"] if not ip else ("✔ " if ip == want or not want else "! ") + ip
            say(f"    {n}  ({mark})")
    if v["PROXY_MODE"] == "host":
        say("\n" + T["host_caddy"])
        say(f"    import {HOST_CADDY_COPY}")
        say("  " + T["host_caddy_perm"])

    ports = []
    if v["NONNA_MODE"] == "public":
        ports += ["80/tcp", "443/tcp"]
    if v.get("ENABLE_MEET") == "1" and v["NONNA_MODE"] != "tailscale":
        ports.append(f"{v.get('JVB_PORT') or 10000}/udp")
    if ports:
        say("\n" + T["firewall"].format(ports=", ".join(ports)))
    say()


def cmd_set(key, value=None):
    values = read_env(ENV_FILE)
    if value is None:
        value = ask(key, values.get(key, ""))
    if not re.match(r"^[A-Za-z0-9._\-:/+=]*$", value):
        sys.exit("Refusing value with unexpected characters.")
    values[key] = value
    write_env(values)


# Named after the person, e.g. "Photos for Nonna"; plain "Tablet" if no name was given.
ALBUM_NAMES = {"en": ("Photos for {}", "Tablet"), "fr": ("Photos pour {}", "Tablette")}
ALBUM_DESCRIPTIONS = {"en": "NonnaHub: photos in this album appear on the tablet.",
                      "fr": "NonnaHub : les photos de cet album s'affichent sur la tablette."}


def immich_album():
    """Point the slideshow at one album that the family shares, instead of the whole library."""
    v = read_env(ENV_FILE)
    if "photos" not in v.get("COMPOSE_PROFILES", "").split(",") or not v.get("IMMICH_API_KEY"):
        return
    base = os.environ.get("NONNA_IMMICH_URL") or f"http://127.0.0.1:{v.get('PHOTOS_PORT') or 2283}"
    named, plain = ALBUM_NAMES.get(v.get("NONNA_LANG"), ALBUM_NAMES["en"])
    name = named.format(v["SENIOR_NAME"]) if v.get("SENIOR_NAME") else plain
    description = ALBUM_DESCRIPTIONS.get(v.get("NONNA_LANG"), ALBUM_DESCRIPTIONS["en"])

    def api(method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(base + "/api" + path, data=data, method=method, headers={
            "x-api-key": v["IMMICH_API_KEY"], "Accept": "application/json",
            "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)

    try:
        album_id = v.get("IMMICH_ALBUM_ID", "")
        if album_id:
            try:
                album = api("GET", f"/albums/{album_id}?withoutAssets=true")
                # Still there (it may have been renamed: keep it). Before 2026-12-15 the
                # description was always English: follow the setup language, unless edited.
                if album.get("description") in ALBUM_DESCRIPTIONS.values() and album["description"] != description:
                    api("PATCH", f"/albums/{album_id}", {"description": description})
                return
            except urllib.error.HTTPError as e:
                if e.code not in (400, 404):
                    raise
        same_name = [a for a in api("GET", "/albums") if a.get("albumName") == name]
        if same_name:
            album_id, verb = same_name[0]["id"], "Using"
        else:
            album_id, verb = api("POST", "/albums", {
                "albumName": name,
                "description": description})["id"], "Created"
    except urllib.error.HTTPError as e:
        hint = " Check the API key and that it has the album.read and album.create permissions." \
            if e.code in (401, 403) else ""
        say(f"  ! Immich answered {e.code} while setting up the '{name}' album.{hint}"
              " The slideshow shows the whole library until this works"
              " (retry with: INSTALL immich-key).")
        return
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        say(f"  ! Could not reach Immich at {base} ({e}). The slideshow shows the whole library"
              " until this works (retry with: INSTALL immich-key).")
        return
    v["IMMICH_ALBUM_ID"] = album_id
    write_env(v)
    say(f"  ✔ {verb} the Immich album '{name}': the slideshow shows only its photos."
          " The family step shares it with each family member.")


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "configure"
    if cmd == "configure":
        configure()
    elif cmd == "summary":
        summary()
    elif cmd == "ha-bootstrap":
        v = read_env(ENV_FILE)
        bootstrap_homeassistant(v, build_urls(v))
    elif cmd == "upgrade-env":
        v = read_env(ENV_FILE)
        before = dict(v)
        if upgrade_env(v):
            print("  \u2714 Image versions: now the ones tested with this NonnaHub release (docker-compose.yml).")
        derive(v)  # values added by newer releases (e.g. HUB_URL for the admin dashboard)
        if v != before:
            write_env(v)
        render_caddyfile(v, build_urls(v))
    elif cmd == "immich-album":
        immich_album()
    elif cmd == "step" and len(argv) == 3:
        import steps
        return steps.cmd_step(argv[2])
    elif cmd == "status":
        import steps
        return steps.cmd_status("--json" in argv)
    elif cmd == "install":
        import steps
        return steps.cmd_install()
    elif cmd == "set" and len(argv) in (3, 4):
        cmd_set(argv[2], argv[3] if len(argv) == 4 else None)
    elif cmd == "url" and len(argv) == 3:
        v = read_env(ENV_FILE)
        print(build_urls(v).get(argv[2], ""))
    elif cmd == "get" and len(argv) == 3:
        print(read_env(ENV_FILE).get(argv[2], ""))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    # Python run with -I (the container) or the Windows embeddable Python (its ._pth file
    # isolates it) does not put the script's folder on sys.path: `import steps` needs it.
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    if os.name == "nt":
        os.system("")  # turns on the console's colour codes (VT mode) in older Windows consoles
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        sys.exit(main(sys.argv))
    except KeyboardInterrupt:
        print()
        sys.exit(130)
