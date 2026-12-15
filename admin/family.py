"""The family as Home Assistant and Immich know it. NonnaHub keeps no list of its own: HA persons
(linked to users) are the people Nonna can call, their HA person picture is their photo, their
phones are the HA app installs attached to the person. Only the people hidden from the tablet,
their order, and which Immich account is whose are stored here (contacts.json)."""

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


# ---------------------------------------------------------------- hidden contacts and their order
def _contacts_file():
    try:
        data = json.loads(CONTACTS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    hide = [x for x in data.get("hidden", []) if isinstance(x, str)] if isinstance(data.get("hidden"), list) else []
    order = [x for x in data.get("order", []) if isinstance(x, str)] if isinstance(data.get("order"), list) else []
    links = data.get("immich") if isinstance(data.get("immich"), dict) else {}
    links = {k: v for k, v in links.items() if isinstance(k, str) and isinstance(v, str)}
    return {"hidden": hide, "order": order, "immich": links}


def _save_contacts(data):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CONTACTS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps({"hidden": sorted(set(data["hidden"])), "order": data["order"],
                               "immich": data.get("immich", {})}, indent=2), encoding="utf-8")
    tmp.replace(CONTACTS_FILE)


def hidden():
    return set(_contacts_file()["hidden"])


def set_hidden(person_id, hide):
    with _lock:
        data = _contacts_file()
        ids = set(data["hidden"])
        (ids.add if hide else ids.discard)(person_id)
        data["hidden"] = sorted(ids)
        _save_contacts(data)


def set_order(person_ids):
    """The order of the people on the tablet's call screen (and the Family page)."""
    with _lock:
        data = _contacts_file()
        seen = set()
        data["order"] = [x for x in person_ids if not (x in seen or seen.add(x))]
        _save_contacts(data)


def forget(person_id):
    """A removed person leaves no trace in contacts.json."""
    with _lock:
        data = _contacts_file()
        data["hidden"] = [x for x in data["hidden"] if x != person_id]
        data["order"] = [x for x in data["order"] if x != person_id]
        data["immich"].pop(person_id, None)
        _save_contacts(data)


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

    saved = _contacts_file()
    hide, order = set(saved["hidden"]), {pid: i for i, pid in enumerate(saved["order"])}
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
    # The saved order first (set on the Family page), then everyone else: family, then admins, by name.
    out.sort(key=lambda x: (order.get(x["id"], len(order)), x["admin"], x["name"].casefold()))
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


def rename_person(person_id, name):
    """New name for a person, and for their HA user (the name HA shows when they log in).
    Returns the old name."""
    with ha.Ws(env("HA_TOKEN")) as ws:
        person, user = _person_and_user(ws, person_id)
        # person/update replaces the device trackers and picture unless they are passed along.
        ws.call("person/update", person_id=person_id, name=name, user_id=person.get("user_id"),
                device_trackers=person.get("device_trackers") or [], picture=person.get("picture"))
        if user and not user.get("system_generated"):
            ws.call("config/auth/update", user_id=user["id"], name=name)
    return person.get("name") or ""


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


# ---------------------------------------------------------------- actions (Status and Family pages)
NOTE_ENTITY = "input_text.nonna_latest_note"
RING_ENTITY = "input_boolean.nonnahub_incoming_call"
NOTE_MAX = 255  # input_text max in homeassistant/packages/nonnahub.yaml
TEST_TEXT = {
    "en": ("NonnaHub test", "Test from the NonnaHub dashboard: this phone receives {senior}'s alerts and calls."),
    "fr": ("Test NonnaHub", "Test depuis le tableau de bord NonnaHub : ce téléphone reçoit les alertes et appels de {senior}."),
}


def _service(domain, service, data):
    code, res = ha.http("POST", f"/api/services/{domain}/{service}", data, token=env("HA_TOKEN"), timeout=10)
    if code == 401:
        raise ha.TokenRefused()
    if code != 200:
        raise ha.HaError(f"{domain}.{service}", {"message": f"HTTP {code}"})
    return res


def set_note(text):
    _service("input_text", "set_value", {"entity_id": NOTE_ENTITY, "value": text})


def ring(on):
    _service("input_boolean", "turn_on" if on else "turn_off", {"entity_id": RING_ENTITY})


def test_phone(entity_id, lang=None, senior="Nonna"):
    """Send a test notification to one phone (a mobile_app device tracker). False if HA does not
    know that phone, or it has no notify action."""
    with ha.Ws(env("HA_TOKEN")) as ws:
        entry = next((e for e in ws.call("config/entity_registry/list")
                      if e["entity_id"] == entity_id and e.get("platform") == "mobile_app"), None)
    device = (entry or {}).get("device_id") or ""
    if not re.fullmatch(r"[0-9a-f]{32}", device):
        return False
    # The notify action is named after the device, slugified by HA itself (same as the scripts).
    code, slug = ha.http("POST", "/api/template", {"template": f"{{{{ device_attr('{device}', 'name') | slugify }}}}"},
                         token=env("HA_TOKEN"), timeout=10)
    slug = slug.decode() if isinstance(slug, bytes) else str(slug or "")
    if code != 200 or not re.fullmatch(r"[a-z0-9_]+", slug):
        return False
    title, message = TEST_TEXT.get(lang if lang in TEST_TEXT else env("NONNA_LANG"), TEST_TEXT["en"])
    code, _ = ha.http("POST", f"/api/services/notify/mobile_app_{slug}", {
        "title": title, "message": message.format(senior=senior),
        "data": {"ttl": 0, "priority": "high"}}, token=env("HA_TOKEN"), timeout=10)
    return code == 200


def _person_and_user(ws, person_id):
    person = next((p for p in (ws.call("person/list") or {}).get("storage", []) if p["id"] == person_id), None)
    if person is None:
        raise LookupError(person_id)
    user = next((u for u in ws.call("config/auth/list") if u["id"] == person.get("user_id")), None)
    return person, user


def is_admin_user(user):
    return bool(user and (user.get("is_owner") or ADMIN_GROUP in (user.get("group_ids") or [])))


def remove_person(person_id):
    """Remove a family member from Home Assistant: their phones (so they stop getting alerts),
    their person and picture, and their user. Administrators are refused (PermissionError):
    they are managed in Home Assistant. Returns the number of phones removed."""
    token = env("HA_TOKEN")
    with ha.Ws(token) as ws:
        person, user = _person_and_user(ws, person_id)
        if is_admin_user(user):
            raise PermissionError("admin")
        # Each phone is a mobile_app config entry; HA keeps pushing to it even once the user is
        # gone, so it must go too. Only the phones attached to this person.
        trackers = set(person.get("device_trackers") or [])
        devices = {e.get("device_id") for e in ws.call("config/entity_registry/list")
                   if e["entity_id"] in trackers and e.get("platform") == "mobile_app"}
        app_entries = {e["entry_id"] for e in ws.call("config_entries/get", domain="mobile_app")}
        entries = {c for d in ws.call("config/device_registry/list") if d["id"] in devices
                   for c in d.get("config_entries") or [] if c in app_entries}
        for entry_id in entries:
            code, _ = ha.http("DELETE", f"/api/config/config_entries/entry/{entry_id}", token=token, timeout=20)
            if code != 200:
                raise ha.HaError("remove phone", {"message": f"HTTP {code}"})
        ws.call("person/delete", person_id=person_id)
        if user and not user.get("system_generated"):
            ws.call("config/auth/delete", user_id=user["id"])
        old = PICTURE_RE.match(person.get("picture") or "")
        if old:
            try:
                ws.call("image/delete", image_id=old.group(1))
            except ha.HaError:
                pass
    forget(person_id)
    return len(entries)


def reset_ha_password(person_id, password):
    """New Home Assistant password for a family member (not an administrator). Their logged-in
    phones stay logged in (HA keeps their refresh tokens)."""
    with ha.Ws(env("HA_TOKEN")) as ws:
        person, user = _person_and_user(ws, person_id)
        if not user or user.get("system_generated"):
            raise LookupError(person_id)
        if is_admin_user(user):
            raise PermissionError("admin")
        ws.call("config/auth_provider/homeassistant/admin_change_password", user_id=user["id"], password=password)
        login = next((c for c in user.get("credentials") or [] if c.get("type") == "homeassistant"), None)
        return person.get("name") or user.get("name"), user.get("username") or (login or {}).get("username")


# ---------------------------------------------------------------- Immich
def immich(method, path, body=None, timeout=15):
    """(status, parsed JSON); status None when Immich does not answer at all (stopped, starting)."""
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
    except (OSError, ValueError):  # refused, timed out, not JSON
        return None, None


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


def immich_match(im, person_id, name):
    """The family's Immich account for a Home Assistant person. The link saved in contacts.json
    first; else the one non-admin Immich user with the same name (the installer and the dashboard
    create both with the same name), which is then saved, so renaming either side keeps it."""
    if not im:
        return None
    users = {u["id"]: u for u in im["users"]}
    links = _contacts_file()["immich"]
    if links.get(person_id) in users:
        return users[links[person_id]]
    taken = {v for k, v in links.items() if k != person_id}
    found = [u for u in im["users"] if u["id"] not in taken
             and u["name"].strip().casefold() == (name or "").strip().casefold()]
    if len(found) != 1:
        return None
    link_immich(person_id, found[0]["id"])
    return found[0]


def link_immich(person_id, immich_id):
    """Save (or, with None, forget) which Immich account is this person's."""
    with _lock:
        data = _contacts_file()
        if immich_id:
            data["immich"] = {k: v for k, v in data["immich"].items() if v != immich_id}
            data["immich"][person_id] = immich_id
        else:
            data["immich"].pop(person_id, None)
        _save_contacts(data)


def set_immich_name(user_id, name):
    code, _ = immich("PUT", f"/admin/users/{user_id}", {"name": name})
    return code == 200


def remove_immich_user(user_id):
    """Immich's own soft delete: the account and the photos it uploaded go after Immich's
    deletion delay (Administration > Users can restore it until then)."""
    code, _ = immich("DELETE", f"/admin/users/{user_id}", {"force": False})
    return code in (200, 204)


def set_immich_password(user_id, password):
    code, _ = immich("PUT", f"/admin/users/{user_id}", {"password": password, "shouldChangePassword": False})
    return code == 200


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
