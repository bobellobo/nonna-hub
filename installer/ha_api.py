"""Home Assistant admin calls made by the installer, over HA's websocket API.

Runs INSIDE the Home Assistant container, so it can use HA's own aiohttp (the Python stdlib
has no websocket client). The launchers pipe it in, with the owner's long-lived token in the
HA_TOKEN environment variable (passed by name, so it never appears on a command line):

    HA_TOKEN=... docker exec -i -e HA_TOKEN nonna-homeassistant python3 - default-dashboard < ha_api.py

Commands:
  default-dashboard   Make the NonnaHub dashboard the landing page for every user, unless an
                      admin already chose another default (only "unset" or "Overview" is replaced).

Never fails the install: problems are printed as warnings and the exit code is 0.
Keep this file ASCII-only (Windows pipes it through PowerShell).
"""

import asyncio
import json
import os
import sys

URL = "http://127.0.0.1:8123/api/websocket"
DASHBOARD = "nonna-hub"  # url_path declared in homeassistant/packages/nonnahub.yaml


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
                    raise RuntimeError(f"{msg_type}: {reply.get('error')}")
                return reply.get("result")


async def connect(session):
    # Home Assistant may still be starting (e.g. right after `INSTALL update` restarts it).
    for _ in range(40):
        try:
            ws = await session.ws_connect(URL)
            await ws.receive_json()  # auth_required
            await ws.send_json({"type": "auth", "access_token": os.environ.get("HA_TOKEN", "")})
            reply = await ws.receive_json()
            if reply.get("type") != "auth_ok":
                raise RuntimeError("the Home Assistant token was refused (INSTALL ha-token to paste a new one)")
            return Api(ws)
        except OSError:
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


async def main(cmd):
    import aiohttp  # available inside the Home Assistant container

    commands = {"default-dashboard": default_dashboard}
    if cmd not in commands:
        print(__doc__)
        return
    async with aiohttp.ClientSession() as session:
        api = await connect(session)
        try:
            await commands[cmd](api)
        finally:
            await api.ws.close()


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else ""))
    except Exception as e:  # never break the install
        print(f"  ! Home Assistant setup step skipped: {e}")
