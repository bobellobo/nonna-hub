# 1. Server installation

*[Version française](../fr/01-installation-serveur.md)*

The "server" is the computer that runs NonnaHub around the clock. It can be:
- a **mini-PC / NUC** or an old laptop at home (Linux recommended),
- a **small VPS** (Hetzner, OVH, …: 2 vCPU and 4 GB RAM minimum with photos and video),
- a **Windows PC** with Docker Desktop (domain and home-Wi-Fi modes only for now).

## 1. Install Docker

**Debian / Ubuntu**
```sh
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # then log out and back in
```
**Windows / macOS:** install [Docker Desktop](https://www.docker.com/products/docker-desktop/), start it once, and enable "Start Docker Desktop when you sign in". On Windows, also stop the PC from going to sleep.

## 2. Choose how the family will connect

| | Domain | Tailscale | Home Wi-Fi only |
|---|---|---|---|
| Family can connect from anywhere | ✅ | ✅ (with the Tailscale app) | ❌ |
| Video calls | ✅ | ✅ | ❌ |
| Needs a domain name | yes | no | no |
| Needs open ports on the router/firewall | 80, 443 TCP + 10000 UDP | none | none |

### Domain mode
1. Choose a main name, e.g. `nonna.example.com`. NonnaHub uses it plus four sub-domains: `care.`, `photos.`, `slideshow.` and `meet.`.
2. At your DNS provider, create an **A record** for each of the five names (or one wildcard `*.nonna.example.com` plus `nonna.example.com`) pointing at the server's public IP.
3. Open **TCP 80, TCP 443 and UDP 10000** in your firewall (on a VPS, also in the provider's cloud firewall). At home, forward these ports from the router to the server.
4. **Is a Caddy already running on the server** for other sites? Answer *yes* in the wizard. NonnaHub then won't start its own proxy. The installer copies its config to `/etc/caddy/nonnahub.Caddyfile` (Caddy can't read your home folder), asks you to add this line once to `/etc/caddy/Caddyfile`:
   ```
   import /etc/caddy/nonnahub.Caddyfile
   ```
   then checks the config and reloads Caddy. **Delete any older blocks for the same names** from your Caddyfile: Caddy refuses a site defined twice. After re-running the wizard by hand, refresh the copy with `./INSTALL.sh caddy`.

### Tailscale mode (Linux)
1. Create a free account at [tailscale.com](https://tailscale.com) and [install Tailscale](https://tailscale.com/download/linux) on the server: `sudo tailscale up`.
2. In the Tailscale admin console > **DNS**, enable **MagicDNS** and **HTTPS certificates**.
3. Note the server's name (e.g. `nuc.tail1234.ts.net`) and IP (`100.x.y.z`) from `tailscale status`. The wizard asks for them.
4. The tablet and every family phone/PC install the Tailscale app and join the same network. On the free plan, family members can be invited as users, or you can share the server with their accounts.

### Home Wi-Fi mode
Give the server a fixed IP in your router (a "DHCP reservation"). Video calls are disabled, because browsers only allow camera and microphone over HTTPS.

## 3. Run the installer

```sh
git clone https://github.com/bobellobo/nonna-hub.git
cd nonna-hub
./INSTALL.sh        # Windows: INSTALL.bat
```

The wizard:
1. checks Docker,
2. asks the language, the senior's first name, the time zone, the connection mode and which services to enable,
3. writes `docker/.env` (with random secrets), the Caddy config and the Home Assistant starter files,
4. downloads and starts everything, then checks that each service answers,
5. prints **your links**. Keep the *tablet start URL* private: it contains the tablet key.

Re-running `./INSTALL.sh` is safe: your answers become the defaults and the secrets are kept.

> **Coming soon: setup in the browser, without SSH.** The installer will soon ask only the first questions here (language, connection mode, domain), then give you a link to finish everything else in your browser, from a computer or a phone:
> - **domain mode:** `https://<your domain>/setup/…`, over NonnaHub's own HTTPS;
> - **home Wi-Fi and Tailscale modes:** the server's address on your network.
>
> The link works only while setup runs. The Home Assistant step below will then be automatic (no SSH tunnel), and on Windows the installer will fetch a portable Python by itself. Until then, follow the steps below.

## 4. Finish the setup (5 minutes)

**Home Assistant** (link "Family / caregivers"):

Until step 3 below is done, the caregiver link answers **"400: Bad Request"**. That's expected: Home Assistant rejects requests from a reverse proxy until you allow it in its own settings, and since version 2026.8 that can only be done in its UI, over a *direct* connection.

1. Open Home Assistant **directly**, without the proxy:
   - on a VPS, from your computer: `ssh -L 8123:127.0.0.1:8123 you@your-server`, then browse to **http://localhost:8123** (keep the SSH window open until step 3 is **confirmed**: if it closes first, Home Assistant undoes the setting after 5 minutes and the caregiver link shows "400: Bad Request" again; just redo step 3);
   - on a home server with a screen: open **http://localhost:8123** on the server itself.
2. Create the owner account and complete the welcome steps.
3. **Settings > System > Network > HTTP server:** turn on **Use X-Forwarded-For**, add the trusted proxies `127.0.0.1`, `::1` and `172.16.0.0/12`, and save. Home Assistant restarts; reload the page and **confirm the new settings within 5 minutes**, or they are undone. The caregiver link now works.
4. Click your name (bottom-left) > **Security** > **Long-lived access tokens** > **Create token**, then copy it.
5. Paste it when the installer asks, or later with `./INSTALL.sh ha-token`.

**Immich** (link "Family photos"):
1. Open it and create the admin account.
2. **Account settings > API Keys > New API Key** (keep all permissions selected), then copy it.
3. Paste it when the installer asks, or later with `./INSTALL.sh immich-key`. The installer then creates an album named after the tablet's name (e.g. **Photos for Nonna**) in this account: the slideshow shows only the photos in that album.

Then go on to [tablet setup](02-tablet-setup.md).

## Everyday commands

| Command | What it does |
|---|---|
| `./INSTALL.sh status` | Container list and health checks |
| `./INSTALL.sh links` | Print the links again |
| `./INSTALL.sh update` | Download new versions and restart |
| `./INSTALL.sh logs [service]` | Live logs (e.g. `logs homeassistant`) |
| `./INSTALL.sh stop` | Stop everything (data is kept) |

## Backups
Everything important is in the `data/` folder (photos, Home Assistant) and in Docker volumes (Immich database). Until `INSTALL.sh backup` exists (see the [roadmap](../ROADMAP.md)), back up `data/` and `docker/.env` regularly.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "port is already allocated" | Another program uses that port. Change the matching `*_PORT` in `docker/.env` and re-run. |
| Tablet says "not paired" | Open the full start URL (with `?key=…`) once on the tablet. |
| Family note never updates | The Home Assistant token is missing or was deleted: `./INSTALL.sh ha-token`. |
| Video call connects but no sound/picture | UDP 10000 is not reachable: check the firewall/router, and that the public IP in the wizard is right. |
| Home Assistant shows "400: Bad Request" | Reverse-proxy access isn't allowed and confirmed yet: do step 3 of "Home Assistant" above over a direct connection. |
| Slideshow shows "Forbidden" | Open it from the tablet's Photos button (the tablet key cookie is needed). |
