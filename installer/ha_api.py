"""Home Assistant admin calls made by the installer, over HA's websocket API.

Runs INSIDE the Home Assistant container, so it can use HA's own aiohttp (the Python stdlib
has no websocket client). The launchers pipe it in, with the owner's long-lived token in the
HA_TOKEN environment variable (passed by name, so it never appears on a command line):

    HA_TOKEN=... docker exec -i -e HA_TOKEN nonna-homeassistant python3 - default-dashboard < ha_api.py

Commands:
  default-dashboard   Make the NonnaHub dashboard the landing page for every user, unless an
                      admin already chose another default (only "unset" or "Overview" is replaced).
  reverse-proxy [URL] Allow Home Assistant behind NonnaHub's proxy (Settings > System > Network >
                      HTTP server, UI-only since HA 2026.8): trust X-Forwarded-For from the local
                      and Docker networks. Stores it as "pending" (HA restarts), checks that URL
                      (the care link) answers, then promotes it to "stable", which cancels HA's
                      5-minute auto-revert. A no-op when the stable setting already covers it.
  reverse-proxy --check
                      Read only: exit code 0 when the stable setting covers it, 1 otherwise.

Never breaks the install: problems are printed as warnings (exit code 1, which the launchers
ignore). Keep this file ASCII-only (Windows pipes it through PowerShell).
"""

import asyncio
import ipaddress
import os
import sys
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8123/api/websocket"
DASHBOARD = "nonna-hub"  # url_path declared in homeassistant/packages/nonnahub.yaml


class HaError(RuntimeError):
    def __init__(self, msg_type, error):
        error = error or {}
        self.code = error.get("code")
        super().__init__(f"{msg_type}: {error.get('message') or error}")


class Api:
    def __init__(self, ws):
        self.ws, self.next_id = ws, 1

    async def call(self, msg_type, **fields):
        self.next_id += 1
        await self.ws.send_json({"id": self.next_id, "type": msg_type, **fields})
        while True:
            reply = await self.ws.receive_json()
            if reply.get("id") == self.next_id:
                if not reply.get("success"):
                    raise HaError(msg_type, reply.get("error"))
                return reply.get("result")


class TokenRefused(RuntimeError):
    pass


async def connect(session, tries=40):
    # Home Assistant may still be starting (e.g. right after `INSTALL update` restarts it).
    import aiohttp

    for _ in range(tries):
        try:
            ws = await session.ws_connect(URL)
            await ws.receive_json()  # auth_required
            await ws.send_json({"type": "auth", "access_token": os.environ.get("HA_TOKEN", "")})
            reply = await ws.receive_json()
            if reply.get("type") != "auth_ok":
                raise TokenRefused("the Home Assistant token was refused (INSTALL ha-token to paste a new one)")
            return Api(ws)
        except TokenRefused:
            raise
        except (OSError, aiohttp.ClientError, asyncio.TimeoutError, TypeError, ValueError):
            # Refused, or the socket closed mid-handshake while HA stops or starts.
            await asyncio.sleep(3)
    raise RuntimeError("Home Assistant did not answer")


async def default_dashboard(api):
    panels = await api.call("get_panels")
    if DASHBOARD not in panels:
        raise RuntimeError("the NonnaHub dashboard is not loaded yet (restart Home Assistant, then retry)")
    core = ((await api.call("frontend/get_system_data", key="core")) or {}).get("value") or {}
    current = core.get("default_panel")
    if current not in (None, "", "lovelace", DASHBOARD):
        print(f"  ! Home Assistant's default dashboard is '{current}' (chosen by an admin): left as is.")
        return
    if current != DASHBOARD:
        await api.call("frontend/set_system_data", key="core", value={**core, "default_panel": DASHBOARD})
    print("  \u2714 Everyone now lands on the NonnaHub dashboard in Home Assistant.")


# ---------------------------------------------------------------- reverse proxy
# Where NonnaHub's proxies reach Home Assistant from: the host Caddy through the published
# loopback port (127.0.0.1 or ::1, or the Docker gateway with the userland proxy), and the hub
# and edge containers from a Docker network. Docker's usual pools are in 172.16.0.0/12; the
# container's own networks are added too, for hosts whose Docker uses another range.
BASE_PROXIES = ("127.0.0.1/32", "::1/128", "172.16.0.0/12")
META_KEYS = ("created_at", "error", "error_message")  # stored by HA, refused by configure
RESTART_TIMEOUT = 240  # seconds; HA's own revert fires 300 s after it starts on the pending config


def own_networks():
    """IPv4 networks this container is directly attached to (from /proc/net/route)."""
    nets = set()
    try:
        with open("/proc/net/route") as f:
            next(f)
            for line in f:
                cols = line.split()
                dest, mask = int(cols[1], 16), int(cols[7], 16)
                if dest and mask and cols[0] != "lo":
                    # /proc/net/route is little-endian
                    d = ipaddress.IPv4Address(dest.to_bytes(4, "little"))
                    m = ipaddress.IPv4Address(mask.to_bytes(4, "little"))
                    nets.add(str(ipaddress.ip_network(f"{d}/{m}", strict=False)))
    except (OSError, ValueError, IndexError, StopIteration):
        pass
    return nets


def wanted_proxies():
    return [str(ipaddress.ip_network(n)) for n in BASE_PROXIES] + sorted(
        n for n in own_networks() if not covered([n], BASE_PROXIES))


def covered(needed, trusted):
    trusted = [ipaddress.ip_network(t, strict=False) for t in trusted or ()]
    return all(
        any(n.version == t.version and n.subnet_of(t) for t in trusted)
        for n in (ipaddress.ip_network(x, strict=False) for x in needed))


def allows_proxy(conf):
    return bool(conf) and bool(conf.get("use_x_forwarded_for")) and covered(
        wanted_proxies(), conf.get("trusted_proxies"))


def http_status(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (OSError, ValueError):
        return None


def proxied_ok(care_url):
    """Does Home Assistant accept proxied requests now? Through the real care link when it can
    be reached from here, otherwise a local request carrying X-Forwarded-For (HA answers 400 to
    those unless the setting is in effect)."""
    if care_url:
        code = http_status(care_url.rstrip("/") + "/manifest.json")
        if code is not None:
            return code == 200, f"{care_url} answered {code}"
    code = http_status("http://127.0.0.1:8123/manifest.json", {"X-Forwarded-For": "203.0.113.1"})
    return code == 200, f"a proxied test request answered {code} (care link not reachable from Home Assistant)"


async def http_config(session, tries=40):
    api = await connect(session, tries)
    try:
        return await api.call("http/config")
    finally:
        await api.ws.close()


async def reverse_proxy(session, args):
    check_only = "--check" in args
    urls = [a for a in args if not a.startswith("--")]
    care_url = urls[0] if urls else ""

    cfg = await http_config(session)
    if allows_proxy(cfg["stable"]):
        if check_only:
            return 0
        print("  \u2714 Home Assistant already accepts the NonnaHub proxy.")
        return 0
    if check_only:
        return 1

    pending = cfg.get("pending")
    if allows_proxy(pending) and not pending.get("error") and cfg.get("active_config_type") == "pending":
        print("  ... The reverse-proxy setting is already on trial; checking it.")
    else:
        conf = {k: v for k, v in cfg["stable"].items() if k not in META_KEYS}
        conf["use_x_forwarded_for"] = True
        conf["trusted_proxies"] = list(dict.fromkeys((conf.get("trusted_proxies") or []) + wanted_proxies()))
        print("  ... Allowing Home Assistant behind the NonnaHub proxy (Home Assistant restarts, about a minute).")
        for _ in range(40):  # HA refuses while it is still starting
            api = await connect(session)
            try:
                await api.call("http/config/configure", config=conf)
                break
            except HaError as e:
                if e.code != "not_running":
                    raise
                await asyncio.sleep(3)
            finally:
                await api.ws.close()
        else:
            raise RuntimeError("Home Assistant did not finish starting")

    # Wait until HA runs on the pending config (the old instance may still answer for a moment).
    loop = asyncio.get_running_loop()
    deadline = loop.time() + RESTART_TIMEOUT
    while True:
        await asyncio.sleep(3)
        try:
            cfg = await http_config(session, tries=2)
        except TokenRefused:
            raise
        except Exception:  # restarting: the socket closes, or HA isn't up yet
            cfg = None
        if cfg:
            if allows_proxy(cfg["stable"]):  # e.g. promoted meanwhile in the UI
                print("  \u2714 Home Assistant now accepts the NonnaHub proxy.")
                return 0
            pending = cfg.get("pending") or {}
            if pending.get("error"):
                raise RuntimeError(f"Home Assistant could not use the new setting ({pending.get('error')}: "
                                   f"{pending.get('error_message')}); it went back to the previous one")
            if cfg.get("active_config_type") == "pending":
                break
        if loop.time() > deadline:
            raise RuntimeError("Home Assistant did not come back on the new setting in time")

    # Confirm only when proxied requests really work; otherwise HA reverts by itself.
    ok, detail = False, ""
    for _ in range(20):  # the proxy may need a moment to reconnect to the restarted HA
        ok, detail = proxied_ok(care_url)
        if ok:
            break
        await asyncio.sleep(3)
    if not ok:
        raise RuntimeError(f"left unconfirmed, so Home Assistant reverts it within 5 minutes: {detail}")
    api = await connect(session)
    try:
        await api.call("http/config/promote")
    finally:
        await api.ws.close()
    print(f"  \u2714 Home Assistant now accepts the NonnaHub proxy ({detail}).")
    return 0


# ---------------------------------------------------------------- main
async def run_on_connection(command, session):
    api = await connect(session)
    try:
        await command(api)
    finally:
        await api.ws.close()
    return 0


async def main(cmd, args):
    import aiohttp  # available inside the Home Assistant container

    async with aiohttp.ClientSession() as session:
        if cmd == "default-dashboard":
            return await run_on_connection(default_dashboard, session)
        if cmd == "reverse-proxy":
            return await reverse_proxy(session, args)
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        code = asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]))
    except Exception as e:  # never break the install
        print(f"  ! Home Assistant setup step skipped: {e}")
        code = 1
    sys.exit(code)
