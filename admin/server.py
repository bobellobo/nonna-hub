"""NonnaHub admin dashboard: monitor the hub, manage the family and their photos.

Runs in the `admin` container (docker-compose.yml) and is reached at <hub URL>/admin/ through the
hub's Caddy (docker/hub/Caddyfile). It also serves the cookie-gated tablet endpoints
/api/contacts, /api/settings, /api/hello and /api/slides (the family's photos). Stdlib only.

Login: a Home Assistant admin account (HA's own login flow; the HA session is revoked at once).
The dashboard then keeps its own session cookie and does its work with HA_TOKEN.
It never logs request paths, passwords or tokens.

It also serves the family's "Send a photo" page at <hub URL>/send/ (any Home Assistant user, own
long session cookie on Path=/send; storage in photos.py) and the family's app at <hub URL>/family/
(same accounts, cookie on Path=/family): an installable page that will replace Home Assistant for
the family. For now, notifications on their phones (push.py) and a way to test them.
"""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import alerts
import family
import ha
import photos
import push
import qr
import settings

WEB_DIR = Path(__file__).resolve().parent / "web"
FILES = {  # the only files served
    "": ("index.html", "text/html; charset=utf-8"),
    "app.js": ("app.js", "text/javascript; charset=utf-8"),
    "style.css": ("style.css", "text/css; charset=utf-8"),
    "favicon.svg": ("favicon.svg", "image/svg+xml"),
}
SEND_FILES = {  # the family's "Send a photo" page, at /send/
    "": ("send/index.html", "text/html; charset=utf-8"),
    "send.js": ("send/send.js", "text/javascript; charset=utf-8"),
    "send.css": ("send/send.css", "text/css; charset=utf-8"),
    "style.css": ("style.css", "text/css; charset=utf-8"),  # the dashboard's look, shared
    "favicon.svg": ("favicon.svg", "image/svg+xml"),
}
FAMILY_FILES = {  # the family's app, at /family/
    "": ("family/index.html", "text/html; charset=utf-8"),
    "family.js": ("family/family.js", "text/javascript; charset=utf-8"),
    "family.css": ("family/family.css", "text/css; charset=utf-8"),
    "sw.js": ("family/sw.js", "text/javascript; charset=utf-8"),
    "manifest.webmanifest": ("family/manifest.webmanifest", "application/manifest+json"),
    "icon-192.png": ("family/icon-192.png", "image/png"),
    "icon-512.png": ("family/icon-512.png", "image/png"),
    "apple-touch-icon.png": ("family/apple-touch-icon.png", "image/png"),
    "badge.png": ("family/badge.png", "image/png"),
    "send.css": ("send/send.css", "text/css; charset=utf-8"),  # the brand bar, shared
    "style.css": ("style.css", "text/css; charset=utf-8"),
    "favicon.svg": ("favicon.svg", "image/svg+xml"),
}
TEST_PUSH = {  # {time}: filled in by the phone (sw.js)
    "en": ("NonnaHub test", "Sent at {time}. This phone gets {senior}'s calls."),
    "fr": ("Test NonnaHub", "Envoyé à {time}. Ce téléphone reçoit les appels de {senior}."),
}
SESSION_HOURS = 12
COOKIE = "nonna_admin"
FAMILY_COOKIE = "nonna_family"
MAX_PHOTO = 8 * 1024 * 1024
CSP = ("default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
env = family.env
ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")  # HA person IDs


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + msg, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- state
class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.sessions = {}  # token -> {"name", "expires"}
        self.failures = []  # times of failed logins (throttling)
        self.tablet_seen = None  # last /api/hello from the paired tablet
        self.contacts_cache = (0.0, None)

    def new_session(self, name):
        token = secrets.token_urlsafe(32)
        with self.lock:
            now = time.time()
            self.sessions = {k: s for k, s in self.sessions.items() if s["expires"] > now}
            self.sessions[token] = {"name": name, "expires": now + SESSION_HOURS * 3600}
        return token

    def session(self, token):
        if not token:
            return None
        with self.lock:
            for k, s in self.sessions.items():
                if hmac.compare_digest(k, token) and s["expires"] > time.time():
                    s["expires"] = time.time() + SESSION_HOURS * 3600  # sliding
                    return s
        return None

    def end(self, token):
        with self.lock:
            self.sessions.pop(token, None)

    def throttled(self):
        """Seconds to wait before the next login attempt (none for the first 5 failures in 10 minutes)."""
        with self.lock:
            now = time.time()
            self.failures = [t for t in self.failures if now - t < 600]
            if len(self.failures) < 5:
                return 0
            wait = min(60, 5 * 2 ** (len(self.failures) - 5)) - (now - self.failures[-1])
            return max(0, int(wait) + 1)

    def failed(self):
        with self.lock:
            self.failures.append(time.time())


S = State()
FAMILY = photos.Sessions()
PUSH_TESTS = push.Tests(log)
ALERTS = alerts.Alerts(log, settings.senior, lambda: settings.ring_minutes() or settings.RING_DEFAULT,
                       lambda: env("HUB_URL"))


def ring(on):
    family.ring(on)
    ALERTS.ring(on)


def ha_user_exists(user_id):
    """For family sessions: True/False, or None when Home Assistant can't say right now."""
    try:
        with ha.Ws(env("HA_TOKEN")) as ws:
            return any(u["id"] == user_id and u.get("is_active", True) for u in ws.call("config/auth/list"))
    except (OSError, ha.HaError):
        return None


def end_family_sessions(person_id):
    """A family member removed or given a new password: their phones must log in again."""
    try:
        with ha.Ws(env("HA_TOKEN")) as ws:
            _, user = family._person_and_user(ws, person_id)
    except (OSError, ha.HaError, LookupError):
        return
    if user:
        FAMILY.end_user(user["id"])
        push.forget_user(user["id"])


def cookies(header):
    out = {}
    for part in (header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k:
            out[k] = v
    return out


def tablet_paired(handler):
    key = env("TABLET_KEY")
    got = cookies(handler.headers.get("Cookie")).get("nonna_key", "")
    return bool(key) and hmac.compare_digest(got.encode(), key.encode())


# ---------------------------------------------------------------- API
def api_status():
    """Everything the Status page shows, gathered in parallel."""
    checks = family.service_checks()
    out = {"services": [], "ha": {}, "photos": {}, "tablet": {}}
    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(lambda c: family.http_code(c[1]), checks))
        ha_future = pool.submit(ha_summary)
        out["ha"] = ha_future.result()
    out["photos"] = photos_summary()
    for (name, _, ok), (code, ms) in zip(checks, codes):
        out["services"].append({"name": name, "ok": ok(code), "code": code, "ms": ms})
    seen = S.tablet_seen
    out["tablet"] = {"last_seen": seen, "ago": int(time.time() - seen) if seen else None}
    return out


def ha_summary():
    token = env("HA_TOKEN")
    if not token:
        return {"token": "missing"}
    out = {"token": "ok"}
    try:
        code, cfg = ha.http("GET", "/api/config", token=token, timeout=5)
        if code == 401:
            return {"token": "refused"}
        if code == 200 and isinstance(cfg, dict):
            out["version"] = cfg.get("version")
        for key, entity in (("note", "input_text.nonna_latest_note"),
                            ("ringing", "input_boolean.nonnahub_incoming_call")):
            code, st = ha.http("GET", f"/api/states/{entity}", token=token, timeout=5)
            out[key] = st.get("state") if code == 200 and isinstance(st, dict) else None
        with ha.Ws(token, timeout=8) as ws:
            people, loose, _ = family.people(ws)
        out["people"] = len(people)
        out["phones"] = sum(len(p["phones"]) for p in people) + len(loose)
        out["on_tablet"] = sum(1 for p in people if p["on_tablet"])
        out["with_photo"] = sum(1 for p in people if p["on_tablet"] and p["photo"])
    except (OSError, ha.HaError, ha.TokenRefused, ValueError) as e:
        out["error"] = type(e).__name__
    return out


def fingerprint(secret):
    """A short, one-way tag of a secret: lets the installer check that this container runs with
    the current token/key from docker/.env without either side revealing it."""
    return hashlib.sha256(secret.encode()).hexdigest()[:12] if secret else ""


def api_health():
    """For the installer's checks (installer/steps.py): can the dashboard use Home Assistant, and
    with which token? States: ok, missing, refused, down."""
    out = {"ha": "missing", "ha_token": fingerprint(env("HA_TOKEN"))}
    if env("HA_TOKEN"):
        try:
            code, _ = ha.http("GET", "/api/", token=env("HA_TOKEN"), timeout=5)
            out["ha"] = "ok" if code == 200 else "refused" if code in (401, 403) else "down"
        except OSError:
            out["ha"] = "down"
    return out


def photos_summary():
    """The Status page's line about photos: how many, and the newest."""
    if env("ENABLE_PHOTOS") != "1":
        return {"enabled": False}
    items = photos.listing()
    return {"enabled": True, "count": len(items), "latest": items[0].get("at") if items else None}


def api_family():
    with ha.Ws(env("HA_TOKEN")) as ws:
        people, loose, _ = family.people(ws)
    return {"people": people, "loose_phones": loose, "photos": {"enabled": env("ENABLE_PHOTOS") == "1"}}


def send_url():
    """Where the family sends photos, or "" when photos are off."""
    hub = env("HUB_URL").rstrip("/")
    return hub + "/send/" if hub and env("ENABLE_PHOTOS") == "1" else ""


def start_link():
    hub, key = env("HUB_URL").rstrip("/"), env("TABLET_KEY")
    return f"{hub}/?key={key}" if hub and key else ""


def tablet_state():
    """The family note and whether the tablet is ringing (None: Home Assistant doesn't say)."""
    out = {"note": None, "ringing": None, "note_max": family.NOTE_MAX}
    for key, entity in (("note", family.NOTE_ENTITY), ("ringing", family.RING_ENTITY)):
        code, st = ha.http("GET", f"/api/states/{entity}", token=env("HA_TOKEN"), timeout=5)
        if code == 401:
            raise ha.TokenRefused()
        out[key] = st.get("state") if code == 200 and isinstance(st, dict) else None
    if out["note"] in ("unknown", "unavailable"):
        out["note"] = ""
    if env("ENABLE_MEET") == "1":
        out["ring_minutes"] = settings.ring_minutes() or settings.RING_DEFAULT
    return out


def api_tablet():
    """The Tablet page: the state above, when the tablet was last seen, and the start link (it
    carries the tablet key: dashboard admins only)."""
    seen = S.tablet_seen
    return {**tablet_state(), "link": start_link(), "ago": int(time.time() - seen) if seen else None}


def api_family_tablet():
    """The family's page: never the start link."""
    meet = env("ENABLE_MEET") == "1"
    return {**tablet_state(), "meet": meet, "meet_url": env("TABLET_MEET_URL") if meet else ""}


def api_photos():
    """Every photo the family sent (newest first), what they take, and the link to send more."""
    items = photos.listing()
    try:
        free = photos.shutil.disk_usage(photos.PHOTOS_DIR).free
    except OSError:
        free = None
    return {"photos": [{"id": p["id"], "name": p.get("name", ""), "at": p.get("at", 0), "bytes": p.get("bytes", 0)}
                       for p in items],
            "bytes": sum(p.get("bytes", 0) for p in items), "free": free, "max": photos.MAX_PHOTOS,
            "send_url": send_url()}


def api_save_settings(body):
    values, errors = settings.validate(body)
    if errors:
        return 422, {"errors": errors}
    if "ring_minutes" in body and env("ENABLE_MEET") == "1":
        if settings.ring_minutes() is None:
            return 422, {"errors": {"ring_minutes": "ring_restart"}}
        settings.set_ring_minutes(int(body["ring_minutes"]))
    settings.save(values)
    log("settings changed")
    return 200, settings.for_dashboard()


def api_note(body):
    note = " ".join(str(body.get("note", "")).split())  # one line, as the tablet shows it
    if len(note) > family.NOTE_MAX:
        return 422, {"error": "note_long"}
    family.set_note(note)
    log("family note changed")
    return 200, {"note": note}


def api_remove(pid, body):
    """Remove a family member (HA user, person, phones). The photos they sent stay on the tablet."""
    end_family_sessions(pid)
    try:
        phones = family.remove_person(pid)
    except PermissionError:
        return 403, {"error": "remove_admin"}
    out = {"phones": phones}
    log("family member removed")
    S.contacts_cache = (0.0, None)
    return 200, out


def api_password(pid, body):
    """New password for a family member (Home Assistant: also the "Send a photo" page, whose
    sessions on their phones end)."""
    password = str(body.get("password", "")) or family.readable_password()
    if len(password) < 8 or " " in password:
        return 422, {"error": "password_invalid"}
    try:
        name, username = family.reset_ha_password(pid, password)
    except PermissionError:
        return 403, {"error": "password_admin"}
    end_family_sessions(pid)
    out = {"name": name, "username": username, "password": password, "care": env("CARE_URL"),
           "senior": settings.senior(), "send": send_url()}
    log("family member password reset")
    return 200, out


def api_rename(pid, body):
    """New name for a person in Home Assistant (person and user)."""
    name = " ".join(str(body.get("name", "")).split())
    if not family.is_name(name):
        return 422, {"error": "name_invalid"}
    family.rename_person(pid, name)
    out = {"name": name}
    log("family member renamed")
    S.contacts_cache = (0.0, None)
    return 200, out


def api_check(body):
    """Live check of one field of the add-a-person form: ok / bad + code."""
    field, value = body.get("field"), str(body.get("value", ""))
    if field == "username":
        value = value.strip().casefold()
        if not family.is_username(value):
            return {"state": "bad", "code": "username_invalid"}
        with ha.Ws(env("HA_TOKEN")) as ws:
            _, _, usernames = family.people(ws)
        return {"state": "bad", "code": "username_taken"} if value in usernames else {"state": "ok"}
    return {"state": "ok"}


def api_add(body):
    """Add a family member: HA user + person (the same account sends photos from /send/)."""
    name = str(body.get("name", "")).strip()
    username = str(body.get("username", "")).strip().casefold() or family.slug(name)
    password = str(body.get("password", "")) or family.readable_password()
    errors = {}
    if not family.is_name(name):
        errors["name"] = "name_invalid"
    if not family.is_username(username):
        errors["username"] = "username_invalid"
    if len(password) < 8 or " " in password:
        errors["password"] = "password_invalid"
    if errors:
        return 422, {"errors": errors}
    with ha.Ws(env("HA_TOKEN")) as ws:
        try:
            _, person_ok = family.add_ha_person(ws, name, username, password)
        except ValueError:
            return 422, {"errors": {"username": "username_taken"}}
        except ha.HaError as e:
            return 422, {"errors": {"": "ha_failed"}, "detail": str(e)[:200]}
    result = {"name": name, "username": username, "password": password, "person": person_ok,
              "care": env("CARE_URL"), "senior": settings.senior(), "send": send_url()}
    log("family member added")
    S.contacts_cache = (0.0, None)
    return 200, result


def tablet_contacts():
    """Cached a few seconds: the tablet asks on every press of the Call button."""
    at, data = S.contacts_cache
    if data is None or time.time() - at > 15:
        data = family.contacts()
        S.contacts_cache = (time.time(), data)
    return data


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "NonnaHub-admin"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # never log paths (they could carry IDs) or anything else
        pass

    # -- replies
    def send(self, code, body=b"", ctype="application/json", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        if not (headers or {}).get("Cache-Control"):
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def read_body(self):
        """Read the whole body up front, so a refused request never leaves bytes on the
        keep-alive connection (they would be parsed as the next request). False if too large."""
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > MAX_PHOTO or self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            self._body = b""
            return False
        self._body = self.rfile.read(n) if n else b""
        return True

    def body(self, limit=64 * 1024):
        if len(self._body) > limit:
            raise ValueError("too large")
        return self._body

    def json_body(self):
        try:
            data = json.loads(self.body() or b"{}")
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def family_cookie(self, token, max_age, path="/send"):
        return "; ".join([f"{FAMILY_COOKIE}={token}", f"Path={path}", "HttpOnly", "SameSite=Strict", "Secure",
                          f"Max-Age={max_age}"])

    def session_cookie(self, token, max_age):
        attrs = [f"{COOKIE}={token}", "Path=/admin", "HttpOnly", "SameSite=Strict", "Secure",
                 f"Max-Age={max_age}"]
        return "; ".join(attrs)

    # -- routing
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_PUT(self):
        self.route("PUT")

    def route(self, method):
        path = self.path.split("?", 1)[0]
        if not self.read_body():
            return self.send(413, {"error": "photo_size"})
        try:
            if path.startswith("/api/"):
                return self.tablet(method, path)
            if path == "/admin":
                return self.send(308, b"", headers={"Location": "/admin/"})
            if path == "/send":
                return self.send(308, b"", headers={"Location": "/send/"})
            if path.startswith("/send/"):
                return self.send_page(method, path[len("/send/"):])
            if path == "/family":
                return self.send(308, b"", headers={"Location": "/family/"})
            if path.startswith("/family/"):
                return self.family_page(method, path[len("/family/"):])
            if not path.startswith("/admin/"):
                return self.send(404, {"error": "not found"})
            rest = path[len("/admin/"):]
            if method == "GET" and rest in FILES:
                name, ctype = FILES[rest]
                headers = {"Content-Security-Policy": CSP, "X-Frame-Options": "DENY"}
                return self.send(200, (WEB_DIR / name).read_bytes(), ctype, headers)
            if rest.startswith("api/"):
                return self.admin_api(method, rest[4:])
            self.send(404, {"error": "not found"})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except ha.TokenRefused:
            self.send(503, {"error": "ha_token" if env("HA_TOKEN") else "ha_token_missing"})
        except (OSError, ha.HaError) as e:
            log(f"error: {type(e).__name__}: {e}"[:300])
            self.send(503, {"error": "unreachable"})
        except Exception:
            traceback.print_exc()
            self.send(500, {"error": "internal"})

    def tablet(self, method, path):
        """The paired tablet's endpoints (the hub also checks the cookie before proxying)."""
        if not tablet_paired(self):
            return self.send(401, {"error": "unpaired"})
        if path == "/api/hello" and method == "POST":
            S.tablet_seen = time.time()
            return self.send(204)
        if path == "/api/alert" and method == "POST":  # the video call was opened on the tablet
            if env("ENABLE_MEET") == "1":
                body = self.json_body()
                ALERTS.call(body.get("person"), body.get("answered") is True)
            return self.send(204)
        if path == "/api/contacts" and method == "GET":
            return self.send(200, tablet_contacts())
        if path == "/api/settings" and method == "GET":
            return self.send(200, settings.for_tablet())
        if path == "/api/slides" and method == "GET":  # the family's photos, newest first
            if env("ENABLE_PHOTOS") != "1":
                return self.send(200, {"photos": []})
            return self.send(200, {"photos": [{"id": p["id"], "name": p.get("name", ""), "at": p.get("at", 0),
                                               "w": p.get("w"), "h": p.get("h")} for p in photos.listing()]})
        if path.startswith("/api/slides/") and path.endswith(".jpg") and method == "GET":
            data = photos.file(path[len("/api/slides/"):-4]) if env("ENABLE_PHOTOS") == "1" else None
            if not data:
                return self.send(404, {"error": "not found"})
            # IDs never change content: the tablet's cache keeps them (an old tablet, a slow line)
            return self.send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=31536000, immutable"})
        parts = path.strip("/").split("/")  # api / contacts / <id> / photo
        if method == "GET" and len(parts) == 4 and parts[1] == "contacts" and parts[3] == "photo":
            known = {c["id"] for c in tablet_contacts()}
            if parts[2] in known:
                return self.photo(parts[2], 256)
        self.send(404, {"error": "not found"})

    def photo(self, person_id, size):
        image_id = family.photo_id(person_id)
        data, ctype = family.image(image_id, size) if image_id else (None, None)
        if not data:
            return self.send(404, {"error": "no photo"})
        self.send(200, data, ctype, {"Cache-Control": "private, max-age=300"})

    # -- the family's "Send a photo" page
    def send_page(self, method, rest):
        if method == "GET" and rest in SEND_FILES:
            name, ctype = SEND_FILES[rest]
            headers = {"Content-Security-Policy": CSP, "X-Frame-Options": "DENY"}
            return self.send(200, (WEB_DIR / name).read_bytes(), ctype, headers)
        if not rest.startswith("api/"):
            return self.send(404, {"error": "not found"})
        rest = rest[4:]
        if method != "GET" and self.headers.get("X-NonnaHub") != "1":
            return self.send(404, {"error": "not found"})
        token = cookies(self.headers.get("Cookie")).get(FAMILY_COOKIE)
        on = env("ENABLE_PHOTOS") == "1"
        if rest == "login" and method == "POST":
            return self.family_login()
        s = FAMILY.get(token, ha_user_exists)
        if rest == "session" and method == "GET":
            return self.send(200, {"user": s["name"] if s else None, "lang": env("NONNA_LANG") or "en",
                                   "senior": settings.senior(), "photos": on})
        if rest == "logout" and method == "POST":
            FAMILY.end(token)
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.family_cookie("", 0)})
        if not s:
            return self.send(401, {"error": "login"})
        if not on:
            return self.send(403, {"error": "photos_off"})
        if rest == "photos" and method == "GET":
            mine = s["user"]
            return self.send(200, [{"id": p["id"], "name": p.get("name", ""), "at": p.get("at", 0),
                                    "mine": p.get("by") == mine} for p in photos.listing(60)])
        if rest == "photos" and method == "POST":
            try:
                data = json.loads(self.body(limit=MAX_PHOTO) or b"{}")
                photo = base64.b64decode(data["photo"], validate=True)
                thumb = base64.b64decode(data["thumb"], validate=True)
            except (ValueError, KeyError, TypeError):
                return self.send(422, {"error": "not_jpeg"})
            try:
                entry = photos.add(photo, thumb, s["user"], s["name"])
            except photos.PhotoError as e:
                return self.send(413 if e.code in ("too_big", "disk_full", "too_many") else 422,
                                 {"error": e.code})
            log("photo received")
            return self.send(200, {"id": entry["id"]})
        parts = rest.split("/")  # photos / <id> / thumb|delete
        if len(parts) == 3 and parts[0] == "photos" and photos.valid_id(parts[1]):
            if parts[2] == "thumb" and method == "GET":
                data = photos.file(parts[1], thumb=True)
                if not data:
                    return self.send(404, {"error": "not found"})
                return self.send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=86400"})
            if parts[2] == "delete" and method == "POST":
                if photos.remove(parts[1], s["user"]):
                    log("photo removed by its sender")
                    return self.send(200, {"ok": True})
                return self.send(404, {"error": "not found"})
        self.send(404, {"error": "not found"})

    # -- the family's app
    def family_page(self, method, rest):
        if method == "GET" and rest in FAMILY_FILES:
            name, ctype = FAMILY_FILES[rest]
            headers = {"Content-Security-Policy": CSP, "X-Frame-Options": "DENY"}
            return self.send(200, (WEB_DIR / name).read_bytes(), ctype, headers)
        if not rest.startswith("api/"):
            return self.send(404, {"error": "not found"})
        rest = rest[4:]
        if method != "GET" and self.headers.get("X-NonnaHub") != "1":
            return self.send(404, {"error": "not found"})
        token = cookies(self.headers.get("Cookie")).get(FAMILY_COOKIE)
        if rest == "login" and method == "POST":
            return self.family_login("/family")
        s = FAMILY.get(token, ha_user_exists)
        if rest == "session" and method == "GET":
            return self.send(200, {"user": s["name"] if s else None, "lang": env("NONNA_LANG") or "en",
                                   "senior": settings.senior(), "push_key": push.public_key()})
        if rest == "logout" and method == "POST":
            FAMILY.end(token)
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.family_cookie("", 0, "/family")})
        if not s:
            return self.send(401, {"error": "login"})
        if rest == "push/tests" and method == "GET":
            return self.send(200, PUSH_TESTS.listing(s["user"]))
        if rest == "tablet" and method == "GET":
            return self.send(200, api_family_tablet())
        body = self.json_body() if method == "POST" else {}
        if rest == "tablet/note" and method == "POST":
            code, res = api_note(body)
            return self.send(code, res)
        if rest == "tablet/ring" and method == "POST":
            if env("ENABLE_MEET") != "1":
                return self.send(403, {"error": "meet_off"})
            on = body.get("on")
            if not isinstance(on, bool):
                return self.send(422, {"error": "invalid"})
            ring(on)
            log("tablet ringing from the family's page" if on else "tablet ringing stopped from the family's page")
            return self.send(200, {"ringing": "on" if on else "off"})
        if rest == "push/subscribe" and method == "POST":
            try:
                push.subscribe(s["user"], s["name"], body.get("subscription"), body.get("device", ""),
                               body.get("lang") or env("NONNA_LANG"))
            except push.PushError as e:
                return self.send(422, {"error": e.code})
            return self.send(200, {"ok": True})
        if rest == "push/unsubscribe" and method == "POST":
            push.unsubscribe(s["user"], body.get("endpoint"))
            return self.send(200, {"ok": True})
        if rest == "push/received" and method == "POST":
            if not ALERTS.received(s["user"], body.get("id")):
                PUSH_TESTS.received(s["user"], body.get("id"))
            return self.send(200, {"ok": True})
        if rest == "push/test" and method == "POST":
            delay = body.get("delay")
            if delay not in push.Tests.DELAYS:
                return self.send(422, {"error": "delay"})
            if not push.phone(s["user"], body.get("endpoint")):
                return self.send(410, {"error": "gone"})
            title, text = TEST_PUSH.get(body.get("lang"), TEST_PUSH["en"])
            message = {"title": title, "body": text.replace("{senior}", settings.senior() or "Nonna")}
            if not PUSH_TESTS.add(s["user"], body["endpoint"], delay, message, env("HUB_URL")):
                return self.send(429, {"error": "too_many"})
            return self.send(200, {"ok": True})
        self.send(404, {"error": "not found"})

    def family_login(self, path="/send"):
        """Any active Home Assistant user (the family's own account, or an administrator).
        path: the page logged in to, which has its own cookie."""
        wait = S.throttled()
        if wait:
            return self.send(429, {"error": "throttled", "wait": wait})
        body = self.json_body()
        username = str(body.get("username", "")).strip().casefold()
        password = str(body.get("password", ""))
        code = str(body.get("code", "")).strip() or None
        if not username or not password:
            return self.send(422, {"error": "invalid_auth"})
        try:
            access, refresh = ha.login(username, password, code)
        except ha.LoginError as e:
            if e.code in ("invalid_auth", "invalid_code"):
                S.failed()
                log("failed family login")
            return self.send(401 if e.code != "login_failed" else 503, {"error": e.code})
        try:
            with ha.Ws(access) as ws:
                me = ws.call("auth/current_user")
        finally:
            ha.revoke(refresh)
        name = me.get("name") or username
        token = FAMILY.new(me["id"], name, me.get("is_admin"))
        log("family login")
        self.send(200, {"user": name},
                  headers={"Set-Cookie": self.family_cookie(token, photos.SESSION_DAYS * 86400, path)})

    def admin_api(self, method, rest):
        token = cookies(self.headers.get("Cookie")).get(COOKIE)
        if method != "GET" and self.headers.get("X-NonnaHub") != "1":
            return self.send(404, {"error": "not found"})  # not our page (no CORS preflight is ever answered)

        if rest == "session" and method == "GET":
            s = S.session(token)
            return self.send(200, {"user": s["name"] if s else None, "lang": env("NONNA_LANG") or "en",
                                   "senior": settings.senior(), "photos": env("ENABLE_PHOTOS") == "1",
                                   "meet": env("ENABLE_MEET") == "1", "hub": env("HUB_URL"),
                                   "care": env("CARE_URL"), "tailscale": env("NONNA_MODE") == "tailscale"})
        if rest == "login" and method == "POST":
            return self.login()
        if rest == "logout" and method == "POST":
            S.end(token or "")
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.session_cookie("", 0)})

        if rest == "health" and method == "GET" and (tablet_paired(self) or S.session(token)):
            return self.send(200, api_health())
        if not S.session(token):
            return self.send(401, {"error": "login"})
        if rest == "status" and method == "GET":
            return self.send(200, api_status())
        if rest == "family" and method == "GET":
            return self.send(200, api_family())
        if rest == "family" and method == "POST":
            code, res = api_add(self.json_body())
            return self.send(code, res)
        if rest == "family/check" and method == "POST":
            return self.send(200, api_check(self.json_body()))
        if rest == "family/suggest" and method == "POST":
            body = self.json_body()
            return self.send(200, {"username": family.slug(str(body.get("name", ""))),
                                   "password": family.readable_password()})
        if rest == "family/order" and method == "POST":
            order = self.json_body().get("order")
            if not isinstance(order, list) or not all(isinstance(x, str) and ID_RE.fullmatch(x) for x in order):
                return self.send(422, {"error": "invalid"})
            family.set_order(order[:500])
            S.contacts_cache = (0.0, None)
            return self.send(200, {"ok": True})
        if rest == "family/phone-test" and method == "POST":
            body = self.json_body()
            entity = str(body.get("entity", ""))
            if not re.fullmatch(r"device_tracker\.[a-z0-9_]+", entity):
                return self.send(422, {"error": "phone_unknown"})
            ok = family.test_phone(entity, str(body.get("lang", "")), settings.senior())
            log("test alert sent" if ok else "test alert failed")
            return self.send(200 if ok else 422, {"ok": True} if ok else {"error": "phone_unknown"})
        if rest == "photos" and method == "GET":
            return self.send(200, api_photos())
        m = re.fullmatch(r"photos/([0-9a-f-]{24})/(thumb|delete)", rest)
        if m and m.group(2) == "thumb" and method == "GET":
            data = photos.file(m.group(1), thumb=True)
            if not data:
                return self.send(404, {"error": "not found"})
            return self.send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=86400"})
        if m and m.group(2) == "delete" and method == "POST":
            if not photos.remove(m.group(1)):
                return self.send(404, {"error": "not found"})
            log("photo removed from the dashboard")
            return self.send(200, {"ok": True})
        if rest == "tablet" and method == "GET":
            return self.send(200, api_tablet())
        if rest == "settings" and method == "GET":
            return self.send(200, settings.for_dashboard())
        if rest == "settings" and method == "POST":
            code, res = api_save_settings(self.json_body())
            return self.send(code, res)
        if rest == "tablet/qr.svg" and method == "GET":
            link = start_link()
            if not link:
                return self.send(404, {"error": "no_link"})
            return self.send(200, qr.svg(link), "image/svg+xml",
                             {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
        if rest == "tablet/note" and method == "POST":
            code, res = api_note(self.json_body())
            return self.send(code, res)
        if rest == "tablet/ring" and method == "POST":
            on = bool(self.json_body().get("on"))
            ring(on)
            log("tablet ringing from the dashboard" if on else "tablet ringing stopped from the dashboard")
            return self.send(200, {"ringing": "on" if on else "off"})
        parts = rest.split("/")  # family / <person id> / photo|tablet|remove|password|rename
        if len(parts) == 3 and parts[0] == "family" and ID_RE.fullmatch(parts[1]):
            pid, what = parts[1], parts[2]
            if what == "photo" and method == "GET":
                return self.photo(pid, 512)
            if what == "photo" and method == "PUT":
                ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
                if ctype not in ("image/jpeg", "image/png"):
                    return self.send(415, {"error": "photo_type"})
                try:
                    data = self.body(MAX_PHOTO)
                except ValueError:
                    return self.send(413, {"error": "photo_size"})
                try:
                    family.set_photo(pid, data, ctype)
                except LookupError:
                    return self.send(404, {"error": "not found"})
                S.contacts_cache = (0.0, None)
                return self.send(200, {"ok": True})
            if what == "tablet" and method == "POST":
                family.set_hidden(pid, not bool(self.json_body().get("show")))
                S.contacts_cache = (0.0, None)
                return self.send(200, {"ok": True})
            if what in ("remove", "password", "rename") and method == "POST":
                handler = {"remove": api_remove, "password": api_password, "rename": api_rename}[what]
                try:
                    code, res = handler(pid, self.json_body())
                except LookupError:
                    return self.send(404, {"error": "not found"})
                return self.send(code, res)
        self.send(404, {"error": "not found"})

    def login(self):
        wait = S.throttled()
        if wait:
            return self.send(429, {"error": "throttled", "wait": wait})
        body = self.json_body()
        username = str(body.get("username", "")).strip().casefold()
        password = str(body.get("password", ""))
        code = str(body.get("code", "")).strip() or None
        if not username or not password:
            return self.send(422, {"error": "invalid_auth"})
        try:
            access, refresh = ha.login(username, password, code)
        except ha.LoginError as e:
            if e.code in ("invalid_auth", "invalid_code"):
                S.failed()
                log("failed dashboard login")
            return self.send(401 if e.code != "login_failed" else 503, {"error": e.code})
        try:
            with ha.Ws(access) as ws:
                me = ws.call("auth/current_user")
        finally:
            ha.revoke(refresh)  # the dashboard keeps its own session, not HA's
        if not me.get("is_admin"):
            S.failed()
            return self.send(403, {"error": "not_admin"})
        token = S.new_session(me.get("name") or username)
        log("dashboard login")
        self.send(200, {"user": me.get("name") or username},
                  headers={"Set-Cookie": self.session_cookie(token, SESSION_HOURS * 3600)})


def main():
    port = int(os.environ.get("ADMIN_PORT_INTERNAL", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    log(f"NonnaHub admin dashboard listening on port {port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
