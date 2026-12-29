# 2. Configuration de la tablette

*[English version](../en/02-tablet-setup.md)*

Objectif : la tablette affiche toujours NonnaHub en plein écran, démarre toute seule, et ne peut pas être « cassée » par un appui malencontreux.

Recommandé : une tablette Android récente (10" ou plus) avec caméra frontale, plus **[Fully Kiosk Browser](https://www.fully-kiosk.com)**. Les réglages marqués PLUS ci-dessous (le verrouillage en mode kiosque, et celui qui permet à la tablette de jouer sa sonnerie et de rallumer son écran) nécessitent la licence **Fully PLUS** (quelques euros, une seule fois par appareil). Tout le reste fonctionne avec la version gratuite.

## Quelle tablette ?
Inutile d'en acheter une neuve : une vieille tablette qui dort dans un tiroir suffit souvent pour le mot, la sonnerie et les photos. Seuls les appels vidéo sont exigeants.

| Vous voulez | Minimum |
|---|---|
| Le mot de la famille, la sonnerie, les photos | Android **7.1.1** ou plus récent, 2 Go de mémoire (RAM), un écran de 7" ou plus. La plupart des tablettes sorties depuis 2016. |
| Tout cela, plus les **appels vidéo** | Android **10** ou plus récent (12 ou plus, c'est mieux), **4 Go** de mémoire, un **processeur de milieu de gamme** sorti en 2020 ou après, une caméra frontale, un écran de 8" ou plus. Une tablette plus ancienne ou plus lente se connecte, mais l'image saccade ou arrive en retard, et la tablette chauffe. |

Bon à savoir :
- **Pour les appels vidéo, c'est le processeur qui compte le plus :** la tablette envoie sa propre image tout en affichant celle de l'autre personne. Évitez l'entrée de gamme, même récente : ces processeurs n'ont souvent que de petits cœurs (Cortex-A53 ou A55). Cherchez-en un qui a aussi des cœurs rapides (Cortex-A7x), par exemple un Snapdragon 680 ou 695, ou un Helio G99.
- **En dessous d'Android 7.1.1, impossible :** la tablette ne reconnaît pas les certificats HTTPS gratuits qu'utilise NonnaHub, et la page ne s'ouvre pas.
- **Fully Kiosk affiche la page grâce à l'appli « Android System WebView ».** Mettez-la à jour depuis le Play Store. Sur une vieille version d'Android, elle ne reçoit plus de mises à jour et, un jour, les appels vidéo risquent de la refuser : c'est pourquoi Android 12 ou plus est le choix confortable.
- **Les tablettes Amazon Fire** (Fire OS 7 ou plus récent) sont prises en charge par Fully Kiosk et ne coûtent pas cher.
- **iPad :** Fully Kiosk n'existe pas sur iPad. Safari avec l'Accès guidé affiche la page, mais la tablette ne peut ni se réveiller ni sonner toute seule quand la famille appelle. Non testé.
- **Un vieux téléphone** fonctionne aussi, mais l'écran est petit pour lire, et un modèle d'entrée de gamme peut être trop lent pour les appels vidéo.
- **La batterie :** la tablette reste branchée jour et nuit, et une vieille batterie peut gonfler. Si la tablette propose une limite de charge (par ex. « Protéger la batterie » chez Samsung), activez-la.
- **Wi-Fi :** une connexion ordinaire suffit (un appel vidéo utilise 1 à 2 Mbit/s dans chaque sens). Préférez le réseau 5 GHz si la tablette le capte bien.

**Tester une tablette en 5 minutes :** ouvrez l'adresse de démarrage (si la page s'affiche, le certificat est reconnu), puis passez un appel vidéo de 5 minutes et regardez l'image, le retard, la chauffe et la batterie.

Ces chiffres viennent de ce dont la page et les appels vidéo ont besoin ; ils n'ont pas encore été vérifiés sur un éventail de vraies tablettes. L'appel d'essai ci-dessus vous en dira plus qu'une fiche technique.

## 1. Préparer la tablette
1. Réinitialisez-la ou créez un compte dédié, puis faites les mises à jour système.
2. **Paramètres > Affichage :** délai de mise en veille maximal, grande police si besoin.
3. **Mode Tailscale uniquement :** installez l'appli Tailscale, connectez-vous avec le compte du serveur (ou un compte avec qui il est partagé) et laissez-la active : dans les réglages VPN d'Android, activez le **VPN permanent** pour Tailscale.

## 2. Installer et configurer Fully Kiosk Browser
Installez-le depuis le Play Store, ouvrez-le et autorisez caméra, micro et « affichage par-dessus les autres applis » quand c'est demandé. Pour la caméra et le micro, choisissez **Lorsque vous utilisez l'appli** (pas « Uniquement cette fois-ci »), sinon Android redemandera à chaque appel. Avec les deux réglages Web Content ci-dessous activés, Fully les accorde ensuite seul à NonnaHub : aucune demande d'autorisation pendant les appels.

Les noms des menus de Fully changent selon les versions ; cherchez ces réglages :

| Section | Réglage | Valeur |
|---|---|---|
| Web Content | **Start URL** | L'*adresse de démarrage de la tablette* donnée par l'installateur (`https://…/?key=…`) ; aussi sur le tableau de bord d'administration, page **Tablette**, avec un QR code à scanner plutôt que de la taper |
| Web Content | Enable Webcam Access / Enable Microphone Access | ON |
| Web Content | Autoplay videos | ON |
| Web Auto Reload | **Go back to Start URL on idle** | ex. 300 s (un filet de sécurité : ramène l'accueil si quelque chose est resté ouvert ; le diaporama a aussi son propre bouton Accueil). Il ferme aussi les photos : pour le défilement *Flèches* ou *Cadre photo*, choisissez une durée plus longue ou désactivez-le |
| Device Management | Keep screen on | ON |
| Advanced Web Settings (PLUS) | Enable JavaScript Interface | ON (permet à la tablette de jouer la sonnerie et de rallumer l'écran quand la famille sonne) |
| Device Management | Launch on boot | ON |
| Kiosk Mode (PLUS) | Enable kiosk mode + PIN | ON, avec un code PIN connu de la famille |

Ouvrez une fois l'adresse de démarrage : la tablette est maintenant **associée** (la clé est mémorisée puis retirée de la barre d'adresse). Vérifiez que le mot de la famille s'affiche.

## 3. Tester chaque bouton
- **Mot de la famille :** le mot écrit dans l'appli de la famille ou le tableau de bord s'affiche en haut de l'accueil. Un mot long montre ses trois premières lignes et un bouton **Lire la suite**. **OK, j'ai vu** prévient la personne qui l'a écrit.
- **Appel vidéo :** montre qui appeler ; choisissez une personne, ou **Toute la famille**. Les téléphones sonnent, et la tablette dit qui elle appelle, avec une tonalité et un grand bouton rouge **Raccrocher**. Dès que quelqu'un répond, l'appel s'ouvre en plein écran avec la **caméra avant** et le micro actifs, sans demande d'autorisation (voir plus haut). Si personne ne répond (au bout de 3 minutes par défaut), la tablette le dit et propose **Rappeler**. L'écran d'appel n'a pas de bouton pour changer de caméra : la caméra avant ne peut pas être changée par erreur. Le bouton rouge **Raccrocher** ramène à l'accueil ; c'est le seul bouton pour raccrocher.
- **Sonnerie :** dans l'appli de la famille (`<lien de la tablette>/family/`), ouvrez **Appel** et touchez le bouton vert **Appeler**. La tablette sonne en moins de 5 secondes. Dans Fully Kiosk la sonnerie est toujours audible (avec la JavaScript Interface activée). Dans un navigateur normal, elle ne l'est que si l'écran a été touché depuis le chargement de la page (règle des navigateurs).
- **Photos :** lance le diaporama en plein écran (ou affiche « Pas encore de photos » tant que la famille n'en a pas envoyé). Le grand bouton **Accueil**, en haut à gauche, ramène à l'accueil. Chaque photo affiche son mot, ou qui l'a envoyée. Leur défilement (automatique, avec flèches, en cadre photo) se choisit dans le tableau de bord d'administration, **Réglages** ; la tablette applique un changement, ou une mise à jour de NonnaHub, une fois revenue à l'accueil.

## Sans Fully Kiosk
Dans Chrome, ouvrez l'adresse de démarrage puis **⋮ > Ajouter à l'écran d'accueil**, et utilisez l'**épinglage d'application** d'Android (Paramètres > Sécurité > Épingler l'application) pour verrouiller la tablette dessus. C'est moins robuste : pas de retour automatique à l'accueil ni de démarrage automatique.

## Pourquoi le HTTPS compte
Les navigateurs Android n'autorisent caméra et micro que sur les pages sécurisées (`https://`). Tous les liens de NonnaHub le sont, avec un domaine comme avec Tailscale.
