# 1. Server installation

*[Version française](../fr/01-installation-serveur.md)*

The "server" is the computer that runs NonnaHub around the clock. It can be:
- a **mini-PC / NUC** or an old laptop at home (Linux recommended),
- a **small VPS** (Hetzner, OVH, …: 2 vCPU and 2 GB RAM minimum with photos and video),
- a **Windows PC** or a **Mac** with Docker Desktop (domain mode only for now; not tested on a real machine yet).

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
| Server | Linux, Windows, macOS | Linux |

Both work at home and on a VPS. Without a domain, choose Tailscale.

### Domain mode
1. Choose a main name, e.g. `nonna.example.com`. NonnaHub uses it plus one sub-domain for the video calls: `meet.nonna.example.com`.
2. At your DNS provider, create an **A record** for each of the two names pointing at the server's public IP.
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

**Shorter links.** Every link starts with the server's Tailscale name (`https://nuc.tail1234.ts.net/family/` for the family app, port `:9443` for video calls, because Tailscale gives a machine a single name). You can shorten the name, **before the family sets up their phones** (they save the address): in the admin console, rename the machine (**⋯** menu, **Edit machine name**, e.g. `nonna`), and optionally pick a friendlier tailnet name than `tail1234` ([DNS settings](https://login.tailscale.com/admin/dns), **Rename tailnet**). Then run `./INSTALL.sh step access` again: it picks up the new name. That gives links like `https://nonna.cat-crocodile.ts.net/family/`.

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
| **features** | asks which services to enable (photos, video calls) and where to keep the data; writes `docker/.env` (with random secrets) and the Caddy config |
| **services** | downloads and starts everything, then checks that each service answers |
| **proxy** | gives the config to Caddy (yours, or the bundled one) and checks every link over HTTPS |
| **account**, **family** | the accounts: see section 4 |

It ends with **your links** (tablet start URL, admin dashboard, family app, video room); `./INSTALL.sh links` prints them again. Keep the *tablet start URL* private: it contains the tablet key.

Re-running `./INSTALL.sh` is safe: your answers become the defaults and the secrets are kept. Each step can also be redone on its own, e.g. `./INSTALL.sh step access` to change the domain (then `step services` and `step proxy` to apply it). `./INSTALL.sh status` shows ✔ or ✘ for each step, with the reason.

> **Windows:** nothing to install besides Docker Desktop. On first run `INSTALL.bat` downloads python.org's official portable ("embeddable") Python, about 12 MB, into `installer\.python`, checks its checksum and uses it for the same steps as on Linux. Nothing is installed in Windows and no admin rights are needed. If that download fails (no internet, a proxy blocking python.org), it falls back to an installed Python 3.9+, or to the hand-done steps below.
>
> **Without Python 3.9+** (`sudo apt install python3` on Debian/Ubuntu/Raspberry Pi OS), the questions run in a small container and a few steps ask you to do things by hand: they are mentioned below.

## 4. Accounts (2 minutes, in the terminal)

The installer asks for **your** name, a username and a password (at least 8 characters, typed twice and not shown). That creates **your administrator account**, for the admin dashboard and the family app. Redo it with `./INSTALL.sh step account`: it only asks when there is no administrator yet.

**Family** (redo any time with `./INSTALL.sh step family`): for each person, the installer asks their name, a username and an initial password (Enter keeps a generated, easy-to-type one). It creates their account and prints a message to send them with the link and their login. That login opens the family app at `<tablet link>/family/`: calls, message, photos, notifications.

> **Without Python** (Linux without Python 3.9+, or Windows when the portable Python could not be downloaded): the installer still asks for your administrator account; create the family's accounts in the admin dashboard below.

Check everything with `./INSTALL.sh status`: each step shows ✔, or ✘ with the reason.

### The admin dashboard
Once installed, NonnaHub has an **admin dashboard** at `<tablet link>/admin/` (for example `https://example.com/admin/`; `./INSTALL.sh links` shows it). Log in with an **administrator** account (yours was created during setup). It shows:
- **Status:** whether the tablet is on, how many phones get the alerts, the family note and how many photos the tablet has, then the services in one line (listed one by one when one doesn't answer).
- **Family:** the people your relative can call, with their phones. What can be done for someone is in the **⋮** menu of their card. **Add a photo** to each one: it appears on the tablet's call screen, so your relative can recognise who they are calling. Below the list is a preview of the tablet's call screen. Untick **Can be called from the tablet** to remove someone's tile: they still get the calls to everyone. **Add a family member** creates their account (as the installer's family step does) and gives you the message to send them. Each phone with the family app's notifications on is listed; **Send a test** sends a notification to that phone only, to check it gets the alerts. The ↑ ↓ buttons (for people on the tablet) set the order of the tiles on the tablet's call screen. Also in the ⋮ menu: **Rename**; **New password** gives you the message to send them (they log in to the family app again and turn its notifications back on); **Make administrator** lets them use this dashboard, and several administrators are a good idea, since one can help another who is locked out; **Remove** deletes their account, and their phones stop getting alerts, while the photos they sent stay on the tablet. For your own role or removal, ask another administrator: that way there is always one left.
- **Photos** (when photos are on): the link the family uses to send photos (`<tablet link>/family/#photos`, to copy into a message), how much room is left on the server, and every photo on the tablet, newest first, with who sent it, 24 per page. Click a photo to see it larger or delete it; **Select** then **Delete** removes several at once. Each family member can also delete their own photos from the family app. NonnaHub keeps up to 5,000 photos, and refuses new ones when the server has less than about 500 MB free.
- **Tablet:** change or remove the **family note** shown on the tablet, **ring the tablet** (when video calls are on), and **set up a tablet**: the start link and its **QR code**, to scan with a new or reset tablet's camera.
- **Settings:** what the tablet shows, without running the installer again: the **name** in the greeting and in video calls (empty = the name chosen at setup), the **tablet's language**, which **buttons** it shows (Video call, Photos; the family can still ring the tablet without the Video call button), the **size of the family note**, how the **photos play** (*Automatic*: a new one every 8 seconds; *Arrows*: previous and next buttons, and the next photo by itself after 1 to 30 minutes without a press, 5 by default; *Automatic, with arrows*; *Photo frame*: every 30 seconds, in random order, with the time and date), the **size of the arrows**, in **random order** or the newest first, and how one replaces the other (**fade** or **slide**), the **ring duration** (how long the tablet, or the family's phones, ring: 1 to 10 minutes, 3 by default), and who gets the ✅ notification when the tablet **answers a ring** (the whole family by default, or only the person who rang). The tablet applies a change within two minutes, once it is back on its home screen. These settings are kept in the data folder (`admin/settings.json`).
- **Language:** the menu at the bottom of the navigation (and on the login box) switches the dashboard between English and French, for this browser only. It starts in the setup language. The tablet's language is in Settings. The **Theme** menu next to it makes the dashboard light (the default), dark or the same as your device. The choice is kept in this browser, for the family app too.

Then go on to [tablet setup](02-tablet-setup.md). The family guide is [here](03-caregiver-guide.md).

## Everyday commands

| Command | What it does |
|---|---|
| `./INSTALL.sh status` | Container list, health checks and the setup checklist (✔ / ✘ per step, and why), and whether devices reached the video server in the last call |
| `./INSTALL.sh step family` | Add a family member (account, message to send them) |
| `./INSTALL.sh step NAME` | Redo one setup step (basics, access, features, services, proxy, account, family): safe to repeat |
| `./INSTALL.sh links` | Print the links again |
| `./INSTALL.sh update` | Apply a NonnaHub update (after `git pull`) and restart |
| `./INSTALL.sh logs [service]` | Live logs (e.g. `logs admin`) |
| `./INSTALL.sh stop` | Stop everything (data is kept) |
| `./INSTALL.sh password NAME` | New password for someone who is locked out, administrator included (without a name: list the accounts) |

## Versions and updates
Each NonnaHub release uses exact versions of Jitsi and the rest, tested together. Updating never pulls an untested version on its own.

To update: back up first (see below), then
```sh
git pull
./INSTALL.sh update
```

To try a newer version of a single service, set it in `docker/.env` (e.g. `JITSI_VERSION=stable-11031`) and run `./INSTALL.sh update`. Clear the value to go back to the tested version.

## Backups
Everything important is in the `data/` folder (accounts, photos, settings). Back up `data/` and `docker/.env` regularly.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "port is already allocated" | Another program uses that port. Change the matching `*_PORT` in `docker/.env` and re-run. |
| Tablet says "This tablet is not set up yet" | Open the full start URL (with `?key=…`) once on the tablet. |
| Family note never updates, or the tablet says it has no connection | The `admin` container may be stopped: `./INSTALL.sh status`, then `./INSTALL.sh logs admin`. |
| Video call connects but no sound/picture | UDP 10000 is not reachable (`./INSTALL.sh status` says whether devices reached the video server in the last call): check the firewall/router, and that the public IP in the wizard is right. |
| The family app says "wrong username or password" | Admin dashboard, **Family**, the **⋮** menu of the person's card, **New password**. An administrator who is locked out: ask another administrator, or `./INSTALL.sh password NAME` on the server. |
