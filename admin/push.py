"""Web Push: notifications on the family's phones, without an app store.

A phone that opens <hub>/family/ and allows notifications gets a subscription: an address at its
browser's push service (Google, Apple, Mozilla, Microsoft) and two keys. A notification is
encrypted for that phone (RFC 8291: the push service can't read it), signed with this server's own
key (VAPID, RFC 8292) and posted to that address.

Stored in <DATA_DIR>/admin/push.json: the server's key pair (made once; a new one would break every
subscription) and the subscriptions. The cryptography is OpenSSL's libcrypto, which Python itself
needs for HTTPS, called through ctypes: nothing to install."""

import base64
import ctypes
import ctypes.util
import hashlib
import hmac
import json
import os
import re
import secrets
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

STORE = Path(os.environ.get("NONNA_ADMIN_DATA", "/data")) / "push.json"
# The only places this server posts to: a logged-in user chooses the address, so without this
# list they could make the server call anything on its own network.
SERVICES = ("fcm.googleapis.com", "jmt17.google.com", ".push.apple.com", ".push.services.mozilla.com",
            ".notify.windows.com")
MAX_PER_USER = 10  # phones and browsers; the oldest goes first
MAX_TEXT = 3000    # bytes; push services refuse more than 4096 once encrypted
P256 = 415         # OpenSSL's number for the P-256 curve
_lock = threading.RLock()


class PushError(RuntimeError):
    """code: bad_subscription, gone, refused, unreachable"""

    def __init__(self, code, detail=""):
        super().__init__(detail or code)
        self.code = code


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text):
    if not isinstance(text, str) or not re.fullmatch(r"[A-Za-z0-9_-]+=*", text):
        raise ValueError("not base64url")
    text = text.rstrip("=")
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


# ---------------------------------------------------------------- libcrypto
_c = None


def _lib():
    global _c
    if _c is None:
        name = ctypes.util.find_library("crypto") or "libcrypto.so.3"
        try:
            c = ctypes.CDLL(name)
        except OSError:
            c = ctypes.CDLL("libcrypto.so.3")
        p, i, s, z = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_size_t
        for fn, res, args in (
            ("EC_KEY_new_by_curve_name", p, [i]), ("EC_KEY_free", None, [p]),
            ("EC_KEY_generate_key", i, [p]), ("EC_KEY_check_key", i, [p]),
            ("EC_KEY_get0_public_key", p, [p]),
            ("EC_KEY_oct2priv", i, [p, s, z]), ("EC_KEY_priv2oct", z, [p, s, z]),
            ("EC_KEY_oct2key", i, [p, s, z, p]), ("EC_KEY_key2buf", z, [p, i, ctypes.POINTER(p), p]),
            ("CRYPTO_free", None, [p, s, i]),
            ("ECDH_compute_key", i, [s, z, p, p, p]),
            ("ECDSA_size", i, [p]), ("ECDSA_sign", i, [i, s, i, s, ctypes.POINTER(ctypes.c_uint), p]),
            ("EVP_CIPHER_CTX_new", p, []), ("EVP_CIPHER_CTX_free", None, [p]), ("EVP_aes_128_gcm", p, []),
            ("EVP_EncryptInit_ex", i, [p, p, p, s, s]),
            ("EVP_EncryptUpdate", i, [p, s, ctypes.POINTER(i), s, i]),
            ("EVP_EncryptFinal_ex", i, [p, s, ctypes.POINTER(i)]),
            ("EVP_CIPHER_CTX_ctrl", i, [p, i, i, p]),
        ):
            f = getattr(c, fn)
            f.restype, f.argtypes = res, args
        _c = c
    return _c


def _ok(result):
    if result is None or result <= 0:
        raise ValueError("libcrypto refused the operation")
    return result


class Key:
    """A P-256 key: a new pair, a stored one (private + public), or a phone's public key only."""

    def __init__(self, private=None, public=None):
        c = _lib()
        self.ptr = _ok(c.EC_KEY_new_by_curve_name(P256))
        if private is None and public is None:
            _ok(c.EC_KEY_generate_key(self.ptr))
            return
        if private is not None:
            _ok(c.EC_KEY_oct2priv(self.ptr, private, len(private)))
        _ok(c.EC_KEY_oct2key(self.ptr, public, len(public), None))
        _ok(c.EC_KEY_check_key(self.ptr))  # on the curve, and the two halves match

    def __del__(self):
        if getattr(self, "ptr", None) and _c:
            _c.EC_KEY_free(self.ptr)

    @property
    def private(self):
        buf = ctypes.create_string_buffer(32)
        _ok(_lib().EC_KEY_priv2oct(self.ptr, buf, 32))
        return buf.raw

    @property
    def public(self):
        out = ctypes.c_void_p()
        n = _ok(_lib().EC_KEY_key2buf(self.ptr, 4, ctypes.byref(out), None))  # 4 = uncompressed
        try:
            return ctypes.string_at(out, n)
        finally:
            _lib().CRYPTO_free(out, None, 0)

    def shared(self, other):
        buf = ctypes.create_string_buffer(32)
        n = _ok(_lib().ECDH_compute_key(buf, 32, _lib().EC_KEY_get0_public_key(other.ptr), self.ptr, None))
        return buf.raw[:n]

    def sign(self, data):
        """ES256: SHA-256, then r and s as 32 bytes each (OpenSSL gives them wrapped in DER)."""
        c = _lib()
        buf, n = ctypes.create_string_buffer(_ok(c.ECDSA_size(self.ptr))), ctypes.c_uint()
        _ok(c.ECDSA_sign(0, hashlib.sha256(data).digest(), 32, buf, ctypes.byref(n), self.ptr))
        der, out, at = buf.raw[:n.value], b"", 2
        for _ in range(2):
            size = der[at + 1]
            out += der[at + 2:at + 2 + size].lstrip(b"\x00").rjust(32, b"\x00")
            at += 2 + size
        return out


def aes_128_gcm(key, nonce, data):
    c = _lib()
    ctx = _ok(c.EVP_CIPHER_CTX_new())
    try:
        out, tag, n, end = ctypes.create_string_buffer(len(data) + 16), ctypes.create_string_buffer(16), \
            ctypes.c_int(), ctypes.c_int()
        _ok(c.EVP_EncryptInit_ex(ctx, c.EVP_aes_128_gcm(), None, key, nonce))  # 12-byte nonce: the default
        _ok(c.EVP_EncryptUpdate(ctx, out, ctypes.byref(n), data, len(data)))
        _ok(c.EVP_EncryptFinal_ex(ctx, None, ctypes.byref(end)))
        _ok(c.EVP_CIPHER_CTX_ctrl(ctx, 0x10, 16, tag))  # 0x10 = get the tag
        return out.raw[:n.value] + tag.raw
    finally:
        c.EVP_CIPHER_CTX_free(ctx)


def _hkdf(salt, secret, info, size):
    prk = hmac.new(salt, secret, hashlib.sha256).digest()
    return hmac.new(prk, info + b"\x01", hashlib.sha256).digest()[:size]


def encrypt(text, phone_public, phone_auth, server=None, salt=None):
    """The body of a push message (RFC 8291, one aes128gcm record). server and salt: tests only."""
    phone, server, salt = Key(public=phone_public), server or Key(), salt or secrets.token_bytes(16)
    mine = server.public
    ikm = _hkdf(phone_auth, server.shared(phone), b"WebPush: info\x00" + phone_public + mine, 32)
    key = _hkdf(salt, ikm, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = _hkdf(salt, ikm, b"Content-Encoding: nonce\x00", 12)
    return salt + struct.pack(">IB", 4096, len(mine)) + mine + aes_128_gcm(key, nonce, text + b"\x02")


# ---------------------------------------------------------------- storage
def _load():
    try:
        data = json.loads(STORE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        data = {}
    # Any other problem (unreadable, damaged) is raised: starting again from nothing would replace
    # the server's key and silently cut off every phone.
    if "private" not in data:
        key = Key()
        data = {"private": b64(key.private), "public": b64(key.public), "phones": []}
        _save(data)
    return data


def _save(data):
    STORE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STORE.with_name(STORE.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # it holds the private key
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, STORE)


def public_key():
    """What the browser needs to subscribe (applicationServerKey)."""
    with _lock:
        return _load()["public"]


def _allowed(endpoint):
    try:
        u = urllib.parse.urlsplit(endpoint)
        host, port = u.hostname or "", u.port
    except ValueError:
        return False
    return (u.scheme == "https" and port in (None, 443) and not u.username and len(endpoint) < 2000
            and any(host == s or (s[0] == "." and host.endswith(s)) for s in SERVICES))


def subscribe(user_id, name, sub, device="", lang=""):
    """Remember a phone (again: a phone may change address, or be used by someone else now)."""
    try:
        endpoint, p256dh, auth = sub["endpoint"], sub["keys"]["p256dh"], sub["keys"]["auth"]
        if not isinstance(endpoint, str) or not _allowed(endpoint) or len(unb64(auth)) != 16:
            raise ValueError
        Key(public=unb64(p256dh))
    except (KeyError, TypeError, ValueError):
        raise PushError("bad_subscription") from None
    with _lock:
        data = _load()
        phones = [p for p in data["phones"] if p["endpoint"] != endpoint]
        mine = [p for p in phones if p["user"] == user_id]
        for old in mine[:max(0, len(mine) - MAX_PER_USER + 1)]:
            phones.remove(old)
        phones.append({"user": user_id, "name": name, "device": str(device)[:60], "lang": str(lang)[:5], "endpoint": endpoint,
                       "p256dh": p256dh, "auth": auth, "since": int(time.time())})
        data["phones"] = phones
        _save(data)


def _drop(gone):
    with _lock:
        data = _load()
        kept = [p for p in data["phones"] if not gone(p)]
        if len(kept) != len(data["phones"]):
            data["phones"] = kept
            _save(data)


def unsubscribe(user_id, endpoint):
    _drop(lambda p: p["user"] == user_id and p["endpoint"] == endpoint)


def forget_user(user_id):
    """Removed from the family, or a new password: their phones stop getting notifications."""
    _drop(lambda p: p["user"] == user_id)


def phones():
    with _lock:
        return list(_load()["phones"])


def tag(p):
    """A phone's ID for the dashboard: its endpoint lets anyone who has it push to it."""
    return hashlib.sha256(p["endpoint"].encode()).hexdigest()[:16]


def phone(user_id, endpoint):
    with _lock:
        return next((p for p in _load()["phones"] if p["user"] == user_id and p["endpoint"] == endpoint), None)


# ---------------------------------------------------------------- sending
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _authorization(endpoint, contact):
    """VAPID: proves the message comes from the server the phone subscribed to. contact (a link to
    this hub) is who the push service can reach; Apple refuses messages without one."""
    with _lock:
        data = _load()
    u = urllib.parse.urlsplit(endpoint)
    head = b64(json.dumps({"typ": "JWT", "alg": "ES256"}).encode())
    claims = b64(json.dumps({"aud": f"https://{u.netloc}", "exp": int(time.time()) + 12 * 3600,
                             "sub": contact}).encode())
    key = Key(unb64(data["private"]), unb64(data["public"]))
    return f"vapid t={head}.{claims}.{b64(key.sign(f'{head}.{claims}'.encode()))}, k={data['public']}"


def send(p, message, contact, ttl=3600):
    """One notification to one phone. message: JSON for admin/web/family/sw.js. ttl: how long the
    push service keeps trying while the phone is off. Raises PushError; a phone that is gone (app
    removed, notifications turned off) is forgotten."""
    text = json.dumps(message, ensure_ascii=False).encode()
    if len(text) > MAX_TEXT:
        raise ValueError("notification too long")
    req = urllib.request.Request(p["endpoint"], method="POST",
                                 data=encrypt(text, unb64(p["p256dh"]), unb64(p["auth"])), headers={
        "Authorization": _authorization(p["endpoint"], contact), "Content-Encoding": "aes128gcm",
        "Content-Type": "application/octet-stream", "TTL": str(ttl),
        "Urgency": "high",  # wakes a sleeping phone
        "User-Agent": "NonnaHub"})
    host = urllib.parse.urlsplit(p["endpoint"]).hostname
    try:
        with _opener.open(req, timeout=15):
            return
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            _drop(lambda q: q["endpoint"] == p["endpoint"])
            raise PushError("gone", f"{host}: HTTP {e.code}") from None
        reason = re.sub(r"[^\x20-\x7e]+", " ", e.read(200).decode("utf-8", "replace"))
        raise PushError("refused", f"{host}: HTTP {e.code} {reason}".strip()) from None
    except OSError as e:
        raise PushError("unreachable", f"{host}: {type(e).__name__}") from None


# ---------------------------------------------------------------- test notifications
class Tests:
    """Test notifications of the /family/ page, some sent later so the phone can fall asleep
    first. Kept in memory: a restart forgets them, waiting ones included."""

    DELAYS = (0, 1800)  # seconds
    WAITING = 5  # per user
    KEEP = 10    # per user, in the list

    def __init__(self, log):
        self.lock, self.items, self.log = threading.Lock(), [], log

    def add(self, user_id, endpoint, delay, message, contact):
        """The test's ID, or None when too many are already waiting."""
        t = {"id": secrets.token_urlsafe(12), "user": user_id, "at": time.time() + delay, "delay": delay,
             "state": "waiting", "received": None}
        with self.lock:
            mine = [x for x in self.items if x["user"] == user_id]
            if sum(x["state"] == "waiting" for x in mine) >= self.WAITING:
                return None
            for old in [x for x in mine if x["state"] != "waiting"][:max(0, len(mine) - self.KEEP + 1)]:
                self.items.remove(old)
            self.items.append(t)
        timer = threading.Timer(delay, self._send, (t, endpoint, message, contact))
        timer.daemon = True
        timer.start()
        return t["id"]

    def _send(self, t, endpoint, message, contact):
        try:
            p = phone(t["user"], endpoint)  # looked up now: it may have logged out meanwhile
            if not p:
                raise PushError("gone")
            t["at"] = time.time()
            send(p, {**message, "id": t["id"], "at": int(t["at"])}, contact, ttl=86400)
            t["state"] = "sent"
            self.log("test notification sent")
        except PushError as e:
            t["state"] = e.code
            self.log(f"test notification failed: {e}")
        except Exception as e:
            t["state"] = "refused"
            self.log(f"test notification failed: {type(e).__name__}: {e}"[:300])

    def received(self, user_id, test_id):
        """The phone says the notification arrived."""
        with self.lock:
            for t in self.items:
                if t["user"] == user_id and t["id"] == test_id and t["received"] is None:
                    t["received"] = time.time()
                    self.log(f"test notification received after {t['received'] - t['at']:.0f} s "
                             f"(sent {t['delay']} s after the request)")

    def listing(self, user_id):
        with self.lock:
            return [{"at": int(t["at"]), "delay": t["delay"], "state": t["state"],
                     "took": None if t["received"] is None else max(0, round(t["received"] - t["at"], 1))}
                    for t in reversed(self.items) if t["user"] == user_id]
