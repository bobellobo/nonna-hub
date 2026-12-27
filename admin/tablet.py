"""What the family put on the tablet, and what happened with it: its message, and the recent
activity (calls, rings, messages) shown in the family's app.

<DATA_DIR>/admin/tablet.json: {"note": text, "note_by": name, "note_user": account ID, "note_id",
"note_seen": when the senior pressed OK (epoch s, 0: not yet), "activity": [{at, kind, by, to}, ...]}
(newest first; a note entry also has its text, "" when the message was removed).
kind: call (to: someone, or "" for everyone), then call_answered (by), call_declined (by: "" when
everyone did) or call_missed; ring and ring_stopped (by), answered, no_answer, note
(by), note_seen (to: who wrote it). Names, not accounts: an entry still makes sense once someone left. The ringing itself is in
memory (alerts.py): a restart stops it."""

import json
import threading
import time

import family

FILE = family.DATA_DIR / "tablet.json"
NOTE_MAX = 255
KEEP = 100
_lock = threading.Lock()


def _load():
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    note, items = data.get("note"), data.get("activity")
    items = [x for x in items if isinstance(x, dict)] if isinstance(items, list) else []
    by = data.get("note_by")
    if not isinstance(by, str):  # a message from before names were kept: who changed it last
        by = next((str(x.get("by") or "") for x in items if x.get("kind") == "note"), "")
    note = note if isinstance(note, str) else ""
    note_id, seen = data.get("note_id"), data.get("note_seen")
    return {"note": note, "note_by": by, "note_user": data.get("note_user"),
            "note_id": note_id if isinstance(note_id, str) else "1" if note else "",  # "1": from before IDs
            "note_seen": seen if isinstance(seen, int) else 0, "activity": items}


def _add(data, kind, by, to, **more):
    entry = {"at": int(time.time()), "kind": kind, "by": by, "to": to, **more}
    data["activity"] = [entry, *data["activity"]][:KEEP]


def note():
    return _load()["note"]


def signed_note():
    """The message, the name of who wrote it and whether it was seen, for the tablet."""
    data = _load()
    return {"note": data["note"], "by": data["note_by"] if data["note"] else "",
            "id": data["note_id"] if data["note"] else "", "seen": bool(data["note_seen"])}


def note_state(user):
    """For the family's page of this account: the message, who wrote it, whether that is them, and
    when it was seen (epoch s, 0: not yet)."""
    data = _load()
    return {"note": data["note"], "note_by": data["note_by"], "note_seen": data["note_seen"],
            "note_mine": bool(data["note"]) and data["note_user"] == user}


def see_note(note_id):
    """The senior pressed OK on this message. Returns it the first time ({note, note_user...}), None
    when that was already known. Raises LookupError when another message replaced it meanwhile."""
    with _lock:
        data = _load()
        if not data["note"] or note_id != data["note_id"]:
            raise LookupError("note")
        if data["note_seen"]:
            return None
        data["note_seen"] = int(time.time())
        _add(data, "note_seen", "", data["note_by"])
        family.write_json(FILE, data)
    return data


def set_note(text, by="", user=None):
    """by, user: the name and the account ID of who writes it."""
    with _lock:
        data = _load()
        if text != data["note"]:
            data.update(note=text, note_by=by, note_user=user, note_id=str(time.time_ns() // 1000), note_seen=0)
            _add(data, "note", by, "", text=text)
            family.write_json(FILE, data)


def record(kind, by="", to=""):
    with _lock:
        data = _load()
        _add(data, kind, by, to)
        family.write_json(FILE, data)


def activity(limit=20):
    return _load()["activity"][:limit]
