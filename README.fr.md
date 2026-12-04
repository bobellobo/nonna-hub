# NonnaHub

*[English version](README.md)*

**Un hub gratuit, auto-hébergé et sans abonnement qui transforme une tablette ordinaire en écran d'accueil simple pour un proche âgé**, avec un espace pour que la famille garde le lien.

Sur la tablette, le dernier mot de la famille et trois grands boutons :

| | |
|---|---|
| **Appel vidéo** | Choisir qui appeler (ou toute la famille) ; son téléphone reçoit une notification qui ouvre l'appel. |
| **Photos** | Diaporama plein écran des photos ajoutées par la famille, avec un grand bouton Accueil. |
| **Urgence** | Demande confirmation, puis alerte les téléphones de la famille. |

Sous le capot : [Caddy](https://caddyserver.com) (serveur web et HTTPS), [Home Assistant](https://www.home-assistant.io) (messages, alertes, notifications), [Immich](https://immich.app) + [immich-kiosk](https://github.com/damongolding/immich-kiosk) (photos) et [Jitsi Meet](https://jitsi.org) (vidéo). Tout tourne dans Docker sur votre propre matériel : mini-PC/NUC à la maison, vieux portable ou petit VPS.

## Installation

Prérequis : un ordinateur allumé en permanence (Linux conseillé, Windows possible) avec [Docker](https://docs.docker.com/get-docker/), environ 4 Go de RAM et 20 Go de disque libres, plus la place pour les photos.

```sh
git clone https://github.com/bobellobo/nonna-hub.git
cd nonna-hub
./INSTALL.sh          # Windows : double-cliquez sur INSTALL.bat
```

L'installateur pose quelques questions simples dans le terminal et fait le reste lui-même. Il propose trois façons de se connecter :

| Mode | Pour qui | Appels vidéo |
|---|---|---|
| **Domaine** | Vous avez un nom de domaine et un VPS, ou un serveur maison avec les ports 80/443 ouverts | ✅ |
| **Tailscale** | Ni domaine ni ports ouverts ; la famille installe l'appli gratuite Tailscale | ✅ |
| **Wi-Fi maison seulement** | Le plus simple ; tout reste à la maison | ❌ (le navigateur exige le HTTPS pour caméra/micro) |

Ensuite, suivez les guides :

1. [Installation du serveur](docs/fr/01-installation-serveur.md)
2. [Configuration de la tablette (Android + Fully Kiosk Browser)](docs/fr/02-configuration-tablette.md)
3. [Guide des aidants et de la famille](docs/fr/03-guide-aidants.md)

Commandes du quotidien : `./INSTALL.sh status | update | links | logs | stop` (ou `INSTALL.bat …`).

## État du projet

Développement en cours. Voir la [feuille de route](docs/ROADMAP.md). Retours et contributions bienvenus.

## Licence

[MIT](LICENSE)
