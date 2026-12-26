"""Home Assistant admin calls made by the installer, over HA's websocket API.

Runs INSIDE the Home Assistant container, so it can use HA's own aiohttp (the Python stdlib
has no websocket client). The launchers pipe it in, with the owner's long-lived token in the
HA_TOKEN environment variable (passed by name, so it never appears on a command line):

    HA_TOKEN=... docker exec -i -e HA_TOKEN nonna-homeassistant python3 - default-dashboard < ha_api.py

Commands:
  default-dashboard   Make the NonnaHub dashboard the landing page for every user, unless an
                      admin already chose another default (only "unset" or "Overview" is replaced).
  entity-names LANG   Name NonnaHub's entities in the setup language (en, fr), so Home Assistant's
                      lists and activity log match the dashboard. Uses HA's own rename (entity
                      registry), so the package stays one file; a name someone changed by hand is
                      left alone. English = the names in the package.
  reverse-proxy [URL] Allow Home Assistant behind NonnaHub's proxy (Settings > System > Network >
                      HTTP server, UI-only since HA 2026.8): trust X-Forwarded-For from the local
                      and Docker networks. Stores it as "pending" (HA restarts), checks that URL
                      (the care link) answers, then promotes it to "stable", which cancels HA's
                      5-minute auto-revert. A no-op when the stable setting already covers it.
  reverse-proxy --check
                      Read only: exit code 0 when the stable setting covers it, 1 otherwise.
  status              Read only. Prints one result line (below): onboarding, token, admin,
                      reverse_proxy, dashboard. HA_TOKEN may be empty.
  token               Get a long-lived token for the installer, without the HA UI (read from
                      the environment, never from the command line):
                        HA_OWNER_NAME, HA_USERNAME, HA_PASSWORD   no owner yet: create it through
                                         HA's onboarding API and finish the welcome screens
                                         (HA_LANGUAGE, HA_TIME_ZONE)
                        HA_USERNAME, HA_PASSWORD [, HA_MFA_CODE]  owner exists: log in through
                                         HA's normal login flow (an admin account is required)
                      The short-lived login session is revoked afterwards.

  family-list         The family's accounts: active users that are not the owner, not admins and
                      not system users.
  family-add          Create a non-admin user who logs in with a username and password, and the
                      matching person (so the HA app on their phone can be tracked and alerted):
                      FAM_NAME, FAM_USERNAME, FAM_PASSWORD (environment). Undone if a part fails.

"status", "token" and "family-*" end with one line "@@result <JSON>" for installer/steps.py.
Never breaks the install: problems are printed as warnings (exit code 1, which the launchers
ignore). Keep this file ASCII-only (Windows pipes it through PowerShell).
"""

import asyncio
import ipaddress
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8123"
URL = BASE + "/api/websocket"
CLIENT_ID = BASE + "/"  # loopback client IDs are accepted by HA's IndieAuth checks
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


async def connect(session, tries=40, token=None):
    # Home Assistant may still be starting (e.g. right after `INSTALL update` restarts it).
    import aiohttp

    for _ in range(tries):
        try:
            ws = await session.ws_connect(URL)
            await ws.receive_json()  # auth_required
            await ws.send_json({"type": "auth", "access_token": token or os.environ.get("HA_TOKEN", "")})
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


# ---------------------------------------------------------------- entity names
# English is the package's own names (None = no override). Only names that are unset or one of
# these are changed, so a name an admin chose in the UI stays. Escapes keep this file ASCII.
ENTITY_NAMES = {
    "input_text.nonna_latest_note": {"fr": "NonnaHub \u2013 Mot de la famille"},
    "input_text.nonnahub_meet_url": {"fr": "NonnaHub \u2013 Lien de la salle vid\u00e9o"},
    "input_boolean.nonnahub_incoming_call": {"fr": "NonnaHub \u2013 Faire sonner la tablette"},
    "input_number.nonnahub_ring_minutes": {"fr": "NonnaHub \u2013 Dur\u00e9e de la sonnerie (minutes, 0 = 3)"},
    "script.nonnahub_alert_family": {"fr": "NonnaHub \u2013 Pr\u00e9venir la famille"},
    "script.nonnahub_alert_person": {"fr": "NonnaHub \u2013 Pr\u00e9venir une personne"},
    "automation.nonnahub_video_call_started": {"fr": "NonnaHub \u2013 Appel vid\u00e9o lanc\u00e9"},
    "automation.nonnahub_ring_not_answered": {"fr": "NonnaHub \u2013 Sonnerie sans r\u00e9ponse"},
    "automation.nonnahub_ring_from_a_phone_notification": {"fr": "NonnaHub \u2013 Sonnerie depuis une notification"},
}


# Entities of removed features: Home Assistant keeps them in its registry (shown as unavailable)
# after they leave the package.
REMOVED_ENTITIES = ("automation.nonnahub_emergency_button",)  # removed on 2026-12-26


async def forget_removed(api):
    # "restored" = nothing provides the entity any more, so a running one is never touched.
    gone = {s["entity_id"] for s in await api.call("get_states") if s["attributes"].get("restored")}
    for entity_id in REMOVED_ENTITIES:
        if entity_id in gone:
            await api.call("config/entity_registry/remove", entity_id=entity_id)


async def entity_names(api, lang):
    await forget_removed(api)
    changed = 0
    for entity_id, names in ENTITY_NAMES.items():
        try:
            entry = await api.call("config/entity_registry/get", entity_id=entity_id)
        except HaError:
            continue  # not loaded (e.g. the family script was removed) or renamed by an admin
        ours = set(names.values())
        current = entry.get("name")
        if current is not None and current not in ours:
            continue  # chosen by hand in Home Assistant
        wanted = names.get(lang)  # None: the package's (English) name
        if wanted != current:
            await api.call("config/entity_registry/update", entity_id=entity_id, name=wanted)
            changed += 1
    if changed:
        print(f"  \u2714 Home Assistant's NonnaHub entities renamed for the setup language ({changed}).")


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


# ---------------------------------------------------------------- status / token
def result(**fields):
    print("@@result " + json.dumps(fields))


async def onboarding_state(session):
    """'done' (finished: HA no longer serves the API), 'no_owner', or 'unfinished'."""
    async with session.get(BASE + "/api/onboarding") as r:
        if r.status == 404:
            return "done", []
        r.raise_for_status()
        steps = await r.json()
    done = [s["step"] for s in steps if s.get("done")]
    if len(done) == len(steps):  # finished; the API stays served until HA restarts
        return "done", done
    return ("unfinished" if "user" in done else "no_owner"), done


async def status(session, args):
    import aiohttp

    for _ in range(40):  # Home Assistant may still be starting
        try:
            onboarding, _ = await onboarding_state(session)
            break
        except (OSError, aiohttp.ClientError, asyncio.TimeoutError):
            await asyncio.sleep(3)
    else:
        raise RuntimeError("Home Assistant did not answer")
    out = {"onboarding": onboarding, "token": "missing", "admin": False,
           "reverse_proxy": False, "dashboard": False}
    if os.environ.get("HA_TOKEN"):
        try:
            api = await connect(session)
        except TokenRefused:
            out["token"] = "refused"
        else:
            try:
                out["token"] = "ok"
                out["admin"] = bool((await api.call("auth/current_user")).get("is_admin"))
                if out["admin"]:
                    out["reverse_proxy"] = allows_proxy((await api.call("http/config"))["stable"])
                    core = ((await api.call("frontend/get_system_data", key="core")) or {}).get("value") or {}
                    # NonnaHub, or another default an admin chose on purpose (never replaced).
                    out["dashboard"] = core.get("default_panel") not in (None, "", "lovelace")
            finally:
                await api.ws.close()
    result(**out)
    return 0


class LoginError(RuntimeError):
    def __init__(self, code, message=""):
        self.code = code
        super().__init__(message or code)


async def login_code(session, username, password, mfa_code):
    """HA's normal login flow (what its login page does) -> authorization code."""
    async with session.post(BASE + "/auth/login_flow", json={
            "client_id": CLIENT_ID, "handler": ["homeassistant", None], "redirect_uri": CLIENT_ID}) as r:
        flow = await r.json()
    if r.status != 200 or "flow_id" not in flow:
        raise LoginError("login_failed", f"login refused ({r.status}: {flow})")
    url = f"{BASE}/auth/login_flow/{flow['flow_id']}"
    step = {"username": username, "password": password}
    for _ in range(3):
        async with session.post(url, json={"client_id": CLIENT_ID, **step}) as r:
            flow = await r.json()
        if flow.get("type") == "create_entry":
            return flow["result"]
        errors = (flow.get("errors") or {}).get("base")
        if errors in ("invalid_auth", "invalid_code"):
            await session.delete(url)
            raise LoginError(errors)
        if flow.get("step_id") == "mfa":
            if not mfa_code:
                await session.delete(url)
                raise LoginError("mfa_required")
            step = {"code": mfa_code}
            continue
        break
    await session.delete(url)
    raise LoginError("login_failed", f"unexpected login step ({flow.get('step_id') or flow.get('type')})")


async def create_owner(session, name, username, password, language):
    async with session.post(BASE + "/api/onboarding/users", json={
            "name": name, "username": username, "password": password,
            "client_id": CLIENT_ID, "language": language}) as r:
        body = await r.json()
    if r.status == 400:
        raise LoginError("invalid_username", body.get("message", ""))
    if r.status != 200:
        raise LoginError("onboarding_failed", f"{r.status}: {body.get('message', body)}")
    return body["auth_code"]


async def finish_onboarding(session, api, access_token, done):
    """The welcome screens after the account: time zone and language, analytics left off."""
    if "core_config" not in done:
        update = {"language": os.environ.get("HA_LANGUAGE") or "en"}
        if os.environ.get("HA_TIME_ZONE"):
            update["time_zone"] = os.environ["HA_TIME_ZONE"]
        try:
            await api.call("config/core/update", **update)
        except HaError as e:
            print(f"  ! Home Assistant kept its default time zone/language ({e}).")
    auth = {"Authorization": f"Bearer {access_token}"}
    for step, body in (("core_config", None), ("analytics", None),
                       ("integration", {"client_id": CLIENT_ID, "redirect_uri": CLIENT_ID})):
        if step not in done:
            async with session.post(f"{BASE}/api/onboarding/{step}", json=body or {}, headers=auth) as r:
                if r.status not in (200, 403):  # 403: already done
                    print(f"  ! Home Assistant welcome step '{step}' answered {r.status}.")


async def get_token(session, args):
    env = os.environ.get
    onboarding, done = await onboarding_state(session)
    try:
        if onboarding == "no_owner":
            if not env("HA_OWNER_NAME"):
                raise LoginError("no_owner")
            code = await create_owner(session, env("HA_OWNER_NAME"), env("HA_USERNAME", ""),
                                      env("HA_PASSWORD", ""), env("HA_LANGUAGE") or "en")
        else:
            code = await login_code(session, env("HA_USERNAME", ""), env("HA_PASSWORD", ""), env("HA_MFA_CODE"))
    except LoginError as e:
        result(ok=False, error=e.code, message=str(e))
        return 1
    async with session.post(BASE + "/auth/token", data={
            "grant_type": "authorization_code", "code": code, "client_id": CLIENT_ID}) as r:
        tokens = await r.json()
    if r.status != 200:
        result(ok=False, error="token_failed", message=str(tokens))
        return 1
    api = await connect(session, 3, tokens["access_token"])
    try:
        if not (await api.call("auth/current_user")).get("is_admin"):
            result(ok=False, error="not_admin")
            return 1
        if onboarding != "done":
            await finish_onboarding(session, api, tokens["access_token"], done)
        # Names must be unique per user; a timestamp keeps any earlier token untouched.
        name = "NonnaHub installer " + time.strftime("%Y-%m-%d %H:%M:%S")
        long_lived = await api.call("auth/long_lived_access_token", client_name=name, lifespan=3650)
    finally:
        await api.ws.close()
        # Only the long-lived token is kept: end the login session used to create it.
        await session.post(BASE + "/auth/revoke", data={"token": tokens["refresh_token"]})
    result(ok=True, token=long_lived, created_owner=onboarding == "no_owner")
    return 0


# ---------------------------------------------------------------- family
ADMIN_GROUP, USER_GROUP = "system-admin", "system-users"


def is_family(user):
    return (user.get("is_active") and not user.get("system_generated") and not user.get("is_owner")
            and ADMIN_GROUP not in (user.get("group_ids") or []))


async def family_list(session, args):
    api = await connect(session)
    try:
        users = await api.call("config/auth/list")
    finally:
        await api.ws.close()
    result(ok=True, family=[{"name": u["name"], "username": u.get("username")} for u in users if is_family(u)],
           usernames=[u["username"] for u in users if u.get("username")])
    return 0


async def family_add(session, args):
    name, username, password = (os.environ.get(k, "") for k in ("FAM_NAME", "FAM_USERNAME", "FAM_PASSWORD"))
    if not (name and username and password):
        result(ok=False, error="missing", message="FAM_NAME, FAM_USERNAME and FAM_PASSWORD are required")
        return 1
    api = await connect(session)
    try:
        if any(u.get("username") == username for u in await api.call("config/auth/list")):
            result(ok=False, error="username_taken", message=f"the username '{username}' is already used")
            return 1
        user = (await api.call("config/auth/create", name=name, group_ids=[USER_GROUP], local_only=False))["user"]
        try:
            await api.call("config/auth_provider/homeassistant/create",
                           user_id=user["id"], username=username, password=password)
        except HaError as e:
            await api.call("config/auth/delete", user_id=user["id"])  # leave nothing half-made
            result(ok=False, error="credentials", message=str(e))
            return 1
        try:
            await api.call("person/create", name=name, user_id=user["id"])
        except HaError as e:  # the account works without it; say so
            print(f"  ! Home Assistant person for {name} not created ({e}).")
    finally:
        await api.ws.close()
    result(ok=True, user_id=user["id"])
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
        if cmd == "entity-names":
            lang = args[0] if args else "en"
            return await run_on_connection(lambda api: entity_names(api, lang), session)
        if cmd == "reverse-proxy":
            return await reverse_proxy(session, args)
        if cmd == "status":
            return await status(session, args)
        if cmd == "token":
            return await get_token(session, args)
        if cmd == "family-list":
            return await family_list(session, args)
        if cmd == "family-add":
            return await family_add(session, args)
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        code = asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]))
    except Exception as e:  # never break the install
        print(f"  ! Home Assistant setup step skipped: {e}")
        code = 1
    sys.exit(code)
