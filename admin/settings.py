"""Settings changed from the dashboard, on top of docker/.env (which this container can't write).

Stored in <DATA_DIR>/admin/settings.json. An empty value means "the setup's value" (.env). The
tablet reads the result from GET /api/settings, on top of its static /config.json, so it still
starts with the setup's values if this container is down. The ring duration lives in Home
Assistant (input_number.nonnahub_ring_minutes), where the ring automation reads it."""

import json
import threading

import family
import ha

env = family.env
FILE = family.DATA_DIR / "settings.json"
LANGS = ("en", "fr")
NOTE_SIZES = ("normal", "large", "larger")
RING_ENTITY = "input_number.nonnahub_ring_minutes"
RING_DEFAULT, RING_MAX = 3, 10  # 0 in Home Assistant = the default (a fresh input_number starts at its minimum)
DEFAULTS = {"senior_name": "", "tablet_lang": "", "show_call": True, "show_photos": True, "note_size": "normal"}
_lock = threading.Lock()


def load():
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    out = dict(DEFAULTS)
    name = data.get("senior_name")
    if isinstance(name, str) and (not name or family.is_name(name)):
        out["senior_name"] = name.strip()
    if data.get("tablet_lang") in LANGS:
        out["tablet_lang"] = data["tablet_lang"]
    for key in ("show_call", "show_photos"):
        if isinstance(data.get(key), bool):
            out[key] = data[key]
    if data.get("note_size") in NOTE_SIZES:
        out["note_size"] = data["note_size"]
    return out


def save(values):
    with _lock:
        family.DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(values, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(FILE)


def senior():
    """The senior's name: the dashboard's setting, else the setup's, else "Nonna"."""
    return load()["senior_name"] or env("SENIOR_NAME") or "Nonna"


def validate(body):
    """The new settings from the dashboard's form: (values, errors)."""
    values, errors = load(), {}
    if "senior_name" in body:
        name = " ".join(str(body["senior_name"] or "").split())
        if name and not family.is_name(name):
            errors["senior_name"] = "name_invalid"
        values["senior_name"] = name
    if "tablet_lang" in body:
        lang = str(body["tablet_lang"] or "")
        if lang and lang not in LANGS:
            errors["tablet_lang"] = "invalid"
        values["tablet_lang"] = lang
    for key in ("show_call", "show_photos"):
        if key in body:
            values[key] = bool(body[key])
    if "note_size" in body:
        if body["note_size"] not in NOTE_SIZES:
            errors["note_size"] = "invalid"
        else:
            values["note_size"] = body["note_size"]
    if "ring_minutes" in body:
        try:
            minutes = int(body["ring_minutes"])
        except (TypeError, ValueError):
            minutes = -1
        if not 1 <= minutes <= RING_MAX:
            errors["ring_minutes"] = "invalid"
    return values, errors


def ring_minutes():
    """The ring duration set in Home Assistant, or None if HA doesn't have the entity yet (its
    package is read at start-up: `./INSTALL.sh update` restarts it)."""
    code, st = ha.http("GET", f"/api/states/{RING_ENTITY}", token=env("HA_TOKEN"), timeout=5)
    if code == 401:
        raise ha.TokenRefused()
    if code != 200 or not isinstance(st, dict):
        return None
    try:
        minutes = int(float(st.get("state")))
    except (TypeError, ValueError):
        return None
    return minutes if 1 <= minutes <= RING_MAX else RING_DEFAULT


def set_ring_minutes(minutes):
    code, _ = ha.http("POST", "/api/services/input_number/set_value",
                      {"entity_id": RING_ENTITY, "value": minutes}, token=env("HA_TOKEN"), timeout=10)
    if code == 401:
        raise ha.TokenRefused()
    if code != 200:
        raise ha.HaError(f"input_number.set_value answered {code}")


def for_dashboard():
    """The Settings page: current values, the setup's values they replace, what is set up."""
    out = {"values": load(), "setup": {"senior_name": env("SENIOR_NAME"), "lang": env("NONNA_LANG") or "en"},
           "meet": env("ENABLE_MEET") == "1", "photos": env("ENABLE_PHOTOS") == "1", "ring_max": RING_MAX,
           "ring_minutes": None, "senior": senior()}
    if out["meet"] and env("HA_TOKEN"):
        try:
            out["ring_minutes"] = ring_minutes()
        except (OSError, ha.HaError, ha.TokenRefused):
            pass  # shown as "can't be changed right now"
    return out


def for_tablet():
    """What the tablet applies on top of /config.json (no secrets)."""
    s = load()
    return {"seniorName": s["senior_name"], "lang": s["tablet_lang"], "showCall": s["show_call"],
            "showPhotos": s["show_photos"], "noteSize": s["note_size"]}
