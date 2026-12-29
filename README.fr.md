# NonnaHub

*[English version](README.md)*

**Un hub gratuit, auto-hébergé et sans abonnement qui transforme une tablette ordinaire en écran d'accueil simple pour un proche âgé**, avec un espace pour que la famille garde le lien.

Sur la tablette, le dernier mot de la famille et deux grands boutons :

| | |
|---|---|
| **Appel vidéo** | Choisir qui appeler (ou toute la famille) : les téléphones sonnent, et l'appel vidéo s'ouvre dès que quelqu'un répond. |
| **Photos** | Diaporama plein écran des photos que la famille envoie depuis son téléphone (une page web, sans appli), avec un grand bouton Accueil. |

Sous le capot : [Caddy](https://caddyserver.com) (serveur web et HTTPS), son propre petit serveur (l'appli de la famille et ses notifications, le tableau de bord, les comptes et les photos) et [Jitsi Meet](https://jitsi.org) (vidéo). Tout tourne dans Docker sur votre propre matériel : mini-PC/NUC à la maison, vieux portable ou petit VPS.

## Installation

Prérequis : un ordinateur allumé en permanence (Linux conseillé ; Windows et macOS pas encore testés) avec [Docker](https://docs.docker.com/get-docker/), environ 2 Go de RAM et 10 Go de disque libres, plus la place pour les photos.

```sh
git clone https://github.com/bobellobo/nonna-hub.git
cd nonna-hub
./INSTALL.sh          # Windows : double-cliquez sur INSTALL.bat
```

L'installateur pose quelques questions simples dans le terminal et fait le reste lui-même. Il propose deux façons de se connecter :

| Mode | Pour qui | Appels vidéo |
|---|---|---|
| **Domaine** | Vous avez un nom de domaine et un VPS, ou un serveur maison avec les ports 80/443 (TCP) et 10000 (UDP) ouverts | ✅ |
| **Tailscale** | Ni domaine ni ports ouverts ; l'installateur le met en place, la famille installe l'appli gratuite Tailscale (serveur Linux) | ✅ |

Ensuite, suivez les guides :

1. [Installation du serveur](docs/fr/01-installation-serveur.md)
2. [Configuration de la tablette (Android + Fully Kiosk Browser)](docs/fr/02-configuration-tablette.md)
3. [Guide des aidants et de la famille](docs/fr/03-guide-aidants.md)

Commandes du quotidien : `./INSTALL.sh status | update | links | logs | stop`, `step NOM` pour refaire une étape de l'installation, `password NOM` pour quelqu'un qui ne peut plus se connecter (sous Windows, `INSTALL.bat …`).

## Organisation du dépôt

```
client/          Page web de la tablette (HTML/JS simple, français et anglais)
docker/          docker-compose.yml, .env.example, configurations de Caddy
admin/           Le serveur : appli de la famille, tableau de bord, comptes, photos, notifications (Python, bibliothèque standard seule)
installer/       Assistant d'installation (Python, bibliothèque standard seule) et lanceur Windows
dev/             Aperçu des pages avec des données d'exemple, pour travailler sur l'interface
docs/            Guides (en / fr) et feuille de route (ROADMAP, en anglais)
data/            Créé à l'installation : comptes, photos et réglages (à sauvegarder !)
```

## État du projet

Développement en cours. Utilisé jusqu'ici sous Linux, avec un domaine derrière un Caddy existant et avec Tailscale. Pas encore testés sur une vraie machine : Windows, macOS, et le Caddy fourni avec un domaine. Voir la [feuille de route](docs/ROADMAP.md) (en anglais). Retours et contributions bienvenus.

## Licence

[MIT](LICENSE)
