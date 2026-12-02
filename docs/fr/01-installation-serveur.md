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
> Le lien ne fonctionne que pendant la configuration. L'étape Home Assistant ci-dessous deviendra alors automatique (sans tunnel SSH), et sous Windows l'installateur récupérera seul un Python portable. En attendant, suivez les étapes ci-dessous.

## 4. Terminer la configuration (5 minutes)

**Home Assistant** (lien « Famille / aidants ») :

Tant que l'étape 3 ci-dessous n'est pas faite, le lien aidants répond **« 400: Bad Request »**. C'est normal : Home Assistant refuse les requêtes venant d'un reverse proxy tant que vous ne l'avez pas autorisé dans ses propres réglages, et depuis la version 2026.8 cela ne se fait que dans son interface, via une connexion *directe*.

1. Ouvrez Home Assistant **directement**, sans passer par le proxy :
   - sur un VPS, depuis votre ordinateur : `ssh -L 8123:127.0.0.1:8123 vous@votre-serveur`, puis allez sur **http://localhost:8123** (gardez la fenêtre SSH ouverte jusqu'à ce que l'étape 3 soit **confirmée** : si elle se ferme avant, Home Assistant annule le réglage au bout de 5 minutes et le lien aidants affiche de nouveau « 400: Bad Request » ; refaites simplement l'étape 3) ;
   - sur un serveur maison avec écran : ouvrez **http://localhost:8123** sur le serveur lui-même.
2. Créez le compte propriétaire et terminez les étapes d'accueil.
3. **Paramètres > Système > Réseau > Serveur HTTP :** activez **Utiliser X-Forwarded-For**, ajoutez les proxys de confiance `127.0.0.1`, `::1` et `172.16.0.0/12`, puis enregistrez. Home Assistant redémarre ; rechargez la page et **confirmez les nouveaux réglages dans les 5 minutes**, sinon ils sont annulés. Le lien aidants fonctionne alors.
4. Cliquez sur votre nom (en bas à gauche) > **Sécurité** > **Jetons d'accès longue durée** > **Créer un jeton**, puis copiez-le.
5. Collez-le quand l'installateur le demande, ou plus tard avec `./INSTALL.sh ha-token`.

**Immich** (lien « Photos de famille ») :
1. Ouvrez-le et créez le compte administrateur.
2. **Paramètres du compte > Clés API > Nouvelle clé API** (gardez toutes les permissions cochées), puis copiez-la.
3. Collez-la quand l'installateur la demande, ou plus tard avec `./INSTALL.sh immich-key`. L'installateur crée alors un album au nom de la personne (ex. **Photos pour Nonna**) dans ce compte : le diaporama n'affiche que les photos de cet album.

Passez ensuite à la [configuration de la tablette](02-configuration-tablette.md).

## Commandes du quotidien

| Commande | Effet |
|---|---|
| `./INSTALL.sh status` | Liste des conteneurs et vérifications |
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
| Le message de la famille ne se met jamais à jour | Le jeton Home Assistant manque ou a été supprimé : `./INSTALL.sh ha-token`. |
| L'appel vidéo se connecte mais sans son ni image | Le port UDP 10000 n'est pas joignable : vérifiez le pare-feu/la box, et que l'IP publique saisie dans l'assistant est correcte. |
| Home Assistant affiche « 400: Bad Request » | L'accès par reverse proxy n'est pas encore autorisé et confirmé : faites l'étape 3 de « Home Assistant » ci-dessus via une connexion directe. |
| Le diaporama affiche « Forbidden » | Ouvrez-le depuis le bouton Photos de la tablette (le cookie de la clé tablette est nécessaire). |
