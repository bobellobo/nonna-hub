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
   puis vérifie la configuration et recharge Caddy. **Supprimez les anciens blocs pour les mêmes noms** de votre Caddyfile : Caddy refuse un site défini deux fois. Après une relance manuelle de l'assistant, mettez la copie à jour avec `./INSTALL.sh caddy`.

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

L'assistant :
1. vérifie Docker,
2. demande la langue, le prénom de la personne âgée, le fuseau horaire, le mode de connexion et les services à activer,
3. écrit `docker/.env` (avec des secrets aléatoires), la configuration Caddy et les fichiers de départ de Home Assistant,
4. télécharge et démarre tout, puis vérifie que chaque service répond,
5. affiche **vos liens**. Gardez l'*adresse de démarrage de la tablette* privée : elle contient la clé de la tablette.

Relancer `./INSTALL.sh` est sans risque : vos réponses deviennent les valeurs par défaut et les secrets sont conservés.

> **Bientôt : la configuration dans le navigateur, sans SSH.** L'installateur posera bientôt ici seulement les premières questions (langue, mode de connexion, domaine), puis donnera un lien pour terminer tout le reste dans votre navigateur, depuis un ordinateur ou un téléphone :
> - **mode domaine :** `https://<votre domaine>/setup/…`, via le HTTPS de NonnaHub ;
> - **modes Wi-Fi maison et Tailscale :** l'adresse du serveur sur votre réseau.
>
> Le lien ne fonctionne que pendant la configuration. Sous Windows, l'installateur récupérera aussi seul un Python portable. En attendant, terminez dans le terminal comme ci-dessous.

## 4. Terminer la configuration (5 minutes)

**Home Assistant** (lien « Famille / aidants ») :

L'installateur fait cette partie dans le terminal, **sans ouvrir Home Assistant et sans tunnel SSH** :
- **Première installation :** il demande **votre** nom, un nom d'utilisateur et un mot de passe (8 caractères minimum, saisi deux fois et non affiché). Cela crée le **compte propriétaire** Home Assistant, avec lequel vous gérerez NonnaHub (les membres de la famille auront leur propre compte ensuite). Il termine aussi les écrans d'accueil de Home Assistant (fuseau horaire et langue repris de l'assistant).
- **Home Assistant a déjà un propriétaire** (réinstallation, ou jeton supprimé) : il vous demande de vous connecter avec ce compte administrateur, avec le code à deux facteurs si vous l'avez activé. Appuyez sur Entrée sans nom d'utilisateur pour coller plutôt un jeton longue durée (dans Home Assistant : votre nom > **Sécurité** > **Jetons d'accès longue durée**).

Il crée ensuite son propre jeton, autorise Home Assistant derrière le proxy de NonnaHub (Home Assistant redémarre, environ une minute), vérifie le lien aidants et confirme le réglage, puis fait du tableau de bord **NonnaHub** la page d'accueil de tous. Tant que ce n'est pas fait, le lien aidants répond « 400: Bad Request ». Votre mot de passe n'est enregistré nulle part, seulement le jeton, dans `docker/.env`.

Refaites-la quand vous voulez avec `./INSTALL.sh step homeassistant` ; elle ne fait que ce qui manque.

> **Windows, ou Linux sans Python 3.9+** : l'installateur vous demande encore d'ouvrir Home Assistant directement (**http://localhost:8123** sur le serveur, ou `ssh -L 8123:127.0.0.1:8123 vous@votre-serveur` depuis votre ordinateur), de créer le compte propriétaire, puis de créer un jeton longue durée (votre nom > **Sécurité** > **Jetons d'accès longue durée**) et de le coller. Il règle ensuite lui-même le proxy et le tableau de bord.

**Immich** (lien « Photos de famille ») :
1. Ouvrez-le et créez le compte administrateur.
2. **Paramètres du compte > Clés API > Nouvelle clé API** (gardez toutes les permissions cochées), puis copiez-la.
3. Collez-la quand l'installateur la demande, ou plus tard avec `./INSTALL.sh immich-key`. L'installateur crée alors un album au nom de la personne (ex. **Photos pour Nonna**) dans ce compte : le diaporama n'affiche que les photos de cet album.

Passez ensuite à la [configuration de la tablette](02-configuration-tablette.md).

## Commandes du quotidien

| Commande | Effet |
|---|---|
| `./INSTALL.sh status` | Liste des conteneurs, vérifications et liste des étapes d'installation (✔ / ✘ par étape, et pourquoi) |
| `./INSTALL.sh step homeassistant` | Refaire l'étape Home Assistant (sans risque : elle ne fait que ce qui manque) |
| `./INSTALL.sh links` | Réaffiche les liens |
| `./INSTALL.sh update` | Télécharge les nouvelles versions et redémarre |
| `./INSTALL.sh logs [service]` | Journaux en direct (ex. `logs homeassistant`) |
| `./INSTALL.sh stop` | Arrête tout (les données sont conservées) |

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
