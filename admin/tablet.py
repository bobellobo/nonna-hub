"""What the family put on the tablet, and what happened with it: its message, and the recent
activity (calls, rings, messages) shown in the family's app.

<DATA_DIR>/admin/tablet.json: {"note": text, "note_by": name, "activity": [{at, kind, by, to}, ...]}
(newest first; a note entry also has its text, "" when the message was removed).
kind: call (to: someone, or "" for everyone), ring and ring_stopped (by), answered, no_answer, note
(by). Names, not accounts: an entry still makes sense once someone left. The ringing itself is in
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
    return {"note": note if isinstance(note, str) else "", "note_by": by, "activity": items}


def _add(data, kind, by, to, **more):
    entry = {"at": int(time.time()), "kind": kind, "by": by, "to": to, **more}
    data["activity"] = [entry, *data["activity"]][:KEEP]


def note():
    return _load()["note"]


def signed_note():
    """The message and the name of who wrote it, for the tablet."""
    data = _load()
    return {"note": data["note"], "by": data["note_by"] if data["note"] else ""}


def set_note(text, by=""):
    with _lock:
        data = _load()
        if text != data["note"]:
            data["note"], data["note_by"] = text, by
            _add(data, "note", by, "", text=text)
            family.write_json(FILE, data)


def record(kind, by="", to=""):
    with _lock:
        data = _load()
        _add(data, kind, by, to)
        family.write_json(FILE, data)


def activity(limit=20):
    return _load()["activity"][:limit]
