# 3. Guide des aidants et de la famille

*[English version](../en/03-caregiver-guide.md)*

Au quotidien, la famille passe par deux applis gratuites :
- **Home Assistant** (lien « Famille / aidants ») : écrire les messages, recevoir les alertes.
- **Immich** (lien « Photos de famille ») : envoyer des photos à la tablette.

Les appels vidéo se font simplement avec un lien dans le navigateur (ou l'appli Jitsi Meet).

## Recevoir les alertes sur son téléphone (à faire en premier)
1. Installez l'appli **Home Assistant** ([Android](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) / [iPhone](https://apps.apple.com/app/home-assistant/id1099568401)) et connectez-vous avec le lien aidants et le compte créé pour vous par l'administrateur.
2. L'administrateur ouvre ensuite **Paramètres > Automatisations et scènes > Scripts > « NonnaHub – Alert family »** et ajoute une action *Notifications : envoyer une notification via mobile_app_…* par téléphone, avec `{{ title }}` comme titre et `{{ message }}` comme message. Gardez l'action « notification persistante » existante, pour que les alertes apparaissent aussi dans Home Assistant.
3. Testez avec le bouton **Urgence** de la tablette. Prévenez tout le monde avant !

Vous êtes prévenu quand :
- 🚨 le bouton **Urgence** est confirmé : appelez tout de suite ;
- 📞 le bouton **Appel vidéo** est pressé : la notification contient le lien de la salle, rejoignez-la.

Les alertes apparaissent aussi dans le panneau **Notifications** de Home Assistant.

## Écrire le message affiché sur la tablette
Dans Home Assistant : **Paramètres > Appareils et services > Entrées > « NonnaHub – Family note »**, saisissez le texte (255 caractères max) et validez. La tablette l'affiche en moins d'une minute.

Astuce : ajoutez le message à votre tableau de bord Home Assistant (Modifier le tableau de bord > Ajouter une carte > Entités > `input_text.nonna_latest_note`) pour le changer en deux gestes.

## Envoyer des photos
1. Installez l'appli **Immich** et connectez-vous avec le lien photos (l'administrateur crée votre compte dans **Administration > Utilisateurs**).
2. L'administrateur crée un album (ex. « Tablette ») et le partage avec chaque membre de la famille.
3. Ajoutez des photos à cet album depuis votre téléphone.

Le diaporama utilise le compte Immich dont la clé API a été donnée à l'installateur. Pour n'afficher qu'un album, réglez l'album dans la configuration du diaporama (voir les réglages d'[immich-kiosk](https://github.com/damongolding/immich-kiosk) ; l'automatisation est prévue dans la [feuille de route](../ROADMAP.md)).

## Appels vidéo
- **Quand la tablette vous appelle :** vous recevez la notification 📞, ouvrez le lien.
- **Pour appeler la tablette :** ouvrez le lien de la salle vidéo (`./INSTALL.sh links` l'affiche), puis demandez à votre proche d'appuyer sur **Appel vidéo**. Il n'y a pas encore de « sonnerie » sur la tablette ; c'est prévu.
- Sur ordinateur, tout navigateur récent fonctionne. Sur téléphone, utilisez le navigateur ou l'appli Jitsi Meet avec l'adresse du serveur.

## Quand l'alerte d'urgence arrive
1. Appelez immédiatement votre proche (fixe/portable).
2. Sans réponse, contactez un voisin ou les secours : **112** (ou le 15 en France).
3. Prévenez le reste de la famille dans votre groupe habituel, pour que personne ne fasse doublon ou n'oublie.

> NonnaHub est un outil de confort, **pas une téléalarme médicale certifiée**. Les alertes dépendent de la connexion internet, du serveur et des notifications de votre téléphone.
