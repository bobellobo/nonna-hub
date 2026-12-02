"""NonnaHub's setup page: the same steps as the terminal (installer/steps.py), in a browser.

    python installer/wizard.py gui [--local]      (./INSTALL.sh gui, INSTALL.bat gui)

It runs only while setup is in progress: it stops when "Finish" is pressed, after IDLE_MINUTES
without a visit, or on Ctrl-C. Every URL starts with /setup/<one-time key>/; anything else is a 404.
It handles passwords and tokens, so it never logs request paths and never echoes a secret.
Stdlib only, like the rest of the installer.
"""

import hmac
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import forms
import steps
import wizard

WEB_DIR = Path(__file__).resolve().parent / "web"
FILES = {  # the only files served
    "": ("index.html", "text/html; charset=utf-8"),
    "app.js": ("app.js", "text/javascript; charset=utf-8"),
    "style.css": ("style.css", "text/css; charset=utf-8"),
    "favicon.svg": ("favicon.svg", "image/svg+xml"),
}
IDLE_MINUTES = 30
LOG_KEEP = 4000  # lines kept for the page
DEFAULT_PORT = 8199

TEXTS = {
    "en": {
        "title": "NonnaHub setup",
        "intro": "Pick a step on the left. ✔ = done; the others say what is missing.",
        "brand_sub": "Setup",
        "step_n": "Step {n} of {m}",
        "next_step": "Next step",
        "pill_done": "Done",
        "pill_todo": "To do",
        "pill_checking": "Checking…",
        "pill_running": "In progress…",
        "pill_unused": "Not used",
        "console": "What the installer is doing",
        "form_errors": "Some answers need a fix: see the fields marked in red.",
        "other_running": "Another step is in progress: wait until it finishes.",
        "copy": "Copy",
        "working": "Working…",
        "copied": "Copied",
        "all_good": "Every step is done. You can close this page with \u201cFinish\u201d (bottom-left).",
        "do": "Do it",
        "redo": "Redo",
        "stop": "Stop",
        "ok": "OK",
        "yes": "Yes",
        "no": "No",
        "checking": "Checking…",
        "running": "In progress…",
        "recheck": "Check again",
        "finish": "Finish",
        "finish_confirm": "Close the setup page? You can open it again later with: {cmd}",
        "stopped": "Stopped.",
        "error": "Something went wrong: {e}. The details are in the server's terminal.",
        "closed": "The setup page is closed. To open it again, run on the server: {cmd}",
        "busy": "Another step is in progress: wait until it finishes.",
        "finished_title": "Setup page closed",
        "links": "Your links",
        "links_private": "Keep the tablet start URL private: it contains the tablet key.",
        "next": "Next: set up the tablet with its start URL (guide: docs/en/02-tablet-setup.md).",
        # terminal
        "open": "Continue in your browser (a computer or a phone):",
        "open_local": "This page only answers on this server. From your computer, first run:",
        "open_lan": "The device must be on the same network as this server.",
        "keep_open": "Keep this window open. The page stops when you press 'Finish', after {m} minutes without a visit, or with Ctrl-C.",
        "bind_failed": "Could not listen on {addr} ({e}). Try: {cmd} --local",
        "no_env": "Not configured yet: run the installer first ({cmd}).",
        "server_stopped": "Setup page closed.",
        "unreachable": "This server could not open the setup link ({why}). If your browser can't either: Caddy may not have NonnaHub's latest config (run {cmd} step proxy, then {cmd} gui again), or a firewall blocks it. Fallback: {cmd} gui --local and an SSH tunnel.",
        "step_start": "Running from the page: {title}",
        "step_end": "Finished: {title} ({result})",
    },
    "fr": {
        "title": "Installation NonnaHub",
        "intro": "Choisissez une étape à gauche. ✔ = faite ; les autres disent ce qui manque.",
        "brand_sub": "Installation",
        "step_n": "Étape {n} sur {m}",
        "next_step": "Étape suivante",
        "pill_done": "Faite",
        "pill_todo": "À faire",
        "pill_checking": "Vérification…",
        "pill_running": "En cours…",
        "pill_unused": "Non utilisée",
        "console": "Ce que fait l'installateur",
        "form_errors": "Certaines réponses sont à corriger : voir les champs en rouge.",
        "other_running": "Une autre étape est en cours : attendez qu'elle se termine.",
        "copy": "Copier",
        "working": "Un instant…",
        "copied": "Copié",
        "all_good": "Toutes les étapes sont faites. Vous pouvez fermer cette page avec « Terminer » (en bas à gauche).",
        "do": "Faire",
        "redo": "Refaire",
        "stop": "Arrêter",
        "ok": "OK",
        "yes": "Oui",
        "no": "Non",
        "checking": "Vérification…",
        "running": "En cours…",
        "recheck": "Vérifier à nouveau",
        "finish": "Terminer",
        "finish_confirm": "Fermer la page d'installation ? Vous pourrez la rouvrir plus tard avec : {cmd}",
        "stopped": "Arrêté.",
        "error": "Un problème est survenu : {e}. Les détails sont dans le terminal du serveur.",
        "closed": "La page d'installation est fermée. Pour la rouvrir, lancez sur le serveur : {cmd}",
        "busy": "Une autre étape est en cours : attendez qu'elle se termine.",
        "finished_title": "Page d'installation fermée",
        "links": "Vos liens",
        "links_private": "Gardez l'adresse de démarrage de la tablette privée : elle contient la clé de la tablette.",
        "next": "Ensuite : installez la tablette avec son adresse de démarrage (guide : docs/fr/02-configuration-tablette.md).",
        "open": "Continuez dans votre navigateur (un ordinateur ou un téléphone) :",
        "open_local": "Cette page ne répond que sur ce serveur. Depuis votre ordinateur, lancez d'abord :",
        "open_lan": "L'appareil doit être sur le même réseau que ce serveur.",
        "keep_open": "Laissez cette fenêtre ouverte. La page s'arrête quand vous appuyez sur « Terminer », après {m} minutes sans visite, ou avec Ctrl-C.",
        "bind_failed": "Impossible d'écouter sur {addr} ({e}). Essayez : {cmd} --local",
        "no_env": "Pas encore configuré : lancez d'abord l'installateur ({cmd}).",
        "server_stopped": "Page d'installation fermée.",
        "unreachable": "Ce serveur n'a pas pu ouvrir le lien d'installation ({why}). Si votre navigateur n'y arrive pas non plus : Caddy n'a peut-être pas la dernière config de NonnaHub (lancez {cmd} step proxy, puis à nouveau {cmd} gui), ou un pare-feu le bloque. En dernier recours : {cmd} gui --local et un tunnel SSH.",
        "step_start": "Lancée depuis la page : {title}",
        "step_end": "Terminée : {title} ({result})",
    },
}


def launcher():
    return "INSTALL.bat" if wizard.HOST_OS == "windows" else "./INSTALL.sh"


def gui_texts(v):
    t = dict(TEXTS.get(v.get("NONNA_LANG"), TEXTS["en"]))
    cmd = launcher() + " gui"
    for k in ("finish_confirm", "closed"):
        t[k] = t[k].format(cmd=cmd)
    return t


class Cancelled(Exception):
    """The person pressed Stop, or the page is closing, while a step waited for an answer."""


class Session:
    """What the page shows: the checks, the running step, its log and its pending question."""

    def __init__(self):
        self.cond = threading.Condition()
        self.log = []          # {"n", "step", "run", "kind", "text"}
        self.n = 0
        self.run_id = 0
        self.running = None    # name of the step being run
        self.worker = None     # its thread
        self.question = None   # {"id", "kind", "label", "default", "options", "error"}
        self.answer = None
        self.cancel = False
        self.closing = False
        self.checks = {}       # name -> {"state": checking|done|todo, "reasons": [...]}
        self.results = {}      # name -> {"run", "ok", "errors": {field: message}} of its last run
        self.errors = {}       # field errors of the running step
        self.check_gen = 0
        self.last_seen = time.time()

    def add(self, kind, text):
        with self.cond:
            for line in str(text).split("\n"):
                self.n += 1
                self.log.append({"n": self.n, "step": self.running, "run": self.run_id,
                                 "kind": kind, "text": line})
            del self.log[:-LOG_KEEP]


class WebUI:
    """The `ui` of installer/steps.py, for the browser. Only the step's own thread may talk:
    the checks, which run at the same time, are kept quiet. Steps get their answers from the
    form (api/submit); ask*() remain for anything that still asks while running."""

    web = True

    def field_error(self, name, text):
        if self._mine():
            with self.s.cond:
                self.s.errors[name] = text
            if text:
                self.s.add("warn", text)

    def message(self, title, text):
        if self._mine():
            self.s.add("say", title)
            with self.s.cond:
                self.s.n += 1
                self.s.log.append({"n": self.s.n, "step": self.s.running, "run": self.s.run_id,
                                   "kind": "message", "text": text})

    def __init__(self, session):
        self.s = session

    def _mine(self):
        return threading.current_thread() is self.s.worker

    def say(self, text=""):
        if self._mine():
            self.s.add("say", text)

    def ok(self, text):
        if self._mine():
            self.s.add("ok", text)

    def warn(self, text):
        if self._mine():
            self.s.add("warn", text)

    def _check_cancel(self):
        if self.s.cancel or self.s.closing:
            raise Cancelled()

    def _question(self, q):
        s = self.s
        with s.cond:
            q["id"] = secrets.token_hex(6)
            s.question, s.answer = q, None
            s.cond.notify_all()
            while s.answer is None:
                if s.cancel or s.closing:
                    s.question = None
                    raise Cancelled()
                s.cond.wait(1)
            answer, s.question, s.answer = s.answer, None, None
            return answer

    def ask(self, label, default="", validate=None):
        error = ""
        while True:
            value = self._question({"kind": "text", "label": label, "default": default or "",
                                    "error": error}).strip() or default
            if validate is None or validate(value):
                self.s.add("answer", f"{label} {value}")
                return value
            error = wizard.T["invalid"]

    def ask_yes(self, label, default=True):
        value = self._question({"kind": "yes", "label": label, "default": bool(default), "error": ""})
        yes = value == "y"
        self.s.add("answer", f"{label} {gui_texts(wizard.read_env(wizard.ENV_FILE))['yes' if yes else 'no']}")
        return yes

    def choose(self, title, options, default):
        error = ""
        while True:
            value = self._question({"kind": "choice", "label": title, "options": list(options),
                                    "default": str(default), "error": error})
            if value.isdigit() and 1 <= int(value) <= len(options):
                self.s.add("answer", f"{title} {options[int(value) - 1]}")
                return int(value)
            error = wizard.T["invalid"]

    def secret(self, label):
        value = self._question({"kind": "secret", "label": label, "default": "", "error": ""}).strip()
        self.s.add("answer", f"{label} {'••••••' if value else ''}")
        return value

    def run(self, cmd, cwd=None):
        p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL)
        try:
            for raw in p.stdout:
                text = raw.decode("utf-8", "replace").rstrip("\r\n").split("\r")[-1]
                if text.strip():
                    self.say(text)
                self._check_cancel()
        except Cancelled:
            p.terminate()
            raise
        return p.wait()

    def wait(self, label, ready, timeout):
        self.say(f"  … {label}")
        end = time.time() + timeout
        while not ready() and time.time() < end:
            self._check_cancel()
            time.sleep(3)
        return ready()


class SetupApp:
    def __init__(self, key):
        self.key = key
        self.s = Session()
        self.ui = WebUI(self.s)
        self.server = None
        self.form_cache = {}  # step -> (time, form): live checks reuse it (building the family
        #                       form asks Home Assistant and Immich, a few seconds)

    # ---------------------------------------------------------------- checks
    def refresh_checks(self):
        v = wizard.read_env(wizard.ENV_FILE)
        with self.s.cond:
            self.s.check_gen += 1
            gen = self.s.check_gen
            for step in steps.STEPS:
                self.s.checks[step.name] = {"state": "checking", "reasons": []}

        def check(step):
            try:
                if not step.used(v):
                    result = {"state": "unused", "reasons": [steps.texts(v)["not_used"]]}
                else:
                    done, reasons = step.check(v)
                    result = {"state": "done" if done else "todo", "reasons": list(reasons)}
            except Exception as e:  # a check must never take the page down
                result = {"state": "todo", "reasons": [str(e)]}
            with self.s.cond:
                if self.s.check_gen == gen:
                    self.s.checks[step.name] = result

        for step in steps.STEPS:
            threading.Thread(target=check, args=(step,), daemon=True).start()

    # ---------------------------------------------------------------- steps
    def start_step(self, name, values=None):
        step = steps.BY_NAME.get(name)
        s = self.s
        with s.cond:
            if step is None or s.running or s.closing:
                return False
            s.running, s.cancel, s.errors = name, False, {}
            self.form_cache.clear()
            s.run_id += 1
            s.worker = threading.Thread(target=self._work, args=(step, values or {}), daemon=True)
            s.worker.start()
        return True

    def form(self, name, values):
        """The step's form as the page shows it, built with the answers typed so far."""
        step = steps.BY_NAME[name]
        v = wizard.read_env(wizard.ENV_FILE)
        steps.use_language(v)
        form = step.form(v, values)
        out = form.to_json(values)
        out["intro"] = " ".join(out["intro"].split())  # terminal line breaks
        return out

    def validate(self, name, values, field_name):
        step = steps.BY_NAME[name]
        v = wizard.read_env(wizard.ENV_FILE)
        steps.use_language(v)
        cached = self.form_cache.get(name)
        if cached and time.time() - cached[0] < 20:
            form = cached[1]
        else:
            form = step.form(v, values)
            self.form_cache[name] = (time.time(), form)
        f = form.field(field_name)
        if f is None:
            return {"state": "", "message": "", "fill": {}}
        state, message, fill = forms.check_field(step, v, forms.normalized(form, values), f)
        return {"state": state, "message": message, "fill": fill}

    def submit(self, name, values):
        """Check every visible answer; start the step if none is refused. Returns {field: message}."""
        step = steps.BY_NAME.get(name)
        if step is None:
            return {"": "unknown step"}
        v = wizard.read_env(wizard.ENV_FILE)
        steps.use_language(v)
        form = step.form(v, values)
        values = {k: val for k, val in forms.normalized(form, values).items()
                  if (f := form.field(k)) is not None and forms.visible(f, values)}
        errors = forms.check_all(step, v, values, form)
        if errors:
            return errors
        return None if self.start_step(name, values) else {"": gui_texts(v)["busy"]}

    def _work(self, step, values):
        v = wizard.read_env(wizard.ENV_FILE)
        steps.use_language(v)
        title = step.title(v)
        print("  ▶ " + gui_texts(v)["step_start"].format(title=title), flush=True)
        result = "error"
        try:
            if not step.used(v):
                self.ui.say(steps.texts(v)["not_used"])
                result = "ok"
            elif step.apply(v, values, self.ui):
                self.ui.ok(steps.texts(wizard.read_env(wizard.ENV_FILE))["step_done"])
                result = "ok"
            else:
                result = "not done"
        except Cancelled:
            self.ui.warn(gui_texts(v)["stopped"])
            result = "stopped"
        except Exception as e:
            traceback.print_exc()
            self.ui.warn(gui_texts(v)["error"].format(e=e))
        finally:
            with self.s.cond:
                self.s.results[step.name] = {"run": self.s.run_id, "ok": result == "ok",
                                             "errors": dict(self.s.errors)}
                self.s.running, self.s.question, self.s.worker = None, None, None
                self.s.cond.notify_all()
            self.form_cache.clear()
            print("  ◀ " + gui_texts(v)["step_end"].format(title=title, result=result), flush=True)
            self.refresh_checks()

    # ---------------------------------------------------------------- page data
    def state(self, since):
        v = wizard.read_env(wizard.ENV_FILE)
        s = self.s
        with s.cond:
            rows = []
            for step in steps.STEPS:
                title = step.title(v)
                name, _, sub = title.partition(" (")
                c = s.checks.get(step.name) or {"state": "checking", "reasons": []}
                rows.append({"name": step.name, "title": name, "subtitle": sub.rstrip(")"),
                             "used": c["state"] != "unused", "state": c["state"], "reasons": c["reasons"]})
            q = dict(s.question) if s.question else None
            return {
                "lang": v.get("NONNA_LANG") or "en",
                "texts": gui_texts(v),
                "steps": rows,
                "running": s.running,
                "checking": any(r["state"] == "checking" for r in rows),
                "question": q,
                "results": dict(s.results),
                "log": [e for e in s.log if e["n"] > since],
            }

    def links(self):
        v = wizard.read_env(wizard.ENV_FILE)
        wizard.use_language(v)
        t, urls = wizard.T, wizard.build_urls(v)
        out = [(t["tablet_link"], f"{urls['hub']}/?key={v['TABLET_KEY']}"), (t["care_link"], urls["care"])]
        if "photos" in urls:
            out.append((t["photos_link"], urls["photos"]))
        if "meet" in urls:
            out.append((t["meet_link"], f"{urls['meet']}/{v['JITSI_ROOM']}"))
        return [{"label": a, "url": b} for a, b in out]

    def finish(self):
        with self.s.cond:
            if self.s.running:
                return None
            self.s.closing = True
        links = self.links()
        threading.Timer(1.0, self.server.shutdown).start()
        return links

    def watch_idle(self):
        while True:
            time.sleep(20)
            with self.s.cond:
                idle = time.time() - self.s.last_seen > IDLE_MINUTES * 60 and not self.s.running
                if self.s.closing:
                    return
                if idle:
                    self.s.closing = True
            if idle:
                self.server.shutdown()
                return


def make_handler(app):
    prefix = "/setup/"

    class Handler(BaseHTTPRequestHandler):
        server_version = "NonnaHub"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # the one-time key is in every path: never log requests
            pass

        def _headers(self, code, ctype, length, extra=()):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            for k, val in extra:
                self.send_header(k, val)
            self.end_headers()

        def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=()):
            self._headers(code, ctype, len(body), extra)
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, data, code=200):
            self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")

        def _route(self):
            """The part of the path after /setup/<key>/, or None (wrong key: 404)."""
            path = self.path.split("?", 1)[0]
            if not path.startswith(prefix):
                return None
            key, slash, rest = path[len(prefix):].partition("/")
            if not hmac.compare_digest(key.encode(), app.key.encode()):
                return None
            with app.s.cond:
                app.s.last_seen = time.time()
            if not slash:
                self._send(302, extra=[("Location", f"{prefix}{key}/")])
                return False
            return rest

        def do_GET(self):
            sub = self._route()
            if sub is False:
                return
            if sub is None:
                return self._send(404, b"Not found")
            if sub in FILES:
                fname, ctype = FILES[sub]
                return self._send(200, (WEB_DIR / fname).read_bytes(), ctype)
            if sub == "api/state":
                query = self.path.partition("?")[2]
                since = 0
                for part in query.split("&"):
                    k, _, val = part.partition("=")
                    if k == "since" and val.isdigit():
                        since = int(val)
                return self._json(app.state(since))
            self._send(404, b"Not found")

        do_HEAD = do_GET

        def do_POST(self):
            sub = self._route()
            if sub is False:
                return
            # The custom header can't be sent by another site's form or plain request (it would
            # need a CORS preflight, which this server never answers).
            if sub is None or self.headers.get("X-NonnaHub") != "1":
                return self._send(404, b"Not found")
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}") if 0 <= length <= 65536 else None
            except (ValueError, json.JSONDecodeError):
                body = None
            if not isinstance(body, dict):
                return self._send(400, b"Bad request")
            s = app.s
            step = str(body.get("step", ""))
            values = body.get("values") if isinstance(body.get("values"), dict) else {}
            values = {str(k): str(val)[:4096] for k, val in values.items()}
            if sub in ("api/form", "api/validate", "api/submit") and step not in steps.BY_NAME:
                return self._send(404, b"Not found")
            if sub == "api/form":
                return self._json(app.form(step, values))
            if sub == "api/validate":
                return self._json(app.validate(step, values, str(body.get("field", ""))))
            if sub == "api/submit":
                errors = app.submit(step, values)
                if errors:
                    return self._json({"errors": errors}, 422)
                return self._json({"ok": True})
            if sub == "api/answer":
                with s.cond:
                    if not s.question or body.get("id") != s.question["id"]:
                        return self._json({"error": "stale"}, 409)
                    s.answer = str(body.get("value", ""))[:4096]
                    s.cond.notify_all()
                return self._json({"ok": True})
            if sub == "api/cancel":
                with s.cond:
                    s.cancel = True
                    s.cond.notify_all()
                return self._json({"ok": True})
            if sub == "api/recheck":
                if not s.running:
                    app.refresh_checks()
                return self._json({"ok": True})
            if sub == "api/finish":
                links = app.finish()
                if links is None:
                    return self._json({"error": "busy"}, 409)
                return self._json({"links": links})
            self._send(404, b"Not found")

    return Handler


# --------------------------------------------------------------------------- where it listens
def bind_address(v, local):
    """(address to listen on, URL to open without the /setup/<key>/ part, extra hint or '')."""
    port = int(v.get("SETUP_PORT") or DEFAULT_PORT)
    mode = v.get("NONNA_MODE")
    if local or mode not in ("public", "lan", "tailscale"):
        return "127.0.0.1", f"http://127.0.0.1:{port}", "local"
    if mode == "public":
        # The hub's Caddy (the host's, or the bundled edge) proxies /setup/* to this address.
        return proxy_listen_address(v), f"https://{v['BASE_DOMAIN']}", ""
    if mode == "lan":
        return v["LAN_IP"], f"http://{v['LAN_IP']}:{port}", "lan"
    ip = v.get("JVB_ADVERTISE_IPS", "")  # the server's Tailscale address
    return ip, f"http://{ip}:{port}", ""


def proxy_listen_address(v):
    """Where Caddy can reach the setup page in domain mode. A host Caddy (or Docker Desktop's
    host.docker.internal) reaches 127.0.0.1; the bundled edge on Linux needs the host's address
    on the Docker network (still unreachable from outside)."""
    if v.get("PROXY_MODE") == "host" or wizard.HOST_OS != "linux":
        return "127.0.0.1"
    return docker_gateway() or "127.0.0.1"


def docker_gateway():
    """The host's address on Docker's default bridge: what host.docker.internal (host-gateway)
    points to inside the edge container."""
    p = subprocess.run(["docker", "network", "inspect", "bridge", "-f",
                        "{{range .IPAM.Config}}{{.Gateway}}{{end}}"], capture_output=True, text=True)
    gw = p.stdout.strip() if p.returncode == 0 else ""
    return gw if wizard.is_ip(gw) else ""


def self_test(url, t, wait=60):
    """Domain mode: open the page's own public link (through Caddy) from this server, and say so
    plainly if that fails. Retried for a while: a first certificate can take a minute."""
    end, why = time.time() + wait, ""
    while True:
        for local in (False, True):  # True: for routers that don't loop the server's address back
            try:
                code = steps.fetch_status(url + "api/state", local=local)
            except Exception as e:
                why = str(getattr(e, "reason", "") or e)
                continue
            if code == 200:
                return
            why = f"HTTP {code}"
        if time.time() > end:
            break
        time.sleep(5)
    print("  ! " + t["unreachable"].format(why=why, cmd=launcher()) + "\n", flush=True)


def announce(v, url):
    """Tell the admin dashboard (admin/server.py) where the page is while it runs: it shows an
    "Open the setup page" link to logged-in admins. Returns the file to remove at the end."""
    try:
        folder = (wizard.DOCKER_DIR / (v.get("DATA_DIR") or "../data")).resolve() / "admin"
        folder.mkdir(parents=True, exist_ok=True)
        f = folder / "setup.json"
        f.write_text(json.dumps({"url": url, "started": int(time.time())}), encoding="utf-8")
        os.chmod(f, 0o600)  # holds the one-time key; the admin container runs as root
        return f
    except OSError:
        return None


def main(argv):
    local = "--local" in argv
    if not wizard.ENV_FILE.exists():
        print(TEXTS["en"]["no_env"].format(cmd=launcher()))
        return 1
    v = wizard.read_env(wizard.ENV_FILE)
    steps.use_language(v)
    t = gui_texts(v)
    host, base, hint = bind_address(v, local)
    port = int(v.get("SETUP_PORT") or DEFAULT_PORT)
    app = SetupApp(secrets.token_urlsafe(18))
    try:
        app.server = ThreadingHTTPServer((host, port), make_handler(app))
    except OSError as e:
        print("  ! " + t["bind_failed"].format(addr=f"{host}:{port}", e=e.strerror or e, cmd=launcher() + " gui"))
        return 1
    app.server.daemon_threads = True
    wizard.UI = app.ui  # wizard.say()/ask() from the step's thread now go to the page
    app.refresh_checks()
    threading.Thread(target=app.watch_idle, daemon=True).start()

    url = f"{base}/setup/{app.key}/"
    announced = announce(v, url)
    print(f"\n\033[1m{t['open']}\033[0m\n\n    {url}\n")
    if base.startswith("https://"):
        threading.Thread(target=self_test, args=(url, t), daemon=True).start()
    if hint == "local":
        print("  " + t["open_local"])
        print(f"    ssh -L {port}:127.0.0.1:{port} <you>@<this server>\n")
    elif hint == "lan":
        print("  " + t["open_lan"] + "\n")
    print("  " + t["keep_open"].format(m=IDLE_MINUTES) + "\n", flush=True)
    try:
        app.server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        with app.s.cond:
            app.s.closing = True
            app.s.cond.notify_all()
        app.server.server_close()
        wizard.UI = None
        if announced:
            try:
                announced.unlink()
            except OSError:
                pass
    print("\n" + gui_texts(wizard.read_env(wizard.ENV_FILE))["server_stopped"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
