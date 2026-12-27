"""What people.py and server.py need around the accounts: the rules for names and passwords, who is
hidden from the tablet and in which order (contacts.json), the people and phones of Home Assistant,
and the note and the ringing, which still go through it."""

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

DATA_DIR = Path(os.environ.get("NONNA_ADMIN_DATA", "/data"))
CONTACTS_FILE = DATA_DIR / "contacts.json"
ADMIN_GROUP, USER_GROUP = "system-admin", "system-users"
PICTURE_RE = re.compile(r"^/api/image/serve/([0-9a-f]{32})/(original|\d+x\d+)$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_lock = threading.Lock()


def env(name):
    return os.environ.get(name, "")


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
    return {"hidden": hide, "order": order}


def _save_contacts(data):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = CONTACTS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps({"hidden": sorted(set(data["hidden"])), "order": data["order"]}, indent=2),
                   encoding="utf-8")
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
        _save_contacts(data)


# ---------------------------------------------------------------- Home Assistant
def links(ws):
    """user ID -> its Home Assistant person: {contact (person ID), entity, picture (image ID)}."""
    entity = {e.get("unique_id"): e["entity_id"] for e in ws.call("config/entity_registry/list")
              if e.get("platform") == "person"}
    out = {}
    for p in (ws.call("person/list") or {}).get("storage", []):
        if p.get("user_id"):
            m = PICTURE_RE.match(p.get("picture") or "")
            out[p["user_id"]] = {"contact": p["id"], "entity": entity.get(p["id"], "person." + p["id"]),
                                 "picture": m.group(1) if m else None}
    return out


def ha_phones(ws):
    """The Home Assistant app installs: (user ID -> its phones, those attached to nobody), and the
    owner's user ID."""
    devices = {d["id"]: d for d in ws.call("config/device_registry/list")}
    trackers = {e["entity_id"]: e.get("device_id") for e in ws.call("config/entity_registry/list")
                if e.get("platform") == "mobile_app" and e["entity_id"].startswith("device_tracker.")}

    def phone(entity_id):
        d = devices.get(trackers.get(entity_id)) or {}
        return {"entity": entity_id, "name": d.get("name_by_user") or d.get("name") or entity_id}

    phones, attached = {}, set()
    for p in (ws.call("person/list") or {}).get("storage", []):
        mine = [t for t in p.get("device_trackers") or [] if t in trackers]
        attached.update(mine)
        if p.get("user_id"):
            phones[p["user_id"]] = [phone(t) for t in mine]
    owner = next((u["id"] for u in ws.call("config/auth/list") if u.get("is_owner")), None)
    return phones, [phone(t) for t in trackers if t not in attached], owner


def has_ha_phone(user_id):
    """For alerts.py: does Home Assistant's own alert reach this person? False when it doesn't say."""
    try:
        with ha.Ws(env("HA_TOKEN"), timeout=5) as ws:
            return bool(ha_phones(ws)[0].get(user_id))
    except (OSError, ha.HaError, ha.TokenRefused):
        return False


def image(image_id, size):
    """The picture's bytes (HA's image view needs no token) and its content type."""
    code, data = ha.http("GET", f"/api/image/serve/{image_id}/{size}x{size}")
    if code != 200 or not isinstance(data, bytes):
        return None, None
    return data, image_type(data)


def image_type(data):
    return "image/png" if data[:4] == b"\x89PNG" else "image/gif" if data[:3] == b"GIF" else "image/jpeg"


def rename_ha_person(ws, user_id, name):
    """New name for a person and for their user in Home Assistant, if they are there."""
    person, user = _person_and_user(ws, user_id)
    if person:
        # person/update replaces the device trackers and picture unless they are passed along.
        ws.call("person/update", person_id=person["id"], name=name, user_id=user_id,
                device_trackers=person.get("device_trackers") or [], picture=person.get("picture"))
    if user:
        ws.call("config/auth/update", user_id=user_id, name=name)


def add_ha_person(ws, name, username, password):
    """Non-admin user + login + person in Home Assistant."""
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


def ringing():
    """True, False, or None when Home Assistant doesn't say."""
    code, st = ha.http("GET", f"/api/states/{RING_ENTITY}", token=env("HA_TOKEN"), timeout=5)
    state = st.get("state") if code == 200 and isinstance(st, dict) else None
    return {"on": True, "off": False}.get(state)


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


def _person_and_user(ws, user_id):
    """Someone's Home Assistant person and user; None for what isn't there."""
    person = next((p for p in (ws.call("person/list") or {}).get("storage", []) if p.get("user_id") == user_id), None)
    return person, next((u for u in ws.call("config/auth/list") if u["id"] == user_id), None)


def is_admin_user(user):
    return bool(user and (user.get("is_owner") or ADMIN_GROUP in (user.get("group_ids") or [])))


def remove_ha_person(ws, user_id):
    """Remove someone from Home Assistant: their phones (so they stop getting alerts), their person
    and picture, and their user. PermissionError for its owner and for the user HA_TOKEN belongs to:
    NonnaHub couldn't use it any more. Returns the number of phones removed."""
    person, user = _person_and_user(ws, user_id)
    if user and (user.get("is_owner") or user_id == (ws.call("auth/current_user") or {}).get("id")):
        raise PermissionError("owner")
    entries = set()
    if person:
        # Each phone is a mobile_app config entry; HA keeps pushing to it even once the user is
        # gone, so it must go too. Only the phones attached to this person.
        trackers = set(person.get("device_trackers") or [])
        devices = {e.get("device_id") for e in ws.call("config/entity_registry/list")
                   if e["entity_id"] in trackers and e.get("platform") == "mobile_app"}
        app_entries = {e["entry_id"] for e in ws.call("config_entries/get", domain="mobile_app")}
        entries = {c for d in ws.call("config/device_registry/list") if d["id"] in devices
                   for c in d.get("config_entries") or [] if c in app_entries}
        for entry_id in entries:
            code, _ = ha.http("DELETE", f"/api/config/config_entries/entry/{entry_id}", token=env("HA_TOKEN"), timeout=20)
            if code != 200:
                raise ha.HaError("remove phone", {"message": f"HTTP {code}"})
        ws.call("person/delete", person_id=person["id"])
    if user:
        ws.call("config/auth/delete", user_id=user_id)
    old = PICTURE_RE.match((person or {}).get("picture") or "")
    if old:
        try:
            ws.call("image/delete", image_id=old.group(1))
        except ha.HaError:
            pass
    return len(entries)


# ---------------------------------------------------------------- status
def service_checks():
    """(name, url, ok(code)) for each service, reached from inside the Docker network."""
    checks = [("hub", "http://hub:80/config.json", lambda c: c == 200),
              ("homeassistant", ha.HA_URL + "/manifest.json", lambda c: c == 200)]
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
