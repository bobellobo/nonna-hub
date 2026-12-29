# NonnaHub

*[Version française](README.fr.md)*

**A free, self-hosted, subscription-free hub that turns an ordinary tablet into a simple home screen for an older relative**, with a backend the family uses to stay in touch.

On the tablet, the family's latest note and two big buttons:

| | |
|---|---|
| **Video call** | Pick who to call (or everyone); their phones ring, and the video call opens once someone answers. |
| **Photos** | Full-screen slideshow of the photos the family sends from their phones (a web page, no app), with a big Home button. |

Under the hood: [Caddy](https://caddyserver.com) (web server and HTTPS), a small server of its own (the family app with its notifications, the admin dashboard, accounts and photos), and [Jitsi Meet](https://jitsi.org) (video). Everything runs in Docker on your own hardware: a home mini-PC/NUC, an old laptop, or a small VPS.

## Install

Requirements: a computer that stays on (Linux recommended; Windows and macOS are not tested yet) with [Docker](https://docs.docker.com/get-docker/), and about 2 GB RAM and 10 GB disk free plus space for photos.

```sh
git clone https://github.com/bobellobo/nonna-hub.git
cd nonna-hub
./INSTALL.sh          # Windows: double-click INSTALL.bat
```

The installer asks a few plain questions in the terminal and does the rest itself. It offers two ways to connect:

| Mode | For whom | Video calls |
|---|---|---|
| **Domain** | You have a domain name and a VPS, or a home server with ports 80/443 (TCP) and 10000 (UDP) open | ✅ |
| **Tailscale** | No domain and no open ports; the installer sets it up, family members install the free Tailscale app (Linux server) | ✅ |

Then follow the guides:

1. [Server installation](docs/en/01-server-installation.md)
2. [Tablet setup (Android + Fully Kiosk Browser)](docs/en/02-tablet-setup.md)
3. [Family & caregiver guide](docs/en/03-caregiver-guide.md)

Day-to-day commands: `./INSTALL.sh status | update | links | logs | stop`, `step NAME` to redo a setup step, `password NAME` for someone who is locked out (on Windows, `INSTALL.bat …`).

## Repository layout

```
client/          Tablet web page (plain HTML/JS, French and English)
docker/          docker-compose.yml, .env.example, Caddy configs
admin/           The server: family app, dashboard, accounts, photos, notifications (Python, stdlib only)
installer/       Setup wizard (Python, stdlib only) and Windows launcher
dev/             Preview of the pages with sample data, to work on the interface
docs/            Guides (en / fr) and ROADMAP
data/            Created at install: accounts, photos and settings (back it up!)
```

## Status

Early development. Used so far on Linux, with a domain behind an existing Caddy and with Tailscale. Not tested on a real machine yet: Windows, macOS, and the bundled Caddy with a domain. See [docs/ROADMAP.md](docs/ROADMAP.md). Contributions and feedback are welcome.

## License

[MIT](LICENSE)
