"""NonnaHub's own accounts: the family and the administrators, on the way to doing without Home
Assistant (docs/ROADMAP.md).

<DATA_DIR>/admin/accounts.json (mode 0600): {"accounts": [{
    id           the Home Assistant user ID, kept: sessions, notifications and photos refer to it
    name, username, admin
    password     a scrypt hash, or missing until NonnaHub has seen the password once
    mfa          true: logs in with a two-factor code, still checked by Home Assistant
    since        sessions opened before this time are over (set by a new password)
    contact      its ID on the dashboard and the tablet (the Home Assistant person's; contacts.json)
    entity       its Home Assistant person entity: the tablet's calls name it
    photo        a tag of the photo in faces/<id>, "" when there is none
}]}

This file is the list of people; people.py keeps Home Assistant in step while it is still there.
Passwords from before are copied at a login, which Home Assistant checks one last time (server.py,
check_login). The file is read again each time, so the server sees what the installer's command
(people.py) changes."""

import base64
import contextlib
import fcntl
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

import family
import ha

STORE = Path(os.environ.get("NONNA_ADMIN_DATA", "/data")) / "accounts.json"
N, R, P = 2 ** 15, 8, 1  # scrypt: about 0.3 s and 32 MB per password on a small server
_lock = threading.RLock()
_hashing = threading.Lock()  # one at a time: many logins at once must not use up the memory


# ---------------------------------------------------------------- passwords
def _scrypt(password, salt, n, r, p):
    with _hashing:
        return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, maxmem=256 * n * r, dklen=32)


def hash_password(password):
    salt = os.urandom(16)
    key = _scrypt(password, salt, N, R, P)
    return "$".join(["scrypt", str(N), str(R), str(P), base64.b64encode(salt).decode(), base64.b64encode(key).decode()])


_nobody = None


def verify(account, password):
    """Is this the account's password? As slow for an unknown account (None) as for a real one,
    so the time doesn't tell which usernames exist."""
    global _nobody
    stored = (account or {}).get("password")
    if not stored:
        _nobody = _nobody or hash_password(secrets.token_hex(8))
    _, n, r, p, salt, key = (stored or _nobody).split("$")
    same = hmac.compare_digest(_scrypt(password, base64.b64decode(salt), int(n), int(r), int(p)), base64.b64decode(key))
    return same and bool(stored)


# ---------------------------------------------------------------- the file
def _load():
    try:
        data = json.loads(STORE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    # Any other problem (unreadable, damaged) is raised: starting again from nothing would lose
    # every password.
    return data["accounts"]


@contextlib.contextmanager
def _change():
    """The accounts, to change in place; saved at the end if they changed. Alone: the command
    above may run while the server does."""
    STORE.parent.mkdir(parents=True, exist_ok=True)
    with _lock, open(STORE.with_name(STORE.name + ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        items = _load()
        before = json.dumps(items)
        yield items
        if json.dumps(items) == before:
            return
        tmp = STORE.with_name(STORE.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"accounts": items}, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STORE)


def listing():
    return _load()


def get(user_id):
    return next((a for a in _load() if a["id"] == user_id), None)


def find(username):
    username = username.strip().casefold()
    return next((a for a in _load() if a["username"] == username), None)


def set_password(user_id, password, over=True):
    """over: end the sessions opened until now (a new password, not a copied one)."""
    hashed = hash_password(password)
    with _change() as items:
        for a in items:
            if a["id"] == user_id:
                a["password"] = hashed
                a.pop("mfa", None)
                if over:
                    a["since"] = time.time()


def end_sessions(user_id):
    with _change() as items:
        for a in items:
            if a["id"] == user_id:
                a["since"] = time.time()


def set_mfa(user_id):
    """This account has a two-factor code in Home Assistant: never keep its password here, or the
    code would no longer be asked."""
    with _change() as items:
        for a in items:
            if a["id"] == user_id:
                a["mfa"] = True
                a.pop("password", None)


def by_contact(contact_id):
    return next((a for a in _load() if contact(a) == contact_id), None)


def contact(a):
    return a.get("contact") or a["id"]


def state(a):
    """own (its password is here), mfa, or waiting (Home Assistant still has to check it)."""
    return "own" if a.get("password") else "mfa" if a.get("mfa") else "waiting"


# ---------------------------------------------------------------- changes
def update(user_id, **fields):
    with _change() as items:
        for a in items:
            if a["id"] == user_id:
                a.update(fields)


def add(user_id, name, username, password):
    hashed = hash_password(password)
    with _change() as items:
        items.append({"id": user_id, "name": name, "username": username, "admin": False, "password": hashed,
                      "contact": user_id, "entity": "person." + user_id, "photo": ""})


def remove(user_id):
    with _change() as items:
        items[:] = [a for a in items if a["id"] != user_id]


def set_admin(user_id, admin):
    with _change() as items:
        for a in items:
            if a["id"] == user_id:
                a["admin"] = bool(admin)
        if not any(a["admin"] for a in items):  # two administrators removing each other at once
            raise PermissionError("last_admin")


def absorb(users, links):
    """Add Home Assistant's users that aren't here, and link each account to its person
    (links: user ID -> {contact, entity}). False when Home Assistant's list makes no sense."""
    users = [u for u in users if u.get("username") and u.get("is_active", True) and not u.get("system_generated")]
    if not users:  # there is always an owner
        return False
    with _change() as items:
        ids, names = {a["id"] for a in items}, {a["username"] for a in items}
        for u in users:
            username = u["username"].strip().casefold()
            if u["id"] not in ids and username not in names:
                items.append({"id": u["id"], "name": u.get("name") or username, "username": username,
                              "admin": family.is_admin_user(u)})
        for a in items:
            if a.get("contact") in (None, a["id"]):
                link = links.get(a["id"]) or {}
                a["contact"], a["entity"] = link.get("contact") or a["id"], link.get("entity") or "person." + a["id"]
    return True


# ---------------------------------------------------------------- Home Assistant
def change_password(account, password):
    """A new password chosen for this account, in Home Assistant too while it is there (its app
    uses it). Raises HaError or OSError, with nothing changed here, when Home Assistant refuses or
    doesn't answer. An account with two-factor codes keeps being checked by Home Assistant."""
    with ha.Ws(family.env("HA_TOKEN"), timeout=10) as ws:
        try:
            ws.call("config/auth_provider/homeassistant/admin_change_password", user_id=account["id"], password=password)
        except ha.HaError as e:
            if e.code not in ("user_not_found", "credentials_not_found"):  # gone there, still here
                raise
    if account.get("mfa"):
        end_sessions(account["id"])
    else:
        set_password(account["id"], password)
