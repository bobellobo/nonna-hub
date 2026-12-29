"""Settings changed from the dashboard, on top of docker/.env (which this container can't write).

Stored in <DATA_DIR>/admin/settings.json. An empty value means "the setup's value" (.env). The
tablet reads the result from GET /api/settings, on top of its static /config.json, so it still
starts with the setup's values if this container is down."""

import json
import threading

import family

env = family.env
FILE = family.DATA_DIR / "settings.json"
LANGS = ("en", "fr")
NOTE_SIZES = ("normal", "large", "larger")
RING_DEFAULT, RING_MAX = 3, 10  # minutes the tablet rings before it gives up
ANSWERED_TO = ("everyone", "ringer")  # who gets the "answered" alert: the family, or only the person who rang
PHOTO_MODES = ("auto", "arrows", "both", "frame")  # how the tablet plays the photos: see startSlides() in client/app.js
PHOTO_TRANSITIONS = ("fade", "slide")
PHOTO_ARROWS = ("small", "normal", "large")
PHOTO_WAITS = (1, 2, 5, 10, 30)  # minutes without a press before "arrows" shows the next photo by itself
DEFAULTS = {"senior_name": "", "tablet_lang": "", "show_call": True, "show_photos": True, "note_size": "normal",
            "ring_minutes": RING_DEFAULT, "answered_to": "everyone",
            "photo_mode": "auto", "photo_transition": "fade", "photo_wait": 5, "photo_random": False, "photo_arrows": "normal"}
_CHOICES = {"photo_arrows": PHOTO_ARROWS, "photo_mode": PHOTO_MODES, "photo_transition": PHOTO_TRANSITIONS, "photo_wait": PHOTO_WAITS}
_lock = threading.Lock()


def _is_choice(value, allowed):
    return type(value) is type(allowed[0]) and value in allowed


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
    for key in ("show_call", "show_photos", "photo_random"):
        if isinstance(data.get(key), bool):
            out[key] = data[key]
    if data.get("note_size") in NOTE_SIZES:
        out["note_size"] = data["note_size"]
    minutes = data.get("ring_minutes")
    if type(minutes) is int and 1 <= minutes <= RING_MAX:
        out["ring_minutes"] = minutes
    if data.get("answered_to") in ANSWERED_TO:
        out["answered_to"] = data["answered_to"]
    for key, allowed in _CHOICES.items():
        if _is_choice(data.get(key), allowed):
            out[key] = data[key]
    return out


def save(values):
    with _lock:
        family.write_json(FILE, values)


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
    for key in ("show_call", "show_photos", "photo_random"):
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
        else:
            values["ring_minutes"] = minutes
    if "answered_to" in body:
        if body["answered_to"] not in ANSWERED_TO:
            errors["answered_to"] = "invalid"
        else:
            values["answered_to"] = body["answered_to"]
    for key, allowed in _CHOICES.items():
        if key in body:
            if _is_choice(body[key], allowed):
                values[key] = body[key]
            else:
                errors[key] = "invalid"
    return values, errors


def ring_minutes():
    return load()["ring_minutes"]


def answered_to():
    return load()["answered_to"]


def for_dashboard():
    """The Settings page: current values, the setup's values they replace, what is set up."""
    values = load()
    return {"values": values, "setup": {"senior_name": env("SENIOR_NAME"), "lang": env("NONNA_LANG") or "en"},
            "meet": env("ENABLE_MEET") == "1", "photos": env("ENABLE_PHOTOS") == "1", "ring_max": RING_MAX,
            "photo_waits": PHOTO_WAITS,
            "ring_minutes": values["ring_minutes"], "senior": senior()}


def for_tablet():
    """What the tablet applies on top of /config.json (no secrets)."""
    s = load()
    return {"seniorName": s["senior_name"], "lang": s["tablet_lang"], "showCall": s["show_call"],
            "showPhotos": s["show_photos"], "noteSize": s["note_size"], "photoMode": s["photo_mode"],
            "photoTransition": s["photo_transition"], "photoWait": s["photo_wait"],
            "photoRandom": s["photo_random"], "photoArrows": s["photo_arrows"]}
