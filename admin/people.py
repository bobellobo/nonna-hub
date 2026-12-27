"""The people of NonnaHub: its accounts (accounts.py) with what goes with them: photo, place on the
tablet (family.py, contacts.json), phones (push.py). Used by the dashboard, the tablet's call screen
and the installer.

Also a command, for the installer (installer/steps.py), run in the admin container:
    python people.py list
    python people.py reset USERNAME-OR-NAME     a new password (./INSTALL.sh password)
    python people.py add NAME USERNAME          password in NONNA_NEW_PASSWORD
    python people.py admin NAME USERNAME        the same, for an administrator
Each prints one "@@result <JSON>" line.
    python people.py setup                      asks for the first administrator (servers without Python)"""

import getpass
import hashlib
import json
import os
import sys

import accounts
import family
import photos
import push

FACES = family.DATA_DIR / "faces"
MAX_FACE = 2 * 1024 * 1024


class Refused(Exception):
    """Not allowed; str() is the code the dashboard explains."""


def _save_face(user_id, data):
    FACES.mkdir(parents=True, exist_ok=True)
    photos._write(FACES / user_id, data)
    return hashlib.sha256(data).hexdigest()[:12]


# ---------------------------------------------------------------- reading
def _ordered(items):
    """The order chosen on the Family page first, then the family, then administrators, by name."""
    saved = family._contacts_file()
    order = {pid: i for i, pid in enumerate(saved["order"])}
    return sorted(items, key=lambda a: (order.get(a["id"], len(order)), a["admin"], a["name"].casefold())), \
        set(saved["hidden"])


def overview(me=None):
    """For the dashboard: everyone, with the phones whose family app has its notifications on."""
    phones = push.phones()
    items, hide = _ordered(accounts.listing())
    return {"people": [{
        "id": a["id"], "name": a["name"], "username": a["username"], "admin": a["admin"],
        "you": a["id"] == me, "photo": a.get("photo") or None, "on_tablet": a["id"] not in hide,
        "phones": [{"id": push.tag(p), "name": p.get("device") or ""} for p in phones if p["user"] == a["id"]]}
        for a in items]}


def contacts():
    """The people on the tablet's call screen: only what the tablet needs."""
    items, hide = _ordered(accounts.listing())
    return [{"id": a["id"], "name": a["name"],
             "photo": f"api/contacts/{a['id']}/photo" if a.get("photo") else None}
            for a in items if a["id"] not in hide]


def face(user_id):
    """Someone's photo (JPEG), or None."""
    a = accounts.get(user_id)
    try:
        return (FACES / a["id"]).read_bytes() if a and a.get("photo") else None
    except OSError:
        return None


# ---------------------------------------------------------------- changes (dashboard, installer)
def _get(user_id):
    a = accounts.get(user_id)
    if not a:
        raise LookupError(user_id)
    return a


def rename(user_id, name):
    accounts.update(_get(user_id)["id"], name=name)


def set_photo(user_id, data):
    """Raises photos.PhotoError when it isn't a JPEG."""
    a = _get(user_id)
    clean, _, _ = photos.clean_jpeg(data, 4096)
    if len(clean) > MAX_FACE:
        raise photos.PhotoError("too_big")
    accounts.update(a["id"], photo=_save_face(a["id"], clean))


def set_admin(user_id, admin, me):
    """me: the administrator who does it. Never on oneself, so there is always one left."""
    a = _get(user_id)
    if a["id"] == me:
        raise Refused("self")
    accounts.set_admin(a["id"], admin)


def new_password(user_id, password, me):
    """A password chosen for someone else. Returns the account."""
    a = _get(user_id)
    if a["id"] == me:
        raise Refused("self")
    accounts.set_password(a["id"], password)
    return a


def remove(user_id, me):
    """Returns the account that was removed."""
    a = _get(user_id)
    if a["id"] == me:
        raise Refused("self")
    accounts.remove(a["id"])
    family.forget(a["id"])
    try:
        (FACES / a["id"]).unlink()
    except OSError:
        pass
    return a


# ---------------------------------------------------------------- the command
SETUP = {
    "en": {"intro": "Your administrator account (for the dashboard and the family app)", "name": "Your name",
           "username": "Username (lowercase, no spaces)", "password": "Password (at least 8 characters, no spaces, not shown)",
           "again": "Same password again", "bad": "Not accepted, try again.", "taken": "This username is already used.",
           "done": "Administrator account created."},
    "fr": {"intro": "Votre compte administrateur (pour le tableau de bord et l'appli de la famille)", "name": "Votre nom",
           "username": "Nom d'utilisateur (minuscules, sans espaces)",
           "password": "Mot de passe (8 caractères minimum, sans espaces, non affiché)", "again": "Le même mot de passe",
           "bad": "Refusé, réessayez.", "taken": "Ce nom d'utilisateur est déjà pris.",
           "done": "Compte administrateur créé."},
}


def is_password(x):
    return len(x) >= 8 and " " not in x


def setup():
    """The first administrator, asked here: only for a server without Python, where the installer's
    steps can't run."""
    if any(a["admin"] for a in accounts.listing()):
        return 0
    t = SETUP.get(family.env("NONNA_LANG"), SETUP["en"])

    def ask(label, ok, read=input, default=""):
        while True:
            value = read(f"  {label}{f' [{default}]' if default else ''}: ").strip() or default
            if ok(value):
                return value
            print("  " + t["bad"])

    print("\n" + t["intro"])
    name = ask(t["name"], family.is_name)
    while True:
        username = ask(t["username"], lambda x: family.is_username(x.casefold()), default=family.slug(name)).casefold()
        if not accounts.find(username):
            break
        print("  " + t["taken"])
    password = ask(t["password"], is_password, getpass.getpass)
    ask(t["again"], lambda x: x == password, getpass.getpass)
    accounts.add(name, username, password, admin=True)
    print("  " + t["done"])
    return 0


def main(argv):
    def result(**out):
        print("@@result " + json.dumps(out, ensure_ascii=False))
        return 0 if out.get("ok") else 1

    cmd, args = (argv[1] if len(argv) > 1 else ""), argv[2:]
    secret = os.environ.get("NONNA_NEW_PASSWORD", "")
    if (cmd, len(args)) not in (("list", 0), ("reset", 1), ("add", 2), ("admin", 2), ("setup", 0)):
        print(__doc__)
        return 2
    if cmd == "setup":
        try:
            return setup()
        except (EOFError, KeyboardInterrupt):
            print()
            return 1
    items = accounts.listing()
    listed = [{"name": a["name"], "username": a["username"], "admin": a["admin"]} for a in items]
    if cmd == "list":
        return result(ok=True, accounts=listed)
    if cmd in ("add", "admin"):
        name, username = args[0].strip(), args[1].strip().casefold()
        if not family.is_name(name) or not family.is_username(username) or not is_password(secret):
            return result(ok=False, error="invalid", message="name, username or password not accepted")
        try:
            accounts.add(name, username, secret, admin=cmd == "admin")
        except ValueError:
            return result(ok=False, error="username_taken", message=f"the username '{username}' is already used")
        return result(ok=True)
    asked = args[0].strip().casefold()
    found = [a for a in items if a["username"] == asked] or [a for a in items if a["name"].casefold() == asked]
    if len(found) != 1:
        return result(ok=False, error="which" if found else "unknown", accounts=listed)
    a, password = found[0], family.readable_password()
    accounts.set_password(a["id"], password)
    return result(ok=True, name=a["name"], username=a["username"], password=password)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
