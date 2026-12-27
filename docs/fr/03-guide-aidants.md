# 3. Guide des aidants et de la famille

*[English version](../en/03-caregiver-guide.md)*

Au quotidien, la famille passe par une appli gratuite et une page web :
- **Home Assistant** (lien « Famille / aidants ») : écrire les messages, recevoir les alertes.
- **La page de la famille** (`<lien de la tablette>/family/`, lien « Photos de famille ») : appeler la tablette, changer le message affiché, envoyer des photos et recevoir ses appels.

Les appels vidéo se font simplement avec un lien dans le navigateur (ou l'appli Jitsi Meet).

Sur la page de la famille, un menu mène à **Appel**, **Message**, **Photos** et **Réglages**. Dans **Réglages**, activez les notifications : les appels de la tablette arrivent alors aussi sur ce téléphone (sur iPhone, seulement une fois la page sur l'écran d'accueil ; les Réglages expliquent comment). Gardez l'appli Home Assistant pour l'instant : les appels arrivent dans les deux.

## Vos comptes
L'administrateur ajoute chaque membre de la famille avec `./INSTALL.sh step family` (à refaire quand on veut pour ajouter quelqu'un). Cela crée votre compte Home Assistant et affiche un court message à vous envoyer : les liens, votre nom d'utilisateur et votre mot de passe. Les mêmes identifiants servent sur la page des photos. Vous pouvez changer votre mot de passe dans l'appli Home Assistant (votre profil). Vous pouvez changer votre mot de passe sur la page de la famille : **Réglages > Changer mon mot de passe** (il change aussi dans Home Assistant). Oublié ? Demandez-en un nouveau à l'administrateur.

Home Assistant s'ouvre sur le tableau de bord **NonnaHub** (aussi dans son menu latéral), pour tous les comptes. Tout y est : faire sonner la tablette, le lien de la salle vidéo, le message affiché sur la tablette et l'activité récente (appels, sonneries).

## Recevoir les alertes sur son téléphone (à faire en premier)
1. Installez l'appli **Home Assistant** ([Android](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) / [iPhone](https://apps.apple.com/app/home-assistant/id1099568401)) et connectez-vous avec le lien aidants, le nom d'utilisateur et le mot de passe du message de l'administrateur.
2. Autorisez les notifications quand l'appli le demande. C'est tout : chaque téléphone connecté à l'appli reçoit les alertes automatiquement, livrées tout de suite même téléphone en veille. Elles apparaissent aussi dans le panneau **Notifications** de Home Assistant.
   Pour exclure un téléphone, ou ajouter d'autres moyens d'alerte, l'administrateur modifie **Paramètres > Automatisations et scènes > Scripts > « NonnaHub – Alert family »**.
3. Demandez à l'administrateur d'appuyer sur **Envoyer un test** à côté de votre téléphone (tableau de bord d'administration, page **Famille**) : seul votre téléphone le reçoit. Pour un test complet, appuyez sur **Appel vidéo** sur la tablette.

Vous êtes prévenu quand :
- 📞 le bouton **Appel vidéo** est pressé : la notification contient le lien de la salle, rejoignez-la ;
- ✅ la tablette a répondu à votre sonnerie, ou 📵 elle a sonné sans réponse (3 minutes par défaut) (avec un bouton **Rappeler**).

Pour éviter une rafale d'alertes, une deuxième notification d'appel vidéo dans les 30 secondes est ignorée.

Les alertes apparaissent aussi dans le panneau **Notifications** de Home Assistant.

## Écrire le message affiché sur la tablette
Sur la page de la famille, ouvrez **Message**, écrivez le texte (255 caractères max) et touchez **Afficher sur la tablette**. La tablette l'affiche en moins d'une minute. Le tableau de bord **NonnaHub** de Home Assistant permet aussi de le changer.

## Envoyer des photos
1. Ouvrez sur votre téléphone le lien photos du message de l'administrateur (`<lien de la tablette>/family/#photos` ; l'ancien lien `/send/` y mène aussi) et connectez-vous avec votre nom d'utilisateur et votre mot de passe Home Assistant. Le téléphone reste connecté 90 jours après votre dernière visite ; un nouveau mot de passe le déconnecte.
2. Appuyez sur **Envoyer des photos** et choisissez-en une ou plusieurs. Chaque photo est réduite sur votre téléphone avant l'envoi (rapide même en 4G) et sa position est retirée. La tablette l'affiche d'ici quelques minutes, des plus récentes aux plus anciennes, avec « De » et votre nom.
3. La page liste les dernières photos ; les vôtres ont un bouton **Supprimer**. L'administrateur peut supprimer n'importe quelle photo depuis le tableau de bord d'administration (**Photos**).

Astuce : ajoutez la page à l'écran d'accueil du téléphone (menu du navigateur, **Ajouter à l'écran d'accueil**) pour la retrouver d'un geste.

## Appels vidéo
- **Quand la tablette vous appelle :** vous recevez la notification 📞 : touchez-la (ou ouvrez le lien) pour rejoindre l'appel. Quand votre proche appuie sur **Appel vidéo**, la tablette affiche les membres de la famille avec leur photo, et **Toute la famille**. Si elle vous choisit, seuls vos téléphones sont prévenus ; **Toute la famille** prévient tout le monde. Une personne dont le téléphone n'est pas encore configuré ne peut pas être appelée seule : un appel vers elle prévient tout le monde.
- **Pour appeler la tablette (la faire sonner) :**
  1. Sur la page de la famille, ouvrez **Appel** et touchez **Faire sonner la tablette**. (Le tableau de bord **NonnaHub** de Home Assistant peut aussi la faire sonner.)
  2. Touchez **Rejoindre l'appel vidéo**.
  3. La tablette sonne et affiche un grand bouton **Répondre**. Quand votre proche répond, vous recevez une notification ✅ et il vous rejoint. Sans réponse au bout de quelques minutes (3 par défaut), la sonnerie s'arrête et vous recevez une notification 📵.
- Sur ordinateur, tout navigateur récent fonctionne. Sur téléphone, utilisez le navigateur ou l'appli Jitsi Meet avec l'adresse du serveur.

> NonnaHub est un outil de confort, **pas une téléalarme** : la tablette n'a pas de bouton d'urgence. En cas d'urgence, votre proche doit utiliser le téléphone (**112**, ou le 15 en France). Les notifications dépendent de la connexion internet, du serveur et des notifications de votre téléphone.
