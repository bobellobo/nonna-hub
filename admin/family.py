"""The family as Home Assistant and Immich know it. NonnaHub keeps no list of its own: HA persons
(linked to users) are the people Nonna can call, their HA person picture is their photo, their
phones are the HA app installs attached to the person. Only the people hidden from the tablet are
stored here (contacts.json)."""

import json
import os
import re
import secrets
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

import ha

IMMICH_URL = os.environ.get("NONNA_IMMICH_URL", "http://immich-server:2283").rstrip("/")
DATA_DIR = Path(os.environ.get("NONNA_ADMIN_DATA", "/data"))
CONTACTS_FILE = DATA_DIR / "contacts.json"
ADMIN_GROUP, USER_GROUP = "system-admin", "system-users"
PICTURE_RE = re.compile(r"^/api/image/serve/([0-9a-f]{32})/(original|\d+x\d+)$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_lock = threading.Lock()


def env(name):
    return os.environ.get(name, "")


def photos_on():
    return env("ENABLE_PHOTOS") == "1" and bool(env("IMMICH_API_KEY"))


# ---------------------------------------------------------------- validation (same rules as the installer)
def slug(name):
    """A username suggested from a name: "Élise Martin" -> "elise.martin"."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9._-]", "", plain.casefold().strip().replace(" ", "."))


def is_name(x):
    return bool(x.strip()) and len(x) <= 40 and not any(c in x for c in '"\\{}$`\n')


def is_username(x):
    return bool(re.fullmatch(r"[a-z0-9._@-]+", x))


def readable_password():
    """Easy to read aloud or type on a phone: 3 groups of 4, no look-alike characters."""
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3))


# ---------------------------------------------------------------- hidden contacts
def hidden():
    try:
        return set(json.loads(CONTACTS_FILE.read_text(encoding="utf-8")).get("hidden", []))
    except (OSError, ValueError, AttributeError):
        return set()


def set_hidden(person_id, hide):
    with _lock:
        ids = hidden()
        (ids.add if hide else ids.discard)(person_id)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONTACTS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps({"hidden": sorted(ids)}, indent=2), encoding="utf-8")
        tmp.replace(CONTACTS_FILE)


# ---------------------------------------------------------------- Home Assistant
def people(ws):
    """Every HA person stored in the UI, with its user, phones and photo, plus the HA app
    installs that are not attached to anyone."""
    users = {u["id"]: u for u in ws.call("config/auth/list")}
    persons = (ws.call("person/list") or {}).get("storage", [])
    entities = ws.call("config/entity_registry/list")
    devices = {d["id"]: d for d in ws.call("config/device_registry/list")}
    person_entity = {e.get("unique_id"): e["entity_id"] for e in entities if e.get("platform") == "person"}
    trackers = {e["entity_id"]: e.get("device_id") for e in entities
                if e.get("platform") == "mobile_app" and e["entity_id"].startswith("device_tracker.")}

    def phone(entity_id):
        d = devices.get(trackers.get(entity_id)) or {}
        return {"entity": entity_id, "name": d.get("name_by_user") or d.get("name") or entity_id}

    hide = hidden()
    out, attached = [], set()
    for p in persons:
        user = users.get(p.get("user_id")) or {}
        account = bool(user) and user.get("is_active") and not user.get("system_generated")
        phones = [phone(t) for t in p.get("device_trackers") or [] if t in trackers]
        attached.update(x["entity"] for x in phones)
        m = PICTURE_RE.match(p.get("picture") or "")
        out.append({
            "id": p["id"],
            "entity_id": person_entity.get(p["id"], "person." + p["id"]),
            "name": p.get("name") or user.get("name") or p["id"],
            "username": user.get("username"),
            "account": bool(account),
            "admin": bool(user.get("is_owner") or ADMIN_GROUP in (user.get("group_ids") or [])),
            "owner": bool(user.get("is_owner")),
            "photo": m.group(1) if m else None,
            "phones": phones,
            "on_tablet": bool(account) and p["id"] not in hide,
            "hidden": p["id"] in hide,
        })
    out.sort(key=lambda x: (x["admin"], x["name"].casefold()))
    loose = [phone(t) for t in trackers if t not in attached]
    usernames = sorted(u["username"] for u in users.values() if u.get("username"))
    return out, loose, usernames


def contacts():
    """The people shown on the tablet's call picker: only what the tablet needs."""
    with ha.Ws(env("HA_TOKEN")) as ws:
        found, _, _ = people(ws)
    return [{"id": p["id"], "entity_id": p["entity_id"], "name": p["name"],
             "photo": f"api/contacts/{p['id']}/photo" if p["photo"] else None}
            for p in found if p["on_tablet"]]


def photo_id(person_id):
    """The HA image ID of a person's picture, or None."""
    with ha.Ws(env("HA_TOKEN")) as ws:
        for p in (ws.call("person/list") or {}).get("storage", []):
            if p["id"] == person_id:
                m = PICTURE_RE.match(p.get("picture") or "")
                return m.group(1) if m else None
    return None


def image(image_id, size):
    """The picture's bytes (HA's image view needs no token) and its content type."""
    code, data = ha.http("GET", f"/api/image/serve/{image_id}/{size}x{size}")
    if code != 200 or not isinstance(data, bytes):
        return None, None
    ctype = "image/png" if data[:4] == b"\x89PNG" else "image/gif" if data[:3] == b"GIF" else "image/jpeg"
    return data, ctype


def set_photo(person_id, data, content_type):
    """Upload the picture to HA and make it the person's picture; the old one is deleted."""
    token = env("HA_TOKEN")
    with ha.Ws(token) as ws:
        person = next((p for p in (ws.call("person/list") or {}).get("storage", []) if p["id"] == person_id), None)
        if person is None:
            raise LookupError(person_id)
        item = ha.upload_image(token, data, "photo." + content_type.split("/")[-1], content_type)
        # person/update replaces the device trackers with [] unless they are passed along.
        ws.call("person/update", person_id=person_id, name=person["name"], user_id=person.get("user_id"),
                device_trackers=person.get("device_trackers") or [],
                picture=f"/api/image/serve/{item['id']}/512x512")
        old = PICTURE_RE.match(person.get("picture") or "")
        if old and old.group(1) != item["id"]:
            try:
                ws.call("image/delete", image_id=old.group(1))
            except ha.HaError:
                pass  # still used elsewhere or already gone: harmless


def add_ha_person(ws, name, username, password):
    """Non-admin user + login + person (same as installer/ha_api.py family-add)."""
    if any(u.get("username") == username for u in ws.call("config/auth/list")):
        raise ValueError("username_taken")
    user = ws.call("config/auth/create", name=name, group_ids=[USER_GROUP], local_only=False)["user"]
    try:
        ws.call("config/auth_provider/homeassistant/create", user_id=user["id"], username=username,
                password=password)
    except ha.HaError:
        ws.call("config/auth/delete", user_id=user["id"])  # leave nothing half-made
        raise
    try:
        ws.call("person/create", name=name, user_id=user["id"])
    except ha.HaError:
        return user["id"], False
    return user["id"], True


# ---------------------------------------------------------------- Immich
def immich(method, path, body=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(IMMICH_URL + "/api" + path, data=data, method=method, headers={
        "x-api-key": env("IMMICH_API_KEY"), "Accept": "application/json", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null")
        except ValueError:
            return e.code, None


def immich_family():
    """Non-admin Immich users, each with in_album; plus the album's name. None if unreachable."""
    album = env("IMMICH_ALBUM_ID")
    code, users = immich("GET", "/admin/users")
    code2, info = immich("GET", f"/albums/{album}?withoutAssets=true") if album else (404, None)
    if code != 200:
        return None
    members = {au["user"]["id"] for au in (info or {}).get("albumUsers", [])} if code2 == 200 else set()
    return {
        "album": (info or {}).get("albumName", "") if code2 == 200 else "",
        "album_ok": code2 == 200,
        "users": [{"id": u["id"], "name": u.get("name", ""), "email": u.get("email", ""),
                   "in_album": u["id"] in members}
                  for u in users if not u.get("isAdmin") and not u.get("deletedAt")],
        "emails": sorted(u.get("email", "").lower() for u in users),
    }


def share_album(user_ids):
    if not user_ids:
        return True
    code, _ = immich("PUT", f"/albums/{env('IMMICH_ALBUM_ID')}/users",
                     {"albumUsers": [{"userId": i, "role": "editor"} for i in user_ids]})
    return code == 200


def add_immich_user(name, email, password):
    """Immich user (same password, no forced change) with the tablet album. (ok, message)."""
    code, user = immich("POST", "/admin/users", {
        "email": email, "password": password, "name": name, "shouldChangePassword": False})
    if code not in (200, 201) or not isinstance(user, dict) or "id" not in user:
        return False, (user or {}).get("message") if isinstance(user, dict) else f"HTTP {code}"
    if not share_album([user["id"]]):
        return False, "album"
    return True, ""


# ---------------------------------------------------------------- status
def service_checks():
    """(name, url, ok(code)) for each service, reached from inside the Docker network."""
    checks = [("hub", "http://hub:80/config.json", lambda c: c == 200),
              ("homeassistant", ha.HA_URL + "/manifest.json", lambda c: c == 200)]
    if env("ENABLE_PHOTOS") == "1":
        checks += [("photos", IMMICH_URL + "/api/server/ping", lambda c: c == 200),
                   ("slideshow", "http://slideshow:3000/", lambda c: c is not None and c < 500)]
    if env("ENABLE_MEET") == "1":
        checks += [("meet", "http://jitsi-web:80/", lambda c: c is not None and c < 500)]
    return checks


def http_code(url, timeout=4):
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url), timeout=timeout) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except (OSError, ValueError):
        code = None
    return code, round((time.monotonic() - t0) * 1000)
