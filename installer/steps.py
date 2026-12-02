"""NonnaHub setup steps: each one knows whether it is done (check) and how to do it (run).

Used by `wizard.py step <name>` and `wizard.py status`. Every run() is safe to repeat: it skips
what is already done. Steps talk to Docker, so they need the host's Python (not the container
fallback of the launchers). Pure standard library.

The user interface goes through a small `ui` object (say / ask / secret / ok / warn), so the
planned web page can drive the same steps.
"""

import getpass
import json
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request

import wizard

TEXTS = {
    "en": {
        "ha_title": "Home Assistant (owner account, token, reverse proxy, dashboard)",
        "ha_down": "Home Assistant is not running (./INSTALL.sh status)",
        "ha_no_owner": "no owner account yet",
        "ha_token_missing": "the installer has no Home Assistant token",
        "ha_token_refused": "the Home Assistant token was refused",
        "ha_not_admin": "the token's account is not an administrator",
        "ha_proxy": "the care link is not allowed through the proxy yet",
        "ha_dashboard": "the NonnaHub dashboard is not the default yet",
        "ha_waiting": "Waiting for Home Assistant",
        "ha_owner_intro": "Create the Home Assistant owner account (you, the person who manages NonnaHub).\n"
                          "  Family members get their own accounts later.",
        "ha_owner_name": "Your name",
        "ha_username": "Username (lowercase, no spaces)",
        "ha_password": "Password (at least 8 characters, not shown)",
        "ha_password2": "Same password again",
        "ha_login_password": "Password (not shown)",
        "ha_password_short": "At least 8 characters, please.",
        "ha_password_mismatch": "The two passwords differ, try again.",
        "ha_login_intro": "Log in with your Home Assistant administrator account: the installer creates its\n"
                          "  token itself. Press Enter with no username to paste a token instead.",
        "ha_login_bad": "Wrong username or password.",
        "ha_mfa": "Two-factor code from your authenticator app",
        "ha_not_admin_login": "This account is not an administrator. Log in with the owner account.",
        "ha_paste_intro": "In Home Assistant: your name (bottom-left) > Security > Long-lived access tokens >\n"
                          "  Create token. Paste it here (Enter to skip).",
        "ha_token": "Token",
        "ha_owner_ok": "Owner account created; Home Assistant's welcome screens are done.",
        "ha_token_ok": "Token saved: the tablet can now show the family note.",
        "ha_gave_up": "Home Assistant step not finished. Redo it with: ./INSTALL.sh step homeassistant",
        "ha_failed": "Home Assistant refused",
        "ph_title": "Photos (Immich admin account, API key, tablet album)",
        "ph_down": "Immich (photos) is not answering (./INSTALL.sh status)",
        "ph_no_admin": "no Immich admin account yet",
        "ph_key_missing": "the installer has no Immich API key",
        "ph_key_refused": "the Immich API key was refused",
        "ph_not_admin": "the key's account is not the Immich administrator",
        "ph_album": "the tablet album is not set up yet",
        "ph_waiting": "Waiting for Immich",
        "ph_admin_intro": "Create the Immich administrator account (you). It also manages the photos of\n"
                          "  family members, who get their own accounts later.",
        "ph_email": "Email (used to log in to Immich; no email is sent)",
        "ph_email_login": "Immich administrator email",
        "ph_login_intro": "Log in with your Immich administrator account: the installer creates its API key\n"
                          "  itself. Press Enter with no email to paste an API key instead.",
        "ph_login_bad": "Wrong email or password.",
        "ph_paste_intro": "In Immich: Account settings > API Keys > New API Key (all permissions). Paste it\n"
                          "  here (Enter to skip).",
        "ph_key": "API key",
        "ph_admin_ok": "Immich administrator created; its welcome screens are done.",
        "ph_key_ok": "Immich API key saved.",
        "ph_gave_up": "Photos step not finished. Redo it with: ./INSTALL.sh step photos",
        "ph_failed": "Immich refused",
        "not_used": "not used (photos are turned off)",
        "fa_title": "Family (Home Assistant and Immich accounts, tablet album)",
        "fa_none": "no family member yet",
        "fa_not_in_album": "no access to the tablet album yet: {}",
        "fa_needs": "do the {} step first",
        "fa_current": "Family now:",
        "fa_nobody": "  (nobody yet)",
        "fa_shared": "Tablet album shared with {}.",
        "fa_add": "Add a family member?",
        "fa_add_more": "Add another family member?",
        "fa_intro": "Each person gets a Home Assistant account (alerts, the note, ringing the tablet)\n"
                    "  and an Immich account (photos for the tablet), with the same initial password.",
        "fa_intro_ha": "Each person gets a Home Assistant account (alerts, the note, ringing the tablet).",
        "fa_name": "Their name, as the family calls them (e.g. Julie)",
        "fa_username": "Home Assistant username (lowercase, no spaces)",
        "fa_username_taken": "That username is already used.",
        "fa_email": "Email for Immich (only to log in; no email is sent)",
        "fa_email_taken": "That email already has an Immich account.",
        "fa_password": "Initial password (at least 8 characters; Enter keeps the one shown)",
        "fa_ha_ok": "Home Assistant account created for {}.",
        "fa_im_ok": "Immich account created for {}, with access to the tablet album.",
        "fa_failed": "Not created",
        "fa_send": "Send this to {} (by message, or read it to them):",
        "fa_message": (
            "Hello {name}! Here is how to help {senior} with NonnaHub.\n"
            "1. Install the \"Home Assistant\" app. Server: {care}\n"
            "   Username: {username}   Password: {password}\n"
            "   Allow notifications: that is how you get {senior}'s alerts and calls.\n"
            "{photos}"
            "You can change your password in each app (your profile)."),
        "fa_message_photos": (
            "2. Install the \"Immich\" app. Server: {photos}\n"
            "   Email: {email}   Password: {password}\n"
            "   Add photos to the album \"{album}\": they appear on {senior}'s tablet.\n"),
        "step_done": "Step done.",
        "done": "done",
        "todo": "to do",
        "status_title": "NonnaHub setup",
        "redo": "Do or redo a step: ./INSTALL.sh step <name>",
    },
    "fr": {
        "ha_title": "Home Assistant (compte propriétaire, jeton, reverse proxy, tableau de bord)",
        "ha_down": "Home Assistant ne tourne pas (./INSTALL.sh status)",
        "ha_no_owner": "pas encore de compte propriétaire",
        "ha_token_missing": "l'installateur n'a pas de jeton Home Assistant",
        "ha_token_refused": "le jeton Home Assistant est refusé",
        "ha_not_admin": "le compte du jeton n'est pas administrateur",
        "ha_proxy": "le lien aidants n'est pas encore autorisé via le proxy",
        "ha_dashboard": "le tableau de bord NonnaHub n'est pas encore celui par défaut",
        "ha_waiting": "Attente de Home Assistant",
        "ha_owner_intro": "Créez le compte propriétaire Home Assistant (vous, qui gérez NonnaHub).\n"
                          "  Les membres de la famille auront leur propre compte ensuite.",
        "ha_owner_name": "Votre nom",
        "ha_username": "Nom d'utilisateur (minuscules, sans espaces)",
        "ha_password": "Mot de passe (8 caractères minimum, non affiché)",
        "ha_password2": "Le même mot de passe",
        "ha_login_password": "Mot de passe (non affiché)",
        "ha_password_short": "8 caractères minimum, s'il vous plaît.",
        "ha_password_mismatch": "Les deux mots de passe diffèrent, réessayez.",
        "ha_login_intro": "Connectez-vous avec votre compte administrateur Home Assistant : l'installateur crée\n"
                          "  son jeton lui-même. Entrée sans nom d'utilisateur pour coller un jeton à la place.",
        "ha_login_bad": "Nom d'utilisateur ou mot de passe incorrect.",
        "ha_mfa": "Code à deux facteurs de votre application d'authentification",
        "ha_not_admin_login": "Ce compte n'est pas administrateur. Connectez-vous avec le compte propriétaire.",
        "ha_paste_intro": "Dans Home Assistant : votre nom (en bas à gauche) > Sécurité > Jetons d'accès longue\n"
                          "  durée > Créer un jeton. Collez-le ici (Entrée pour passer).",
        "ha_token": "Jeton",
        "ha_owner_ok": "Compte propriétaire créé ; les écrans d'accueil de Home Assistant sont faits.",
        "ha_token_ok": "Jeton enregistré : la tablette peut afficher le mot de la famille.",
        "ha_gave_up": "Étape Home Assistant non terminée. Refaites-la avec : ./INSTALL.sh step homeassistant",
        "ha_failed": "Home Assistant a refusé",
        "ph_title": "Photos (compte administrateur Immich, clé API, album de la tablette)",
        "ph_down": "Immich (photos) ne répond pas (./INSTALL.sh status)",
        "ph_no_admin": "pas encore de compte administrateur Immich",
        "ph_key_missing": "l'installateur n'a pas de clé API Immich",
        "ph_key_refused": "la clé API Immich est refusée",
        "ph_not_admin": "le compte de la clé n'est pas l'administrateur Immich",
        "ph_album": "l'album de la tablette n'est pas encore prêt",
        "ph_waiting": "Attente d'Immich",
        "ph_admin_intro": "Créez le compte administrateur Immich (vous). Il gère aussi les photos de la\n"
                          "  famille, dont chaque membre aura son propre compte ensuite.",
        "ph_email": "E-mail (pour se connecter à Immich ; aucun e-mail n'est envoyé)",
        "ph_email_login": "E-mail de l'administrateur Immich",
        "ph_login_intro": "Connectez-vous avec votre compte administrateur Immich : l'installateur crée sa clé\n"
                          "  API lui-même. Entrée sans e-mail pour coller une clé API à la place.",
        "ph_login_bad": "E-mail ou mot de passe incorrect.",
        "ph_paste_intro": "Dans Immich : Paramètres du compte > Clés API > Nouvelle clé API (toutes les\n"
                          "  permissions). Collez-la ici (Entrée pour passer).",
        "ph_key": "Clé API",
        "ph_admin_ok": "Administrateur Immich créé ; ses écrans d'accueil sont faits.",
        "ph_key_ok": "Clé API Immich enregistrée.",
        "ph_gave_up": "Étape Photos non terminée. Refaites-la avec : ./INSTALL.sh step photos",
        "ph_failed": "Immich a refusé",
        "not_used": "non utilisée (photos désactivées)",
        "fa_title": "Famille (comptes Home Assistant et Immich, album de la tablette)",
        "fa_none": "pas encore de membre de la famille",
        "fa_not_in_album": "pas encore accès à l'album de la tablette : {}",
        "fa_needs": "faites d'abord l'étape {}",
        "fa_current": "La famille aujourd'hui :",
        "fa_nobody": "  (personne pour l'instant)",
        "fa_shared": "Album de la tablette partagé avec {}.",
        "fa_add": "Ajouter un membre de la famille ?",
        "fa_add_more": "Ajouter un autre membre de la famille ?",
        "fa_intro": "Chaque personne reçoit un compte Home Assistant (alertes, mot du jour, faire sonner la\n"
                    "  tablette) et un compte Immich (photos de la tablette), avec le même mot de passe initial.",
        "fa_intro_ha": "Chaque personne reçoit un compte Home Assistant (alertes, mot du jour, faire sonner la tablette).",
        "fa_name": "Son prénom, comme la famille l'appelle (ex. Julie)",
        "fa_username": "Nom d'utilisateur Home Assistant (minuscules, sans espaces)",
        "fa_username_taken": "Ce nom d'utilisateur est déjà pris.",
        "fa_email": "E-mail pour Immich (seulement pour se connecter ; aucun e-mail n'est envoyé)",
        "fa_email_taken": "Cet e-mail a déjà un compte Immich.",
        "fa_password": "Mot de passe initial (8 caractères minimum ; Entrée garde celui affiché)",
        "fa_ha_ok": "Compte Home Assistant créé pour {}.",
        "fa_im_ok": "Compte Immich créé pour {}, avec accès à l'album de la tablette.",
        "fa_failed": "Non créé",
        "fa_send": "Envoyez ceci à {} (par message, ou lisez-le-lui) :",
        "fa_message": (
            "Bonjour {name} ! Voici comment aider {senior} avec NonnaHub.\n"
            "1. Installez l'application « Home Assistant ». Serveur : {care}\n"
            "   Nom d'utilisateur : {username}   Mot de passe : {password}\n"
            "   Autorisez les notifications : c'est ainsi que vous recevez les alertes et appels de {senior}.\n"
            "{photos}"
            "Vous pouvez changer votre mot de passe dans chaque application (votre profil)."),
        "fa_message_photos": (
            "2. Installez l'application « Immich ». Serveur : {photos}\n"
            "   E-mail : {email}   Mot de passe : {password}\n"
            "   Ajoutez des photos à l'album « {album} » : elles s'affichent sur la tablette de {senior}.\n"),
        "step_done": "Étape terminée.",
        "done": "fait",
        "todo": "à faire",
        "status_title": "Installation NonnaHub",
        "redo": "Faire ou refaire une étape : ./INSTALL.sh step <nom>",
    },
}


def texts(v):
    return TEXTS.get(v.get("NONNA_LANG"), TEXTS["en"])


# --------------------------------------------------------------------------- terminal UI
class TerminalUI:
    def say(self, text):
        print(text, flush=True)

    def ok(self, text):
        print(f"  ✔ {text}", flush=True)

    def warn(self, text):
        print(f"  ! {text}", flush=True)

    def ask(self, label, default="", validate=None):
        return wizard.ask(label, default, validate)

    def ask_yes(self, label, default=True):
        return wizard.ask_yes(label, default)

    def secret(self, label):
        try:
            return getpass.getpass(f"? {label}: ").strip()
        except EOFError:
            return ""


# --------------------------------------------------------------------------- docker helpers
def compose(*args):
    return subprocess.run(["docker", "compose", *args], cwd=wizard.DOCKER_DIR,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


def container_running(name):
    p = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", name],
                       capture_output=True, text=True)
    return p.returncode == 0 and p.stdout.strip() == "true"


HA_CONTAINER = os.environ.get("NONNA_HA_CONTAINER") or "nonna-homeassistant"  # override: tests only
HA_API = wizard.ROOT / "installer" / "ha_api.py"


def ha_api(cmd, *args, env=None, capture=False):
    """Run installer/ha_api.py inside the HA container. Secrets go through the environment and
    are passed to docker by name only, so they never show on a command line.
    Returns (exit code, parsed @@result or None)."""
    env = {k: val for k, val in (env or {}).items() if val is not None}
    names = [a for k in env for a in ("-e", k)]
    full_env = {**os.environ, **env}
    p = subprocess.run(["docker", "exec", "-i", *names, HA_CONTAINER, "python3", "-", cmd, *args],
                       input=HA_API.read_bytes(), env=full_env,
                       stdout=subprocess.PIPE if capture else None)
    res = None
    if capture:
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            if line.startswith("@@result "):
                res = json.loads(line[len("@@result "):])
            else:
                print(line)
    return p.returncode, res


# --------------------------------------------------------------------------- steps
class Step:
    name = ""

    def used(self, v):
        """False when the user turned this feature off: the step is then skipped."""
        return True

    def title(self, v):
        raise NotImplementedError

    def check(self, v):
        """(done, [reasons it is not done])"""
        raise NotImplementedError

    def run(self, v, ui):
        """Do whatever is missing; return True when the step is done."""
        raise NotImplementedError


class HomeAssistantStep(Step):
    """Owner account and long-lived token (no HA UI needed), reverse-proxy setting, dashboard."""

    name = "homeassistant"

    def title(self, v):
        return texts(v)["ha_title"]

    def status(self, v):
        if not container_running(HA_CONTAINER):
            return None
        _, res = ha_api("status", env={"HA_TOKEN": v.get("HA_TOKEN", "")}, capture=True)
        return res

    def check(self, v):
        t = texts(v)
        st = self.status(v)
        if st is None:
            return False, [t["ha_down"]]
        reasons = []
        if st["onboarding"] == "no_owner":
            reasons.append(t["ha_no_owner"])
        elif st["token"] != "ok":
            reasons.append(t["ha_token_missing" if st["token"] == "missing" else "ha_token_refused"])
        elif not st["admin"]:
            reasons.append(t["ha_not_admin"])
        else:
            if not st["reverse_proxy"]:
                reasons.append(t["ha_proxy"])
            if not st["dashboard"]:
                reasons.append(t["ha_dashboard"])
        return not reasons, reasons

    def run(self, v, ui):
        t = texts(v)
        ui.say(f"  \u2026 {t['ha_waiting']}")  # ha_api waits up to 2 minutes for HA to start
        st = self.status(v)
        if st is None:
            ui.warn(t["ha_down"])
            return False
        if st["token"] != "ok" or not st["admin"]:
            token = self.new_token(v, ui, st)
            if not token:
                ui.warn(t["ha_gave_up"])
                return False
            wizard.cmd_set("HA_TOKEN", token)
            v["HA_TOKEN"] = token
            compose("up", "-d", "hub")  # the hub reads the token at start-up
            ui.ok(t["ha_token_ok"])
        # Only after the owner exists: until then HA's onboarding API needs no login, and
        # refusing proxied requests is what keeps it out of reach from the internet.
        env = {"HA_TOKEN": v["HA_TOKEN"]}
        ha_api("reverse-proxy", wizard.build_urls(v).get("care", ""), env=env)
        ha_api("default-dashboard", env=env)
        done, reasons = self.check(v)
        for r in reasons:
            ui.warn(r)
        return done

    # -- token ------------------------------------------------------------
    def token_call(self, v, **fields):
        env = {
            "HA_OWNER_NAME": fields.get("name"),
            "HA_USERNAME": fields.get("username"),
            "HA_PASSWORD": fields.get("password"),
            "HA_MFA_CODE": fields.get("mfa"),
            "HA_LANGUAGE": v.get("NONNA_LANG") or "en",
            "HA_TIME_ZONE": v.get("TZ"),
        }
        _, res = ha_api("token", env=env, capture=True)
        return res or {"ok": False, "error": "no_answer"}

    def new_token(self, v, ui, st):
        t = texts(v)
        if st["onboarding"] == "no_owner":
            return self.create_owner(v, ui)
        ui.say("\n  " + t["ha_login_intro"])
        for _ in range(3):
            username = ui.ask(t["ha_username"]).strip().casefold()
            if not username:
                return self.paste_token(v, ui)
            res = self.token_call(v, username=username, password=ui.secret(t["ha_login_password"]))
            if res.get("error") == "mfa_required":
                # A fresh login with the code (HA's flow is ended after each call).
                code = ui.ask(t["ha_mfa"])
                res = self.token_call(v, username=username, password=ui.secret(t["ha_login_password"]),
                                      mfa=code)
            if res.get("ok"):
                return res["token"]
            if res.get("error") in ("invalid_auth", "invalid_code"):
                ui.warn(t["ha_login_bad"])
            elif res.get("error") == "not_admin":
                ui.warn(t["ha_not_admin_login"])
            else:
                ui.warn(f"{t['ha_failed']}: {res.get('message') or res.get('error')}")
                return self.paste_token(v, ui)
        return None

    def create_owner(self, v, ui):
        t = texts(v)
        ui.say("\n  " + t["ha_owner_intro"])
        name = ui.ask(t["ha_owner_name"], "", wizard.is_safe_text)
        default_user = re.sub(r"[^a-z0-9._-]", "", name.casefold().replace(" ", "."))
        while True:
            username = ui.ask(t["ha_username"], default_user,
                              lambda x: bool(re.fullmatch(r"[a-z0-9._@-]+", x.strip().casefold()))).strip().casefold()
            while True:
                password = ui.secret(t["ha_password"])
                if len(password) < 8:
                    ui.warn(t["ha_password_short"])
                elif password != ui.secret(t["ha_password2"]):
                    ui.warn(t["ha_password_mismatch"])
                else:
                    break
            res = self.token_call(v, name=name, username=username, password=password)
            if res.get("ok"):
                ui.ok(t["ha_owner_ok"])
                return res["token"]
            ui.warn(f"{t['ha_failed']}: {res.get('message') or res.get('error')}")
            if res.get("error") != "invalid_username":
                return None

    def paste_token(self, v, ui):
        t = texts(v)
        ui.say("  " + t["ha_paste_intro"])
        token = ui.secret(t["ha_token"])
        if not token:
            return None
        if not re.fullmatch(r"[A-Za-z0-9._\-]+", token):
            ui.warn(t["ha_token_refused"])
            return None
        st = ha_api("status", env={"HA_TOKEN": token}, capture=True)[1] or {}
        if st.get("token") != "ok":
            ui.warn(t["ha_token_refused"])
            return None
        if not st.get("admin"):
            ui.warn(t["ha_not_admin"])
            return None
        return token


# --------------------------------------------------------------------------- photos (Immich)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PhotosStep(Step):
    """Immich admin account and API key (no Immich UI needed), then the tablet album.

    Immich's API, from its v3.4 source: `GET /api/server/config` says whether an admin exists
    (`isInitialized`); `POST /api/auth/admin-sign-up` needs no login and works only until the
    first admin exists; `POST /api/auth/login` gives a session token; `POST /api/api-keys` makes
    the key. All plain HTTP, so this runs on the host against the published loopback port."""

    name = "photos"

    def used(self, v):
        return "photos" in v.get("COMPOSE_PROFILES", "").split(",")

    def title(self, v):
        return texts(v)["ph_title"]

    @staticmethod
    def call(v, method, path, body=None, key=None, bearer=None):
        """(HTTP status, JSON body or None); status None when Immich can't be reached."""
        base = f"http://127.0.0.1:{v.get('PHOTOS_PORT') or 2283}/api"
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if key:
            headers["x-api-key"] = key
        if bearer:
            headers["Authorization"] = f"Bearer {bearer}"
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read() or b"null")
            except ValueError:
                return e.code, None
        except (urllib.error.URLError, OSError, ValueError):
            return None, None

    def state(self, v, key=None):
        key = v.get("IMMICH_API_KEY", "") if key is None else key
        code, conf = self.call(v, "GET", "/server/config")
        if code != 200:
            return None
        st = {"initialized": bool(conf.get("isInitialized")), "key": "missing", "admin": False, "album": False}
        if key:
            code, me = self.call(v, "GET", "/users/me", key=key)
            st["key"] = "ok" if code == 200 else "refused"
            st["admin"] = code == 200 and bool(me.get("isAdmin"))
            album = v.get("IMMICH_ALBUM_ID")
            if st["key"] == "ok" and album:
                st["album"] = self.call(v, "GET", f"/albums/{album}?withoutAssets=true", key=key)[0] == 200
        return st

    def check(self, v):
        t = texts(v)
        st = self.state(v)
        if st is None:
            return False, [t["ph_down"]]
        if not st["initialized"]:
            return False, [t["ph_no_admin"]]
        if st["key"] != "ok":
            return False, [t["ph_key_missing" if st["key"] == "missing" else "ph_key_refused"]]
        if not st["admin"]:
            return False, [t["ph_not_admin"]]
        return (True, []) if st["album"] else (False, [t["ph_album"]])

    def wait_until_up(self, v, ui, timeout=240):
        end = time.time() + timeout
        ui.say(f"  \u2026 {texts(v)['ph_waiting']}")
        while time.time() < end:
            if self.call(v, "GET", "/server/ping")[0] == 200:
                return True
            time.sleep(3)
        return False

    def run(self, v, ui):
        t = texts(v)
        if not self.wait_until_up(v, ui) or (st := self.state(v)) is None:
            ui.warn(t["ph_down"])
            return False
        if st["key"] != "ok" or not st["admin"]:
            key = self.new_key(v, ui, st)
            if not key:
                ui.warn(t["ph_gave_up"])
                return False
            wizard.cmd_set("IMMICH_API_KEY", key)
            v["IMMICH_API_KEY"] = key
            ui.ok(t["ph_key_ok"])
        wizard.immich_album()  # finds or creates the album and saves IMMICH_ALBUM_ID
        compose("up", "-d", "slideshow", "hub")  # both read the key and album at start-up
        done, reasons = self.check(wizard.read_env(wizard.ENV_FILE))
        for r in reasons:
            ui.warn(r)
        return done

    # -- key --------------------------------------------------------------
    def key_from_session(self, v, token, first_admin=False):
        """Create the installer's API key with a login session, then end the session."""
        try:
            if first_admin:  # skip Immich's welcome screens; every setting stays reachable later
                self.call(v, "POST", "/system-metadata/admin-onboarding", {"isOnboarded": True}, bearer=token)
                self.call(v, "PUT", "/users/me/onboarding", {"isOnboarded": True}, bearer=token)
            name = "NonnaHub installer " + time.strftime("%Y-%m-%d %H:%M:%S")
            code, res = self.call(v, "POST", "/api-keys", {"name": name, "permissions": ["all"]}, bearer=token)
            return res.get("secret") if code in (200, 201) and res else None
        finally:
            self.call(v, "POST", "/auth/logout", {}, bearer=token)

    def login(self, v, email, password):
        code, res = self.call(v, "POST", "/auth/login", {"email": email, "password": password})
        if code in (200, 201) and res and res.get("accessToken"):
            return res
        return None

    def new_key(self, v, ui, st):
        t = texts(v)
        if not st["initialized"]:
            return self.create_admin(v, ui)
        ui.say("\n  " + t["ph_login_intro"])
        for _ in range(3):
            email = ui.ask(t["ph_email_login"]).strip().lower()
            if not email:
                return self.paste_key(v, ui)
            res = self.login(v, email, ui.secret(t["ha_login_password"]))
            if not res:
                ui.warn(t["ph_login_bad"])
                continue
            if not res.get("isAdmin"):
                self.call(v, "POST", "/auth/logout", {}, bearer=res["accessToken"])
                ui.warn(t["ph_not_admin"])
                continue
            key = self.key_from_session(v, res["accessToken"])
            if key:
                return key
            ui.warn(t["ph_failed"])
            return self.paste_key(v, ui)
        return None

    def create_admin(self, v, ui):
        t = texts(v)
        ui.say("\n  " + t["ph_admin_intro"])
        name = ui.ask(t["ha_owner_name"], "", wizard.is_safe_text)
        while True:
            email = ui.ask(t["ph_email"], "", lambda x: bool(EMAIL_RE.match(x.strip()))).strip().lower()
            while True:  # Immich itself asks for at least 8 characters when a password changes
                password = ui.secret(t["ha_password"])
                if len(password) < 8:
                    ui.warn(t["ha_password_short"])
                elif password != ui.secret(t["ha_password2"]):
                    ui.warn(t["ha_password_mismatch"])
                else:
                    break
            code, res = self.call(v, "POST", "/auth/admin-sign-up",
                                  {"email": email, "password": password, "name": name})
            if code in (200, 201):
                break
            message = (res or {}).get("message") if isinstance(res, dict) else None
            ui.warn(f"{t['ph_failed']}: {message or code}")
            if code != 400 or "not available" in str(message):  # e.g. an admin was created meanwhile
                return None
        res = self.login(v, email, password)
        key = self.key_from_session(v, res["accessToken"], first_admin=True) if res else None
        if key:
            ui.ok(t["ph_admin_ok"])
        return key

    def paste_key(self, v, ui):
        t = texts(v)
        ui.say("  " + t["ph_paste_intro"])
        key = ui.secret(t["ph_key"])
        if not key:
            return None
        if not re.fullmatch(r"[A-Za-z0-9._\-]+", key):
            ui.warn(t["ph_key_refused"])
            return None
        st = self.state(v, key) or {}
        if st.get("key") != "ok":
            ui.warn(t["ph_key_refused"])
            return None
        if not st.get("admin"):
            ui.warn(t["ph_not_admin"])
            return None
        return key


# --------------------------------------------------------------------------- family
def readable_password():
    """Easy to read aloud or type on a phone: 3 groups of 4, no look-alike characters."""
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3))


class FamilyStep(Step):
    """Accounts for each family member: Home Assistant (non-admin) and Immich, plus the tablet album.
    Redoable to add people later. The apps are the list: nothing about the family is stored here."""

    name = "family"

    def title(self, v):
        return texts(v)["fa_title"]

    @staticmethod
    def photos_used(v):
        return PhotosStep().used(v)

    def ha_family(self, v):
        _, res = ha_api("family-list", env={"HA_TOKEN": v.get("HA_TOKEN", "")}, capture=True)
        return res if res and res.get("ok") else None

    def immich_family(self, v):
        """(non-admin users, IDs of users who can open the tablet album), or None."""
        key, album = v.get("IMMICH_API_KEY"), v.get("IMMICH_ALBUM_ID")
        code, users = PhotosStep.call(v, "GET", "/admin/users", key=key)
        code2, info = PhotosStep.call(v, "GET", f"/albums/{album}?withoutAssets=true", key=key)
        if code != 200 or code2 != 200:
            return None
        members = {au["user"]["id"] for au in info.get("albumUsers", [])}
        return [u for u in users if not u.get("isAdmin") and not u.get("deletedAt")], members

    def prerequisites(self, v):
        """Names of the steps that must be done first (their access is reused here)."""
        st = HomeAssistantStep().status(v) or {}
        missing = [] if st.get("token") == "ok" and st.get("admin") else ["homeassistant"]
        if self.photos_used(v) and not PhotosStep().check(v)[0]:
            missing.append("photos")
        return missing

    def check(self, v):
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            return False, [t["fa_needs"].format(", ".join(missing))]
        ha = self.ha_family(v)
        if ha is None:
            return False, [t["ha_down"]]
        reasons = []
        people = len(ha["family"])
        if self.photos_used(v):
            im = self.immich_family(v)
            if im is None:
                return False, [t["ph_down"]]
            users, members = im
            people += len(users)
            outside = [u["name"] for u in users if u["id"] not in members]
            if outside:
                reasons.append(t["fa_not_in_album"].format(", ".join(outside)))
        if not people:
            reasons.append(t["fa_none"])
        return not reasons, reasons

    def run(self, v, ui):
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            ui.warn(t["fa_needs"].format(", ".join(missing)))
            return False
        photos = self.photos_used(v)
        ha = self.ha_family(v)
        im = self.immich_family(v) if photos else ([], set())
        if ha is None or im is None:
            ui.warn(t["ha_down"] if ha is None else t["ph_down"])
            return False
        users, members = im

        # Everyone with an Immich account should see the tablet album (added by hand before, too).
        outside = [u for u in users if u["id"] not in members]
        if outside and self.share_album(v, [u["id"] for u in outside]):
            ui.ok(t["fa_shared"].format(", ".join(u["name"] for u in outside)))

        ui.say("\n  " + t["fa_current"])
        names = sorted({p["name"] for p in ha["family"]} | {u["name"] for u in users}, key=str.casefold)
        ui.say("\n".join(f"    - {n}" for n in names) if names else t["fa_nobody"])

        taken_users = set(ha["usernames"])
        taken_emails = {u["email"].lower() for u in PhotosStep.call(
            v, "GET", "/admin/users", key=v.get("IMMICH_API_KEY"))[1] or []} if photos else set()
        first = True
        while ui.ask_yes(t["fa_add"] if first and not names else t["fa_add_more"], default=not names and first):
            first = False
            ui.say("  " + t["fa_intro" if photos else "fa_intro_ha"])
            self.add_person(v, ui, photos, taken_users, taken_emails)
        done, reasons = self.check(v)
        for r in reasons:
            ui.warn(r)
        return done

    def share_album(self, v, user_ids):
        code, _ = PhotosStep.call(v, "PUT", f"/albums/{v['IMMICH_ALBUM_ID']}/users",
                                  {"albumUsers": [{"userId": i, "role": "editor"} for i in user_ids]},
                                  key=v.get("IMMICH_API_KEY"))
        return code == 200

    def add_person(self, v, ui, photos, taken_users, taken_emails):
        t = texts(v)
        name = ui.ask(t["fa_name"], "", lambda x: bool(x.strip()) and wizard.is_safe_text(x)).strip()
        default_user = re.sub(r"[^a-z0-9._-]", "", name.casefold().replace(" ", "."))
        while True:
            username = ui.ask(t["fa_username"], default_user,
                              lambda x: bool(re.fullmatch(r"[a-z0-9._@-]+", x.strip().casefold()))).strip().casefold()
            if username not in taken_users:
                break
            ui.warn(t["fa_username_taken"])
        email = ""
        while photos:
            email = ui.ask(t["fa_email"], "", lambda x: bool(EMAIL_RE.match(x.strip()))).strip().lower()
            if email not in taken_emails:
                break
            ui.warn(t["fa_email_taken"])
        password = ui.ask(t["fa_password"], readable_password(), lambda x: len(x) >= 8 and " " not in x)

        _, res = ha_api("family-add", env={"HA_TOKEN": v["HA_TOKEN"], "FAM_NAME": name,
                                           "FAM_USERNAME": username, "FAM_PASSWORD": password}, capture=True)
        if not (res and res.get("ok")):
            ui.warn(f"{t['fa_failed']}: {(res or {}).get('message') or (res or {}).get('error')}")
            return
        taken_users.add(username)
        ui.ok(t["fa_ha_ok"].format(name))

        photos_part = ""
        if photos:
            # No forced password change: the same password works in both apps, and the message
            # tells them how to change it. Immich's minimum (8) is checked above.
            code, user = PhotosStep.call(v, "POST", "/admin/users", {
                "email": email, "password": password, "name": name, "shouldChangePassword": False,
            }, key=v["IMMICH_API_KEY"])
            if code in (200, 201) and user and self.share_album(v, [user["id"]]):
                taken_emails.add(email)
                ui.ok(t["fa_im_ok"].format(name))
                code, info = PhotosStep.call(v, "GET", f"/albums/{v['IMMICH_ALBUM_ID']}?withoutAssets=true",
                                             key=v["IMMICH_API_KEY"])
                album = (info or {}).get("albumName", "")
                photos_part = t["fa_message_photos"].format(
                    photos=wizard.build_urls(v).get("photos", ""), email=email, password=password,
                    album=album, senior=v.get("SENIOR_NAME") or "Nonna")
            else:
                ui.warn(f"{t['fa_failed']} (Immich): {(user or {}).get('message') if isinstance(user, dict) else code}")

        message = t["fa_message"].format(
            name=name.split()[0], senior=v.get("SENIOR_NAME") or "Nonna", care=wizard.build_urls(v).get("care", ""),
            username=username, password=password, photos=photos_part)
        ui.say("\n  " + t["fa_send"].format(name))
        ui.say("\n".join("  | " + line for line in message.splitlines()) + "\n")


STEPS = [HomeAssistantStep(), PhotosStep(), FamilyStep()]
BY_NAME = {s.name: s for s in STEPS}


# --------------------------------------------------------------------------- commands
def use_language(v):
    wizard.T = wizard.TEXTS.get(v.get("NONNA_LANG"), wizard.TEXTS["en"])  # the wizard's prompt texts


def cmd_step(name):
    v = wizard.read_env(wizard.ENV_FILE)
    use_language(v)
    step = BY_NAME.get(name)
    if step is None:
        print("Steps: " + ", ".join(BY_NAME))
        return 2
    print(f"\n\033[1m{step.title(v)}\033[0m")
    if not step.used(v):
        print("  " + texts(v)["not_used"])
        return 0
    ui = TerminalUI()
    if not step.run(v, ui):
        return 1
    ui.ok(texts(v)["step_done"])
    return 0


def cmd_status(as_json=False):
    v = wizard.read_env(wizard.ENV_FILE)
    t = texts(v)
    rows = []
    for step in STEPS:
        if not step.used(v):
            rows.append({"step": step.name, "title": step.title(v), "done": True, "used": False,
                         "reasons": [t["not_used"]]})
            continue
        done, reasons = step.check(v)
        rows.append({"step": step.name, "title": step.title(v), "done": done, "used": True, "reasons": reasons})
    if as_json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        print(f"\n\033[1m{t['status_title']}\033[0m")
        for r in rows:
            mark = "-" if not r["used"] else "\033[32m✔\033[0m" if r["done"] else "\033[31m✘\033[0m"
            print(f"  {mark} {r['step']:<14} {r['title']}")
            for reason in r["reasons"]:
                print(f"      - {reason}")
        if not all(r["done"] for r in rows):
            print("  " + t["redo"])
    return 0 if all(r["done"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(cmd_status())
