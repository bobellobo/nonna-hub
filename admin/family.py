"""What the other modules need around the accounts: the rules for names and passwords, who is hidden
from the tablet and in which order (contacts.json), and whether the services answer."""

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

DATA_DIR = Path(os.environ.get("NONNA_ADMIN_DATA", "/data"))
CONTACTS_FILE = DATA_DIR / "contacts.json"
_lock = threading.Lock()


def env(name):
    return os.environ.get(name, "")


def write_json(path, data):
    """Written aside, then renamed: never half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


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
    write_json(CONTACTS_FILE, {"hidden": sorted(set(data["hidden"])), "order": data["order"]})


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


# ---------------------------------------------------------------- status
def service_checks():
    """(name, url, ok(code)) for each service, reached from inside the Docker network."""
    checks = [("hub", "http://hub:80/config.json", lambda c: c == 200)]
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
