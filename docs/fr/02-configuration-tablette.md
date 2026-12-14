# 2. Configuration de la tablette

*[English version](../en/02-tablet-setup.md)*

Objectif : la tablette affiche toujours NonnaHub en plein écran, démarre toute seule, et ne peut pas être « cassée » par un appui malencontreux.

Recommandé : une tablette Android récente (10" ou plus) avec caméra frontale, plus **[Fully Kiosk Browser](https://www.fully-kiosk.com)**. Le verrouillage en mode kiosque nécessite la licence **Fully PLUS** (quelques euros, une seule fois par appareil). Tout le reste fonctionne avec la version gratuite.

## 1. Préparer la tablette
1. Réinitialisez-la ou créez un compte dédié, puis faites les mises à jour système.
2. **Paramètres > Affichage :** délai de mise en veille maximal, grande police si besoin.
3. **Mode Tailscale uniquement :** installez l'appli Tailscale, connectez-vous et laissez-la active (activez « VPN permanent » dans les réglages VPN d'Android).

## 2. Installer et configurer Fully Kiosk Browser
Installez-le depuis le Play Store, ouvrez-le et autorisez caméra, micro et « affichage par-dessus les autres applis » quand c'est demandé. Pour la caméra et le micro, choisissez **Lorsque vous utilisez l'appli** (pas « Uniquement cette fois-ci »), sinon Android redemandera à chaque appel. Avec les deux réglages Web Content ci-dessous activés, Fully les accorde ensuite seul à NonnaHub : aucune demande d'autorisation pendant les appels.

Les noms des menus de Fully changent selon les versions ; cherchez ces réglages :

| Section | Réglage | Valeur |
|---|---|---|
| Web Content | **Start URL** | L'*adresse de démarrage de la tablette* donnée par l'installateur (`https://…/?key=…`) ; aussi sur le tableau de bord d'administration, page **Tablette**, avec un QR code à scanner plutôt que de la taper |
| Web Content | Enable Webcam Access / Enable Microphone Access | ON |
| Web Content | Autoplay videos | ON |
| Web Auto Reload | **Go back to Start URL on idle** | ex. 300 s (un filet de sécurité : ramène l'accueil si quelque chose est resté ouvert ; le diaporama a aussi son propre bouton Accueil) |
| Device Management | Keep screen on | ON |
| Advanced Web Settings (PLUS) | Enable JavaScript Interface | ON (permet à la tablette de jouer la sonnerie et de rallumer l'écran quand la famille sonne) |
| Device Management | Launch on boot | ON |
| Kiosk Mode (PLUS) | Enable kiosk mode + PIN | ON, avec un code PIN connu de la famille |

Ouvrez une fois l'adresse de démarrage : la tablette est maintenant **associée** (la clé est mémorisée puis retirée de la barre d'adresse). Vérifiez que le message de la famille s'affiche.

## 3. Tester chaque bouton
- **Mot de la famille :** le mot écrit dans le tableau de bord s'affiche en haut de l'accueil. Un mot long montre ses trois premières lignes et un bouton **Lire la suite**.
- **Urgence :** confirmez, et les téléphones de la famille doivent être prévenus (voir le [guide des aidants](03-guide-aidants.md)). Prévenez d'abord la famille que c'est un test !
- **Appel vidéo :** ouvre l'appel en plein écran avec la **caméra avant** et le micro actifs, sans demande d'autorisation (voir plus haut). L'écran d'appel n'a pas de bouton pour changer de caméra : la caméra avant ne peut pas être changée par erreur. Sous la vidéo, une ligne indique qui est appelé jusqu'à ce que quelqu'un arrive (et, au bout d'une minute, que personne n'a encore répondu). Le grand bouton rouge **Raccrocher** ramène à l'accueil ; c'est le seul bouton pour raccrocher.
- **Sonnerie :** dans Home Assistant, activez « NonnaHub – Ring the tablet ». La tablette sonne en moins de 5 secondes. Dans Fully Kiosk la sonnerie est toujours audible (avec la JavaScript Interface activée). Dans un navigateur normal, elle ne l'est que si l'écran a été touché depuis le chargement de la page (règle des navigateurs).
- **Photos :** lance le diaporama en plein écran (ou affiche « Pas encore de photos » tant que l'album de la famille est vide). Le grand bouton **Accueil**, en haut à gauche, ramène à l'accueil.

## Sans Fully Kiosk
Dans Chrome, ouvrez l'adresse de démarrage puis **⋮ > Ajouter à l'écran d'accueil**, et utilisez l'**épinglage d'application** d'Android (Paramètres > Sécurité > Épingler l'application) pour verrouiller la tablette dessus. C'est moins robuste : pas de retour automatique à l'accueil ni de démarrage automatique.

## Pourquoi le HTTPS compte
Les navigateurs Android n'autorisent caméra et micro que sur les pages sécurisées (`https://`). En mode Wi-Fi maison (`http://`), le bouton d'appel vidéo est donc masqué.
