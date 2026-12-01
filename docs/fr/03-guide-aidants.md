# 3. Guide des aidants et de la famille

*[English version](../en/03-caregiver-guide.md)*

Au quotidien, la famille passe par deux applis gratuites :
- **Home Assistant** (lien « Famille / aidants ») : écrire les messages, recevoir les alertes.
- **Immich** (lien « Photos de famille ») : envoyer des photos à la tablette.

Les appels vidéo se font simplement avec un lien dans le navigateur (ou l'appli Jitsi Meet).

## Recevoir les alertes sur son téléphone (à faire en premier)
1. Installez l'appli **Home Assistant** ([Android](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) / [iPhone](https://apps.apple.com/app/home-assistant/id1099568401)) et connectez-vous avec le lien aidants et le compte créé pour vous par l'administrateur.
2. Autorisez les notifications quand l'appli le demande. C'est tout : chaque téléphone connecté à l'appli reçoit les alertes automatiquement, livrées tout de suite même téléphone en veille. Elles apparaissent aussi dans le panneau **Notifications** de Home Assistant.
   Pour exclure un téléphone, ou ajouter d'autres moyens d'alerte, l'administrateur modifie **Paramètres > Automatisations et scènes > Scripts > « NonnaHub – Alert family »**.
3. Testez avec le bouton **Urgence** de la tablette. Prévenez tout le monde avant !

Vous êtes prévenu quand :
- 🚨 le bouton **Urgence** est confirmé : appelez tout de suite ;
- 📞 le bouton **Appel vidéo** est pressé : la notification contient le lien de la salle, rejoignez-la ;
- ✅ la tablette a répondu à votre sonnerie, ou 📵 elle a sonné 3 minutes sans réponse (avec un bouton **Rappeler**).

Pour éviter une rafale d'alertes, une deuxième notification d'appel vidéo dans les 30 secondes est ignorée.

Les alertes apparaissent aussi dans le panneau **Notifications** de Home Assistant.

## Écrire le message affiché sur la tablette
Dans Home Assistant : **Paramètres > Appareils et services > Entrées > « NonnaHub – Family note »**, saisissez le texte (255 caractères max) et validez. La tablette l'affiche en moins d'une minute.

Astuce : ajoutez le message à votre tableau de bord Home Assistant (Modifier le tableau de bord > Ajouter une carte > Entités > `input_text.nonna_latest_note`) pour le changer en deux gestes.

## Envoyer des photos
1. Installez l'appli **Immich** et connectez-vous avec le lien photos (l'administrateur crée votre compte dans **Administration > Utilisateurs**).
2. L'administrateur partage l'album de la tablette (ex. **Photos pour Nonna**, créé par l'installateur dans son compte) avec chaque membre de la famille : ouvrez l'album > **Partager** > ajoutez la personne.
3. Ajoutez des photos à cet album depuis votre téléphone.

La tablette n'affiche que les photos de cet album. Vous pouvez renommer l'album, le diaporama le suit. S'il est supprimé, `./INSTALL.sh update` en crée un nouveau.

## Appels vidéo
- **Quand la tablette vous appelle :** vous recevez la notification 📞, ouvrez le lien.
- **Pour appeler la tablette (la faire sonner) :**
  1. Ouvrez le lien de la salle vidéo (`./INSTALL.sh links` l'affiche).
  2. Dans Home Assistant, activez **« NonnaHub – Ring the tablet »** (Paramètres > Appareils et services > Entrées, ou ajoutez-le à votre tableau de bord pour y accéder en un geste).
  3. La tablette sonne et affiche un grand bouton **Répondre**. Quand votre proche répond, vous recevez une notification ✅ et il vous rejoint. Sans réponse au bout de 3 minutes, la sonnerie s'arrête et vous recevez une notification 📵.
- Sur ordinateur, tout navigateur récent fonctionne. Sur téléphone, utilisez le navigateur ou l'appli Jitsi Meet avec l'adresse du serveur.

## Quand l'alerte d'urgence arrive
1. Appelez immédiatement votre proche (fixe/portable).
2. Sans réponse, contactez un voisin ou les secours : **112** (ou le 15 en France).
3. Prévenez le reste de la famille dans votre groupe habituel, pour que personne ne fasse doublon ou n'oublie.

> NonnaHub est un outil de confort, **pas une téléalarme médicale certifiée**. Les alertes dépendent de la connexion internet, du serveur et des notifications de votre téléphone.
