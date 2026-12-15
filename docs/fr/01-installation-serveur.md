# 1. Installation du serveur

*[English version](../en/01-server-installation.md)*

Le « serveur » est l'ordinateur qui fait tourner NonnaHub en permanence. Ce peut être :
- un **mini-PC / NUC** ou un vieux portable à la maison (Linux conseillé),
- un **petit VPS** (Hetzner, OVH… : 2 vCPU et 4 Go de RAM minimum avec photos et vidéo),
- un **PC Windows** avec Docker Desktop (mode domaine uniquement pour l'instant).

## 1. Installer Docker

**Debian / Ubuntu**
```sh
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # puis déconnectez-vous et reconnectez-vous
```
**Windows / macOS :** installez [Docker Desktop](https://www.docker.com/products/docker-desktop/), lancez-le une fois et activez « Start Docker Desktop when you sign in ». Sous Windows, empêchez aussi la mise en veille du PC.

## 2. Choisir comment la famille se connecte

| | Domaine | Tailscale |
|---|---|---|
| La famille se connecte de partout | ✅ | ✅ (avec l'appli gratuite Tailscale) |
| Appels vidéo | ✅ | ✅ |
| Nom de domaine nécessaire | oui | non |
| Ports à ouvrir sur la box/le pare-feu | 80, 443 TCP + 10000 UDP | aucun |
| Serveur | Linux, Windows | Linux |

Les deux fonctionnent à la maison comme sur un VPS. Sans domaine, choisissez Tailscale.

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
[Tailscale](https://tailscale.com) est un réseau privé gratuit : le serveur, la tablette et les téléphones de la famille le rejoignent avec une appli, et rien n'est ouvert sur la box. Rien à préparer : choisissez Tailscale dans l'installateur, qui
1. propose d'installer Tailscale sur le serveur (script officiel de Tailscale, utilise `sudo`) ;
2. propose de relier le serveur à votre compte Tailscale : il affiche un lien, à ouvrir sur n'importe quel appareil pour vous connecter (ou créer un compte gratuit) ;
3. vérifie que **MagicDNS** et les **certificats HTTPS** sont activés dans votre compte Tailscale, et sinon indique la page où les activer ([réglages DNS](https://login.tailscale.com/admin/dns)), puis vérifie à nouveau ;
4. remplit le nom Tailscale du serveur (ex. `nuc.tail1234.ts.net`) et son adresse : appuyez sur Entrée.

**Des liens plus courts.** Tous les liens commencent par le nom Tailscale du serveur et ne diffèrent que par le port (`https://nuc.tail1234.ts.net:9441` pour les photos, `:9444` pour l'appli de la famille…) : Tailscale ne donne qu'un nom par machine, et Immich comme Home Assistant ne fonctionnent pas sous un sous-chemin, donc les ports restent. Vous pouvez raccourcir le nom, **avant que la famille installe ses applis** (elles enregistrent l'adresse) : dans la console d'administration, renommez la machine (menu **⋯**, **Edit machine name**, par exemple `nonna`), et choisissez si vous voulez un nom de tailnet plus parlant que `tail1234` ([réglages DNS](https://login.tailscale.com/admin/dns), **Rename tailnet**). Relancez ensuite `./INSTALL.sh step access` : il reprend le nouveau nom. Les liens ressemblent alors à `https://nonna.cat-crocodile.ts.net:9444`.

Ensuite, une fois, dans la [console d'administration Tailscale](https://login.tailscale.com/admin/machines), menu **⋯** du serveur :
- **Disable key expiry** (désactiver l'expiration de la clé). Sinon la connexion Tailscale du serveur expire au bout de quelques mois et NonnaHub ne répond plus. L'installateur vous le rappelle tant qu'elle est active.
- **Share…** (partager) le serveur avec chaque membre de la famille. Chacun reçoit un lien d'invitation, s'inscrit gratuitement à Tailscale et ne voit que ce serveur, aucun de vos autres appareils. Quand vous ajoutez un membre de la famille (étape family de l'installateur, section 4, ou tableau de bord d'administration), collez son lien quand il est demandé : le message à lui envoyer lui dit alors d'installer l'appli Tailscale et de l'ouvrir. Créez un lien par personne.

La tablette a aussi besoin de l'appli Tailscale : voir le [guide de la tablette](02-configuration-tablette.md).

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
| **access** | demande comment la famille se connecte (domaine ou Tailscale) ; vérifie le DNS du domaine, ou met en place Tailscale |
| **features** | demande les services à activer (photos, appels vidéo) et où ranger les données ; écrit `docker/.env` (avec des secrets aléatoires), la configuration Caddy et les fichiers de départ de Home Assistant |
| **services** | télécharge et démarre tout, puis vérifie que chaque service répond |
| **proxy** | donne la configuration à Caddy (le vôtre, ou celui fourni) et vérifie chaque lien en HTTPS |
| **homeassistant**, **photos**, **family** | les comptes : voir la section 4 |

Il se termine par **vos liens** (adresse de démarrage de la tablette, tableau de bord d'administration, famille/aidants, photos, salle vidéo) ; `./INSTALL.sh links` les réaffiche. Gardez l'*adresse de démarrage de la tablette* privée : elle contient la clé de la tablette.

Relancer `./INSTALL.sh` est sans risque : vos réponses deviennent les valeurs par défaut et les secrets sont conservés. Chaque étape peut aussi être refaite seule, ex. `./INSTALL.sh step access` pour changer de domaine (puis `step services` et `step proxy` pour l'appliquer). `./INSTALL.sh status` affiche ✔ ou ✘ pour chaque étape, avec la raison.

> **Windows :** rien à installer à part Docker Desktop. Au premier lancement, `INSTALL.bat` télécharge le Python portable officiel de python.org (« embeddable »), environ 12 Mo, dans `installer\.python`, vérifie sa somme de contrôle et l'utilise pour les mêmes étapes que sous Linux. Rien n'est installé dans Windows et aucun droit administrateur n'est nécessaire. Si ce téléchargement échoue (pas d'internet, proxy qui bloque python.org), il se rabat sur un Python 3.9+ installé, ou sur les étapes à la main ci-dessous.
>
> **Sans Python 3.9+** (`sudo apt install python3` sur Debian/Ubuntu/Raspberry Pi OS), les questions tournent dans un petit conteneur et quelques étapes vous demandent d'agir à la main : elles sont signalées plus bas.

## 4. Les comptes (5 minutes, dans le terminal)

**Home Assistant** (lien « Famille / aidants ») :

L'installateur fait cette partie dans le terminal, **sans ouvrir Home Assistant et sans tunnel SSH** :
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
- **État :** si la tablette est allumée, combien de téléphones reçoivent les alertes, le mot de la famille et les photos de l'album de la tablette, puis les services en une ligne (détaillés quand l'un d'eux ne répond pas).
- **Famille :** les personnes que votre proche peut appeler, avec leurs téléphones. **Ajoutez une photo** à chacune : elle s'affiche sur l'écran d'appel de la tablette, pour que votre proche reconnaisse qui elle appelle. Chaque fiche indique aussi si la personne peut ajouter des photos à l'album de la tablette, et sous la liste se trouve un aperçu de l'écran d'appel de la tablette. Décochez **Joignable depuis la tablette** pour retirer la vignette de quelqu'un : il reçoit toujours les appels à toute la famille et les alertes d'urgence. **Ajouter un membre de la famille** crée ses comptes (comme l'étape famille de l'installateur) et vous donne le message à lui envoyer. À côté de chaque téléphone, **Envoyer un test** envoie une notification à ce seul téléphone, pour vérifier qu'il reçoit les alertes. Les boutons ↑ ↓ (pour les personnes sur la tablette) règlent l'ordre des vignettes sur l'écran d'appel de la tablette. Pour un membre de la famille (pas un administrateur), derrière **Plus** : **Nouveau mot de passe** change son mot de passe dans Home Assistant et Immich et vous donne le message à lui envoyer ; **Retirer** supprime son compte et sa personne Home Assistant et ses téléphones (qui ne reçoivent plus les alertes) et, si vous le cochez, son compte Immich avec les photos qu'il a ajoutées.
- **Tablette :** changer ou retirer le **mot de la famille** affiché sur la tablette, **faire sonner la tablette** (si les appels vidéo sont activés), et **installer une tablette** : le lien de démarrage et son **QR code**, à scanner avec l'appareil photo d'une tablette neuve ou réinitialisée.
- **Réglages :** ce que montre la tablette, sans relancer l'installateur : le **nom** dans la salutation et les appels vidéo (vide = le nom choisi à l'installation), la **langue de la tablette**, les **boutons** affichés (Appel vidéo, Photos ; le bouton Urgence est toujours là, et la famille peut toujours faire sonner la tablette sans le bouton Appel vidéo), la **taille du mot de la famille** et la **durée de la sonnerie** (de 1 à 10 minutes, 3 par défaut). La tablette applique un changement d'ici deux minutes, une fois revenue à l'écran d'accueil. Ces réglages sont gardés dans le dossier de données (`admin/settings.json`) ; la durée de la sonnerie est gardée dans Home Assistant.
- **Langue :** le menu en bas de la navigation (et sur l'écran de connexion) passe le tableau de bord en français ou en anglais, pour ce navigateur seulement. Il démarre dans la langue de l'installation. La langue de la tablette se règle dans Réglages.

Passez ensuite à la [configuration de la tablette](02-configuration-tablette.md). Le guide de la famille est [ici](03-guide-aidants.md).

## Commandes du quotidien

| Commande | Effet |
|---|---|
| `./INSTALL.sh status` | Liste des conteneurs, vérifications et liste des étapes d'installation (✔ / ✘ par étape, et pourquoi) |
| `./INSTALL.sh step family` | Ajouter un membre de la famille (comptes, album, message à lui envoyer) |
| `./INSTALL.sh step NOM` | Refaire une étape (basics, access, features, services, proxy, homeassistant, photos, family) : sans risque |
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
| La tablette indique « Cette tablette n'est pas encore prête » | Ouvrez une fois sur la tablette l'adresse de démarrage complète (avec `?key=…`). |
| Le message de la famille ne se met jamais à jour | Le jeton Home Assistant manque ou a été supprimé : `./INSTALL.sh step homeassistant`. |
| L'appel vidéo se connecte mais sans son ni image | Le port UDP 10000 n'est pas joignable : vérifiez le pare-feu/la box, et que l'IP publique saisie dans l'assistant est correcte. |
| Home Assistant affiche « 400: Bad Request » | L'accès par reverse proxy n'est pas encore autorisé : `./INSTALL.sh step homeassistant` l'autorise de nouveau. |
| Le diaporama affiche « Forbidden » | Ouvrez-le depuis le bouton Photos de la tablette (le cookie de la clé tablette est nécessaire). |
