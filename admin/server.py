"""NonnaHub admin dashboard: monitor the hub, manage the family and their photos.

Runs in the `admin` container (docker-compose.yml) and is reached at <hub URL>/admin/ through the
hub's Caddy (docker/hub/Caddyfile). It also serves the paired tablet's /api/* endpoints: the
family's message, ringing, "a call was opened", contacts, settings and photos. Stdlib only.

Login: an administrator's NonnaHub account (accounts.py). The dashboard then keeps its own session
cookie. It never logs request paths or passwords.

It also serves the family's app at <hub URL>/family/ (any NonnaHub account, own long session
cookie on Path=/family): an installable page to call the tablet, change its message, send photos
(photos.py) and get its calls (alerts.py, push.py).
"""

import base64
import hmac
import json
import os
import re
import secrets
import sys
import threading
import time
import traceback
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import accounts
import alerts
import family
import people
import photos
import push
import qr
import settings
import tablet

WEB_DIR = Path(__file__).resolve().parent / "web"
FILES = {  # the only files served
    "": ("index.html", "text/html; charset=utf-8"),
    "app.js": ("app.js", "text/javascript; charset=utf-8"),
    "theme.js": ("theme.js", "text/javascript; charset=utf-8"),
    "photogrid.js": ("photogrid.js", "text/javascript; charset=utf-8"),
    "style.css": ("style.css", "text/css; charset=utf-8"),
    "favicon.svg": ("favicon.svg", "image/svg+xml"),
}
FAMILY_FILES = {  # the family's app, at /family/
    "": ("family/index.html", "text/html; charset=utf-8"),
    "family.js": ("family/family.js", "text/javascript; charset=utf-8"),
    "photos.js": ("family/photos.js", "text/javascript; charset=utf-8"),
    "theme.js": ("theme.js", "text/javascript; charset=utf-8"),
    "photogrid.js": ("photogrid.js", "text/javascript; charset=utf-8"),
    "family.css": ("family/family.css", "text/css; charset=utf-8"),
    "sw.js": ("family/sw.js", "text/javascript; charset=utf-8"),
    "manifest.webmanifest": ("family/manifest.webmanifest", "application/manifest+json"),
    "icon-192.png": ("family/icon-192.png", "image/png"),
    "icon-512.png": ("family/icon-512.png", "image/png"),
    "apple-touch-icon.png": ("family/apple-touch-icon.png", "image/png"),
    "badge.png": ("family/badge.png", "image/png"),
    "style.css": ("style.css", "text/css; charset=utf-8"),
    "favicon.svg": ("favicon.svg", "image/svg+xml"),
}
TEST_PUSH = {  # {time}: filled in by the phone (sw.js)
    "en": ("NonnaHub test", "Sent at {time}. This phone gets {senior}'s calls."),
    "fr": ("Test NonnaHub", "Envoyé à {time}. Ce téléphone reçoit les appels de {senior}."),
}
TEST_ADMIN = {  # "Send a test" in the dashboard
    "en": ("NonnaHub test", "Sent at {time} by an administrator. This phone gets {senior}'s calls."),
    "fr": ("Test NonnaHub", "Envoyé à {time} par l'administrateur. Ce téléphone reçoit les appels de {senior}."),
}
SESSION_HOURS = 12
COOKIE = "nonna_admin"
FAMILY_COOKIE = "nonna_family"
FAMILY_PAGE, ADMIN_PAGE = 12, 24  # photos per page, on a phone and in the dashboard
MAX_PHOTO = 8 * 1024 * 1024
CSP = ("default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
env = family.env


def family_csp():
    """The family's page also runs the video call, in a frame from the meet. address (client/meetcall.js)."""
    meet = urllib.parse.urlsplit(env("TABLET_MEET_URL")) if env("ENABLE_MEET") == "1" else None
    if not meet or meet.scheme != "https" or not re.fullmatch(r"[A-Za-z0-9.:-]+", meet.netloc):
        return CSP
    origin = f"https://{meet.netloc}"
    return CSP.replace("script-src 'self'", f"script-src 'self' {origin}") + f"; frame-src {origin}"


ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")  # account IDs


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + msg, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- state
class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.sessions = {}  # token -> {"name", "expires"}
        self.failures = []  # times of failed logins (throttling)
        self.tablet_seen = None  # last /api/hello from the paired tablet

    def new_session(self, user_id, name):
        token = secrets.token_urlsafe(32)
        with self.lock:
            now = time.time()
            self.sessions = {k: s for k, s in self.sessions.items() if s["expires"] > now}
            self.sessions[token] = {"user": user_id, "name": name, "since": now, "expires": now + SESSION_HOURS * 3600}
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
ALERTS = alerts.Alerts(log, settings.senior, settings.ring_minutes, settings.answered_to,
                       lambda: env("HUB_URL"), lambda: env("TABLET_MEET_URL"))


def family_session(token):
    """The session for a cookie, or None: also over when the account is gone or got a new password."""
    s = FAMILY.get(token)
    if not s:
        return None
    account = accounts.get(s["user"])
    if not account or account.get("since", 0) > s.get("since", 0):
        FAMILY.end(token)
        return None
    return s


def check_login(username, password):
    """The account that logs in with these, or None."""
    account = accounts.find(username)
    return account if accounts.verify(account, password) else None


def admin_session(token):
    """The dashboard session for a cookie, or None: over at once when the account is gone, no longer
    an administrator's, or got a new password."""
    s = S.session(token)
    if not s:
        return None
    account = accounts.get(s["user"])
    if not account or not account["admin"] or account.get("since", 0) > s["since"]:
        S.end(token)
        return None
    return s


def end_family_sessions(user_id):
    """Someone removed or given a new password: their phones must log in again."""
    FAMILY.end_user(user_id)
    push.forget_user(user_id)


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
    """Everything the Status page shows; the services are asked in parallel."""
    checks = family.service_checks()
    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(lambda c: family.http_code(c[1]), checks))
    seen, everyone = S.tablet_seen, people.overview()["people"]
    shown = [p for p in everyone if p["on_tablet"]]
    return {"services": [{"name": name, "ok": ok(code), "code": code, "ms": ms}
                         for (name, _, ok), (code, ms) in zip(checks, codes)],
            "family": {"people": len(everyone), "phones": sum(len(p["phones"]) for p in everyone),
                       "on_tablet": len(shown), "with_photo": sum(1 for p in shown if p["photo"])},
            "note": tablet.note(), "ringing": ALERTS.ringing(), "photos": photos_summary(),
            "tablet": {"last_seen": seen, "ago": int(time.time() - seen) if seen else None}}


def photos_summary():
    """The Status page's line about photos: how many, and the newest."""
    if env("ENABLE_PHOTOS") != "1":
        return {"enabled": False}
    items = photos.listing()
    return {"enabled": True, "count": len(items), "latest": items[0].get("at") if items else None}


def api_family(me):
    return {**people.overview(me), "photos": {"enabled": env("ENABLE_PHOTOS") == "1"}}


def family_url():
    """The family's app: what the messages to the family link to."""
    hub = env("HUB_URL").rstrip("/")
    return hub + "/family/" if hub else ""


def send_url():
    """Where the family sends photos, or "" when photos are off."""
    return family_url() + "#photos" if family_url() and env("ENABLE_PHOTOS") == "1" else ""


def start_link():
    hub, key = env("HUB_URL").rstrip("/"), env("TABLET_KEY")
    return f"{hub}/?key={key}" if hub and key else ""


def tablet_state():
    """The family note and whether the tablet is ringing."""
    out = {"note": tablet.note(), "ringing": ALERTS.ringing(), "note_max": tablet.NOTE_MAX}
    if env("ENABLE_MEET") == "1":
        out["ring_minutes"] = settings.ring_minutes()
    return out


def api_tablet():
    """The Tablet page: the state above, when the tablet was last seen, and the start link (it
    carries the tablet key: dashboard admins only)."""
    seen = S.tablet_seen
    return {**tablet_state(), "link": start_link(), "ago": int(time.time() - seen) if seen else None}


def api_family_tablet(user):
    """The family's page: never the start link."""
    meet = env("ENABLE_MEET") == "1"
    return {**tablet_state(), **tablet.note_state(user), "meet": meet, "meet_url": env("TABLET_MEET_URL") if meet else "",
            "incoming": ALERTS.calling(user) if meet else None, "activity": tablet.activity()}


def api_photos(page):
    """A page of the photos the family sent (newest first), what they all take, and the link to send more."""
    items = photos.listing()
    shown, page, pages = photos.page_of(items, page, ADMIN_PAGE)
    try:
        free = photos.shutil.disk_usage(photos.PHOTOS_DIR).free
    except OSError:
        free = None
    return {"photos": [{"id": p["id"], "name": p.get("name", ""), "at": p.get("at", 0), "bytes": p.get("bytes", 0),
                        "note": p.get("note", "")} for p in shown], "page": page, "pages": pages, "total": len(items),
            "bytes": sum(p.get("bytes", 0) for p in items), "free": free, "max": photos.MAX_PHOTOS,
            "send_url": send_url()}


def api_save_settings(body):
    values, errors = settings.validate(body)
    if errors:
        return 422, {"errors": errors}
    settings.save(values)
    log("settings changed")
    return 200, settings.for_dashboard()


def one_line(text):
    """A note as the tablet shows it."""
    return " ".join(str(text or "").split())


def api_note(body, by, user):
    note = one_line(body.get("note"))
    if len(note) > tablet.NOTE_MAX:
        return 422, {"error": "note_long"}
    tablet.set_note(note, by, user)
    log("family note changed")
    return 200, {"note": note}


def api_remove(pid, body, me):
    """Remove someone. The photos they sent stay on the tablet."""
    end_family_sessions(people.remove(pid, me)["id"])
    log("family member removed")
    return 200, {"ok": True}


def api_password(pid, body, me):
    """New password for someone else: their phones must log in to the /family/ app again."""
    password = str(body.get("password", "")) or family.readable_password()
    if not people.is_password(password):
        return 422, {"error": "password_invalid"}
    account = people.new_password(pid, password, me)
    end_family_sessions(account["id"])
    log("password reset by an administrator")
    return 200, {"name": account["name"], "username": account["username"], "password": password,
                 "senior": settings.senior(), "send": send_url()}


def api_rename(pid, body, me):
    name = " ".join(str(body.get("name", "")).split())
    if not family.is_name(name):
        return 422, {"error": "name_invalid"}
    people.rename(pid, name)
    log("family member renamed")
    return 200, {"name": name}


def api_role(pid, body, me):
    """Make someone an administrator, or no longer."""
    if not isinstance(body.get("admin"), bool):
        return 422, {"error": "invalid"}
    people.set_admin(pid, body["admin"], me)
    log("administrator added" if body["admin"] else "administrator back to family member")
    return 200, {"admin": body["admin"]}


def api_check(body):
    """Live check of one field of the add-a-person form: ok / bad + code."""
    field, value = body.get("field"), str(body.get("value", ""))
    if field == "username":
        value = value.strip().casefold()
        if not family.is_username(value):
            return {"state": "bad", "code": "username_invalid"}
        return {"state": "bad", "code": "username_taken"} if accounts.find(value) else {"state": "ok"}
    return {"state": "ok"}


def api_add(body):
    """Add a family member: an account for the /family/ app."""
    name = str(body.get("name", "")).strip()
    username = str(body.get("username", "")).strip().casefold() or family.slug(name)
    password = str(body.get("password", "")) or family.readable_password()
    errors = {}
    if not family.is_name(name):
        errors["name"] = "name_invalid"
    if not family.is_username(username):
        errors["username"] = "username_invalid"
    if not people.is_password(password):
        errors["password"] = "password_invalid"
    if errors:
        return 422, {"errors": errors}
    try:
        accounts.add(name, username, password)
    except ValueError:
        return 422, {"errors": {"username": "username_taken"}}
    result = {"name": name, "username": username, "password": password,
              "senior": settings.senior(), "send": send_url()}
    log("family member added")
    return 200, result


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

    def family_cookie(self, token, max_age):
        return "; ".join([f"{FAMILY_COOKIE}={token}", "Path=/family", "HttpOnly", "SameSite=Strict", "Secure",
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
            if path in ("/send", "/send/") and method == "GET":
                return self.old_send_page()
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
        if path == "/api/note" and method == "GET":
            return self.send(200, tablet.signed_note())
        if path == "/api/note-seen" and method == "POST":  # OK pressed on the message
            try:
                seen = tablet.see_note(self.json_body().get("id"))
            except LookupError:
                return self.send(409, {"error": "note_changed"})
            if seen:
                log("family note seen")
                ALERTS.note_seen(seen["note_user"], seen["note"])
            return self.send(200, {"ok": True})
        if path == "/api/incoming" and method == "GET":  # polled: is the family ringing?
            return self.send(200, ALERTS.incoming())
        if path == "/api/call" and method == "POST":  # rings the family's phones
            if env("ENABLE_MEET") != "1":
                return self.send(403, {"error": "meet_off"})
            return self.send(200, ALERTS.place(self.json_body().get("person")))
        if path == "/api/call/state" and method == "POST":  # polled while they ring
            return self.send(200, ALERTS.call_state(self.json_body().get("id")))
        if path == "/api/call/cancel" and method == "POST":
            ALERTS.cancel(self.json_body().get("id"))
            return self.send(204)
        if path == "/api/call-started" and method == "POST":  # the video call was opened on the tablet
            if env("ENABLE_MEET") == "1":
                body = self.json_body()
                if body.get("answered") is True:
                    ALERTS.ring_answered()
                else:  # a tablet page from before /api/call, until it reloads itself
                    ALERTS.place(body.get("person"), polled=False)
            return self.send(204)
        if path == "/api/contacts" and method == "GET":
            return self.send(200, people.contacts())
        if path == "/api/settings" and method == "GET":
            return self.send(200, settings.for_tablet())
        if path == "/api/slides" and method == "GET":  # the family's photos, newest first
            if env("ENABLE_PHOTOS") != "1":
                return self.send(200, {"photos": []})
            return self.send(200, {"photos": [{"id": p["id"], "name": p.get("name", ""), "at": p.get("at", 0),
                                               "note": p.get("note", ""), "w": p.get("w"), "h": p.get("h")} for p in photos.listing()]})
        if path.startswith("/api/slides/") and path.endswith(".jpg") and method == "GET":
            data = photos.file(path[len("/api/slides/"):-4]) if env("ENABLE_PHOTOS") == "1" else None
            if not data:
                return self.send(404, {"error": "not found"})
            # IDs never change content: the tablet's cache keeps them (an old tablet, a slow line)
            return self.send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=31536000, immutable"})
        parts = path.strip("/").split("/")  # api / contacts / <id> / photo
        if method == "GET" and len(parts) == 4 and parts[1] == "contacts" and parts[3] == "photo":
            known = {c["id"] for c in people.contacts()}
            if parts[2] in known:
                return self.photo(parts[2])
        self.send(404, {"error": "not found"})

    def photo(self, contact):
        data = people.face(contact)
        if not data:
            return self.send(404, {"error": "no photo"})
        self.send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=300"})

    # -- the family's app
    def old_send_page(self):
        """The "Send a photo" page of before 2026-12-27: its link was sent to families. Someone
        logged in there stays logged in."""
        headers = {"Location": "/family/#photos"}
        token = cookies(self.headers.get("Cookie")).get(FAMILY_COOKIE)
        if family_session(token):
            headers["Set-Cookie"] = self.family_cookie(token, photos.SESSION_DAYS * 86400)
        self.send(302, b"", headers=headers)

    def page_asked(self):
        """The number in ?page=N, 1 without a usable one."""
        m = re.search(r"[?&]page=(\d{1,6})(?:&|$)", self.path)
        return int(m.group(1)) if m else 1

    def remove_photos(self, user_id=None):
        """{"ids": [...]}: photos to delete, only this person's when user_id is given. Photos already
        gone are no error: the page just shows what is left."""
        ids = self.json_body().get("ids")
        if not isinstance(ids, list) or not ids or not all(photos.valid_id(i) for i in ids):
            return self.send(422, {"error": "invalid"})
        n = photos.remove(ids, user_id)
        log(f"{n} photo(s) removed " + ("by their sender" if user_id else "from the dashboard"))
        return self.send(200, {"removed": n})

    def note_photos(self, user_id):
        """{"ids": [...], "note"}: the same note for these photos of this person, "" to remove it."""
        body = self.json_body()
        ids, note = body.get("ids"), one_line(body.get("note"))
        if not isinstance(ids, list) or not ids or not all(photos.valid_id(i) for i in ids):
            return self.send(422, {"error": "invalid"})
        if len(note) > photos.NOTE_MAX:
            return self.send(422, {"error": "photo_note_long"})
        n = photos.set_note(ids, note, user_id)
        if not n:
            return self.send(404, {"error": "photo_gone"})
        log(f"note changed on {n} photo(s)")
        return self.send(200, {"changed": n, "note": note})

    def family_photos(self, method, rest, s):
        if env("ENABLE_PHOTOS") != "1":
            return self.send(403, {"error": "photos_off"})
        if rest == "photos" and method == "GET":
            mine, items = s["user"], photos.listing()
            shown, page, pages = photos.page_of(items, self.page_asked(), FAMILY_PAGE)
            return self.send(200, {
                "photos": [{"id": p["id"], "name": p.get("name", ""), "at": p.get("at", 0),
                            "note": p.get("note", ""), "mine": p.get("by") == mine} for p in shown],
                "page": page, "pages": pages, "total": len(items), "note_max": photos.NOTE_MAX,
                "mine": sum(p.get("by") == mine for p in items)})
        if rest == "photos/delete" and method == "POST":  # only their own
            return self.remove_photos(s["user"])
        if rest == "photos/note" and method == "POST":  # only their own
            return self.note_photos(s["user"])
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
        parts = rest.split("/")  # photos / <id> / thumb or full
        if len(parts) == 3 and parts[0] == "photos" and photos.valid_id(parts[1]):
            if parts[2] in ("thumb", "full") and method == "GET":
                data = photos.file(parts[1], thumb=parts[2] == "thumb")
                if not data:
                    return self.send(404, {"error": "not found"})
                return self.send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=86400"})
        self.send(404, {"error": "not found"})

    def family_page(self, method, rest):
        if method == "GET" and rest in FAMILY_FILES:
            name, ctype = FAMILY_FILES[rest]
            headers = {"Content-Security-Policy": family_csp(), "X-Frame-Options": "DENY"}
            return self.send(200, (WEB_DIR / name).read_bytes(), ctype, headers)
        if not rest.startswith("api/"):
            return self.send(404, {"error": "not found"})
        rest = rest[4:]
        if method != "GET" and self.headers.get("X-NonnaHub") != "1":
            return self.send(404, {"error": "not found"})
        token = cookies(self.headers.get("Cookie")).get(FAMILY_COOKIE)
        if rest == "login" and method == "POST":
            return self.family_login()
        s = family_session(token)
        if rest == "session" and method == "GET":
            return self.send(200, {"user": s["name"] if s else None, "lang": env("NONNA_LANG") or "en",
                                   "senior": settings.senior(), "push_key": push.public_key(),
                                   "meet": env("ENABLE_MEET") == "1", "photos": env("ENABLE_PHOTOS") == "1"})
        if rest == "logout" and method == "POST":
            FAMILY.end(token)
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.family_cookie("", 0)})
        if not s:
            return self.send(401, {"error": "login"})
        if rest == "push/tests" and method == "GET":
            return self.send(200, PUSH_TESTS.listing(s["user"]))
        if rest == "tablet" and method == "GET":
            return self.send(200, api_family_tablet(s["user"]))
        if rest == "password" and method == "POST":
            return self.family_password(s)
        if rest == "photos" or rest.startswith("photos/"):
            return self.family_photos(method, rest, s)
        body = self.json_body() if method == "POST" else {}
        if rest == "tablet/note" and method == "POST":
            code, res = api_note(body, self.who(s), s["user"])
            return self.send(code, res)
        if rest == "tablet/ring" and method == "POST":
            if env("ENABLE_MEET") != "1":
                return self.send(403, {"error": "meet_off"})
            on = body.get("on")
            if not isinstance(on, bool):
                return self.send(422, {"error": "invalid"})
            if on and ALERTS.answer(s["user"], self.who(s)):  # they are calling each other
                return self.send(200, {"ringing": False, "answered": True})
            ALERTS.ring(on, s["user"], self.who(s))
            log("tablet ringing from the family's page" if on else "tablet ringing stopped from the family's page")
            return self.send(200, {"ringing": on})
        if rest == "call/answer" and method == "POST":  # the tablet's call, on the page or its notification
            if not isinstance(body.get("id"), str) or not ALERTS.answer(s["user"], self.who(s), body["id"], body.get("endpoint")):
                return self.send(409, {"error": "call_over"})
            log("the tablet's call was answered")
            return self.send(200, {"ok": True})
        if rest == "call/decline" and method == "POST":
            ALERTS.decline(s["user"], self.who(s), body.get("id"), body.get("endpoint"))
            return self.send(200, {"ok": True})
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

    @staticmethod
    def who(s):
        """The name of the person behind a session, as it is now."""
        return (accounts.get(s["user"]) or s)["name"]

    def family_password(self, s):
        """A new password chosen by its owner, who types the current one first."""
        wait = S.throttled()
        if wait:
            return self.send(429, {"error": "throttled", "wait": wait})
        body = self.json_body()
        new = str(body.get("new", ""))
        if not people.is_password(new):
            return self.send(422, {"error": "password_invalid"})
        account = accounts.get(s["user"])
        if not account:
            return self.send(401, {"error": "login"})
        if not accounts.verify(account, str(body.get("password", ""))):
            S.failed()
            return self.send(403, {"error": "password_wrong"})
        accounts.set_password(account["id"], new)
        # Everyone else using this account logs in again; this phone goes on with a new session.
        FAMILY.end_user(account["id"])
        push.forget_user(account["id"])
        log("password changed by its owner")
        fresh = FAMILY.new(account["id"], account["name"], account["admin"])
        self.send(200, {"ok": True}, headers={"Set-Cookie": self.family_cookie(fresh, photos.SESSION_DAYS * 86400)})

    def family_login(self):
        """Any NonnaHub account (the family's, or an administrator's)."""
        wait = S.throttled()
        if wait:
            return self.send(429, {"error": "throttled", "wait": wait})
        body = self.json_body()
        username = str(body.get("username", "")).strip().casefold()
        password = str(body.get("password", ""))
        if not username or not password:
            return self.send(422, {"error": "invalid_auth"})
        account = check_login(username, password)
        if not account:
            S.failed()
            log("failed family login")
            return self.send(401, {"error": "invalid_auth"})
        name = account["name"]
        token = FAMILY.new(account["id"], name, account["admin"])
        log("family login")
        self.send(200, {"user": name},
                  headers={"Set-Cookie": self.family_cookie(token, photos.SESSION_DAYS * 86400)})

    def admin_api(self, method, rest):
        token = cookies(self.headers.get("Cookie")).get(COOKIE)
        if method != "GET" and self.headers.get("X-NonnaHub") != "1":
            return self.send(404, {"error": "not found"})  # not our page (no CORS preflight is ever answered)

        if rest == "session" and method == "GET":
            s = admin_session(token)
            return self.send(200, {"user": s["name"] if s else None, "lang": env("NONNA_LANG") or "en",
                                   "senior": settings.senior(), "photos": env("ENABLE_PHOTOS") == "1",
                                   "meet": env("ENABLE_MEET") == "1", "hub": env("HUB_URL"),
                                   "tailscale": env("NONNA_MODE") == "tailscale"})
        if rest == "login" and method == "POST":
            return self.login()
        if rest == "logout" and method == "POST":
            S.end(token or "")
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.session_cookie("", 0)})

        session = admin_session(token)
        if not session:
            return self.send(401, {"error": "login"})
        if rest == "status" and method == "GET":
            return self.send(200, api_status())
        if rest == "family" and method == "GET":
            return self.send(200, api_family(session["user"]))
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
            return self.send(200, {"ok": True})
        if rest == "family/phone-test" and method == "POST":
            body = self.json_body()
            return self.phone_test(str(body.get("id", "")), body.get("lang"))
        if rest == "photos" and method == "GET":
            return self.send(200, api_photos(self.page_asked()))
        if rest == "photos/delete" and method == "POST":
            return self.remove_photos()
        m = re.fullmatch(r"photos/([0-9a-f-]{24})/(thumb|full)", rest)
        if m and method == "GET":
            data = photos.file(m.group(1), thumb=m.group(2) == "thumb")
            if not data:
                return self.send(404, {"error": "not found"})
            return self.send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=86400"})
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
            code, res = api_note(self.json_body(), self.who(session), session["user"])
            return self.send(code, res)
        if rest == "tablet/ring" and method == "POST":
            on = bool(self.json_body().get("on"))
            ALERTS.ring(on, session["user"], self.who(session))
            log("tablet ringing from the dashboard" if on else "tablet ringing stopped from the dashboard")
            return self.send(200, {"ringing": on})
        parts = rest.split("/")  # family / <account id> / photo|tablet|remove|password|rename|role
        if len(parts) == 3 and parts[0] == "family" and ID_RE.fullmatch(parts[1]):
            pid, what = parts[1], parts[2]
            if what == "photo" and method == "GET":
                return self.photo(pid)
            if what == "photo" and method == "PUT":
                ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
                if ctype != "image/jpeg":
                    return self.send(415, {"error": "photo_type"})
                try:
                    data = self.body(MAX_PHOTO)
                except ValueError:
                    return self.send(413, {"error": "photo_size"})
                try:
                    people.set_photo(pid, data)
                except LookupError:
                    return self.send(404, {"error": "not found"})
                except photos.PhotoError as e:
                    return self.send(415, {"error": "photo_size" if str(e) == "too_big" else "photo_type"})
                return self.send(200, {"ok": True})
            if what == "tablet" and method == "POST":
                family.set_hidden(pid, not bool(self.json_body().get("show")))
                return self.send(200, {"ok": True})
            if what in ("remove", "password", "rename", "role") and method == "POST":
                handler = {"remove": api_remove, "password": api_password, "rename": api_rename, "role": api_role}[what]
                try:
                    code, res = handler(pid, self.json_body(), session["user"])
                except LookupError:
                    return self.send(404, {"error": "not found"})
                except (people.Refused, PermissionError) as e:
                    return self.send(403, {"error": "refused_" + str(e)})
                return self.send(code, res)
        self.send(404, {"error": "not found"})

    def phone_test(self, phone_id, lang):
        """A test notification to one phone of the Family page."""
        phone = next((p for p in push.phones() if push.tag(p) == phone_id), None)
        if not phone:
            return self.send(422, {"error": "phone_gone"})
        title, text = TEST_ADMIN.get(lang, TEST_ADMIN["en"])
        message = {"title": title, "body": text.replace("{senior}", settings.senior()), "at": int(time.time())}
        try:
            push.send(phone, message, env("HUB_URL"))
        except push.PushError as e:
            log(f"test alert failed: {e}")
            return self.send(422, {"error": "phone_gone" if e.code == "gone" else "phone_unreachable"})
        log("test alert sent")
        return self.send(200, {"ok": True})

    def login(self):
        wait = S.throttled()
        if wait:
            return self.send(429, {"error": "throttled", "wait": wait})
        body = self.json_body()
        username = str(body.get("username", "")).strip().casefold()
        password = str(body.get("password", ""))
        if not username or not password:
            return self.send(422, {"error": "invalid_auth"})
        account = check_login(username, password)
        if not account:
            S.failed()
            log("failed dashboard login")
            return self.send(401, {"error": "invalid_auth"})
        if not account["admin"]:
            S.failed()
            return self.send(403, {"error": "not_admin"})
        token = S.new_session(account["id"], account["name"])
        log("dashboard login")
        self.send(200, {"user": account["name"]},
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
