# 1. Server installation

*[Version française](../fr/01-installation-serveur.md)*

The "server" is the computer that runs NonnaHub around the clock. It can be:
- a **mini-PC / NUC** or an old laptop at home (Linux recommended),
- a **small VPS** (Hetzner, OVH, …: 2 vCPU and 4 GB RAM minimum with photos and video),
- a **Windows PC** with Docker Desktop (domain mode only for now).

## 1. Install Docker

**Debian / Ubuntu**
```sh
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # then log out and back in
```
**Windows / macOS:** install [Docker Desktop](https://www.docker.com/products/docker-desktop/), start it once, and enable "Start Docker Desktop when you sign in". On Windows, also stop the PC from going to sleep.

## 2. Choose how the family will connect

| | Domain | Tailscale |
|---|---|---|
| Family can connect from anywhere | ✅ | ✅ (with the free Tailscale app) |
| Video calls | ✅ | ✅ |
| Needs a domain name | yes | no |
| Needs open ports on the router/firewall | 80, 443 TCP + 10000 UDP | none |
| Server | Linux, Windows | Linux |

Both work at home and on a VPS. Without a domain, choose Tailscale.

### Domain mode
1. Choose a main name, e.g. `nonna.example.com`. NonnaHub uses it plus four sub-domains: `care.`, `photos.`, `slideshow.` and `meet.`.
2. At your DNS provider, create an **A record** for each of the five names (or one wildcard `*.nonna.example.com` plus `nonna.example.com`) pointing at the server's public IP.
3. Open **TCP 80, TCP 443 and UDP 10000** in your firewall (on a VPS, also in the provider's cloud firewall). At home, forward these ports from the router to the server.
4. **Is a Caddy already running on the server** for other sites? Answer *yes* in the wizard. NonnaHub then won't start its own proxy. The installer copies its config to `/etc/caddy/nonnahub.Caddyfile` (Caddy can't read your home folder), asks you to add this line once to `/etc/caddy/Caddyfile`:
   ```
   import /etc/caddy/nonnahub.Caddyfile
   ```
   then checks the config and reloads Caddy. **Delete any older blocks for the same names** from your Caddyfile: Caddy refuses a site defined twice. After changing the access settings, refresh the copy with `./INSTALL.sh step proxy`.

### Tailscale mode (Linux)
[Tailscale](https://tailscale.com) is a free private network: the server, the tablet and the family's phones join it with an app, and nothing is opened on the router. Nothing to prepare: choose Tailscale in the installer, and it
1. offers to install Tailscale on the server (Tailscale's official script, uses `sudo`);
2. offers to connect the server to your Tailscale account: it shows a link, which you open on any device to log in (or to create a free account);
3. checks that **MagicDNS** and **HTTPS certificates** are on in your Tailscale account, and otherwise gives the page where to turn them on ([DNS settings](https://login.tailscale.com/admin/dns)), then checks again;
4. fills in the server's Tailscale name (e.g. `nuc.tail1234.ts.net`) and address: press Enter.

**Shorter links.** Every link starts with the server's Tailscale name and differs only by its port (`https://nuc.tail1234.ts.net:9441` for photos, `:9444` for the family app…): Tailscale gives a machine a single name, and Immich and Home Assistant can't run under a sub-path, so the ports stay. You can shorten the name, **before the family sets up their apps** (they save the address): in the admin console, rename the machine (**⋯** menu, **Edit machine name**, e.g. `nonna`), and optionally pick a friendlier tailnet name than `tail1234` ([DNS settings](https://login.tailscale.com/admin/dns), **Rename tailnet**). Then run `./INSTALL.sh step access` again: it picks up the new name. That gives links like `https://nonna.cat-crocodile.ts.net:9444`.

Then, once, in the [Tailscale admin console](https://login.tailscale.com/admin/machines), in the server's **⋯** menu:
- **Disable key expiry.** Otherwise the server's Tailscale login expires after a few months and NonnaHub stops answering. The installer reminds you as long as it is on.
- **Share…** the server with each family member. They get an invitation link, sign up to Tailscale for free and see only this server, none of your other devices. When you add a family member (the installer's family step, section 4, or the admin dashboard), paste their link when asked: the message to send them then says to install the Tailscale app and open it. Create one link per person.

The tablet also needs the Tailscale app: see the [tablet guide](02-tablet-setup.md).

## 3. Run the installer

```sh
git clone https://github.com/bobellobo/nonna-hub.git
cd nonna-hub
./INSTALL.sh        # Windows: INSTALL.bat
```

The installer checks Docker, then goes through these steps in order:

| Step | What it does |
|---|---|
| **basics** | asks the language, the senior's first name and the time zone |
| **access** | asks how the family will connect (domain or Tailscale); checks the domain's DNS, or sets up Tailscale |
| **features** | asks which services to enable (photos, video calls) and where to keep the data; writes `docker/.env` (with random secrets), the Caddy config and the Home Assistant starter files |
| **services** | downloads and starts everything, then checks that each service answers |
| **proxy** | gives the config to Caddy (yours, or the bundled one) and checks every link over HTTPS |
| **homeassistant**, **photos**, **family** | the accounts: see section 4 |

It ends with **your links** (tablet start URL, admin dashboard, family/caregivers, photos, video room); `./INSTALL.sh links` prints them again. Keep the *tablet start URL* private: it contains the tablet key.

Re-running `./INSTALL.sh` is safe: your answers become the defaults and the secrets are kept. Each step can also be redone on its own, e.g. `./INSTALL.sh step access` to change the domain (then `step services` and `step proxy` to apply it). `./INSTALL.sh status` shows ✔ or ✘ for each step, with the reason.

> **Windows:** nothing to install besides Docker Desktop. On first run `INSTALL.bat` downloads python.org's official portable ("embeddable") Python, about 12 MB, into `installer\.python`, checks its checksum and uses it for the same steps as on Linux. Nothing is installed in Windows and no admin rights are needed. If that download fails (no internet, a proxy blocking python.org), it falls back to an installed Python 3.9+, or to the hand-done steps below.
>
> **Without Python 3.9+** (`sudo apt install python3` on Debian/Ubuntu/Raspberry Pi OS), the questions run in a small container and a few steps ask you to do things by hand: they are mentioned below.

## 4. Accounts (5 minutes, in the terminal)

**Home Assistant** (link "Family / caregivers"):

The installer does this part in the terminal, **without opening Home Assistant and without an SSH tunnel**:
- **First install:** it asks for **your** name, a username and a password (at least 8 characters, typed twice and not shown). That creates the Home Assistant **owner account**, which you will use to manage NonnaHub (family members get their own accounts later). It also completes Home Assistant's welcome screens (time zone and language from the wizard).
- **Home Assistant already has an owner** (e.g. re-installing, or a token that was deleted): it asks you to log in with that administrator account, including a two-factor code if you turned that on (leave it empty otherwise). Or choose **Paste a long-lived token** instead (in Home Assistant: your name > **Security** > **Long-lived access tokens**).

It then creates its own token, allows Home Assistant behind NonnaHub's proxy (Home Assistant restarts, about a minute), checks the caregiver link and confirms the setting, and makes the **NonnaHub** dashboard everyone's home page. Until that is done, the caregiver link answers "400: Bad Request". Your password is not stored anywhere, only the token, in `docker/.env`.

Redo it any time with `./INSTALL.sh step homeassistant`; it only does what is missing.

> **Without Python** (Linux without Python 3.9+, or Windows when the portable Python could not be downloaded): the installer still asks you to open Home Assistant directly (**http://localhost:8123** on the server, or `ssh -L 8123:127.0.0.1:8123 you@your-server` from your computer), create the owner account, then create a long-lived token (your name > **Security** > **Long-lived access tokens**) and paste it. It then sets up the proxy and the dashboard itself.

**Immich** (link "Family photos"), the same way, **without opening Immich**:
- **First install:** it asks for your name, an email (only used to log in; Immich sends no email) and a password (at least 8 characters, typed twice). That creates the Immich **administrator** and skips Immich's welcome screens: every setting stays under **Administration** in Immich.
- **Immich already has an administrator:** it asks you to log in with it, or choose **Paste an API key** instead (in Immich: **Account settings > API Keys > New API Key**, all permissions).

It then creates its own API key and an album named after the tablet's name (e.g. **Photos for Nonna**): the slideshow shows only the photos in that album. Redo it with `./INSTALL.sh step photos`.

On a public domain, Immich's "create the first administrator" page is open to anyone until an administrator exists, so NonnaHub's proxy refuses it from outside: the installer creates the administrator through the server itself.

> **Without Python** (Linux without Python 3.9+, or Windows when the portable Python could not be downloaded): open the photos link, create the administrator, create an API key (**Account settings > API Keys > New API Key**, all permissions) and paste it when the installer asks.

**Family** (redo any time with `./INSTALL.sh step family`): for each person, the installer asks their name, a Home Assistant username, an email for Immich and an initial password (Enter keeps a generated, easy-to-type one). It creates both accounts (not administrators), shares the tablet album with them so they can add photos, and prints a message to send them with the links and their login. It also gives album access to any Immich account you created by hand.

> **Without Python** (Linux without Python 3.9+, or Windows when the portable Python could not be downloaded): create the family's accounts by hand (Home Assistant: **Settings > People > Add person**; Immich: **Administration > Users**) and share the album with them (open the album > **Share**).

Check everything with `./INSTALL.sh status`: each step shows ✔, or ✘ with the reason.

### The admin dashboard
Once installed, NonnaHub has an **admin dashboard** at `<tablet link>/admin/` (for example `https://example.com/admin/`; `./INSTALL.sh links` shows it). Log in with your Home Assistant **administrator** account (the one created during setup). It shows:
- **Status:** whether the tablet is on, how many phones get the alerts, the family note and the photos in the tablet album, then the services in one line (opened, one by one, when one doesn't answer).
- **Family:** the people your relative can call, with their phones. **Add a photo** to each one: it appears on the tablet's call screen, so your relative can recognise who they are calling. Each card also says whether the person can add photos to the tablet album, and below the list is a preview of the tablet's call screen. Untick **Can be called from the tablet** to remove someone's tile: they still get the calls to everyone and the emergency alerts. **Add a family member** creates their accounts (as the installer's family step does) and gives you the message to send them. Next to each phone, **Send a test** sends a notification to that phone only, to check it gets the alerts. The ↑ ↓ buttons (for people on the tablet) set the order of the tiles on the tablet's call screen. For a family member (not an administrator), behind **More**: **New password** sets a new password in Home Assistant and Immich and gives you the message to send them; **Remove** deletes their Home Assistant account and person and their phones (which stop getting alerts) and, if you tick it, their Immich account with the photos they added.
- **Tablet:** change or remove the **family note** shown on the tablet, **ring the tablet** (when video calls are on), and **set up a tablet**: the start link and its **QR code**, to scan with a new or reset tablet's camera.
- **Settings:** what the tablet shows, without running the installer again: the **name** in the greeting and in video calls (empty = the name chosen at setup), the **tablet's language**, which **buttons** it shows (Video call, Photos; Emergency is always there, and the family can still ring the tablet without the Video call button), the **size of the family note**, and the **ring duration** (1 to 10 minutes, 3 by default). The tablet applies a change within two minutes, once it is back on its home screen. These settings are kept in the data folder (`admin/settings.json`); the ring duration is kept in Home Assistant.
- **Language:** the menu at the bottom of the navigation (and on the login box) switches the dashboard between English and French, for this browser only. It starts in the setup language. The tablet's language is in Settings.

Then go on to [tablet setup](02-tablet-setup.md). The family guide is [here](03-caregiver-guide.md).

## Everyday commands

| Command | What it does |
|---|---|
| `./INSTALL.sh status` | Container list, health checks and the setup checklist (✔ / ✘ per step, and why) |
| `./INSTALL.sh step family` | Add a family member (accounts, album, message to send them) |
| `./INSTALL.sh step NAME` | Redo one setup step (basics, access, features, services, proxy, homeassistant, photos, family): safe to repeat |
| `./INSTALL.sh links` | Print the links again |
| `./INSTALL.sh update` | Apply a NonnaHub update (after `git pull`) and restart |
| `./INSTALL.sh logs [service]` | Live logs (e.g. `logs homeassistant`) |
| `./INSTALL.sh stop` | Stop everything (data is kept) |

## Versions and updates
Each NonnaHub release uses exact versions of Home Assistant, Immich, Jitsi and the rest, tested together. Updating never pulls an untested version on its own.

To update: back up first (see below), then
```sh
git pull
./INSTALL.sh update
```

To try a newer version of a single service, set it in `docker/.env` (e.g. `IMMICH_VERSION=v3.5.0` or `HOMEASSISTANT_VERSION=2026.12.0`) and run `./INSTALL.sh update`. Clear the value to go back to the tested version. Immich and Home Assistant upgrade their databases when they start, so **going back to an older version needs your backup**.

## Backups
Everything important is in the `data/` folder (photos, Home Assistant) and in Docker volumes (Immich database). Until `INSTALL.sh backup` exists (see the [roadmap](../ROADMAP.md)), back up `data/` and `docker/.env` regularly.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "port is already allocated" | Another program uses that port. Change the matching `*_PORT` in `docker/.env` and re-run. |
| Tablet says "This tablet is not set up yet" | Open the full start URL (with `?key=…`) once on the tablet. |
| Family note never updates | The Home Assistant token is missing or was deleted: `./INSTALL.sh step homeassistant`. |
| Video call connects but no sound/picture | UDP 10000 is not reachable: check the firewall/router, and that the public IP in the wizard is right. |
| Home Assistant shows "400: Bad Request" | Reverse-proxy access isn't allowed yet: `./INSTALL.sh step homeassistant` allows it again. |
| Slideshow shows "Forbidden" | Open it from the tablet's Photos button (the tablet key cookie is needed). |
