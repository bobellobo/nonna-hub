"""NonnaHub's accounts: the family and the administrators.

<DATA_DIR>/admin/accounts.json (mode 0600): {"accounts": [{
    id           sessions, notifications, photos and the tablet's calls refer to it
    name, username, admin
    password     a scrypt hash
    since        sessions opened before this time are over (set by a new password)
    photo        a tag of the photo in faces/<id>, "" when there is none
}]}

The file is read again each time, so the server sees what the installer's command (people.py)
changes."""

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


# ---------------------------------------------------------------- changes
def update(user_id, **fields):
    with _change() as items:
        for a in items:
            if a["id"] == user_id:
                a.update(fields)


def set_password(user_id, password):
    """A new password: it also ends the sessions opened until now."""
    update(user_id, password=hash_password(password), since=time.time())


def add(name, username, password, admin=False):
    """Returns the new account. ValueError when the username is taken."""
    account = {"id": secrets.token_hex(16), "name": name, "username": username, "admin": admin,
               "password": hash_password(password), "photo": ""}
    with _change() as items:
        if any(a["username"] == username for a in items):
            raise ValueError("username_taken")
        items.append(account)
    return account


def remove(user_id):
    with _change() as items:
        items[:] = [a for a in items if a["id"] != user_id]
        _one_left(items)


def set_admin(user_id, admin):
    with _change() as items:
        for a in items:
            if a["id"] == user_id:
                a["admin"] = bool(admin)
        _one_left(items)


def _one_left(items):
    """Two administrators removing each other at once: raised before the change is saved."""
    if not any(a["admin"] for a in items):
        raise PermissionError("last_admin")
