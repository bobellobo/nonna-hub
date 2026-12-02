# 1. Installation du serveur

*[English version](../en/01-server-installation.md)*

Le « serveur » est l'ordinateur qui fait tourner NonnaHub en permanence. Ce peut être :
- un **mini-PC / NUC** ou un vieux portable à la maison (Linux conseillé),
- un **petit VPS** (Hetzner, OVH… : 2 vCPU et 4 Go de RAM minimum avec photos et vidéo),
- un **PC Windows** avec Docker Desktop (modes domaine et Wi-Fi maison uniquement pour l'instant).

## 1. Installer Docker

**Debian / Ubuntu**
```sh
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # puis déconnectez-vous et reconnectez-vous
```
**Windows / macOS :** installez [Docker Desktop](https://www.docker.com/products/docker-desktop/), lancez-le une fois et activez « Start Docker Desktop when you sign in ». Sous Windows, empêchez aussi la mise en veille du PC.

## 2. Choisir comment la famille se connecte

| | Domaine | Tailscale | Wi-Fi maison seulement |
|---|---|---|---|
| La famille se connecte de partout | ✅ | ✅ (avec l'appli Tailscale) | ❌ |
| Appels vidéo | ✅ | ✅ | ❌ |
| Nom de domaine nécessaire | oui | non | non |
| Ports à ouvrir sur la box/le pare-feu | 80, 443 TCP + 10000 UDP | aucun | aucun |

### Mode domaine
1. Choisissez un nom principal, ex. `nonna.exemple.fr`. NonnaHub l'utilise avec quatre sous-domaines : `care.`, `photos.`, `slideshow.` et `meet.`.
2. Chez votre fournisseur DNS, créez un **enregistrement A** pour chacun des cinq noms (ou un joker `*.nonna.exemple.fr` plus `nonna.exemple.fr`) vers l'IP publique du serveur.
3. Ouvrez **TCP 80, TCP 443 et UDP 10000** dans le pare-feu (sur un VPS, aussi dans le pare-feu cloud de l'hébergeur). À la maison, redirigez ces ports de la box vers le serveur.
4. **Un Caddy tourne déjà sur le serveur** pour d'autres sites ? Répondez *oui* dans l'assistant. NonnaHub ne lance alors pas son propre proxy. L'installateur copie sa configuration dans `/etc/caddy/nonnahub.Caddyfile` (Caddy ne peut pas lire votre dossier personnel), vous demande d'ajouter une fois cette ligne à `/etc/caddy/Caddyfile` :
   ```
   import /etc/caddy/nonnahub.Caddyfile
   ```
   puis vérifie la configuration et recharge Caddy. **Supprimez les anciens blocs pour les mêmes noms** de votre Caddyfile : Caddy refuse un site défini deux fois. Après un changement des réglages d'accès, mettez la copie à jour avec `./INSTALL.sh step proxy`.

### Mode Tailscale (Linux)
1. Créez un compte gratuit sur [tailscale.com](https://tailscale.com) et [installez Tailscale](https://tailscale.com/download/linux) sur le serveur : `sudo tailscale up`.
2. Dans la console d'administration Tailscale > **DNS**, activez **MagicDNS** et **HTTPS certificates**.
3. Notez le nom (ex. `nuc.tail1234.ts.net`) et l'IP (`100.x.y.z`) du serveur, visibles avec `tailscale status`. L'assistant les demande.
4. La tablette et chaque téléphone/PC de la famille installent l'appli Tailscale et rejoignent le même réseau. Avec l'offre gratuite, vous pouvez inviter les proches comme utilisateurs ou leur partager le serveur.

### Mode Wi-Fi maison
Donnez une IP fixe au serveur dans votre box (« bail DHCP statique »). Les appels vidéo sont désactivés, car les navigateurs n'autorisent caméra et micro qu'en HTTPS.

## 3. Lancer l'installateur

```sh
git clone https://github.com/bobellobo/nonna-hub.git
cd nonna-hub
./INSTALL.sh        # Windows : INSTALL.bat
```

L'installateur vérifie Docker, puis enchaîne ces étapes :

| Étape | Ce qu'elle fait |
|---|---|
| **basics** | demande la langue, le prénom de la personne âgée et le fuseau horaire |
| **access** | demande comment la famille se connecte (domaine, Tailscale ou Wi-Fi maison), vérifie le DNS du domaine |
| **features** | demande les services à activer (photos, appels vidéo) et où ranger les données ; écrit `docker/.env` (avec des secrets aléatoires), la configuration Caddy et les fichiers de départ de Home Assistant |
| **services** | télécharge et démarre tout, puis vérifie que chaque service répond |
| **proxy** | donne la configuration à Caddy (le vôtre, ou celui fourni) et vérifie chaque lien en HTTPS |
| **homeassistant**, **photos**, **family** | les comptes : voir la section 4 |

Il affiche **vos liens** en chemin. Gardez l'*adresse de démarrage de la tablette* privée : elle contient la clé de la tablette.

Relancer `./INSTALL.sh` est sans risque : vos réponses deviennent les valeurs par défaut et les secrets sont conservés. Chaque étape peut aussi être refaite seule, ex. `./INSTALL.sh step access` pour changer de domaine (puis `step services` et `step proxy` pour l'appliquer). `./INSTALL.sh status` affiche ✔ ou ✘ pour chaque étape, avec la raison.

> **Windows :** rien à installer à part Docker Desktop. Au premier lancement, `INSTALL.bat` télécharge le Python portable officiel de python.org (« embeddable »), environ 12 Mo, dans `installer\.python`, vérifie sa somme de contrôle et l'utilise pour les mêmes étapes que sous Linux. Rien n'est installé dans Windows et aucun droit administrateur n'est nécessaire. Si ce téléchargement échoue (pas d'internet, proxy qui bloque python.org), il se rabat sur un Python 3.9+ installé, ou sur les étapes à la main ci-dessous.
>
> **Sans Python 3.9+** (`sudo apt install python3` sur Debian/Ubuntu/Raspberry Pi OS), les questions tournent dans un petit conteneur et quelques étapes vous demandent d'agir à la main : elles sont signalées plus bas.

### Terminer dans le navigateur (conseillé)

Après les questions, l'installateur demande **« Continuer dans votre navigateur ? »**. Répondez oui (le choix par défaut) : il affiche un lien vers la **page d'installation**, à ouvrir depuis un ordinateur ou un téléphone :

| Mode | Lien | Remarques |
|---|---|---|
| Domaine | `https://<votre domaine>/setup/<clé>/` | Via le HTTPS de NonnaHub. Avec votre propre Caddy, l'installateur lui donne d'abord la nouvelle config (il demande votre mot de passe via `sudo` ici, dans le terminal). |
| Wi-Fi maison | `http://<IP du serveur>:8199/setup/<clé>/` | Le téléphone ou l'ordinateur doit être sur le même Wi-Fi. Sous Windows, autorisez Python quand le pare-feu le demande (réseaux privés). |
| Tailscale | `http://<IP Tailscale du serveur>:8199/setup/<clé>/` | Depuis n'importe quel appareil de votre tailnet. |

La page ressemble à une petite application : les **étapes à gauche** (sur un téléphone : en haut), chacune marquée ✔ une fois faite ou ! s'il manque quelque chose, et l'**étape choisie à droite**, avec toutes ses questions à la fois. Les choix sont des boutons ou des listes déroulantes, et chaque réponse est **vérifiée pendant la saisie** : un ✔ vert si elle convient, un ! orange avec une explication (ex. un domaine qui ne pointe pas encore vers ce serveur), ou un ✕ rouge à corriger. Le bouton en bas (**Enregistrer**, **Télécharger et démarrer**, **Créer le compte**…) applique l'étape ; ce que fait l'installateur s'affiche en dessous, et **Étape suivante** vous emmène plus loin. Faites-les de haut en bas : Services (télécharge tout, quelques minutes la première fois), Liens, puis les comptes ci-dessous. Les messages pour la famille ont un bouton **Copier**.

- **Le lien est privé :** sa clé aléatoire est la seule protection, et elle change à chaque lancement de la page. Ne le partagez pas.
- **Il ne fonctionne que pendant l'installation.** La page s'arrête quand vous appuyez sur **Terminer et fermer cette page** (qui affiche vos liens), après 30 minutes sans visite, ou avec Ctrl-C dans le terminal. Rouvrez-la quand vous voulez avec `./INSTALL.sh gui` (Windows : `INSTALL.bat gui`).
- **Le lien ne s'ouvre pas ?** En mode domaine, l'installateur essaie lui-même le lien et le signale en cas d'échec (le plus souvent : Caddy n'a pas encore la nouvelle config : lancez `./INSTALL.sh step proxy`). Dans tous les modes, `./INSTALL.sh gui --local` n'écoute que sur le serveur ; ouvrez-la par un tunnel SSH (`ssh -L 8199:127.0.0.1:8199 vous@votre-serveur`, puis le lien `http://127.0.0.1:8199/…` affiché).
- Vous préférez le terminal ? Répondez **n** et l'installateur continue là, comme décrit ci-dessous.

## 4. Les comptes (5 minutes, sur la page ou dans le terminal)

**Home Assistant** (lien « Famille / aidants ») :

L'installateur fait cette partie sur la page d'installation (étape **Home Assistant**) ou dans le terminal, **sans ouvrir Home Assistant et sans tunnel SSH** :
- **Première installation :** il demande **votre** nom, un nom d'utilisateur et un mot de passe (8 caractères minimum, saisi deux fois et non affiché). Cela crée le **compte propriétaire** Home Assistant, avec lequel vous gérerez NonnaHub (les membres de la famille auront leur propre compte ensuite). Il termine aussi les écrans d'accueil de Home Assistant (fuseau horaire et langue repris de l'assistant).
- **Home Assistant a déjà un propriétaire** (réinstallation, ou jeton supprimé) : il vous demande de vous connecter avec ce compte administrateur, avec le code à deux facteurs si vous l'avez activé (sinon, laissez-le vide). Ou choisissez **Coller un jeton longue durée** (dans Home Assistant : votre nom > **Sécurité** > **Jetons d'accès longue durée**).

Il crée ensuite son propre jeton, autorise Home Assistant derrière le proxy de NonnaHub (Home Assistant redémarre, environ une minute), vérifie le lien aidants et confirme le réglage, puis fait du tableau de bord **NonnaHub** la page d'accueil de tous. Tant que ce n'est pas fait, le lien aidants répond « 400: Bad Request ». Votre mot de passe n'est enregistré nulle part, seulement le jeton, dans `docker/.env`.

Refaites-la quand vous voulez avec `./INSTALL.sh step homeassistant` ; elle ne fait que ce qui manque.

> **Sans Python** (Linux sans Python 3.9+, ou Windows si le Python portable n'a pas pu être téléchargé) : l'installateur vous demande encore d'ouvrir Home Assistant directement (**http://localhost:8123** sur le serveur, ou `ssh -L 8123:127.0.0.1:8123 vous@votre-serveur` depuis votre ordinateur), de créer le compte propriétaire, puis de créer un jeton longue durée (votre nom > **Sécurité** > **Jetons d'accès longue durée**) et de le coller. Il règle ensuite lui-même le proxy et le tableau de bord.

**Immich** (lien « Photos de famille »), de la même façon, **sans ouvrir Immich** :
- **Première installation :** il demande votre nom, un e-mail (seulement pour se connecter ; Immich n'envoie aucun e-mail) et un mot de passe (8 caractères minimum, saisi deux fois). Cela crée l'**administrateur** Immich et passe les écrans d'accueil d'Immich : tous les réglages restent dans **Administration** dans Immich.
- **Immich a déjà un administrateur :** il vous demande de vous connecter avec, ou choisissez **Coller une clé API** (dans Immich : **Paramètres du compte > Clés API > Nouvelle clé API**, toutes les permissions).

Il crée ensuite sa propre clé API et un album au nom de la personne (ex. **Photos pour Nonna**) : le diaporama n'affiche que les photos de cet album. Refaites-la avec `./INSTALL.sh step photos`.

Sur un domaine public, la page « créer le premier administrateur » d'Immich est ouverte à tous tant qu'aucun administrateur n'existe : le proxy de NonnaHub la refuse donc depuis l'extérieur, et l'installateur crée l'administrateur directement sur le serveur.

> **Sans Python** (Linux sans Python 3.9+, ou Windows si le Python portable n'a pas pu être téléchargé) : ouvrez le lien photos, créez l'administrateur, créez une clé API (**Paramètres du compte > Clés API > Nouvelle clé API**, toutes les permissions) et collez-la quand l'installateur la demande.

**Famille** (à refaire quand vous voulez avec `./INSTALL.sh step family`) : pour chaque personne, l'installateur demande son prénom, un nom d'utilisateur Home Assistant, un e-mail pour Immich et un mot de passe initial (Entrée garde celui proposé, facile à taper). Il crée les deux comptes (pas administrateurs), partage l'album de la tablette avec elle pour qu'elle puisse ajouter des photos, et affiche un message à lui envoyer avec les liens et ses identifiants. Il donne aussi accès à l'album aux comptes Immich créés à la main.

> **Sans Python** (Linux sans Python 3.9+, ou Windows si le Python portable n'a pas pu être téléchargé) : créez les comptes de la famille à la main (Home Assistant : **Paramètres > Personnes > Ajouter une personne** ; Immich : **Administration > Utilisateurs**) et partagez l'album avec eux (ouvrez l'album > **Partager**).

Vérifiez le tout avec `./INSTALL.sh status` : chaque étape affiche ✔, ou ✘ avec la raison.

### Le tableau de bord d'administration
Une fois installé, NonnaHub a un **tableau de bord d'administration** à `<lien de la tablette>/admin/` (par exemple `https://example.com/admin/` ; `./INSTALL.sh links` l'affiche). Connectez-vous avec votre compte **administrateur** Home Assistant (celui créé pendant l'installation). Il montre :
- **État :** si chaque service répond, si la tablette est en ligne, combien de téléphones reçoivent les alertes, le mot de la famille.
- **Famille :** les personnes que votre proche peut appeler, avec leurs téléphones. **Ajoutez une photo** à chacune : elle s'affiche sur l'écran d'appel de la tablette, pour que votre proche reconnaisse qui elle appelle. Décochez **Sur la tablette** pour laisser quelqu'un de côté. **Ajouter un membre de la famille** crée ses comptes (comme l'étape famille de l'installateur) et vous donne le message à lui envoyer.
- **Installation :** comment ouvrir la page d'installation, et un lien vers elle quand elle tourne.

Passez ensuite à la [configuration de la tablette](02-configuration-tablette.md). Le guide de la famille est [ici](03-guide-aidants.md).

## Commandes du quotidien

| Commande | Effet |
|---|---|
| `./INSTALL.sh status` | Liste des conteneurs, vérifications et liste des étapes d'installation (✔ / ✘ par étape, et pourquoi) |
| `./INSTALL.sh step family` | Ajouter un membre de la famille (comptes, album, message à lui envoyer) |
| `./INSTALL.sh step NOM` | Refaire une étape (basics, access, features, services, proxy, homeassistant, photos, family) : sans risque |
| `./INSTALL.sh gui` (`--local`) | Ouvrir la page d'installation (les mêmes étapes dans un navigateur), jusqu'à « Terminer » |
| `./INSTALL.sh links` | Réaffiche les liens |
| `./INSTALL.sh update` | Applique une mise à jour de NonnaHub (après `git pull`) et redémarre |
| `./INSTALL.sh logs [service]` | Journaux en direct (ex. `logs homeassistant`) |
| `./INSTALL.sh stop` | Arrête tout (les données sont conservées) |

## Versions et mises à jour
Chaque version de NonnaHub utilise des versions exactes de Home Assistant, Immich, Jitsi et du reste, testées ensemble. Une mise à jour ne télécharge jamais seule une version non testée.

Pour mettre à jour : faites d'abord une sauvegarde (voir ci-dessous), puis
```sh
git pull
./INSTALL.sh update
```

Pour essayer une version plus récente d'un seul service, indiquez-la dans `docker/.env` (ex. `IMMICH_VERSION=v3.5.0` ou `HOMEASSISTANT_VERSION=2026.12.0`) puis lancez `./INSTALL.sh update`. Videz la valeur pour revenir à la version testée. Immich et Home Assistant mettent à jour leur base de données au démarrage : **revenir à une version plus ancienne demande votre sauvegarde**.

## Sauvegardes
Tout ce qui compte est dans le dossier `data/` (photos, Home Assistant) et dans les volumes Docker (base de données Immich). En attendant `INSTALL.sh backup` (voir la [feuille de route](../ROADMAP.md)), sauvegardez régulièrement `data/` et `docker/.env`.

## Dépannage

| Symptôme | Solution |
|---|---|
| « port is already allocated » | Un autre programme utilise ce port. Changez le `*_PORT` correspondant dans `docker/.env` et relancez. |
| La tablette indique « pas encore associée » | Ouvrez une fois sur la tablette l'adresse de démarrage complète (avec `?key=…`). |
| Le message de la famille ne se met jamais à jour | Le jeton Home Assistant manque ou a été supprimé : `./INSTALL.sh step homeassistant`. |
| L'appel vidéo se connecte mais sans son ni image | Le port UDP 10000 n'est pas joignable : vérifiez le pare-feu/la box, et que l'IP publique saisie dans l'assistant est correcte. |
| Home Assistant affiche « 400: Bad Request » | L'accès par reverse proxy n'est pas encore autorisé : `./INSTALL.sh step homeassistant` l'autorise de nouveau. |
| Le diaporama affiche « Forbidden » | Ouvrez-le depuis le bouton Photos de la tablette (le cookie de la clé tablette est nécessaire). |
