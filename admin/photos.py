"""The photos the family sends to the tablet, and the family's sessions in their app (/family/).

Phones resize each photo before sending it (1920 px JPEG plus a 320 px thumbnail), so this module
needs no image library: it only checks that what arrives is a sane JPEG, drops its metadata
(EXIF, GPS location, comments) and stores it. Layout of PHOTOS_DIR (<DATA_DIR>/photos):

    <id>.jpg          the photo shown on the tablet
    thumbs/<id>.jpg   its thumbnail, for the family's lists
    index.json        [{id, by (account ID), name, at (epoch s), w, h, bytes, note (if any)}], oldest first

Family sessions live in <DATA_DIR>/admin/family_sessions.json (SHA-256 of the cookie only), so an
update that restarts the container doesn't log the family out. Stdlib only."""

import hashlib
import hmac
import json
import os
import secrets
import shutil
import struct
import threading
import time
from pathlib import Path

PHOTOS_DIR = Path(os.environ.get("NONNA_PHOTOS_DIR", "/photos"))
SESSIONS_FILE = Path(os.environ.get("NONNA_ADMIN_DATA", "/data")) / "family_sessions.json"
INDEX = "index.json"
MAX_PHOTO_BYTES = 4 * 1024 * 1024
MAX_THUMB_BYTES = 256 * 1024
MAX_SIDE, MAX_THUMB_SIDE = 4096, 640
MAX_PHOTOS = 5000
NOTE_MAX = 140  # a photo's note: read from a distance, over the photo
MIN_FREE = 500 * 1024 * 1024  # keep room for the rest of the server
SESSION_DAYS = 90
_lock = threading.Lock()


class PhotoError(ValueError):
    """code: not_jpeg, too_big, disk_full, too_many"""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


# ---------------------------------------------------------------- JPEG
SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def clean_jpeg(data, max_side):
    """(JPEG without APP1-APP15/COM segments, width, height). Raises PhotoError("not_jpeg").
    Keeps APP0 (JFIF) and everything that decoding needs; the scan data is copied as is."""
    if not data.startswith(b"\xff\xd8\xff"):
        raise PhotoError("not_jpeg")
    out, i, size = [b"\xff\xd8"], 2, None
    while True:
        while i < len(data) and data[i] == 0xFF and i + 1 < len(data) and data[i + 1] == 0xFF:
            i += 1  # fill bytes
        if i + 4 > len(data) or data[i] != 0xFF:
            raise PhotoError("not_jpeg")
        marker = data[i + 1]
        if marker == 0xDA:  # start of scan: the rest is image data up to EOI
            if size is None or not data.rstrip(b"\x00").endswith(b"\xff\xd9"):
                raise PhotoError("not_jpeg")
            out.append(data[i:])
            break
        (length,) = struct.unpack(">H", data[i + 2:i + 4])
        if length < 2 or i + 2 + length > len(data):
            raise PhotoError("not_jpeg")
        segment = data[i:i + 2 + length]
        if marker in SOF and length >= 7:
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            size = (w, h)
        if not (0xE1 <= marker <= 0xEF or marker == 0xFE):
            out.append(segment)
        i += 2 + length
    w, h = size
    if not (0 < w <= max_side and 0 < h <= max_side):
        raise PhotoError("too_big")
    return b"".join(out), w, h


# ---------------------------------------------------------------- storage
def _read_index():
    try:
        data = json.loads((PHOTOS_DIR / INDEX).read_text(encoding="utf-8"))
        return [p for p in data if isinstance(p, dict) and isinstance(p.get("id"), str)]
    except (OSError, ValueError):
        return []


def _write(path, data):
    """Atomic: a crash never leaves half a file (the tablet would show a broken photo)."""
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _write_index(items):
    _write(PHOTOS_DIR / INDEX, json.dumps(items, ensure_ascii=False, indent=1).encode())


def valid_id(photo_id):
    return isinstance(photo_id, str) and len(photo_id) == 24 and all(
        c in "0123456789abcdef-" for c in photo_id)


def add(photo, thumb, user_id, name):
    """Store one photo; returns its index entry. Raises PhotoError."""
    if len(photo) > MAX_PHOTO_BYTES or len(thumb) > MAX_THUMB_BYTES:
        raise PhotoError("too_big")
    photo, w, h = clean_jpeg(photo, MAX_SIDE)
    thumb, _, _ = clean_jpeg(thumb, MAX_THUMB_SIDE)
    (PHOTOS_DIR / "thumbs").mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(PHOTOS_DIR).free < MIN_FREE + len(photo) + len(thumb):
        raise PhotoError("disk_full")
    with _lock:
        items = _read_index()
        if len(items) >= MAX_PHOTOS:
            raise PhotoError("too_many")
        photo_id = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(4)  # 24 characters
        _write(PHOTOS_DIR / "thumbs" / f"{photo_id}.jpg", thumb)
        _write(PHOTOS_DIR / f"{photo_id}.jpg", photo)
        entry = {"id": photo_id, "by": user_id, "name": name, "at": int(time.time()),
                 "w": w, "h": h, "bytes": len(photo)}
        items.append(entry)
        _write_index(items)
    return entry


def listing():
    """Newest first."""
    return _read_index()[::-1]


def page_of(items, number, size):
    """One page of a list: (its items, its number, how many pages). A number outside gives the
    nearest page (the last one may be gone after a removal)."""
    pages = max(1, -(-len(items) // size))
    number = min(max(1, number), pages)
    return items[(number - 1) * size:number * size], number, pages


def get(photo_id):
    return next((p for p in _read_index() if p["id"] == photo_id), None) if valid_id(photo_id) else None


def remove(photo_ids, user_id=None):
    """Delete photos (only the sender's own when user_id is given). Returns how many; the ones not
    found or not theirs are skipped."""
    wanted = {i for i in photo_ids if valid_id(i)}
    with _lock:
        items = _read_index()
        gone = {p["id"] for p in items if p["id"] in wanted and (user_id is None or p.get("by") == user_id)}
        if not gone:
            return 0
        _write_index([p for p in items if p["id"] not in gone])
        for photo_id in gone:
            for path in (PHOTOS_DIR / f"{photo_id}.jpg", PHOTOS_DIR / "thumbs" / f"{photo_id}.jpg"):
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
    return len(gone)


def set_note(photo_ids, text, user_id):
    """The note shown with these photos ("" removes it), only on this person's own. Returns how many
    of the photos are theirs and still there."""
    wanted = set(photo_ids)
    with _lock:
        items = _read_index()
        mine = [p for p in items if p["id"] in wanted and p.get("by") == user_id]
        for p in mine:
            p.pop("note", None)
            if text:
                p["note"] = text
        if mine:
            _write_index(items)
    return len(mine)


def file(photo_id, thumb=False):
    if not valid_id(photo_id):
        return None
    path = PHOTOS_DIR / ("thumbs" if thumb else "") / f"{photo_id}.jpg"
    try:
        return path.read_bytes()
    except OSError:
        return None


# ---------------------------------------------------------------- family sessions
class Sessions:
    """Long sessions for family phones, kept on disk by hash. A session ends after SESSION_DAYS
    without use, on logout, or once its account is gone or has a new password (server.py,
    family_session)."""

    def __init__(self, path=SESSIONS_FILE):
        self.path = path
        self.lock = threading.Lock()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.items = data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            self.items = {}
        self.saved = time.time()

    @staticmethod
    def _key(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def _save(self):
        now = time.time()
        self.items = {k: s for k, s in self.items.items() if s.get("expires", 0) > now}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            _write(self.path, json.dumps(self.items).encode())
            self.saved = now
        except OSError:
            pass  # sessions then last until the next restart only

    def new(self, user_id, name, admin):
        token = secrets.token_urlsafe(32)
        with self.lock:
            self.items[self._key(token)] = {"user": user_id, "name": name, "admin": bool(admin),
                                            "expires": time.time() + SESSION_DAYS * 86400,
                                            "since": time.time()}
            self._save()
        return token

    def get(self, token):
        """The session for a cookie, or None."""
        if not token:
            return None
        key = self._key(token)
        with self.lock:
            s = next((v for k, v in self.items.items() if hmac.compare_digest(k, key)), None)
            if s is None or s.get("expires", 0) <= time.time():
                return None
            s["expires"] = time.time() + SESSION_DAYS * 86400  # sliding
            if time.time() - self.saved > 3600:
                self._save()
        return s

    def end(self, token):
        with self.lock:
            if self.items.pop(self._key(token or ""), None) is not None:
                self._save()

    def end_user(self, user_id):
        """Log a user out everywhere (removed from the family, or a new password)."""
        with self.lock:
            before = len(self.items)
            self.items = {k: s for k, s in self.items.items() if s.get("user") != user_id}
            if len(self.items) != before:
                self._save()
