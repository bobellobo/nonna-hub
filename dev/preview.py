#!/usr/bin/env python3
"""NonnaHub preview: the real tablet page and admin dashboard with made-up answers.

For working on the interface without a NonnaHub stack (no Docker, Home Assistant, Immich or
Jitsi). Serves client/ at /, admin/web/ at /admin/ and the family's "Send a photo" page at /send/,
exactly as the hub and the admin container do, and answers the same API paths with sample data.
Every state is chosen in the URL:

    /?s=ringing                 a scenario (what the server answers)
    /?s=default&do=emergency    plus an action the preview performs on the page once it is ready
    /admin/?s=fresh#family      same for the dashboard (the hash picks the page)
    /send/?s=empty              same for the "Send a photo" page
    &lang=fr                    the setup language (NONNA_LANG); &name=Maria the senior's name

The list of every state is at /__preview/. Nothing is ever stored and nothing leaves the
machine: test alerts, new passwords and removals answer like the real dashboard without
changing anything. Never used in production; it holds no secrets.

    python dev/preview.py [--port 8770] [--lan]

Binds 127.0.0.1; --lan binds every interface, to try it on a real tablet on the same network.
Stdlib only, Python 3.9+, any OS.
"""

import argparse
import json
import mimetypes
import re
import socket
import struct
import sys
import time
import urllib.parse
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENT = ROOT / "client"
ADMIN_WEB = ROOT / "admin" / "web"
PREVIEW = Path(__file__).resolve().parent / "preview"
sys.path.insert(0, str(ROOT / "admin"))
import family  # noqa: E402  (validation helpers only: slug, passwords, names; no network)
import qr  # noqa: E402

# Same CSP as admin/server.py, so a page change that breaks it shows up here too; only
# frame-ancestors is relaxed to 'self' (and X-Frame-Options left out) so /__preview/frame.html
# can show the dashboard at a phone or tablet size.
ADMIN_CSP = ("default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; "
             "connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'")
ADMIN_FILES = {"": "index.html", "app.js": "app.js", "style.css": "style.css", "favicon.svg": "favicon.svg"}
SEND_FILES = {"": "send/index.html", "send.js": "send/send.js", "send.css": "send/send.css", "style.css": "style.css",
              "favicon.svg": "favicon.svg"}
TABLET_KEY = "preview-not-a-secret"
SAMPLE_CARE, SAMPLE_PHOTOS = "https://care.example.org/", "https://photos.example.org/"
RING_SINCE = "2026-12-04T10:00:00.000000+00:00"

# ---------------------------------------------------------------- sample data
NOTES = {"en": "Luca is coming for lunch on Sunday at noon. Love you!",
         "fr": "Luca vient déjeuner dimanche à midi. On t'embrasse !"}
LONG_NOTES = {
    "en": ("Good morning! The nurse comes at 10 today, then Sophie will drop by with the shopping around 4. "
           "Don't forget your blue pills after lunch. We are all thinking of you, see you on Sunday for the birthday!"),
    "fr": ("Bonjour ! L'infirmière passe à 10 h aujourd'hui, puis Sophie viendra avec les courses vers 16 h. "
           "N'oublie pas tes cachets bleus après le déjeuner. On pense tous à toi, à dimanche pour l'anniversaire !"),
}
ALBUMS = {"en": "Photos for {}", "fr": "Photos pour {}"}


def person(pid, name, username, *, admin=False, owner=False, photo=True, phones=(), on_tablet=True,
           account=True, immich=None):
    return {"id": pid, "entity_id": "person." + pid, "name": name, "username": username if account else None,
            "account": account, "admin": admin, "owner": owner,
            "photo": pid.encode().hex().ljust(32, "0")[:32] if photo else None,
            "phones": [{"entity": "device_tracker." + re.sub(r"[^a-z0-9]+", "_", p.lower()).strip("_"), "name": p}
                       for p in phones],
            "on_tablet": account and on_tablet, "hidden": not on_tablet, "immich": immich}


def sample_people():
    return [
        person("marie", "Marie Rossi", "marie", admin=True, owner=True, phones=["Pixel 8"]),
        person("luca", "Luca Rossi", "luca", phones=["iPhone de Luca", "Old Galaxy S9"],
               immich={"id": "im-luca", "email": "luca@example.com", "in_album": True}),
        person("sophie", "Sophie Martin", "sophie", immich={"id": "im-sophie", "email": "sophie@example.com", "in_album": True}),
        person("paul", "Paul", "paul", photo=False, phones=["Moto G"], immich={"id": "im-paul", "email": "paul@example.com", "in_album": False}),
        person("jean", "Jean Bernard", "jean", photo=False, on_tablet=False, phones=["Jean's tablet"]),
        person("guest", "Visitor", "", photo=False, account=False),
    ]


MANY = ["Marie", "Luca", "Sophie", "Paul", "Emma", "Hugo", "Chiara", "Léonard Delacroix-Fontaine"]

# Tablet scenarios: what /config.json and /api/* answer. Unset keys take DEFAULT_TABLET's.
DEFAULT_TABLET = {"note": "default", "contacts": "family", "ringing": False, "api": "ok", "emergency": 200,
                  "album": 42, "slides": "family", "meet": True, "photos": True, "jitsi": "ok", "cache": None,
                  "show_call": True, "note_size": "normal", "tablet_lang": ""}
TABLET = {
    "default": {},
    "nonote": {"note": ""},
    "stalenote": {"note": "", "cache": "old"},
    "longnote": {"note": "long"},
    "nocontacts": {"contacts": "none"},
    "nofaces": {"contacts": "nofaces"},
    "manycontacts": {"contacts": "many"},
    "ringing": {"ringing": True},
    "offline": {"api": "down", "cache": "note"},
    "unpaired": {"api": "unpaired"},
    "alertfail": {"emergency": 500},
    "emptyalbum": {"album": 0, "slides": "none"},
    "immichonly": {"slides": "none"},
    "slideserror": {"slides": "error", "immich_url": False},
    "nomeet": {"meet": False},
    "noservices": {"meet": False, "photos": False},
    "callfail": {"jitsi": "missing"},
    "callslow": {"jitsi": "slow"},
    "callalone": {"jitsi": "alone"},
    "largenote": {"note_size": "large", "note": "long"},
    "largestnote": {"note_size": "larger", "note": "long"},
    "nocallbutton": {"show_call": False},
    "frtablet": {"tablet_lang": "fr"},
}

# Dashboard scenarios.
DEFAULT_ADMIN = {"session": True, "people": "family", "immich": "up", "tablet_ago": 35, "ha_token": "ok",
                 "immich_key": "ok", "photos": True, "meet": True, "ringing": False, "note": True, "link": True,
                 "ring_minutes": 3, "tailscale": False}
ADMIN = {
    "default": {},
    "login": {"session": False},
    "fresh": {"people": "owner", "tablet_ago": None, "note": False},
    "immichdown": {"immich": "down"},
    "tabletoff": {"tablet_ago": 3 * 3600 + 600},
    "tokens": {"ha_token": "missing", "immich_key": "refused"},
    "nophotos": {"photos": False, "meet": False},
    "ringing": {"ringing": True},
    "nolink": {"link": False},
    "oldha": {"ring_minutes": None},
    "tailscale": {"tailscale": True},
}

DEFAULT_SEND = {"session": True, "photos": True, "list": "family", "upload": "ok"}
SEND = {
    "default": {},
    "login": {"session": False},
    "empty": {"list": "none"},
    "off": {"photos": False},
    "full": {"upload": "disk_full"},
    "offline": {"upload": "offline"},
}
SEND_PHOTOS = [("s1", "Marie Rossi", 600, True), ("s2", "Luca", 5400, False), ("s3", "Sophie", 86400 * 2, False),
               ("s4", "Marie Rossi", 86400 * 6, True), ("s5", "Luca", 86400 * 9, False)]

SCENARIO_HELP = {
    "tablet": {
        "default": "Family note, four people to call (three with a photo), 42 photos",
        "nonote": "No family note (fresh tablet, nothing cached)",
        "stalenote": "Note removed in the dashboard, an old note cached on the tablet (replaced by the default text once the hub answers)",
        "longnote": "A note near the 255-character limit",
        "nocontacts": "Nobody ticked: Video call calls everyone at once",
        "nofaces": "People to call, none with a photo",
        "manycontacts": "Eight people to call, one with a long name",
        "ringing": "The family is ringing the tablet",
        "offline": "Home Assistant down (502): last note cached",
        "unpaired": "Tablet not paired (no key cookie): every call answers 401",
        "alertfail": "The emergency alert fails (500)",
        "emptyalbum": "No photos at all: none sent from /send/, and the Immich album is empty",
        "immichonly": "No photos sent from /send/ yet: the Immich slideshow is shown (an install before the change)",
        "slideserror": "The family's photos can't be fetched and there is no Immich slideshow",
        "nomeet": "Video calls not set up",
        "noservices": "Neither video calls nor photos set up",
        "callfail": "Jitsi can't be reached (its script fails to load)",
        "callslow": "The call never connects",
        "callalone": "The call connects but nobody joins (the no-answer line after a minute)",
        "largenote": "Dashboard setting: family note in large text (a long note)",
        "largestnote": "Dashboard setting: family note in very large text, two lines (a long note)",
        "nocallbutton": "Dashboard setting: Video call button hidden (ringing still works)",
        "frtablet": "Dashboard setting: tablet in French, whatever the setup language",
    },
    "admin": {
        "default": "Logged in, sample family, everything up",
        "login": "Not logged in. Try user mfa (two-factor), password wrong, user user (not an admin), user throttle",
        "fresh": "Just installed: only the owner, tablet never seen, no note",
        "immichdown": "Immich does not answer",
        "tabletoff": "Tablet last seen three hours ago",
        "tokens": "No Home Assistant token, Immich key refused",
        "nophotos": "Photos and video calls turned off",
        "ringing": "The tablet is ringing",
        "nolink": "No start link (hub address unknown)",
        "oldha": "Home Assistant without the ring-duration setting (package not reloaded yet)",
        "tailscale": "Tailscale mode: adding a family member asks for a Tailscale invitation link",
    },
    "send": {
        "default": "Logged in as Marie Rossi, five recent photos (two hers, with Delete)",
        "login": "Not logged in. Same test users as the dashboard (mfa, password wrong, throttle); any other logs in",
        "empty": "No photos yet",
        "off": "Photos are turned off (ENABLE_PHOTOS=0)",
        "full": "Every upload is refused: the server is full",
        "offline": "Every upload fails as if the phone had no connection",
    },
}

# What the preview can do on the page once it is ready (dev/preview/*-auto.js): ?do=NAME.
ACTIONS = {
    "tablet": {
        "picker": "Press Video call (the call picker, or the call itself with nobody ticked)",
        "call": "Video call to the first person (placeholder frame)",
        "call-everyone": "Video call to everyone",
        "note": "Press Read more on the family note (with s=longnote)",
        "photos": "Press Photos (the family's photos with Home; the Immich slideshow; or No photos yet)",
        "emergency": "Press Emergency (the confirmation)",
        "emergency-send": "Press Emergency, then Yes (sent, or failed with s=alertfail / offline / unpaired)",
    },
    "admin": {
        "add": "Family: open the add form",
        "add-errors": "Family: submit the add form with mistakes",
        "added": "Family: add someone (the message to send them)",
        "password": "Family: open New password for Luca",
        "password-done": "Family: set Luca's new password",
        "remove": "Family: open Remove for Luca",
        "removed": "Family: remove Luca with his photo account",
        "test": "Family: send a test to every phone (one fails)",
        "pair": "Tablet: show the start link and QR code",
        "login-mfa": "Login: an account with two-factor",
        "login-error": "Login: wrong password",
    },
}


def scenario(table, default, name):
    out = dict(default)
    out.update(table.get(name, {}))
    return out


def contacts_for(kind):
    if kind == "none":
        return []
    if kind == "many":
        return [{"id": f"p{i}", "entity_id": f"person.p{i}", "name": n,
                 "photo": f"api/contacts/p{i}/photo" if i % 3 else None} for i, n in enumerate(MANY)]
    out = []
    for p in sample_people():
        if p["on_tablet"]:
            photo = f"api/contacts/{p['id']}/photo" if p["photo"] and kind != "nofaces" else None
            out.append({"id": p["id"], "entity_id": p["entity_id"], "name": p["name"], "photo": photo})
    return out


# A made-up portrait, as a PNG like the real (JPEG) photos: a coloured background and a light
# head-and-shoulders silhouette. Drawn with the stdlib and kept, one per person.
COLOURS = [(201, 111, 83), (95, 143, 122), (106, 127, 181), (181, 138, 60), (138, 95, 168), (63, 143, 160),
           (168, 95, 111), (122, 143, 63)]
_avatars = {}


def avatar(pid, size=192):
    if pid in _avatars:
        return _avatars[pid]
    bg = COLOURS[sum(map(ord, pid)) % len(COLOURS)]
    skin = (243, 227, 211)
    rows = []
    for y in range(size):
        row = bytearray([0])  # PNG filter: none
        for x in range(size):
            u, v = x / size, y / size
            head = (u - .5) ** 2 + (v - .41) ** 2 < .195 ** 2
            body = v > .66 and ((u - .5) / .36) ** 2 + ((v - 1.0) / .34) ** 2 < 1
            shade = 1 - .35 * (u + v) / 2  # a soft diagonal gradient
            row += bytes(skin) if head or body else bytes(int(c * shade) for c in bg)
        rows.append(bytes(row))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    png = (bytes([137, 80, 78, 71, 13, 10, 26, 10]) + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(b"".join(rows), 6)) + chunk(b"IEND", b""))
    _avatars[pid] = png
    return png


# Made-up family photos for the slideshow: a sky, a sun and hills, in a few colours and shapes.
SLIDES = [("Marie Rossi", 600, 1920, 1440), ("Luca", 5400, 1440, 1920), ("Sophie", 86400 * 2, 1920, 1280),
          ("", 86400 * 6, 1920, 1440)]
_scenes = {}


def scene(n, w, h):
    if (n, w, h) in _scenes:
        return _scenes[(n, w, h)]
    skies = [((120, 170, 230), (235, 220, 200)), ((250, 160, 110), (255, 225, 170)), ((60, 80, 150), (190, 150, 200)),
             ((150, 200, 220), (240, 240, 230))]
    top, low = skies[n % len(skies)]
    hill = COLOURS[(n * 3) % len(COLOURS)]
    sun = (.25 + .5 * ((n * 37) % 10) / 10, .3)
    rows = []
    for y in range(h):
        v = y / h
        sky = bytes(int(a + (b - a) * v) for a, b in zip(top, low))
        row = bytearray([0])
        for x in range(w):
            u = x / w
            ground = v > .62 + .08 * __import__("math").sin(u * 6 + n)
            if ground:
                row += bytes(int(c * (1.1 - .4 * v)) for c in hill)
            elif ((u - sun[0]) * w / h) ** 2 + (v - sun[1]) ** 2 < .012:
                row += b"\xff\xf0\xb4"
            else:
                row += sky
        rows.append(bytes(row))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    png = (bytes([137, 80, 78, 71, 13, 10, 26, 10]) + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(b"".join(rows), 6)) + chunk(b"IEND", b""))
    _scenes[(n, w, h)] = png
    return png


# ---------------------------------------------------------------- tablet API
def tablet_api(h, method, path, sc, lang):
    if sc["api"] == "unpaired":
        return h.json(401, {"error": "unpaired"})
    if sc["api"] == "down":
        return h.send(502, b"", "text/plain")
    if path == "/api/note" and method == "GET":
        note = {"default": NOTES[lang], "long": LONG_NOTES[lang], "": ""}[sc["note"]]
        return h.json(200, {"entity_id": "input_text.nonna_latest_note", "state": note, "attributes": {}})
    if path == "/api/incoming" and method == "GET":
        return h.json(200, {"entity_id": "input_boolean.nonnahub_incoming_call",
                            "state": "on" if sc["ringing"] else "off", "last_changed": RING_SINCE})
    if path == "/api/slides" and method == "GET":
        if sc["slides"] == "error":
            return h.send(502, b"", "text/plain")
        now = int(time.time())
        return h.json(200, {"photos": [] if sc["slides"] == "none" else [
            {"id": f"slide{i}", "name": n, "at": now - a, "w": w, "h": hh}
            for i, (n, a, w, hh) in enumerate(SLIDES)]})
    m = re.fullmatch(r"/api/slides/slide(\d+)\.jpg", path)
    if m and method == "GET" and int(m.group(1)) < len(SLIDES):
        _, _, w, hh = SLIDES[int(m.group(1))]
        return h.send(200, scene(int(m.group(1)), w // 4, hh // 4), "image/png")
    if path == "/api/photos" and method == "GET":
        return h.json(200, [{"timeBucket": "2026-11-01T00:00:00.000Z", "count": sc["album"]}] if sc["album"] else [])
    if path == "/api/contacts" and method == "GET":
        return h.json(200, contacts_for(sc["contacts"]))
    m = re.fullmatch(r"/api/contacts/([\w-]+)/photo", path)
    if m and method == "GET":
        return h.send(200, avatar(m.group(1)), "image/png")
    if path == "/api/hello" and method == "POST":
        return h.send(204, b"", "text/plain")
    if path == "/api/settings" and method == "GET":
        return h.json(200, {"seniorName": "", "lang": sc["tablet_lang"], "showCall": sc["show_call"],
                            "showPhotos": True, "noteSize": sc["note_size"]})
    if path == "/api/emergency" and method == "POST":
        time.sleep(0.8)  # long enough to see "Sending…"
        return h.send(sc["emergency"], b"", "text/plain")
    if path == "/api/call-started" and method == "POST":
        return h.send(200, b"", "text/plain")
    return h.json(404, {"error": "not found"})


# ---------------------------------------------------------------- dashboard API
def admin_people(sc):
    people = sample_people()
    if sc["people"] == "owner":
        people = people[:1]
    if not sc["photos"] or sc["immich"] == "down":
        for p in people:
            p["immich"] = None
    if not sc["photos"]:
        for p in people:
            p.pop("immich")
    return people


def loose_phones(sc):
    return [] if sc["people"] == "owner" else [{"entity": "device_tracker.galaxy_tab_a", "name": "Galaxy Tab A"}]


def album_name(lang, senior):
    return ALBUMS[lang].format(senior)


def admin_status(sc, lang):
    services = [{"name": "hub", "ok": True, "code": 200, "ms": 3},
                {"name": "homeassistant", "ok": True, "code": 200, "ms": 14}]
    if sc["photos"]:
        down = sc["immich"] == "down"
        services += [{"name": "photos", "ok": not down, "code": None if down else 200, "ms": 4001 if down else 9},
                     {"name": "slideshow", "ok": True, "code": 200, "ms": 21}]
    if sc["meet"]:
        services.append({"name": "meet", "ok": True, "code": 200, "ms": 6})
    if sc["ha_token"] == "missing":
        ha = {"token": "missing"}
    else:
        people = admin_people(sc)
        ha = {"token": "ok", "version": "2026.11.3", "note": NOTES[lang] if sc["note"] else "",
              "ringing": "on" if sc["ringing"] else "off", "people": len(people),
              "phones": sum(len(p["phones"]) for p in people) + len(loose_phones(sc)),
              "on_tablet": sum(1 for p in people if p["on_tablet"]),
              "with_photo": sum(1 for p in people if p["on_tablet"] and p["photo"])}
    if not sc["photos"]:
        photos = {"enabled": False}
    elif sc["immich_key"] != "ok":
        photos = {"enabled": True, "key": sc["immich_key"]}
    elif sc["immich"] == "down":
        photos = {"enabled": True, "key": "ok"}  # what the real dashboard gets: no version, no count
    else:
        photos = {"enabled": True, "key": "ok", "version": "v3.4.2",
                  "album_photos": 0 if sc["people"] == "owner" else 42}
    ago = sc["tablet_ago"]
    return {"services": services, "ha": ha, "photos": photos,
            "tablet": {"last_seen": time.time() - ago if ago is not None else None, "ago": ago}}


def admin_family(sc, lang, senior):
    out = {"people": admin_people(sc), "loose_phones": loose_phones(sc), "photos": {"enabled": sc["photos"]}}
    if sc["photos"]:
        if sc["immich"] == "down":
            out["photos"] = {"enabled": True, "reachable": False}
        else:
            users = [] if sc["people"] == "owner" else [
                {"id": "im-luca", "name": "Luca Rossi", "email": "luca@example.com", "in_album": True},
                {"id": "im-sophie", "name": "Sophie Martin", "email": "sophie@example.com", "in_album": True},
                {"id": "im-paul", "name": "Paul", "email": "paul@example.com", "in_album": False},
                {"id": "im-giulia", "name": "Giulia", "email": "giulia@example.com", "in_album": True}]
            out["photos"] = {"enabled": True, "reachable": True, "album": album_name(lang, senior),
                             "album_ok": True, "users": users}
    return out


def find_person(sc, pid):
    for p in admin_people(sc):
        if p["id"] == pid:
            return p
    return None


def admin_api(h, method, rest, sc, lang, senior):
    origin = h.origin()
    care, photos_url = SAMPLE_CARE, SAMPLE_PHOTOS  # what a public-mode install would show
    if method != "GET" and h.headers.get("X-NonnaHub") != "1":
        return h.json(404, {"error": "not found"})
    logged_out = h.cookies().get("pv_out") == "1"
    if rest == "session" and method == "GET":
        user = "Marie Rossi" if sc["session"] and not logged_out else None
        return h.json(200, {"user": user, "lang": lang, "senior": senior, "photos": sc["photos"],
                            "meet": sc["meet"], "hub": origin + "/", "care": care, "tailscale": sc["tailscale"]})
    if rest == "login" and method == "POST":
        b = h.body_json()
        user, password, code = str(b.get("username", "")).strip().casefold(), str(b.get("password", "")), b.get("code")
        time.sleep(0.4)
        if not user or not password or password == "wrong":
            return h.json(401, {"error": "invalid_auth"})
        if user == "mfa" and not code:
            return h.json(401, {"error": "mfa_required"})
        if user == "mfa" and code != "123456":
            return h.json(401, {"error": "invalid_code"})
        if user == "user":
            return h.json(403, {"error": "not_admin"})
        if user == "throttle":
            return h.json(429, {"error": "throttled", "wait": 30})
        return h.json(200, {"user": "Marie Rossi"}, {"Set-Cookie": "pv_out=; Path=/admin; Max-Age=0"})
    if rest == "logout" and method == "POST":
        return h.json(200, {"ok": True}, {"Set-Cookie": "pv_out=1; Path=/admin"})
    if rest == "health" and method == "GET":
        return h.json(200, {"ha": "ok", "photos": "ok" if sc["photos"] else "off", "ha_token": "preview",
                            "immich_key": "preview", "album": "preview"})
    if sc["ha_token"] == "missing" and rest not in ("status",):
        return h.json(503, {"error": "ha_token_missing"})

    if rest == "status" and method == "GET":
        time.sleep(0.3)
        return h.json(200, admin_status(sc, lang))
    if rest == "family" and method == "GET":
        return h.json(200, admin_family(sc, lang, senior))
    if rest == "family/suggest" and method == "POST":
        return h.json(200, {"username": family.slug(str(h.body_json().get("name", ""))),
                            "password": family.readable_password()})
    if rest == "family/check" and method == "POST":
        b = h.body_json()
        field, value = b.get("field"), str(b.get("value", "")).strip()
        if field == "username":
            value = value.casefold()
            if not family.is_username(value):
                return h.json(200, {"state": "bad", "code": "username_invalid"})
            taken = {p["username"] for p in sample_people() if p["username"]}
            return h.json(200, {"state": "bad", "code": "username_taken"} if value in taken else {"state": "ok"})
        if field == "email":
            if not family.EMAIL_RE.match(value.lower()):
                return h.json(200, {"state": "bad", "code": "email_invalid"})
            taken = {"luca@example.com", "sophie@example.com", "paul@example.com", "marie@example.com"}
            return h.json(200, {"state": "bad", "code": "email_taken"} if value.lower() in taken else {"state": "ok"})
        return h.json(200, {"state": "ok"})
    if rest == "family" and method == "POST":
        b = h.body_json()
        name = str(b.get("name", "")).strip()
        username = str(b.get("username", "")).strip().casefold() or family.slug(name)
        email = str(b.get("email", "")).strip().lower()
        password = str(b.get("password", "")) or family.readable_password()
        errors = {}
        if not family.is_name(name):
            errors["name"] = "name_invalid"
        if not family.is_username(username):
            errors["username"] = "username_invalid"
        elif username in {p["username"] for p in sample_people() if p["username"]}:
            errors["username"] = "username_taken"
        if len(password) < 8 or " " in password:
            errors["password"] = "password_invalid"
        if sc["photos"]:
            if not family.EMAIL_RE.match(email):
                errors["email"] = "email_invalid"
            elif sc["immich"] == "down":
                errors[""] = "photos_down"
            elif email in {"luca@example.com", "sophie@example.com", "paul@example.com"}:
                errors["email"] = "email_taken"
        time.sleep(0.8)
        if errors:
            return h.json(422, {"errors": errors})
        out = {"name": name, "username": username, "password": password, "person": True, "care": care,
               "senior": senior}
        if sc["photos"]:
            out.update(email=email, photos=photos_url, album=album_name(lang, senior), immich=True, immich_detail="")
        return h.json(200, out)
    if rest == "family/share-album" and method == "POST":
        return h.json(503, {"error": "photos_down"}) if sc["immich"] == "down" else h.json(200, {"shared": 1})
    if rest == "family/order" and method == "POST":
        return h.json(200, {"ok": True})
    if rest == "family/phone-test" and method == "POST":
        entity = str(h.body_json().get("entity", ""))
        time.sleep(0.7)
        if not re.fullmatch(r"device_tracker\.[a-z0-9_]+", entity) or entity == "device_tracker.old_galaxy_s9":
            return h.json(422, {"error": "phone_unknown"})
        return h.json(200, {"ok": True})
    if rest == "tablet" and method == "GET":
        link = f"{origin}/?key={TABLET_KEY}" if sc["link"] else ""
        return h.json(200, {"link": link, "note": NOTES[lang] if sc["note"] else "",
                            "ringing": "on" if sc["ringing"] else "off", "note_max": family.NOTE_MAX,
                            "ago": sc["tablet_ago"], "ring_minutes": sc["ring_minutes"] or 3})
    if rest == "tablet/qr.svg" and method == "GET":
        if not sc["link"]:
            return h.json(404, {"error": "no_link"})
        return h.send(200, qr.svg(f"{origin}/?key={TABLET_KEY}").encode(), "image/svg+xml",
                      {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
    if rest == "tablet/note" and method == "POST":
        note = " ".join(str(h.body_json().get("note", "")).split())
        if len(note) > family.NOTE_MAX:
            return h.json(422, {"error": "note_long"})
        return h.json(200, {"note": note})
    if rest == "tablet/ring" and method == "POST":
        return h.json(200, {"ringing": "on" if h.body_json().get("on") else "off"})
    if rest == "settings" and method in ("GET", "POST"):
        values = {"senior_name": "", "tablet_lang": "", "show_call": True, "show_photos": True, "note_size": "normal"}
        minutes = sc["ring_minutes"] if sc["meet"] else None
        if method == "POST":  # checked like admin/settings.py, then answered as saved (nothing is stored)
            b = h.body_json()
            name = " ".join(str(b.get("senior_name") or "").split())
            if name and not family.is_name(name):
                return h.json(422, {"errors": {"senior_name": "name_invalid"}})
            if b.get("note_size", "normal") not in ("normal", "large", "larger") or \
                    b.get("tablet_lang", "") not in ("", "en", "fr"):
                return h.json(422, {"errors": {"": "invalid"}})
            if "ring_minutes" in b and not (isinstance(b["ring_minutes"], int) and 1 <= b["ring_minutes"] <= 10):
                return h.json(422, {"errors": {"ring_minutes": "invalid"}})
            values.update(senior_name=name, tablet_lang=b.get("tablet_lang", ""), note_size=b.get("note_size", "normal"))
            for k in ("show_call", "show_photos"):
                if k in b:
                    values[k] = bool(b[k])
            minutes = b.get("ring_minutes", minutes)
        return h.json(200, {"values": values, "setup": {"senior_name": senior, "lang": lang},
                            "meet": sc["meet"], "photos": sc["photos"], "ring_max": 10, "ring_minutes": minutes,
                            "senior": values["senior_name"] or senior})

    parts = rest.split("/")
    if len(parts) == 3 and parts[0] == "family":
        pid, what = parts[1], parts[2]
        p = find_person(sc, pid)
        if what == "photo" and method == "GET":
            return h.send(200, avatar(pid), "image/png") if p and p["photo"] else h.json(404, {"error": "no photo"})
        if p is None:
            return h.json(404, {"error": "not found"})
        if what == "photo" and method == "PUT":
            time.sleep(0.6)
            return h.json(200, {"ok": True})
        if what == "tablet" and method == "POST":
            return h.json(200, {"ok": True})
        if what == "password" and method == "POST":
            if p["admin"]:
                return h.json(403, {"error": "password_admin"})
            password = str(h.body_json().get("password", "")) or family.readable_password()
            if len(password) < 8 or " " in password:
                return h.json(422, {"error": "password_invalid"})
            time.sleep(0.6)
            out = {"name": p["name"], "username": p["username"], "password": password, "care": care, "senior": senior}
            if p.get("immich"):
                out.update(email=p["immich"]["email"], photos=photos_url, album=album_name(lang, senior), immich=True)
            return h.json(200, out)
        if what == "rename" and method == "POST":
            name = " ".join(str(h.body_json().get("name", "")).split())
            if not family.is_name(name):
                return h.json(422, {"error": "name_invalid"})
            time.sleep(0.6)
            immich = None
            if sc["photos"] and p.get("immich"):
                immich = False if sc["immich"] == "down" else True
            return h.json(200, {"name": name, "immich": immich})
        if what == "immich" and method == "POST":
            if sc["immich"] == "down":
                return h.json(503, {"error": "photos_down"})
            time.sleep(0.4)
            return h.json(200, {"ok": True})
        if what == "remove" and method == "POST":
            if p["admin"]:
                return h.json(403, {"error": "remove_admin"})
            time.sleep(0.6)
            asked = bool(h.body_json().get("immich")) and sc["photos"]
            immich = None
            if asked:
                immich = False if sc["immich"] == "down" else (True if p.get("immich") else None)
            return h.json(200, {"phones": len(p["phones"]), "immich": immich})
    return h.json(404, {"error": "not found"})


def send_api(h, method, rest, sc, lang, senior):
    """The family's "Send a photo" page (admin/server.py send_page): sample photos, nothing stored."""
    if method != "GET" and h.headers.get("X-NonnaHub") != "1":
        return h.json(404, {"error": "not found"})
    log = h.cookies().get("pv_slog")  # "in" / "out": logged in or out from the page (like the dashboard's pv_out)
    logged_in = log == "in" or (sc["session"] and log != "out")
    if rest == "session" and method == "GET":
        return h.json(200, {"user": "Marie Rossi" if logged_in else None, "lang": lang, "senior": senior,
                            "photos": sc["photos"]})
    if rest == "login" and method == "POST":
        b = h.body_json()
        user, password, code = str(b.get("username", "")).strip().casefold(), str(b.get("password", "")), b.get("code")
        time.sleep(0.4)
        if not user or not password or password == "wrong":
            return h.json(401, {"error": "invalid_auth"})
        if user == "mfa" and code != "123456":
            return h.json(401, {"error": "invalid_code" if code else "mfa_required"})
        if user == "throttle":
            return h.json(429, {"error": "throttled", "wait": 30})
        return h.json(200, {"user": "Marie Rossi"}, {"Set-Cookie": "pv_slog=in; Path=/send"})
    if rest == "logout" and method == "POST":
        return h.json(200, {"ok": True}, {"Set-Cookie": "pv_slog=out; Path=/send"})
    if not logged_in:
        return h.json(401, {"error": "login"})
    if not sc["photos"]:
        return h.json(403, {"error": "photos_off"})
    if rest == "photos" and method == "GET":
        items = [] if sc["list"] == "none" else SEND_PHOTOS
        now = int(time.time())
        return h.json(200, [{"id": i, "name": n, "at": now - a, "mine": m} for i, n, a, m in items])
    if rest == "photos" and method == "POST":
        time.sleep(0.6)
        if sc["upload"] == "offline":
            h.close_connection = True
            return h.send(502, b"", "text/plain")
        if sc["upload"] != "ok":
            return h.json(413, {"error": sc["upload"]})
        return h.json(200, {"id": "preview"})
    parts = rest.split("/")
    if len(parts) == 3 and parts[0] == "photos":
        if parts[2] == "thumb" and method == "GET":
            return h.send(200, avatar("photo-" + parts[1], 160), "image/png")
        if parts[2] == "delete" and method == "POST":
            return h.json(200, {"ok": True})
    return h.json(404, {"error": "not found"})


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "NonnaHub-preview"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if not self.path.startswith(("/api/hello", "/api/incoming")):  # polled: too chatty
            sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def send(self, code, body=b"", ctype="application/json", headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def json(self, code, data, headers=None):
        self.send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json", headers)

    def origin(self):
        return "http://" + (self.headers.get("Host") or "127.0.0.1")

    def cookies(self):
        out = {}
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k:
                out[k] = urllib.parse.unquote(v)
        return out

    def body_json(self):
        try:
            data = json.loads(self._body or b"{}")
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def state(self, cookie):
        """The scenario, language and name chosen when the page was loaded (kept in a cookie)."""
        q = urllib.parse.parse_qs(self.cookies().get(cookie, ""))
        lang = (q.get("lang") or ["en"])[0]
        return (q.get("s") or ["default"])[0], lang if lang in ("en", "fr") else "en", (q.get("name") or ["Nonna"])[0]

    def page(self, path, cookie, cookie_path, inject_head, inject_body, headers=None):
        """An HTML page from the repo, with the preview's helper scripts added. Loading it saves
        the URL's s / lang / name for the API calls that follow."""
        query = urllib.parse.urlsplit(self.path).query
        q = urllib.parse.parse_qs(query)
        keep = urllib.parse.urlencode({k: q[k][0] for k in ("s", "lang", "name") if k in q})
        html = path.read_text(encoding="utf-8")
        html = html.replace("<head>", "<head>\n" + inject_head, 1).replace("</body>", inject_body + "\n</body>", 1)
        h = {"Set-Cookie": f"{cookie}={urllib.parse.quote(keep)}; Path={cookie_path}; SameSite=Lax"}
        h.update(headers or {})
        self.send(200, html.encode(), "text/html; charset=utf-8", h)

    def file(self, path, headers=None):
        if not path.is_file():
            return self.json(404, {"error": "not found"})
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "image/svg+xml"):
            ctype += "; charset=utf-8"
        self.send(200, path.read_bytes(), ctype, headers)

    def do_HEAD(self):
        self.route("GET")

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_PUT(self):
        self.route("PUT")

    def route(self, method):
        n = int(self.headers.get("Content-Length") or 0)
        self._body = self.rfile.read(n) if n else b""
        path = urllib.parse.urlsplit(self.path).path
        try:
            if path == "/__preview/states.json":
                return self.json(200, {"help": SCENARIO_HELP, "actions": ACTIONS})
            if path in ("/__preview", "/__preview/"):
                return self.file(PREVIEW / "index.html")
            if path.startswith("/__preview/"):
                name = path[len("/__preview/"):]
                return self.file(PREVIEW / name) if re.fullmatch(r"[\w-]+\.(html|js|css)", name) else self.json(404, {})
            if path.startswith("/admin"):
                return self.admin(method, path)
            if path == "/send" or path.startswith("/send/"):
                return self.send_page(method, path)
            s, lang, name = self.state("pv_t")
            sc = scenario(TABLET, DEFAULT_TABLET, s)
            if path in ("/", "/index.html"):
                return self.page(CLIENT / "index.html", "pv_t", "/",
                                 '  <script src="/__preview/tablet-pre.js"></script>',
                                 '  <script src="/__preview/tablet-auto.js"></script>')
            if path == "/config.json":
                o = self.origin()
                return self.json(200, {"lang": lang, "seniorName": name,
                                       "meetUrl": f"{o}/NonnaHub" if sc["meet"] else "",
                                       "photosUrl": f"{o}/__preview/slideshow.html"
                                       if sc["photos"] and sc.get("immich_url", True) else "",
                                       "ownPhotos": "1" if sc["photos"] else "0",
                                       "cookieDomain": "", "careUrl": "https://nonna.example.ts.net:9444"})
            if path == "/external_api.js":  # Jitsi's IFrame API, faked: see dev/preview/external_api.js
                if sc["jitsi"] == "missing":
                    return self.json(404, {"error": "not found"})
                js = (PREVIEW / "external_api.js").read_text(encoding="utf-8")
                js = js.replace("__JOIN_MS__", "-1" if sc["jitsi"] == "slow" else "1500")
                js = js.replace("__PEER_MS__", "-1" if sc["jitsi"] == "alone" else "3000")
                return self.send(200, js.encode(), "text/javascript; charset=utf-8")
            if path.startswith("/api/"):
                return tablet_api(self, method, path, sc, lang)
            name_ = path.lstrip("/")
            if re.fullmatch(r"[\w-]+\.(js|css|wav|png|svg|ico)", name_):
                return self.file(CLIENT / name_)
            self.json(404, {"error": "not found"})
        except (BrokenPipeError, ConnectionResetError):
            pass

    def admin(self, method, path):
        if path == "/admin":
            return self.send(308, b"", "text/plain", {"Location": "/admin/"})
        rest = path[len("/admin/"):]
        s, lang, name = self.state("pv_a")
        sc = scenario(ADMIN, DEFAULT_ADMIN, s)
        if method == "GET" and rest == "":
            return self.page(ADMIN_WEB / "index.html", "pv_a", "/admin", "",
                             '  <script src="/__preview/admin-auto.js"></script>',
                             {"Content-Security-Policy": ADMIN_CSP})
        if method == "GET" and rest in ADMIN_FILES:
            return self.file(ADMIN_WEB / ADMIN_FILES[rest], {"Content-Security-Policy": ADMIN_CSP})
        if rest.startswith("api/"):
            return admin_api(self, method, rest[4:], sc, lang, name)
        self.json(404, {"error": "not found"})


    def send_page(self, method, path):
        if path == "/send":
            return self.send(308, b"", "text/plain", {"Location": "/send/"})
        rest = path[len("/send/"):]
        s, lang, name = self.state("pv_s")
        sc = scenario(SEND, DEFAULT_SEND, s)
        if method == "GET" and rest == "":
            return self.page(ADMIN_WEB / SEND_FILES[""], "pv_s", "/send", "", "",
                             {"Content-Security-Policy": ADMIN_CSP})
        if method == "GET" and rest in SEND_FILES:
            return self.file(ADMIN_WEB / SEND_FILES[rest], {"Content-Security-Policy": ADMIN_CSP})
        if rest.startswith("api/"):
            return send_api(self, method, rest[4:], sc, lang, name)
        self.json(404, {"error": "not found"})


def lan_address():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # no packet is sent: only picks the outgoing interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def main():
    ap = argparse.ArgumentParser(description="NonnaHub preview: the tablet page and dashboard with sample data.")
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--lan", action="store_true", help="listen on every interface, to open it from a tablet")
    a = ap.parse_args()
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    server = ThreadingHTTPServer((host, a.port), Handler)
    server.daemon_threads = True
    shown = lan_address() if a.lan else "127.0.0.1"
    print(f"NonnaHub preview (sample data, nothing is changed)\n"
          f"  every state: http://{shown}:{a.port}/__preview/\n"
          f"  tablet:      http://{shown}:{a.port}/\n"
          f"  dashboard:   http://{shown}:{a.port}/admin/\n"
          f"  send photos: http://{shown}:{a.port}/send/\n"
          f"Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
