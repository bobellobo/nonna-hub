"""The people of NonnaHub: its accounts (accounts.py) with what goes with them: photo, place on the
tablet (family.py, contacts.json), phones. Used by the dashboard, the tablet's call screen, the
alerts, and the installer.

NonnaHub's accounts are the list. Home Assistant follows while it is still there: adding or removing
someone, a new name or password is done there first, then here, so nothing is half-done when it
refuses. Someone new in Home Assistant is added here (sync); nothing it says ever removes, renames or
promotes anyone here. An administrator of NonnaHub is not one in Home Assistant.

Also a command, for the installer (installer/steps.py), run in the admin container:
    python people.py list
    python people.py reset USERNAME-OR-NAME     a new password (./INSTALL.sh password)
    python people.py add NAME USERNAME          password in NONNA_NEW_PASSWORD
    python people.py learn USERNAME             the password Home Assistant just accepted, same variable
Each prints one "@@result <JSON>" line."""

import hashlib
import json
import os
import sys
import threading

import accounts
import family
import ha
import photos
import push

FACES = family.DATA_DIR / "faces"
MAX_FACE = 2 * 1024 * 1024
HA_ERRORS = (OSError, ha.HaError, ha.TokenRefused, ValueError)
_lock = threading.RLock()  # a removal must not cross a sync that still has the old list


class Refused(Exception):
    """Not allowed; str() is the code the dashboard explains."""


# ---------------------------------------------------------------- Home Assistant -> here
def sync():
    """Add the people Home Assistant has and we don't, link everyone to their Home Assistant person
    (the tablet's calls name it) and fetch missing photos. False when it doesn't answer."""
    with _lock:
        try:
            with ha.Ws(family.env("HA_TOKEN"), timeout=5) as ws:
                users, links = ws.call("config/auth/list"), family.links(ws)
        except HA_ERRORS:
            return False
        if not accounts.absorb(users or [], links):
            return False
        for a in accounts.listing():
            if "photo" not in a:
                picture = (links.get(a["id"]) or {}).get("picture")
                try:
                    data = family.image(picture, 512)[0] if picture else None
                except OSError:
                    continue  # next time
                if picture and not data:
                    continue
                accounts.update(a["id"], photo=_save_face(a["id"], data) if data and len(data) <= MAX_FACE else "")
        return True


def _save_face(user_id, data):
    FACES.mkdir(parents=True, exist_ok=True)
    photos._write(FACES / user_id, data)
    return hashlib.sha256(data).hexdigest()[:12]


# ---------------------------------------------------------------- reading
def _ordered(items):
    """The order chosen on the Family page first, then the family, then administrators, by name."""
    saved = family._contacts_file()
    order = {pid: i for i, pid in enumerate(saved["order"])}
    return sorted(items, key=lambda a: (order.get(accounts.contact(a), len(order)), a["admin"], a["name"].casefold())), \
        set(saved["hidden"])


def overview(me=None):
    """For the dashboard: everyone, and the Home Assistant app installs attached to nobody. The
    phones are Home Assistant's to tell: "ha" is False when it doesn't answer."""
    try:
        with ha.Ws(family.env("HA_TOKEN"), timeout=8) as ws:
            phones, loose, owner = family.ha_phones(ws)
        answered = True
    except HA_ERRORS:
        phones, loose, owner, answered = {}, [], None, False
    apps = [p["user"] for p in push.phones()]
    items, hide = _ordered(accounts.listing())
    return {"ha": answered, "loose_phones": loose, "people": [{
        "id": accounts.contact(a), "name": a["name"], "username": a["username"], "admin": a["admin"],
        "you": a["id"] == me, "ha_owner": a["id"] == owner, "login": accounts.state(a),
        "photo": a.get("photo") or None, "phones": phones.get(a["id"], []), "app_phones": apps.count(a["id"]),
        "on_tablet": accounts.contact(a) not in hide} for a in items]}


def contacts():
    """The people on the tablet's call screen: only what the tablet needs."""
    items, hide = _ordered(accounts.listing())
    if not items or any("contact" not in a for a in items):
        # Right after an update, before the first sync: who is hidden isn't known yet. The tablet
        # then calls everyone, as when Home Assistant didn't answer.
        raise ha.HaError("contacts", {"message": "accounts not ready"})
    return [{"id": a["contact"], "entity_id": a["entity"], "name": a["name"],
             "photo": f"api/contacts/{a['contact']}/photo" if a.get("photo") else None}
            for a in items if a["contact"] not in hide]


def face(contact):
    """(bytes, content type) of someone's photo, or (None, None)."""
    a = accounts.by_contact(contact)
    try:
        data = (FACES / a["id"]).read_bytes() if a and a.get("photo") else None
    except OSError:
        data = None
    return (data, family.image_type(data)) if data else (None, None)


# ---------------------------------------------------------------- changes (dashboard, installer)
def _get(contact):
    a = accounts.by_contact(contact)
    if not a:
        raise LookupError(contact)
    return a


def add(name, username, password):
    """A new family member. Returns whether Home Assistant also has the matching person. Raises
    ValueError when the username is taken."""
    with _lock:
        if accounts.find(username):
            raise ValueError("username_taken")
        with ha.Ws(family.env("HA_TOKEN")) as ws:
            user_id, person_ok = family.add_ha_person(ws, name, username, password)
        accounts.add(user_id, name, username, password)
        sync()  # its Home Assistant person; otherwise at the next one
    return person_ok


def rename(contact, name):
    a = _get(contact)
    with ha.Ws(family.env("HA_TOKEN")) as ws:
        family.rename_ha_person(ws, a["id"], name)
    accounts.update(a["id"], name=name)


def set_photo(contact, data):
    """Raises photos.PhotoError when it isn't a JPEG."""
    a = _get(contact)
    clean, _, _ = photos.clean_jpeg(data, 4096)
    if len(clean) > MAX_FACE:
        raise photos.PhotoError("too_big")
    accounts.update(a["id"], photo=_save_face(a["id"], clean))


def set_admin(contact, admin, me):
    """me: the administrator who does it. Never on oneself, so there is always one left."""
    a = _get(contact)
    if a["id"] == me:
        raise Refused("self")
    accounts.set_admin(a["id"], admin)


def new_password(contact, password, me):
    """A password chosen for someone else. Returns the account."""
    a = _get(contact)
    if a["id"] == me:
        raise Refused("self")
    accounts.change_password(a, password)
    return a


def remove(contact, me):
    """Remove someone here and in Home Assistant, phones included (it would keep alerting them).
    Returns the account and how many phones."""
    with _lock:
        a = _get(contact)
        if a["id"] == me:
            raise Refused("self")
        try:
            with ha.Ws(family.env("HA_TOKEN")) as ws:
                phones = family.remove_ha_person(ws, a["id"])
        except PermissionError:
            raise Refused("ha_owner") from None
        accounts.remove(a["id"])
    family.forget(contact)
    try:
        (FACES / a["id"]).unlink()
    except OSError:
        pass
    return a, phones


# ---------------------------------------------------------------- the command
def main(argv):
    def result(**out):
        print("@@result " + json.dumps(out, ensure_ascii=False))
        return 0 if out.get("ok") else 1

    cmd, args = (argv[1] if len(argv) > 1 else ""), argv[2:]
    secret = os.environ.get("NONNA_NEW_PASSWORD", "")
    if (cmd, len(args)) not in (("list", 0), ("reset", 1), ("add", 2), ("learn", 1)):
        print(__doc__)
        return 2
    answered = sync()
    items = accounts.listing()
    listed = [{"name": a["name"], "username": a["username"], "admin": a["admin"], "state": accounts.state(a)}
              for a in items]
    if cmd == "list":
        return result(ok=True, ha=answered, accounts=listed)
    if cmd == "add":
        name, username = args[0].strip(), args[1].strip().casefold()
        if not family.is_name(name) or not family.is_username(username) or len(secret) < 8 or " " in secret:
            return result(ok=False, error="invalid", message="name, username or password not accepted")
        try:
            add(name, username, secret)
        except ValueError:
            return result(ok=False, error="username_taken", message=f"the username '{username}' is already used")
        except HA_ERRORS as e:
            return result(ok=False, error="ha_failed", message=f"Home Assistant: {e}"[:200])
        return result(ok=True)
    if cmd == "learn":
        a = accounts.find(args[0])
        if not a or not secret:
            return result(ok=False, error="unknown")
        if not a.get("password") and not a.get("mfa"):
            accounts.set_password(a["id"], secret, over=False)
        return result(ok=True)
    asked = args[0].strip().casefold()
    found = [a for a in items if a["username"] == asked] or [a for a in items if a["name"].casefold() == asked]
    if len(found) != 1:
        return result(ok=False, error="which" if found else "unknown", accounts=listed)
    a, password, in_ha = found[0], family.readable_password(), True
    try:
        accounts.change_password(a, password)
    except HA_ERRORS:
        in_ha = False  # still the way back into the dashboard
    accounts.set_password(a["id"], password)  # two-factor or not: whoever runs this owns the server
    return result(ok=True, name=a["name"], username=a["username"], password=password, ha=in_ha,
                  mfa=bool(a.get("mfa")))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
