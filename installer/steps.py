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
import subprocess
import sys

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


STEPS = [HomeAssistantStep()]
BY_NAME = {s.name: s for s in STEPS}


# --------------------------------------------------------------------------- commands
def cmd_step(name):
    v = wizard.read_env(wizard.ENV_FILE)
    step = BY_NAME.get(name)
    if step is None:
        print("Steps: " + ", ".join(BY_NAME))
        return 2
    print(f"\n\033[1m{step.title(v)}\033[0m")
    return 0 if step.run(v, TerminalUI()) else 1


def cmd_status(as_json=False):
    v = wizard.read_env(wizard.ENV_FILE)
    t = texts(v)
    rows = []
    for step in STEPS:
        done, reasons = step.check(v)
        rows.append({"step": step.name, "title": step.title(v), "done": done, "reasons": reasons})
    if as_json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        print(f"\n\033[1m{t['status_title']}\033[0m")
        for r in rows:
            mark = "\033[32m✔\033[0m" if r["done"] else "\033[31m✘\033[0m"
            print(f"  {mark} {r['step']:<14} {r['title']}")
            for reason in r["reasons"]:
                print(f"      - {reason}")
        if not all(r["done"] for r in rows):
            print("  " + t["redo"])
    return 0 if all(r["done"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(cmd_status())
