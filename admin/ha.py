"""Home Assistant over HTTP and its websocket API, with the Python stdlib only.

The admin container can't `docker exec` into Home Assistant like installer/ha_api.py does, so it
speaks the websocket protocol itself: text frames, client-masked, no extensions. Plenty for
Home Assistant's JSON messages.
"""

import base64
import json
import os
import secrets
import socket
import struct
import urllib.error
import urllib.parse
import urllib.request

HA_URL = os.environ.get("NONNA_HA_URL", "http://homeassistant:8123").rstrip("/")
# Loopback client IDs are accepted by HA's IndieAuth checks (same as installer/ha_api.py).
CLIENT_ID = "http://127.0.0.1:8123/"
TIMEOUT = 15


class HaError(RuntimeError):
    def __init__(self, msg_type, error):
        error = error or {}
        self.code = error.get("code")
        super().__init__(f"{msg_type}: {error.get('message') or error}")


class TokenRefused(RuntimeError):
    pass


# ---------------------------------------------------------------- HTTP
def http(method, path, body=None, token=None, form=None, raw=None, content_type=None, timeout=TIMEOUT):
    """(status, parsed JSON or bytes). JSON body, form body or raw bytes."""
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    elif form is not None:
        data, headers["Content-Type"] = urllib.parse.urlencode(form).encode(), "application/x-www-form-urlencoded"
    elif raw is not None:
        data, headers["Content-Type"] = raw, content_type
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(HA_URL + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, _decode(r.read(), r.headers.get("Content-Type", ""))
    except urllib.error.HTTPError as e:
        return e.code, _decode(e.read(), e.headers.get("Content-Type", "") if e.headers else "")


def _decode(data, ctype):
    if "json" in ctype:
        try:
            return json.loads(data or b"null")
        except ValueError:
            return None
    return data


def upload_image(token, data, filename="photo.jpg", content_type="image/jpeg"):
    """POST /api/image/upload (multipart, field "file") -> the image item ({id, ...})."""
    boundary = "nonnahub" + secrets.token_hex(12)
    body = b"".join([
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode(),
        f"Content-Type: {content_type}\r\n\r\n".encode(),
        data, f"\r\n--{boundary}--\r\n".encode(),
    ])
    code, res = http("POST", "/api/image/upload", raw=body, token=token,
                     content_type=f"multipart/form-data; boundary={boundary}", timeout=60)
    if code != 200 or not isinstance(res, dict) or "id" not in res:
        raise HaError("image upload", {"message": f"HTTP {code}: {res!r}"[:200]})
    return res


# ---------------------------------------------------------------- login
class LoginError(RuntimeError):
    def __init__(self, code, message=""):
        self.code = code
        super().__init__(message or code)


def login(username, password, mfa_code=None):
    """HA's normal login flow (what its login page does) -> (access token, refresh token,
    whether a two-factor code was needed).
    Raises LoginError: invalid_auth, invalid_code, mfa_required, login_failed."""
    code, flow = http("POST", "/auth/login_flow", {
        "client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID})
    if code != 200 or not isinstance(flow, dict) or "flow_id" not in flow:
        raise LoginError("login_failed", f"HTTP {code}")
    path = f"/auth/login_flow/{flow['flow_id']}"
    step, mfa = {"username": username, "password": password}, False
    try:
        for _ in range(3):
            code, flow = http("POST", path, {"client_id": CLIENT_ID, **step})
            flow = flow if isinstance(flow, dict) else {}
            if flow.get("type") == "create_entry":
                auth_code = flow["result"]
                break
            error = (flow.get("errors") or {}).get("base")
            if error in ("invalid_auth", "invalid_code"):
                raise LoginError(error)
            if flow.get("step_id") == "mfa":
                if not mfa_code:
                    raise LoginError("mfa_required")
                step, mfa = {"code": mfa_code}, True
                continue
            raise LoginError("login_failed", f"unexpected step {flow.get('step_id') or flow.get('type')}")
        else:
            raise LoginError("login_failed")
    except LoginError:
        http("DELETE", path)
        raise
    code, tokens = http("POST", "/auth/token", form={
        "grant_type": "authorization_code", "code": auth_code, "client_id": CLIENT_ID})
    if code != 200 or not isinstance(tokens, dict):
        raise LoginError("login_failed", f"token HTTP {code}")
    return tokens["access_token"], tokens.get("refresh_token"), mfa


def revoke(refresh_token):
    if refresh_token:
        try:
            http("POST", "/auth/revoke", form={"token": refresh_token})
        except OSError:
            pass


# ---------------------------------------------------------------- websocket
class Ws:
    """One authenticated websocket connection. Use as a context manager:

        with Ws(token) as ws:
            users = ws.call("config/auth/list")
    """

    def __init__(self, token, timeout=TIMEOUT):
        self.token, self.timeout, self.next_id, self.sock = token, timeout, 0, None

    def __enter__(self):
        u = urllib.parse.urlsplit(HA_URL)
        self.sock = socket.create_connection((u.hostname, u.port or 80), timeout=self.timeout)
        try:
            key = base64.b64encode(secrets.token_bytes(16)).decode()
            self.sock.sendall((
                f"GET /api/websocket HTTP/1.1\r\nHost: {u.hostname}:{u.port or 80}\r\n"
                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
            head = b""
            while b"\r\n\r\n" not in head:
                chunk = self.sock.recv(4096)
                if not chunk:
                    raise ConnectionError("websocket handshake closed")
                head += chunk
            head, self.buf = head.split(b"\r\n\r\n", 1)
            if b" 101 " not in head.split(b"\r\n", 1)[0]:
                raise ConnectionError("websocket handshake refused: " + head.split(b"\r\n", 1)[0].decode("latin-1"))
            self.recv()  # auth_required
            self.send({"type": "auth", "access_token": self.token})
            if self.recv().get("type") != "auth_ok":
                raise TokenRefused("Home Assistant refused the token")
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            finally:
                self.sock = None

    # -- frames
    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("websocket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _send_frame(self, opcode, payload):
        head = bytes([0x80 | opcode])
        n = len(payload)
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack("!H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack("!Q", n)
        mask = secrets.token_bytes(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(head + mask + masked)

    def send(self, obj):
        self._send_frame(0x1, json.dumps(obj).encode())

    def recv(self):
        message = b""
        while True:
            b0, b1 = self._read(2)
            opcode, n = b0 & 0x0F, b1 & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._read(8))[0]
            mask = self._read(4) if b1 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x8:
                raise ConnectionError("websocket closed by Home Assistant")
            if opcode == 0x9:  # ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:
                continue
            message += payload
            if b0 & 0x80:  # FIN
                return json.loads(message)

    def call(self, msg_type, **fields):
        self.next_id += 1
        self.send({"id": self.next_id, "type": msg_type, **fields})
        while True:
            reply = self.recv()
            if reply.get("id") == self.next_id and reply.get("type") == "result":
                if not reply.get("success"):
                    raise HaError(msg_type, reply.get("error"))
                return reply.get("result")
