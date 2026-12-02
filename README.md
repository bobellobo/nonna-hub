# NonnaHub

*[Version française](README.fr.md)*

**A free, self-hosted, subscription-free hub that turns an ordinary tablet into a simple home screen for an older relative**, with a backend the family uses to stay in touch.

On the tablet, four big buttons:

| | |
|---|---|
| **Video call** | One tap joins the family video room, and the family gets a notification. |
| **Photos** | Full-screen slideshow of photos the family uploads. |
| **Messages** | The latest note from the family, always visible on the home screen. |
| **Emergency** | Asks for confirmation, then alerts the family's phones. |

Under the hood: [Caddy](https://caddyserver.com) (web server and HTTPS), [Home Assistant](https://www.home-assistant.io) (notes, alerts, notifications), [Immich](https://immich.app) + [immich-kiosk](https://github.com/damongolding/immich-kiosk) (photos), and [Jitsi Meet](https://jitsi.org) (video). Everything runs in Docker on your own hardware: a home mini-PC/NUC, an old laptop, or a small VPS.

## Install

Requirements: a computer that stays on (Linux recommended, Windows works) with [Docker](https://docs.docker.com/get-docker/), and about 4 GB RAM and 20 GB disk free plus space for photos.

```sh
git clone https://github.com/bobellobo/nonna-hub.git
cd nonna-hub
./INSTALL.sh          # Windows: double-click INSTALL.bat
```

The wizard asks a few plain questions, then lets you finish on a **setup page** in your browser (from a phone or a computer) or in the terminal. It offers three ways to connect:

| Mode | For whom | Video calls |
|---|---|---|
| **Domain** | You have a domain name and a VPS, or a home server with ports 80/443 open | ✅ |
| **Tailscale** | No domain and no open ports; family members install the free Tailscale app | ✅ |
| **Home Wi-Fi only** | Simplest setup; everything stays at home | ❌ (browsers require HTTPS for camera/mic) |

Then follow the guides:

1. [Server installation](docs/en/01-server-installation.md)
2. [Tablet setup (Android + Fully Kiosk Browser)](docs/en/02-tablet-setup.md)
3. [Family & caregiver guide](docs/en/03-caregiver-guide.md)

Day-to-day commands: `./INSTALL.sh status | update | links | logs | stop` (or `INSTALL.bat …`).

## Repository layout

```
client/          Tablet web page (plain HTML/JS, French and English)
docker/          docker-compose.yml, .env.example, Caddy configs
homeassistant/   Starter configuration + the NonnaHub package (note, alerts)
installer/       Setup wizard (Python, stdlib only) and Windows launcher
docs/            Guides (en / fr) and ROADMAP
data/            Created at install: photos and Home Assistant data (back it up!)
```

## Status

Early development. See [docs/ROADMAP.md](docs/ROADMAP.md). Contributions and feedback are welcome.

## License

[MIT](LICENSE)
