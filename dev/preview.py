#!/usr/bin/env python3
"""NonnaHub preview: the real tablet page and admin dashboard with made-up answers.

For working on the interface without a NonnaHub stack (no Docker or Jitsi). Serves client/ at /, admin/web/ at /admin/ and the family's app at /family/,
exactly as the hub and the admin container do, and answers the same API paths with sample data.
Every state is chosen in the URL:

    /?s=ringing                 a scenario (what the server answers)
    /?s=default&do=photos       plus an action the preview performs on the page once it is ready
    /admin/?s=fresh#family      same for the dashboard (the hash picks the page)
    /family/?s=login            same for the family's app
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
import photos  # noqa: E402  (page_of and NOTE_MAX only)
import qr  # noqa: E402
import settings  # noqa: E402  (the allowed choices only)
import tablet  # noqa: E402  (NOTE_MAX only)

# Same CSP as admin/server.py, so a page change that breaks it shows up here too; only
# frame-ancestors is relaxed to 'self' (and X-Frame-Options left out) so /__preview/frame.html
# can show the dashboard at a phone or tablet size.
ADMIN_CSP = ("default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; "
             "connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'")
ADMIN_FILES = {"": "index.html", "app.js": "app.js", "theme.js": "theme.js", "photogrid.js": "photogrid.js", "style.css": "style.css", "favicon.svg": "favicon.svg"}
FAMILY_FILES = {"": "family/index.html", "style.css": "style.css", "theme.js": "theme.js", "photogrid.js": "photogrid.js", "favicon.svg": "favicon.svg",
                **{n: "family/" + n for n in ("family.js", "photos.js", "family.css", "sw.js", "manifest.webmanifest", "icon-192.png",
                                              "icon-512.png", "apple-touch-icon.png", "badge.png")}}
TABLET_KEY = "preview-not-a-secret"

# ---------------------------------------------------------------- sample data
NOTES = {"en": "Luca is coming for lunch on Sunday at noon. Love you!",
         "fr": "Luca vient déjeuner dimanche à midi. On t'embrasse !"}
LONG_NOTES = {
    "en": ("Good morning! The nurse comes at 10 today, then Sophie will drop by with the shopping around 4. "
           "Don't forget your blue pills after lunch. We are all thinking of you, see you on Sunday for the birthday!"),
    "fr": ("Bonjour ! L'infirmière passe à 10 h aujourd'hui, puis Sophie viendra avec les courses vers 16 h. "
           "N'oublie pas tes cachets bleus après le déjeuner. On pense tous à toi, à dimanche pour l'anniversaire !"),
}


PHOTO_NOTES = {"en": "The whole family at the lake, last summer", "fr": "Toute la famille au lac, l'été dernier"}  # on the first photo


def person(pid, name, username, *, admin=False, you=False, photo=True, phones=(), on_tablet=True):
    return {"id": pid, "name": name, "username": username, "admin": admin, "you": you,
            "photo": pid.encode().hex().ljust(12, "0")[:12] if photo else None,
            "phones": [{"id": re.sub(r"[^a-z0-9]+", "-", f"{pid} {p}".lower()), "name": p} for p in phones],
            "on_tablet": on_tablet}


def sample_people():
    return [
        person("marie", "Marie Rossi", "marie", admin=True, you=True, phones=["Android, Chrome", "Windows, Edge"]),
        person("luca", "Luca Rossi", "luca", phones=["iPhone, Safari", "Android, Firefox"]),
        person("sophie", "Sophie Martin", "sophie", admin=True, phones=["Android, Samsung"]),
        person("paul", "Paul", "paul", photo=False, phones=["iPhone, Safari"]),
        person("jean", "Jean Bernard", "jean", photo=False, on_tablet=False, phones=["iPad, Safari"]),
        person("nina", "Nina", "nina", photo=False),
    ]


MANY = ["Marie", "Luca", "Sophie", "Paul", "Emma", "Hugo", "Chiara", "Léonard Delacroix-Fontaine"]

# Tablet scenarios: what /config.json and /api/* answer. Unset keys take DEFAULT_TABLET's.
DEFAULT_TABLET = {"note": "default", "contacts": "family", "ringing": False, "ring_by": "Luca Rossi", "api": "ok",
                  "slides": "family", "meet": True, "photos": True, "jitsi": "ok", "cache": None,
                  "show_call": True, "note_size": "normal", "tablet_lang": "", "seen": False, "call": "answered",
                  "photo_mode": "auto", "photo_transition": "fade", "photo_random": False, "photo_arrows": "normal"}
TABLET = {
    "default": {},
    "nonote": {"note": ""},
    "stalenote": {"note": "", "cache": "old"},
    "longnote": {"note": "long"},
    "noteseen": {"seen": True},
    "nocontacts": {"contacts": "none"},
    "nofaces": {"contacts": "nofaces"},
    "manycontacts": {"contacts": "many"},
    "ringing": {"ringing": True},
    "ringinglong": {"ringing": True, "ring_by": "Léonard Delacroix-Fontaine"},
    "ringingnoname": {"ringing": True, "ring_by": ""},
    "noanswer": {"call": "no_answer"},
    "declined": {"call": "declined"},
    "nophone": {"call": "no_phone"},
    "ringingout": {"call": "calling"},
    "offline": {"api": "down", "cache": "note"},
    "unpaired": {"api": "unpaired"},
    "nophotos": {"slides": "none"},
    "slideserror": {"slides": "error"},
    "nomeet": {"meet": False},
    "noservices": {"meet": False, "photos": False},
    "callfail": {"jitsi": "missing"},
    "callslow": {"jitsi": "slow"},
    "callalone": {"jitsi": "alone"},
    "largenote": {"note_size": "large", "note": "long"},
    "largestnote": {"note_size": "larger", "note": "long"},
    "nocallbutton": {"show_call": False},
    "frtablet": {"tablet_lang": "fr"},
    "photosarrows": {"photo_mode": "arrows"},
    "photosarrowsslide": {"photo_mode": "arrows", "photo_transition": "slide"},
    "photosboth": {"photo_mode": "both", "photo_transition": "slide"},
    "photosframe": {"photo_mode": "frame"},
    "photosarrowssmall": {"photo_mode": "arrows", "photo_arrows": "small"},
    "photosarrowslarge": {"photo_mode": "arrows", "photo_arrows": "large"},
    "photosrandom": {"photo_random": True},
    "photosarrowsrandom": {"photo_mode": "arrows", "photo_transition": "slide", "photo_random": True},
}

# Dashboard scenarios.
DEFAULT_ADMIN = {"session": True, "people": "family", "tablet_ago": 35,
                 "photos": True, "meet": True, "ringing": False, "note": True, "link": True,
                 "ring_minutes": 3, "tailscale": False, "photo_list": "family"}
ADMIN = {
    "default": {},
    "login": {"session": False},
    "fresh": {"people": "owner", "tablet_ago": None, "note": False, "photo_list": "none"},
    "tabletoff": {"tablet_ago": 3 * 3600 + 600},
    "nophotos": {"photos": False, "meet": False},
    "ringing": {"ringing": True},
    "nolink": {"link": False},
    "tailscale": {"tailscale": True},
}

FAMILY_PHOTOS = [("s1", "Marie Rossi", 600, True), ("s2", "Luca", 5400, False), ("s3", "Sophie", 86400 * 2, False),
               ("s4", "Marie Rossi", 86400 * 6, True), ("s5", "Luca", 86400 * 9, False)]

# (kind, by, to, seconds ago): see admin/tablet.py
ACTIVITY = [("call_missed", "", "", 900), ("call", "", "", 1080), ("answered", "", "", 1500), ("ring", "Marie Rossi", "", 1530), ("call_answered", "Luca Rossi", "", 8990), ("call", "", "Luca Rossi", 9000),
            ("note", "Sophie Martin", "", 20000), ("no_answer", "", "", 90000), ("ring", "Luca Rossi", "", 90200),
            ("call", "", "", 180000)]

DEFAULT_FAMILY = {"session": True, "ringing": False, "meet": True, "up": True, "photos": True, "list": "family", "upload": "ok",
                  "activity": True, "ring_end": "no_answer", "seen": False, "mine": False, "incoming": False}
FAMILY = {"default": {}, "login": {"session": False}, "ringing": {"ringing": True}, "answers": {"ring_end": "answered"},
          "incoming": {"incoming": True},
          "nomeet": {"meet": False}, "noteseen": {"seen": True}, "mynote": {"mine": True},
          "down": {"up": False}, "quiet": {"activity": False}, "nophotos": {"photos": False}, "empty": {"list": "none"}, "manyphotos": {"list": "many"},
          "full": {"upload": "disk_full"}, "offline": {"upload": "offline"}}

SCENARIO_HELP = {
    "family": {
        "default": "Logged in as Marie Rossi, five photos (two hers). No push key: notifications can't be used",
        "login": "Not logged in. Same test users as the dashboard",
        "ringing": "The tablet is ringing",
        "answers": "Press Call: the tablet answers after 6 seconds and joins the call (in the others nobody answers, and the call closes)",
        "incoming": "The tablet is calling the family: Answer or Decline (it calls again 15 seconds later)",
        "nomeet": "Video calls turned off: no ringing, no call link",
        "down": "The server stops answering once the page is open: no message, no ringing",
        "quiet": "Just installed: no recent activity",
        "noteseen": "The senior pressed OK on the message (in the others: not yet)",
        "mynote": "The message on the tablet is Marie's own (in the others: Sophie's)",
        "nophotos": "Photos turned off: no Photos page",
        "empty": "No photos yet",
        "manyphotos": "56 photos: five pages (a deletion changes nothing here)",
        "full": "Every photo is refused: the server is full",
        "offline": "Every photo fails as if the phone had no connection",
    },
    "tablet": {
        "noanswer": "Video call: nobody answers (after 6 seconds)",
        "declined": "Video call: the person called declines (after 4 seconds)",
        "nophone": "Video call: nobody in the family has notifications on",
        "ringingout": "Video call: the phones ring until Hang up is pressed",
        "default": "Calls are answered after 4 seconds. Family note, four people to call (three with a photo), 42 photos",
        "nonote": "No family note (fresh tablet, nothing cached)",
        "stalenote": "Note removed in the dashboard, an old note cached on the tablet (replaced by the default text once the hub answers)",
        "longnote": "A note near the 255-character limit",
        "noteseen": "The senior already pressed OK on the note",
        "nocontacts": "Nobody ticked: Video call calls everyone at once",
        "nofaces": "People to call, none with a photo",
        "manycontacts": "Eight people to call, one with a long name",
        "ringing": "Luca is ringing the tablet",
        "ringinglong": "Someone with a long name is ringing the tablet",
        "ringingnoname": "Ringing without a name (the server not updated yet)",
        "offline": "The admin container is down (502): last note cached",
        "unpaired": "Tablet not paired (no key cookie): every call answers 401",
        "nophotos": "No photos sent from /family/ yet",
        "slideserror": "The family's photos can't be fetched",
        "nomeet": "Video calls not set up",
        "noservices": "Neither video calls nor photos set up",
        "callfail": "Jitsi can't be reached (its script fails to load)",
        "callslow": "The call never connects",
        "callalone": "The call connects but nobody joins (the no-answer line after a minute)",
        "largenote": "Dashboard setting: family note in large text (a long note)",
        "largestnote": "Dashboard setting: family note in very large text, two lines (a long note)",
        "nocallbutton": "Dashboard setting: Video call button hidden (ringing still works)",
        "frtablet": "Dashboard setting: tablet in French, whatever the setup language",
        "photosarrows": "Dashboard setting: photos with arrows (the next one by itself after a minute), fade",
        "photosarrowsslide": "Dashboard setting: photos with arrows, slide",
        "photosboth": "Dashboard setting: photos playing by themselves, with arrows, slide",
        "photosrandom": "Dashboard setting: photos playing by themselves, in random order",
        "photosarrowsrandom": "Dashboard setting: photos with arrows, slide, in random order",
        "photosarrowssmall": "Dashboard setting: photos with small arrows",
        "photosarrowslarge": "Dashboard setting: photos with large arrows",
        "photosframe": "Dashboard setting: photo frame (random order, every 30 seconds, time and date)",
    },
    "admin": {
        "default": "Logged in, sample family, everything up",
        "login": "Not logged in. Try password wrong, user user (not an admin), user throttle",
        "fresh": "Just installed: only the owner, tablet never seen, no note",
        "tabletoff": "Tablet last seen three hours ago",
        "nophotos": "Photos and video calls turned off",
        "ringing": "The tablet is ringing",
        "nolink": "No start link (hub address unknown)",
        "tailscale": "Tailscale mode: adding a family member asks for a Tailscale invitation link",
    },
}

# What the preview can do on the page once it is ready (dev/preview/*-auto.js): ?do=NAME.
ACTIONS = {
    "family": {},
    "tablet": {
        "picker": "Press Video call (the call picker, or the call itself with nobody ticked)",
        "call": "Video call to the first person (placeholder frame)",
        "call-everyone": "Video call to everyone",
        "note": "Press Read more on the family note (with s=longnote)",
        "photos": "Press Photos (the family's photos with Home, or No photos yet)",
    },
    "admin": {
        "menu": "Family: open Luca's menu (the three dots)",
        "add": "Family: open the add form",
        "add-errors": "Family: submit the add form with mistakes",
        "added": "Family: add someone (the message to send them)",
        "password": "Family: open New password for Luca",
        "password-done": "Family: set Luca's new password",
        "role": "Family: open Make administrator for Luca",
        "remove": "Family: open Remove for Luca",
        "removed": "Family: remove Luca with his photo account",
        "test": "Family: send a test to every phone (one fails)",
        "pair": "Tablet: show the start link and QR code",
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
        return [{"id": f"p{i}", "name": n,
                 "photo": f"api/contacts/p{i}/photo" if i % 3 else None} for i, n in enumerate(MANY)]
    out = []
    for p in sample_people():
        if p["on_tablet"]:
            photo = f"api/contacts/{p['id']}/photo" if p["photo"] and kind != "nofaces" else None
            out.append({"id": p["id"], "name": p["name"], "photo": photo})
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
        return h.json(200, {"note": note, "by": "Sophie Martin" if note else "", "id": "1" if note else "", "seen": bool(note) and sc["seen"]})
    if path == "/api/note-seen" and method == "POST":
        return h.json(200, {"ok": True})
    if path == "/api/incoming" and method == "GET":
        return h.json(200, {"ringing": sc["ringing"], "id": 1, "by": sc["ring_by"] if sc["ringing"] else ""})
    if path == "/api/slides" and method == "GET":
        if sc["slides"] == "error":
            return h.send(502, b"", "text/plain")
        now = int(time.time())
        return h.json(200, {"photos": [] if sc["slides"] == "none" else [
            {"id": f"slide{i}", "name": n, "at": now - a, "note": "" if i else PHOTO_NOTES[lang], "w": w, "h": hh}
            for i, (n, a, w, hh) in enumerate(SLIDES)]})
    m = re.fullmatch(r"/api/slides/slide(\d+)\.jpg", path)
    if m and method == "GET" and int(m.group(1)) < len(SLIDES):
        _, _, w, hh = SLIDES[int(m.group(1))]
        return h.send(200, scene(int(m.group(1)), w // 4, hh // 4), "image/png")
    if path == "/api/contacts" and method == "GET":
        return h.json(200, contacts_for(sc["contacts"]))
    m = re.fullmatch(r"/api/contacts/([\w-]+)/photo", path)
    if m and method == "GET":
        return h.send(200, avatar(m.group(1)), "image/png")
    if path == "/api/call" and method == "POST":  # the ID says who and when: nothing is stored
        who = h.body_json().get("person")
        name = next((c["name"] for c in contacts_for(sc["contacts"]) if c["id"] == who), "")
        return h.json(200, {"id": f"{int(time.time() * 1000)}.{name}", "to": name, "by": "",
                            "state": "no_phone" if sc["call"] == "no_phone" else "calling"})
    if path == "/api/call/state" and method == "POST":
        at, _, name = str(h.body_json().get("id", "")).partition(".")
        age = time.time() - int(at) / 1000 if at.isdigit() else 0
        state = sc["call"] if age > (6 if sc["call"] == "no_answer" else 4) else "calling"
        return h.json(200, {"state": state, "by": (name or "Luca Rossi") if state == "answered" else name if state == "declined" else ""})
    if path in ("/api/hello", "/api/call-started", "/api/call/cancel") and method == "POST":
        return h.send(204, b"", "text/plain")
    if path == "/api/settings" and method == "GET":
        return h.json(200, {"seniorName": "", "lang": sc["tablet_lang"], "showCall": sc["show_call"],
                            "showPhotos": True, "photoRandom": sc["photo_random"], "photoArrows": sc["photo_arrows"], "noteSize": sc["note_size"], "photoMode": sc["photo_mode"],
                            "photoTransition": sc["photo_transition"], "photoWait": 1})
    return h.json(404, {"error": "not found"})


# ---------------------------------------------------------------- dashboard API
def admin_people(sc):
    people = sample_people()
    if sc["people"] == "owner":
        people = people[:1]
    return people


def admin_status(sc, lang):
    services = [{"name": "hub", "ok": True, "code": 200, "ms": 3}]
    if sc["meet"]:
        services.append({"name": "meet", "ok": True, "code": 200, "ms": 6})
    people = admin_people(sc)
    shown = [p for p in people if p["on_tablet"]]
    if not sc["photos"]:
        photos = {"enabled": False}
    else:
        n = 0 if sc["photo_list"] == "none" else len(SLIDES)
        photos = {"enabled": True, "count": n, "latest": time.time() - 3600 if n else None}
    ago = sc["tablet_ago"]
    return {"services": services, "photos": photos, "note": NOTES[lang] if sc["note"] else "", "ringing": sc["ringing"],
            "family": {"people": len(people), "phones": sum(len(p["phones"]) for p in people),
                       "on_tablet": len(shown), "with_photo": sum(1 for p in shown if p["photo"])},
            "tablet": {"last_seen": time.time() - ago if ago is not None else None, "ago": ago}}


def admin_family(sc):
    return {"people": admin_people(sc), "photos": {"enabled": sc["photos"]}}


def find_person(sc, pid):
    for p in admin_people(sc):
        if p["id"] == pid:
            return p
    return None


def page_asked(h):
    m = re.search(r"[?&]page=(\d+)", h.path)
    return int(m.group(1)) if m else 1


def admin_api(h, method, rest, sc, lang, senior):
    origin = h.origin()
    send = h.origin() + "/family/#photos" if sc["photos"] else ""
    if method != "GET" and h.headers.get("X-NonnaHub") != "1":
        return h.json(404, {"error": "not found"})
    logged_out = h.cookies().get("pv_out") == "1"
    if rest == "session" and method == "GET":
        user = "Marie Rossi" if sc["session"] and not logged_out else None
        return h.json(200, {"user": user, "lang": lang, "senior": senior, "photos": sc["photos"],
                            "meet": sc["meet"], "hub": origin + "/", "tailscale": sc["tailscale"]})
    if rest == "login" and method == "POST":
        b = h.body_json()
        user, password = str(b.get("username", "")).strip().casefold(), str(b.get("password", ""))
        time.sleep(0.4)
        if not user or not password or password == "wrong":
            return h.json(401, {"error": "invalid_auth"})
        if user == "user":
            return h.json(403, {"error": "not_admin"})
        if user == "throttle":
            return h.json(429, {"error": "throttled", "wait": 30})
        return h.json(200, {"user": "Marie Rossi"}, {"Set-Cookie": "pv_out=; Path=/admin; Max-Age=0"})
    if rest == "logout" and method == "POST":
        return h.json(200, {"ok": True}, {"Set-Cookie": "pv_out=1; Path=/admin"})
    if rest == "photos" and method == "GET":
        now = int(time.time())
        items = [] if sc["photo_list"] == "none" else [
            {"id": f"slide{i}", "name": n, "at": now - a, "bytes": 280_000 + 40_000 * i,
             "note": "" if i else PHOTO_NOTES[lang]} for i, (n, a, _, _) in enumerate(SLIDES)]
        shown, page, pages = photos.page_of(items, page_asked(h), 24)
        return h.json(200, {"photos": shown, "page": page, "pages": pages, "total": len(items),
                            "bytes": sum(p["bytes"] for p in items), "free": 23_400_000_000,
                            "max": 5000, "send_url": h.origin() + "/family/#photos"})
    if rest == "photos/delete" and method == "POST":
        return h.json(200, {"removed": len(h.body_json().get("ids", []))})
    m = re.fullmatch(r"photos/slide(\d+)/(thumb|full)", rest)
    if m and int(m.group(1)) < len(SLIDES) and method == "GET":
        _, _, w, hh = SLIDES[int(m.group(1))]
        small = 6 if m.group(2) == "thumb" else 2
        return h.send(200, scene(int(m.group(1)), w // small, hh // small), "image/png")

    if rest == "status" and method == "GET":
        time.sleep(0.3)
        return h.json(200, admin_status(sc, lang))
    if rest == "family" and method == "GET":
        return h.json(200, admin_family(sc))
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
            taken = {p["username"] for p in sample_people() }
            return h.json(200, {"state": "bad", "code": "username_taken"} if value in taken else {"state": "ok"})
        return h.json(200, {"state": "ok"})
    if rest == "family" and method == "POST":
        b = h.body_json()
        name = str(b.get("name", "")).strip()
        username = str(b.get("username", "")).strip().casefold() or family.slug(name)
        password = str(b.get("password", "")) or family.readable_password()
        errors = {}
        if not family.is_name(name):
            errors["name"] = "name_invalid"
        if not family.is_username(username):
            errors["username"] = "username_invalid"
        elif username in {p["username"] for p in sample_people() }:
            errors["username"] = "username_taken"
        if len(password) < 8 or " " in password:
            errors["password"] = "password_invalid"
        time.sleep(0.8)
        if errors:
            return h.json(422, {"errors": errors})
        return h.json(200, {"name": name, "username": username, "password": password,
                            "senior": senior, "send": send})
    if rest == "family/order" and method == "POST":
        return h.json(200, {"ok": True})
    if rest == "family/phone-test" and method == "POST":
        time.sleep(0.7)
        if h.body_json().get("id") == "luca-android-firefox":
            return h.json(422, {"error": "phone_gone"})
        return h.json(200, {"ok": True})
    if rest == "tablet" and method == "GET":
        link = f"{origin}/?key={TABLET_KEY}" if sc["link"] else ""
        return h.json(200, {"link": link, "note": NOTES[lang] if sc["note"] else "",
                            "ringing": sc["ringing"], "note_max": tablet.NOTE_MAX,
                            "ago": sc["tablet_ago"], "ring_minutes": sc["ring_minutes"]})
    if rest == "tablet/qr.svg" and method == "GET":
        if not sc["link"]:
            return h.json(404, {"error": "no_link"})
        return h.send(200, qr.svg(f"{origin}/?key={TABLET_KEY}").encode(), "image/svg+xml",
                      {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
    if rest == "tablet/note" and method == "POST":
        note = " ".join(str(h.body_json().get("note", "")).split())
        if len(note) > tablet.NOTE_MAX:
            return h.json(422, {"error": "note_long"})
        return h.json(200, {"note": note})
    if rest == "tablet/ring" and method == "POST":
        return h.json(200, {"ringing": bool(h.body_json().get("on"))})
    if rest == "settings" and method in ("GET", "POST"):
        values = {"senior_name": "", "tablet_lang": "", "show_call": True, "show_photos": True, "note_size": "normal",
                  "answered_to": "everyone", "photo_mode": "auto", "photo_transition": "fade", "photo_wait": 5,
                  "photo_random": False, "photo_arrows": "normal"}
        minutes = sc["ring_minutes"]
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
            if b.get("answered_to", "everyone") not in ("everyone", "ringer"):
                return h.json(422, {"errors": {"answered_to": "invalid"}})
            values["answered_to"] = b.get("answered_to", "everyone")
            for k, allowed in (("photo_mode", settings.PHOTO_MODES), ("photo_transition", settings.PHOTO_TRANSITIONS),
                               ("photo_wait", settings.PHOTO_WAITS), ("photo_arrows", settings.PHOTO_ARROWS)):
                if b.get(k, values[k]) not in allowed:
                    return h.json(422, {"errors": {k: "invalid"}})
                values[k] = b.get(k, values[k])
            values.update(senior_name=name, tablet_lang=b.get("tablet_lang", ""), note_size=b.get("note_size", "normal"))
            for k in ("show_call", "show_photos", "photo_random"):
                if k in b:
                    values[k] = bool(b[k])
            minutes = b.get("ring_minutes", minutes)
        return h.json(200, {"values": values, "setup": {"senior_name": senior, "lang": lang},
                            "meet": sc["meet"], "photos": sc["photos"], "ring_max": 10, "ring_minutes": minutes,
                            "photo_waits": settings.PHOTO_WAITS,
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
            if p["you"]:
                return h.json(403, {"error": "refused_self"})
            password = str(h.body_json().get("password", "")) or family.readable_password()
            if len(password) < 8 or " " in password:
                return h.json(422, {"error": "password_invalid"})
            time.sleep(0.6)
            return h.json(200, {"name": p["name"], "username": p["username"], "password": password,
                                "senior": senior, "send": send})
        if what == "role" and method == "POST":
            if p["you"]:
                return h.json(403, {"error": "refused_self"})
            time.sleep(0.6)
            return h.json(200, {"admin": bool(h.body_json().get("admin"))})
        if what == "rename" and method == "POST":
            name = " ".join(str(h.body_json().get("name", "")).split())
            if not family.is_name(name):
                return h.json(422, {"error": "name_invalid"})
            time.sleep(0.6)
            return h.json(200, {"name": name})
        if what == "remove" and method == "POST":
            if p["you"]:
                return h.json(403, {"error": "refused_self"})
            time.sleep(0.6)
            return h.json(200, {"ok": True})
    return h.json(404, {"error": "not found"})


def family_api(h, method, rest, sc, lang, senior):
    """The family's app (admin/server.py family_page). Sample photos, nothing stored; real
    notifications need the server's key, so none here."""
    if method != "GET" and h.headers.get("X-NonnaHub") != "1":
        return h.json(404, {"error": "not found"})
    log = h.cookies().get("pv_slog")  # "in" / "out": logged in or out from the page (like the dashboard's pv_out)
    logged_in = log == "in" or (sc["session"] and log != "out")
    if rest == "session" and method == "GET":
        return h.json(200, {"user": "Marie Rossi" if logged_in else None, "lang": lang, "senior": senior, "push_key": "",
                            "meet": sc["meet"], "photos": sc["photos"]})
    if rest == "login" and method == "POST":
        b = h.body_json()
        user, password = str(b.get("username", "")).strip().casefold(), str(b.get("password", ""))
        time.sleep(0.4)
        if not user or not password or password == "wrong":
            return h.json(401, {"error": "invalid_auth"})
        if user == "throttle":
            return h.json(429, {"error": "throttled", "wait": 30})
        return h.json(200, {"user": "Marie Rossi"}, {"Set-Cookie": "pv_slog=in; Path=/family"})
    if rest == "logout" and method == "POST":
        return h.json(200, {"ok": True}, {"Set-Cookie": "pv_slog=out; Path=/family"})
    if not logged_in:
        return h.json(401, {"error": "login"})
    if rest == "password" and method == "POST":
        b = h.body_json()
        new = str(b.get("new", ""))
        if len(new) < 8 or " " in new:
            return h.json(422, {"error": "password_invalid"})
        return h.json(403, {"error": "password_wrong"}) if b.get("password") in ("", "wrong") else h.json(200, {"ok": True})
    if rest.startswith("tablet") and not sc["up"]:
        return h.send(502, b"", "text/plain")
    if rest == "tablet" and method == "GET":
        now, rang = time.time(), h.cookies().get("pv_ring", "")  # when Call was pressed (below)
        rang = int(rang) if rang.isdigit() and now - int(rang) < 120 else 0
        ringing = sc["ringing"] or bool(rang) and now - rang < 6
        activity = [(k, by, to, a) for k, by, to, a in ACTIVITY if sc["activity"]]
        incoming = sc["incoming"] and "pv_call" not in h.cookies()
        if sc["incoming"]:
            activity.insert(0, ("call", "", "", 5))
            if h.cookies().get("pv_call") == "answer":
                activity.insert(0, ("call_answered", "Marie Rossi", "", 1))
        if sc["seen"]:
            activity.insert(0, ("note_seen", "", "Sophie Martin", 420))
        if rang:
            activity.insert(0, ("ring", "Marie Rossi", "", int(now) - rang))
            if not ringing:
                activity.insert(0, (sc["ring_end"], "", "", int(now) - rang - 6))
        elif ringing:
            activity.insert(0, ("ring", "Luca Rossi", "", 42))
        return h.json(200, {"note": NOTES[lang], "note_seen": int(now) - 420 if sc["seen"] else 0,
                            "note_by": "Marie Rossi" if sc["mine"] else "Sophie Martin", "note_mine": sc["mine"], "ringing": ringing, "note_max": tablet.NOTE_MAX,
                            "ring_minutes": 3, "meet": sc["meet"],
                            "meet_url": h.origin() + "/NonnaHub" if sc["meet"] else "",
                            "incoming": {"id": str(int(now) // 15), "everyone": True} if incoming else None,
                            "activity": [{"at": int(now) - a, "kind": k, "by": by, "to": to, **({"text": NOTES[lang]} if k == "note" else {})}
                                         for k, by, to, a in activity]})
    if rest == "tablet/note" and method == "POST":
        note = " ".join(str(h.body_json().get("note", "")).split())
        if len(note) > tablet.NOTE_MAX:
            return h.json(422, {"error": "note_long"})
        return h.json(200, {"note": note})
    if rest in ("call/answer", "call/decline") and method == "POST":
        return h.json(200, {"ok": True}, {"Set-Cookie": f"pv_call={rest[5:]}; Path=/family; Max-Age=15"})
    if rest == "tablet/ring" and method == "POST":
        on = bool(h.body_json().get("on"))
        return h.json(200, {"ringing": on}, {"Set-Cookie": f"pv_ring={int(time.time()) if on else 0}; Path=/family"})
    if not sc["photos"]:
        return h.json(403, {"error": "photos_off"})
    if rest == "photos" and method == "GET":
        items = {"none": [], "family": FAMILY_PHOTOS,
                 "many": [(f"m{i}", "Luca" if i % 5 == 3 else "Marie Rossi", 600 + 7200 * i, i % 5 != 3) for i in range(56)]}[sc["list"]]
        now = int(time.time())
        shown, page, pages = photos.page_of(items, page_asked(h), 12)
        return h.json(200, {"photos": [{"id": i, "name": n, "at": now - a, "mine": m, "note": PHOTO_NOTES[lang] if i == "s1" else ""}
                                       for i, n, a, m in shown], "note_max": photos.NOTE_MAX,
                            "page": page, "pages": pages, "total": len(items), "mine": sum(m for *_, m in items)})
    if rest == "photos/delete" and method == "POST":
        return h.json(200, {"removed": len(h.body_json().get("ids", []))})
    if rest == "photos/note" and method == "POST":
        b = h.body_json()
        note = " ".join(str(b.get("note", "")).split())
        if len(note) > photos.NOTE_MAX:
            return h.json(422, {"error": "photo_note_long"})
        return h.json(200, {"changed": len(b.get("ids", [])), "note": note})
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
        if parts[2] in ("thumb", "full") and method == "GET":
            return h.send(200, avatar("photo-" + parts[1], 160 if parts[2] == "thumb" else 480), "image/png")
    return h.json(404, {"error": "not found"})


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "NonnaHub-preview"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if not self.path.startswith(("/api/hello", "/api/incoming", "/api/call/state")):  # polled: too chatty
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
        # Not for a HEAD: the tablet's update check asks for "./", without the scenario.
        h = {"Set-Cookie": f"{cookie}={urllib.parse.quote(keep)}; Path={cookie_path}; SameSite=Lax"} if self.command == "GET" else {}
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
            if path in ("/send", "/send/"):
                return self.send(302, b"", "text/plain", {"Location": "/family/#photos"})
            if path == "/family" or path.startswith("/family/"):
                return self.family_page(method, path)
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
                                       "ownPhotos": "1" if sc["photos"] else "0",
                                       "cookieDomain": ""})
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


    def family_page(self, method, path):
        if path == "/family":
            return self.send(308, b"", "text/plain", {"Location": "/family/"})
        rest = path[len("/family/"):]
        s, lang, name = self.state("pv_f")
        if method == "GET" and rest == "":
            return self.page(ADMIN_WEB / FAMILY_FILES[""], "pv_f", "/family", "", "",
                             {"Content-Security-Policy": ADMIN_CSP})
        if method == "GET" and rest in FAMILY_FILES:
            return self.file(ADMIN_WEB / FAMILY_FILES[rest], {"Content-Security-Policy": ADMIN_CSP})
        if rest.startswith("api/"):
            return family_api(self, method, rest[4:], scenario(FAMILY, DEFAULT_FAMILY, s), lang, name)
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
          f"  family app:  http://{shown}:{a.port}/family/\n"
          f"Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
