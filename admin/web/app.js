// NonnaHub admin dashboard (admin/server.py). Plain JS, no build step, no inline script (strict CSP).
(function () {
  "use strict";

  // A text is a string, or {one, other} for a count (picked by plural(), with Intl.PluralRules).
  const TEXTS = {
    en: {
      language: "Language", theme: "Theme", theme_system: "System", theme_light: "Light", theme_dark: "Dark",
      settings: "Settings", settings_sub: "What the tablet shows. The tablet applies a change within two minutes, once it is on its home screen.",
      set_name: "Name shown on the tablet",
      set_name_help: "In the greeting (“Good morning {senior}!”), in video calls and in this dashboard. Leave empty for the name chosen at setup ({setup}).",
      set_lang: "Tablet language", set_lang_help: "This dashboard's own language is chosen in its Language menu, next to Log out.",
      set_lang_setup: "As at setup ({lang})",
      set_g_display: "Display", set_g_calls: "Calls and ringing", set_call_help: "Without it, the family can still ring the tablet.",
      set_call: "Video call button on the tablet", set_photos: "Photos button on the tablet", set_not_setup: "(not set up on this server)",
      set_note_size: "Size of the family note", size_normal: "Normal", size_large: "Large", size_larger: "Very large",
      set_photo_mode: "How they play", photo_mode_auto: "Automatic", photo_mode_arrows: "Arrows", photo_mode_both: "Automatic, with arrows", photo_mode_frame: "Photo frame",
      photo_help_auto: "A new photo every 8 seconds. A touch shows the next one.",
      photo_help_arrows: "Two arrows, beside the photo or below it on an upright tablet, show the previous or the next one. Without a press for a long time, the next one comes by itself.",
      photo_help_both: "A new photo every 8 seconds, and two arrows, beside the photo or below it on an upright tablet. After a press, that photo stays for a minute, then they play again.",
      photo_help_frame: "A new photo every 30 seconds, in random order, with the time and date in a corner. For a tablet left on the photos.",
      photo_help_idle: "If Fully Kiosk returns to the home screen by itself (“Go back to Start URL on idle”), it also closes the photos: choose a longer time there, or turn it off.",
      set_photo_wait: "Next photo by itself after", set_photo_wait_help: "Counted from the last press on an arrow.",
      set_photo_arrows: "Size of the arrows", photo_arrows_small: "Small", photo_arrows_normal: "Normal", photo_arrows_large: "Large",
      set_photo_random: "Random order", set_photo_random_help: "Otherwise the newest photo comes first.",
      set_photo_transition: "From one photo to the next", photo_transition_fade: "Fade", photo_transition_slide: "Slide",
      set_ring: "Ring duration", set_ring_help: "How long the tablet rings when the family calls it, and the family's phones when the tablet calls, before it stops and says that nobody answered.",
      set_answered: "When {senior} answers, notify", answered_everyone: "The whole family", answered_ringer: "Only the person who rang",
      set_answered_help: "The ✅ notification on the phones, when the tablet answers a ring.",
      ring_min: { one: "{n} minute", other: "{n} minutes" },
      settings_save: "Save", settings_saved: "Saved. The tablet applies it within two minutes.",
      invalid: "This value isn't accepted.",
      admin: "Admin", login_intro: "Log in with an administrator account (the one created during setup).",
      username: "Username", password: "Password", login: "Log in", logout: "Log out",
      invalid_auth: "Wrong username or password.",
      not_admin: "This account is not an administrator.",
      throttled: "Too many attempts. Try again in {s} seconds.",
      unreachable: "The server did not answer. Is it running? (./INSTALL.sh status)",
      error: "Something went wrong ({e}).",
      logged_as: "Logged in as {name}", login_ok: "Logged in. Opening the dashboard…",
      status: "Status", family: "Family", refresh: "Refresh",
      photos: "Photos", photos_count: { one: "{n} photo", other: "{n} photos" }, photos_free: "{size} free on the server",
      photos_all: "Photos on the tablet", photos_none: "No photos yet: send the link above to the family.",
      send_title: "How the family sends photos",
      send_help: "Each family member opens this link on their phone and logs in with their own account (the one from their invitation message). Photos appear on {senior}'s tablet within a few minutes.",
      status_sub: "Checked at {time}",
      services_ok: { one: "The service is running", other: "All {n} services are running" },
      services_bad: { one: "{n} service is not answering", other: "{n} services are not answering" },
      svc_hub: "Tablet page",
      svc_meet: "Video calls (Jitsi)",
      svc_ok: "Running", svc_down: "Not answering", svc_code: "Answered {code}",
      tablet: "Tablet", tablet_seen: "The tablet is on (last seen {ago})",
      tablet_never: "The tablet hasn't checked in since the dashboard last restarted. It checks in every minute while it is on.",
      tablet_old: "The tablet was last seen {ago}: is it on, and connected?",
      people_line: { one: "{n} family member, {t} on the tablet's call screen ({p} with a photo)",
        other: "{n} family members, {t} on the tablet's call screen ({p} with a photo)" },
      phones_line: { one: "{n} phone gets the alerts", other: "{n} phones get the alerts" },
      no_phones: "No phone gets the alerts yet: each person turns on notifications in the family app (Settings).",
      note: "Family note: “{n}”", no_note: "No family note on the tablet.", ringing: "The tablet is ringing right now.",
      photos_off: "Photos are turned off.", photos_line: { one: "{n} photo on the tablet", other: "{n} photos on the tablet" },
      ago_s: "{n} s ago", ago_m: "{n} min ago", ago_h: "{n} h ago", ago_d: { one: "{n} day ago", other: "{n} days ago" },
      family_sub: "Who {senior} can call from the tablet, and whose phone gets the alerts.",
      add_person: "Add a family member", add_intro_photos: "Creates their account: calls and alerts on their phone, messages and photos for the tablet.",
      add_intro: "Creates their account: calls and alerts on their phone, messages for the tablet.",
      f_name: "Name (as shown on the tablet)", f_username: "Username",
      f_password: "Initial password", f_password_help: "Suggested: easy to type on a phone. They can change it in the family app.",
      f_invite: "Tailscale invitation link (optional)", f_invite_help: "NonnaHub is only reachable through Tailscale. In the Tailscale admin console, open Machines, then the ⋯ menu of this server > Share…, and paste the link here: it goes into the message to send them.", invite_invalid: "Paste the whole link, starting with https://",
      add_submit: "Create the account", cancel: "Cancel", close: "Close", copy: "Copy", copied: "Copied",
      name_invalid: "Enter a name (40 characters at most, no quotes or braces).",
      username_invalid: "Lower-case letters, digits and . _ - @ only.", username_taken: "Already used.",
      password_invalid: "At least 8 characters, no spaces.",
      added_title: "{name} has been added", added: "Account created",
      send_this: "Send this to {name} (by message, or read it to them):",
      message_ts: "First install the \"Tailscale\" app, then open this link to join NonnaHub's private network: {invite}\n   Keep Tailscale on: the page below is only reachable through it.\n",
      message_ts_nolink: "First install the \"Tailscale\" app, open the invitation link I am sending you, and keep Tailscale on: the page below is only reachable through it.\n",
      message: "Hello {name}! Here is how to help {senior} with NonnaHub.\n{tailscale}1. Open {family} on your phone and log in.\n   Username: {username}   Password: {password}\n2. Add the page to your home screen, and open it from there.\n3. In its Settings, turn on notifications: that is how you get {senior}'s calls.\nThere you can also call {senior} and change the message on the tablet.{photos} Your password can be changed in Settings.",
      message_photos: " You can send photos too.",
      password_message: "Hello {name}! Your NonnaHub password has changed.\nUsername: {username}   Password: {password}\nLog in again on {family}, then turn on notifications in Settings.",
      nobody: "Nobody yet: add the first family member.",
      preview_title: "The tablet's call screen",
      preview_help: "When {senior} presses Video call, the tablet shows these tiles. Calling one person alerts only their phones.",
      preview_none: "Nobody can be called on their own: the Video call button calls the whole family straight away.",
      everyone: "Everyone",
      admin_badge: "Administrator",
      no_phone: "No phone yet: until they turn on notifications in the family app, a call to them alerts everyone.",
      you: "You",
      self_help: "To change your own password, use the family app ({family}, Settings). Only another administrator can remove you or change your role.",
      role_give: "Make administrator", role_take: "No longer administrator",
      role_give_title: "Make {name} an administrator?", role_give_help: "They will be able to use this dashboard: add and remove people, give new passwords, see the tablet's start link. Several administrators are a good idea: one can help another who is locked out.",
      role_take_title: "Remove {name}'s administrator role?", role_take_help: "They keep their account and the family app, but can no longer open this dashboard.",
      role_given: "{name} is now an administrator.", role_taken: "{name} is no longer an administrator.",
      refused_self: "Another administrator must do this for you.", refused_last_admin: "There must always be an administrator.",
      on_tablet: "Can be called from the tablet", on_tablet_title: "{senior} can call this person on their own, from the tablet's call screen",
      off_tablet: "Not on the tablet",
      add_photo: "Add a photo", change_photo: "Change photo", uploading: "Sending…",
      photo_failed: "The photo could not be saved ({e}).", photo_type: "Use a JPEG or PNG picture.",
      tablet_sub: "What {senior}'s tablet shows, and how to set up a tablet.",
      note_title: "Family note", note_help: "Shown at the top of the tablet's home screen with your name, within a minute.",
      note_label: "Note", note_save: "Show on the tablet", note_clear: "Remove the note",
      note_saved: "Saved: the tablet shows it within a minute.", note_cleared: "Removed: the tablet stops showing it within a minute.",
      note_count: "{n} / {max} characters", note_long: "The note is too long (255 characters at most).",
      ring_title: "Ring the tablet", ring_help: "The tablet rings with a big Answer button, for up to {min}. When {senior} answers, a ✅ notification tells the family to join the video call. Who gets it is chosen in Settings.",
      ring_on: "Ring now", ring_off: "Stop ringing", ring_is_on: "Ringing now", ring_is_off: "Not ringing",
      pair_title: "Set up a tablet", pair_help: "For a new tablet, or one that was reset.",
      pair_show: "Show the start link and QR code", pair_hide: "Hide",
      pair_steps: "On the tablet, scan this QR code with the camera, or enter the link as Fully Kiosk's start page (Start URL). Opening it once is enough.",
      pair_secret: "This link lets anyone use the tablet page (send alerts, see the note and photos): only put it on {senior}'s tablet.",
      no_link: "No start link: the dashboard does not know the hub address or the tablet key. On the server, run: ./INSTALL.sh update",
      test_phone: "Send a test: {phone}", test_sent: "Sent: check the phone.", phone_gone: "This phone no longer accepts notifications: turn them on again in its family app (Settings).", phone_unreachable: "The notification service did not answer. Try again in a moment.",
      move_up: "Move up", move_down: "Move down", more: "Options for {name}", remove: "Remove", new_password: "New password",
      rename: "Rename", rename_title: "Rename {name}", rename_save: "Save the name",
      rename_help: "The name {senior} sees on the tablet. The username stays the same.",
      renamed: "Renamed: {name}.",
      remove_title: "Remove {name}?", remove_help: "Their account is deleted and their phones stop getting alerts. {senior} can no longer call them. The photos they sent stay on the tablet.",
      remove_confirm: "Remove {name}", removed: "{name} has been removed.",
      password_title: "New password for {name}", password_help: "Replaces their password. They must log in to the family app again, and turn its notifications back on.",
      password_set: "Set this password", password_done: "New password set for {name}",
    },
    fr: {
      language: "Langue", theme: "Thème", theme_system: "Système", theme_light: "Clair", theme_dark: "Sombre",
      settings: "Réglages", settings_sub: "Ce que montre la tablette. La tablette applique un changement d'ici deux minutes, une fois revenue à l'écran d'accueil.",
      set_name: "Nom affiché sur la tablette",
      set_name_help: "S'affiche dans le message d'accueil (« Bonjour {senior} ! »), dans les appels vidéo et dans ce tableau de bord. \nLaissez vide pour le nom choisi lors de l'installation ({setup}).",
      set_lang: "Langue de la tablette", set_lang_help: "La langue du tableau de bord se choisit dans le menu Langue en bas à gauche de l'écran.",
      set_lang_setup: "Langue d'installation ({lang})",
      set_g_display: "Affichage", set_g_calls: "Appels et sonnerie", set_call_help: "Sans ce bouton, la famille peut toujours faire sonner la tablette.",
      set_call: "Bouton Appel vidéo sur la tablette", set_photos: "Bouton Photos sur la tablette", set_not_setup: "(non installé sur ce serveur)",
      set_note_size: "Taille du message de la famille", size_normal: "Normale", size_large: "Grande", size_larger: "Très grande",
      set_photo_mode: "Défilement des photos", photo_mode_auto: "Automatique", photo_mode_arrows: "Flèches", photo_mode_both: "Automatique, avec flèches", photo_mode_frame: "Cadre photo",
      photo_help_auto: "Une nouvelle photo toutes les 8 secondes. Toucher l'écran montre la suivante.",
      photo_help_arrows: "Deux flèches, à côté de la photo ou en dessous sur une tablette à la verticale, montrent la précédente ou la suivante. Si personne n'y touche pendant longtemps, la suivante arrive toute seule.",
      photo_help_both: "Une nouvelle photo toutes les 8 secondes, et deux flèches, à côté de la photo ou en dessous sur une tablette à la verticale. Après un appui, la photo reste une minute, puis le défilement reprend.",
      photo_help_frame: "Une nouvelle photo toutes les 30 secondes, dans le désordre, avec l'heure et la date dans un coin. Pour une tablette laissée sur les photos.",
      photo_help_idle: "Si Fully Kiosk revient tout seul à l'accueil (« Go back to Start URL on idle »), il ferme aussi les photos : choisissez-y une durée plus longue, ou désactivez ce réglage.",
      set_photo_wait: "Photo suivante toute seule après", set_photo_wait_help: "Compté depuis le dernier appui sur une flèche.",
      set_photo_arrows: "Taille des flèches", photo_arrows_small: "Petite", photo_arrows_normal: "Normale", photo_arrows_large: "Grande",
      set_photo_random: "Dans le désordre", set_photo_random_help: "Sinon, la photo la plus récente passe en premier.",
      set_photo_transition: "Passage d'une photo à l'autre", photo_transition_fade: "Fondu", photo_transition_slide: "Glissement",
      set_ring: "Durée de la sonnerie", set_ring_help: "Le temps pendant lequel la tablette sonne quand la famille l'appelle, et les téléphones de la famille quand la tablette appelle. Passé ce délai, la sonnerie s'arrête et l'on est prévenu que personne n'a répondu.",
      set_answered: "Quand {senior} répond, prévenir", answered_everyone: "Toute la famille", answered_ringer: "Seulement la personne qui a fait sonner",
      set_answered_help: "La notification ✅ sur les téléphones, quand la tablette répond à une sonnerie.",
      ring_min: { one: "{n} minute", other: "{n} minutes" },
      settings_save: "Enregistrer", settings_saved: "Enregistré. La tablette l'applique d'ici deux minutes.",
      invalid: "Cette valeur n'est pas acceptée.",
      admin: "Administration", login_intro: "Connectez-vous avec un compte administrateur (celui créé pendant l'installation).",
      username: "Nom d'utilisateur", password: "Mot de passe", login: "Se connecter", logout: "Se déconnecter",
      invalid_auth: "Nom d'utilisateur ou mot de passe incorrect.",
      not_admin: "Ce compte n'est pas administrateur.",
      throttled: "Trop de tentatives. Réessayez dans {s} secondes.",
      unreachable: "Le serveur n'a pas répondu. Tourne-t-il ? (./INSTALL.sh status)",
      error: "Un problème est survenu ({e}).",
      logged_as: "Connecté : {name}", login_ok: "Connecté. Ouverture du tableau de bord…",
      status: "État", family: "Famille", refresh: "Actualiser",
      photos: "Photos", photos_count: { one: "{n} photo", other: "{n} photos" }, photos_free: "{size} libres sur le serveur",
      photos_all: "Photos disponibles", photos_none: "Pas encore de photos : utilisez le lien ci-dessus pour en ajouter.",
      send_title: "Comment envoyer des photos",
      send_help: "Chaque membre de la famille ouvre ce lien sur son téléphone et se connecte avec son propre compte. Les photos apparaissent sur la tablette de {senior} en quelques minutes.",
      status_sub: "Vérifié à {time}",
      services_ok: { one: "Le service fonctionne", other: "Les {n} services fonctionnent" },
      services_bad: { one: "{n} service ne répond pas", other: "{n} services ne répondent pas" },
      svc_hub: "Page de la tablette",
      svc_meet: "Appels vidéo (Jitsi)",
      svc_ok: "En marche", svc_down: "Ne répond pas", svc_code: "Réponse {code}",
      tablet: "Tablette", tablet_seen: "La tablette est en marche (vue {ago})",
      tablet_never: "La tablette ne s'est pas signalée depuis le dernier redémarrage du tableau de bord. Allumée, elle se signale chaque minute.",
      tablet_old: "Tablette vue pour la dernière fois {ago} : est-elle allumée et connectée ?",
      people_line: { one: "{n} membre de la famille, {t} sur l'écran d'appel de la tablette ({p} avec une photo)",
        other: "{n} membres de la famille, {t} sur l'écran d'appel de la tablette ({p} avec une photo)" },
      phones_line: { one: "{n} téléphone reçoit les alertes", other: "{n} téléphones reçoivent les alertes" },
      no_phones: "Aucun téléphone ne reçoit encore les alertes : chacun active les notifications dans l'appli de la famille (Réglages).",
      note: "Message de la famille : « {n} »", no_note: "Pas de message sur la tablette.", ringing: "La tablette sonne en ce moment.",
      photos_off: "Les photos sont désactivées.", photos_line: { one: "{n} photo sur la tablette", other: "{n} photos sur la tablette" },
      ago_s: "il y a {n} s", ago_m: "il y a {n} min", ago_h: "il y a {n} h", ago_d: { one: "il y a {n} jour", other: "il y a {n} jours" },
      family_sub: "Qui {senior} peut appeler depuis la tablette, et quels téléphones reçoivent les alertes.",
      add_person: "Ajouter un utilisateur", add_intro_photos: "Crée son compte : appels et alertes sur son téléphone, messages et photos pour la tablette.",
      add_intro: "Crée son compte : appels et alertes sur son téléphone, messages pour la tablette.",
      f_name: "Prénom (affiché sur la tablette)", f_username: "Nom d'utilisateur",
      f_password: "Mot de passe initial", f_password_help: "Proposé : facile à taper sur un téléphone. Il pourra être changé dans l'appli de la famille.",
      f_invite: "Lien d'invitation Tailscale (facultatif)", f_invite_help: "NonnaHub n'est joignable que par Tailscale. Dans la console d'administration Tailscale, ouvrez Machines, puis le menu ⋯ de ce serveur > Share…, et collez le lien ici : il est ajouté au message à lui envoyer.", invite_invalid: "Collez le lien entier, qui commence par https://",
      add_submit: "Créer le compte", cancel: "Annuler", close: "Fermer", copy: "Copier", copied: "Copié",
      name_invalid: "Saisissez un prénom (40 caractères au plus, sans guillemets ni accolades).",
      username_invalid: "Minuscules, chiffres et . _ - @ uniquement.", username_taken: "Déjà utilisé.",
      password_invalid: "Au moins 8 caractères, sans espace.",
      added_title: "{name} fait maintenant partie de la famille", added: "Compte créé",
      send_this: "Envoyez ceci à {name} (par message, ou lisez-le-lui) :",
      message_ts: "Installez d'abord l'application « Tailscale », puis ouvrez ce lien pour rejoindre le réseau privé de NonnaHub : {invite}\n   Laissez Tailscale activé : la page ci-dessous n'est joignable que par lui.\n",
      message_ts_nolink: "Installez d'abord l'application « Tailscale », ouvrez le lien d'invitation que je vous envoie, et laissez Tailscale activé : la page ci-dessous n'est joignable que par lui.\n",
      message: "Bonjour {name} ! Voici comment aider {senior} avec NonnaHub.\n{tailscale}1. Ouvrez {family} sur votre téléphone et connectez-vous.\n   Nom d'utilisateur : {username}   Mot de passe : {password}\n2. Ajoutez la page à l'écran d'accueil, et ouvrez-la depuis là.\n3. Dans ses Réglages, activez les notifications : c'est ainsi que vous recevez les appels de {senior}.\nVous pouvez aussi y appeler {senior} et changer le message de la tablette.{photos} Le mot de passe se change dans les Réglages.",
      message_photos: " Vous pouvez y envoyer des photos.",
      password_message: "Bonjour {name} ! Votre mot de passe NonnaHub a changé.\nNom d'utilisateur : {username}   Mot de passe : {password}\nReconnectez-vous sur {family}, puis activez les notifications dans les Réglages.",
      nobody: "Personne pour l'instant : ajoutez le premier membre de la famille.",
      preview_title: "Écran d'appel de la tablette",
      preview_help: "Quand {senior} appuie sur Appel vidéo, la tablette montre ces vignettes. \nAppeler une personne ne fait sonner que son téléphone.",
      preview_none: "Personne n'est joignable seul : le bouton Appel vidéo appelle directement toute la famille.",
      everyone: "Toute la famille",
      admin_badge: "Administrateur",
      no_phone: "Pas encore de téléphone : tant que la personne n'a pas activé les notifications dans l'appli de la famille, l'appeler lance un appel à toute la famille.",
      you: "Vous",
      self_help: "Pour changer votre propre mot de passe, utilisez l'appli de la famille ({family}, Réglages). Seul un autre administrateur peut vous retirer ou changer votre rôle.",
      role_give: "Nommer administrateur", role_take: "Retirer le rôle d'administrateur",
      role_give_title: "Nommer {name} administrateur ?", role_give_help: "Cette personne pourra utiliser ce tableau de bord : ajouter et retirer des personnes, donner de nouveaux mots de passe, voir le lien de démarrage de la tablette. Avoir plusieurs administrateurs est utile : l'un peut aider l'autre s'il ne peut plus se connecter.",
      role_take_title: "Retirer le rôle d'administrateur à {name} ?", role_take_help: "Cette personne garde son compte et l'appli de la famille, mais ne peut plus ouvrir ce tableau de bord.",
      role_given: "{name} fait maintenant partie des administrateurs.", role_taken: "{name} ne fait plus partie des administrateurs.",
      refused_self: "Un autre administrateur doit le faire pour vous.", refused_last_admin: "Il faut toujours un administrateur.",
      on_tablet: "Joignable depuis la tablette", on_tablet_title: "{senior} peut appeler cette personne seule, depuis l'écran d'appel de la tablette",
      off_tablet: "Pas sur la tablette",
      add_photo: "Ajouter une photo", change_photo: "Changer la photo", uploading: "Envoi…",
      photo_failed: "La photo n'a pas pu être enregistrée ({e}).", photo_type: "Utilisez une image JPEG ou PNG.",
      tablet_sub: "Ce que montre la tablette de {senior}, et comment installer une tablette.",
      note_title: "Message de la famille", note_help: "Affiché en haut de l'écran d'accueil de la tablette, avec votre nom, d'ici une minute.",
      note_label: "Message", note_save: "Afficher sur la tablette", note_clear: "Retirer le message",
      note_saved: "Enregistré : la tablette l'affichera d'ici une minute.", note_cleared: "Retiré : la tablette ne l'affichera plus d'ici une minute.",
      note_count: "{n} / {max} caractères", note_long: "Le message est trop long (255 caractères au plus).",
      ring_title: "Faire sonner la tablette", ring_help: "La tablette sonne avec un grand bouton Répondre, pendant {min} au plus. \nQuand {senior} répond, une notification ✅ invite à rejoindre l'appel : qui la reçoit se choisit dans Réglages.",
      ring_on: "Sonner maintenant", ring_off: "Arrêter la sonnerie", ring_is_on: "Sonne en ce moment", ring_is_off: "Ne sonne pas",
      pair_title: "Installer une tablette", pair_help: "Pour une nouvelle tablette, ou une tablette réinitialisée.",
      pair_show: "Afficher le lien de démarrage et le QR code", pair_hide: "Masquer",
      pair_steps: "Sur la tablette, scannez ce QR code avec l'appareil photo, ou saisissez le lien comme page de démarrage de Fully Kiosk (Start URL). \nL'ouvrir une seule fois suffit.",
      pair_secret: "Ce lien permet à n'importe qui d'utiliser la page de la tablette (envoyer des alertes, voir le message de la famille et les photos) : ne le mettez que sur la tablette de {senior}.",
      no_link: "Pas de lien de démarrage : le tableau de bord ne connaît pas l'adresse du hub ou la clé de la tablette. Sur le serveur, lancez : ./INSTALL.sh update",
      test_phone: "Envoyer un test : {phone}", test_sent: "Envoyé : regardez le téléphone.", phone_gone: "Ce téléphone n'accepte plus les notifications : réactivez-les dans son appli de la famille (Réglages).", phone_unreachable: "Le service de notifications n'a pas répondu. Réessayez dans un instant.",
      move_up: "Monter", move_down: "Descendre", more: "Options pour {name}", remove: "Retirer", new_password: "Nouveau mot de passe",
      rename: "Renommer", rename_title: "Renommer {name}", rename_save: "Enregistrer le nom",
      rename_help: "Le nom que {senior} voit sur la tablette. Le nom d'utilisateur ne change pas.",
      renamed: "Nouveau nom : {name}.",
      remove_title: "Retirer {name} ?", remove_help: "Son compte est supprimé et ses téléphones ne reçoivent plus les alertes. {senior} ne peut plus l'appeler. Les photos envoyées restent sur la tablette.",
      remove_confirm: "Retirer {name}", removed: "{name} ne fait plus partie de la famille.",
      password_title: "Nouveau mot de passe pour {name}", password_help: "Remplace son mot de passe. Il faudra se reconnecter à l'appli de la famille et y réactiver les notifications.",
      password_set: "Utiliser ce mot de passe", password_done: "Nouveau mot de passe pour {name}",
    }
  };

  // Each language's name, in that language (the language menu).
  const LANG_NAMES = { en: "English", fr: "Français" };
  const LANG_KEY = "nonnahub_admin_lang"; // this browser's choice; the setup language otherwise

  const $ = (id) => document.getElementById(id);
  let t = TEXTS.en;
  let info = {};
  let page = "status";
  let familyData = null;
  let photoTarget = null;

  function fmt(s, vals) {
    return String(s).replace(/\{(\w+)\}/g, (m, k) => (vals && k in vals ? vals[k] : m));
  }

  // A counted text: {one, other} picked for n by the language's plural rules.
  function plural(key, n, vals) {
    const s = t[key];
    let form = "other";
    try { form = new Intl.PluralRules(info.lang || "en").select(n); } catch (e) { /* old browser */ }
    const text = typeof s === "string" ? s : s[form] || s.other;
    return fmt(text, Object.assign({ n }, vals));
  }

  // Small line icons (24×24 paths), drawn as SVG elements: no icon font, nothing inline for the CSP.
  const ICONS = {
    status: ["M3 12h4l3-8 4 16 3-8h4"],
    family: ["M12 4.5a3 3 0 1 1 0 6 3 3 0 0 1 0-6z", "M6.8 20v-1.2a5.2 5.2 0 0 1 10.4 0V20",
      "M5 7.3a2.2 2.2 0 1 1 0 4.4 2.2 2.2 0 0 1 0-4.4z", "M19 7.3a2.2 2.2 0 1 1 0 4.4 2.2 2.2 0 0 1 0-4.4z",
      "M1.5 19.5v-.7a3.6 3.6 0 0 1 4.6-3.5", "M22.5 19.5v-.7a3.6 3.6 0 0 0-4.6-3.5"],
    tablet: ["M7.5 2.5h9a2.5 2.5 0 0 1 2.5 2.5v14a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 5 19V5a2.5 2.5 0 0 1 2.5-2.5z", "M11 18h2"],
    phone: ["M8 2.5h8a1.5 1.5 0 0 1 1.5 1.5v16a1.5 1.5 0 0 1-1.5 1.5H8A1.5 1.5 0 0 1 6.5 20V4A1.5 1.5 0 0 1 8 2.5z", "M11 18.5h2"],
    settings: ["M4 6h9", "M17 6h3", "M17 6a2 2 0 1 1-4 0 2 2 0 0 1 4 0z", "M4 12h3", "M11 12h9",
      "M11 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0z", "M4 18h11", "M19 18h1", "M19 18a2 2 0 1 1-4 0 2 2 0 0 1 4 0z"],
    photos: ["M3 5h18v14H3z", "M3 16l5-5 4 4 3-3 6 6", "M16 7.5a1.5 1.5 0 1 1 0 3 1.5 1.5 0 0 1 0-3z"],
    up: ["M12 19V5", "M6 11l6-6 6 6"],
    down: ["M12 5v14", "M6 13l6 6 6-6"],
    more: ["M12 5v.01", "M12 12v.01", "M12 19v.01"],
  };

  function icon(name) {
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("class", "icon-svg");
    svg.setAttribute("aria-hidden", "true");
    ICONS[name].forEach((d) => {
      const path = document.createElementNS(NS, "path");
      path.setAttribute("d", d);
      svg.appendChild(path);
    });
    return svg;
  }

  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }

  function ago(seconds) {
    if (seconds < 60) return fmt(t.ago_s, { n: seconds });
    if (seconds < 3600) return fmt(t.ago_m, { n: Math.round(seconds / 60) });
    if (seconds < 86400) return fmt(t.ago_h, { n: Math.round(seconds / 3600) });
    return plural("ago_d", Math.round(seconds / 86400));
  }

  async function api(method, path, body, raw) {
    const opts = { method, credentials: "same-origin", cache: "no-store", headers: {} };
    if (method !== "GET") opts.headers["X-NonnaHub"] = "1";
    if (raw) {
      opts.body = raw;
      opts.headers["Content-Type"] = raw.type || "image/jpeg";
    } else if (body !== undefined) {
      opts.body = JSON.stringify(body);
      opts.headers["Content-Type"] = "application/json";
    }
    const res = await fetch("api/" + path, opts);
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 && data.error === "login") {
      showLogin();
      throw new Error("login");
    }
    return { ok: res.ok, status: res.status, data };
  }

  function errorText(data, status) {
    const code = status >= 502 ? "unreachable" : (data && data.error) || "HTTP " + status;
    return t[code] || fmt(t.error, { e: code });
  }

  function translate() {
    document.documentElement.lang = info.lang || "en";
    document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = t[e.dataset.t] || ""; });
    // The corner label of each page's title block ("01 — Status"), drawn by style.css from data-sheet.
    document.querySelectorAll(".main > .panel").forEach((p, i) => {
      const h = p.querySelector(".panel-head");
      if (h) h.dataset.sheet = String(i + 1).padStart(2, "0") + " \u2014 " + (t[p.id.replace(/^page-/, "")] || "");
    });
  }

  // The texts of a language, with {senior} replaced by the senior's name from the setup.
  function textsFor(lang) {
    const name = info.senior || "Nonna";
    const put = (v) => String(v).replace(/\{senior\}/g, name);
    const out = {};
    Object.entries(TEXTS[lang] || TEXTS.en).forEach(([k, v]) => {
      out[k] = typeof v === "string" ? put(v) : { one: put(v.one), other: put(v.other) };
    });
    return out;
  }

  function savedLang() {
    try { return localStorage.getItem(LANG_KEY); } catch (e) { return null; }
  }

  function setLang(lang, remember) {
    if (!TEXTS[lang]) lang = "en";
    info.lang = lang;
    t = textsFor(lang);
    if (remember) {
      try { localStorage.setItem(LANG_KEY, lang); } catch (e) { /* private mode: this visit only */ }
    }
    translate();
    // Messages already shown were written in the old language: clear them.
    document.querySelectorAll('[role="status"], [role="alert"]').forEach((e) => { e.textContent = ""; });
    document.querySelectorAll(".lang-select").forEach((sel) => { sel.value = lang; });
    if (window.NonnaTheme) NonnaTheme.menus({ system: t.theme_system, light: t.theme_light, dark: t.theme_dark });
    if (!$("app").hidden) startApp(); // redraw the open page in the new language
  }

  function fillLangMenus() {
    document.querySelectorAll(".lang-select").forEach((sel) => {
      sel.replaceChildren();
      Object.entries(LANG_NAMES).forEach(([code, name]) => {
        const o = el("option", "", name);
        o.value = code;
        o.lang = code;
        sel.append(o);
      });
      sel.addEventListener("change", () => setLang(sel.value, true));
    });
  }

  // ------------------------------------------------------------------ login
  function showLogin() {
    $("app").hidden = true;
    $("lg-ok").hidden = true;
    $("login").hidden = false;
    $("lg-user").focus();
  }

  async function submitLogin(ev) {
    ev.preventDefault();
    const btn = $("lg-submit");
    btn.disabled = true;
    $("lg-error").textContent = "";
    try {
      const r = await api("POST", "login", {
        username: $("lg-user").value, password: $("lg-pass").value
      });
      if (r.ok) {
        // Say it worked, then open the dashboard (the login box is replaced, not left above it).
        info.user = r.data.user;
        $("lg-pass").value = "";
        $("lg-ok").textContent = t.login_ok;
        $("lg-ok").hidden = false;
        setTimeout(() => {
          $("login").hidden = true;
          $("lg-ok").hidden = true;
          startApp();
          window.scrollTo(0, 0);
        }, 700);
        return;
      }
      $("lg-error").textContent = r.data.error === "throttled"
        ? fmt(t.throttled, { s: r.data.wait }) : errorText(r.data, r.status);
    } catch (e) {
      $("lg-error").textContent = fmt(t.error, { e: e.message });
    } finally {
      btn.disabled = false;
    }
  }

  // ------------------------------------------------------------------ navigation
  const SECTIONS = [["status", "status"], ["family", "family"], ["photos", "photos"], ["tablet", "tablet"],
    ["settings", "settings"]];
  // Photos only when the install has them.
  const shown = () => SECTIONS.filter(([n]) => n !== "photos" || info.photos);

  function renderNav() {
    const ol = $("sections");
    ol.replaceChildren();
    shown().forEach(([name, iconName]) => {
      const li = el("li");
      const b = el("button", "navitem");
      b.type = "button";
      if (name === page) b.setAttribute("aria-current", "page");
      b.append(icon(iconName), el("span", "name", t[name]));
      b.onclick = () => go(name);
      li.append(b);
      ol.append(li);
    });
  }

  function go(name) {
    page = name;
    if (location.hash !== "#" + name) history.replaceState(null, "", "#" + name);
    SECTIONS.forEach(([n]) => { $("page-" + n).hidden = n !== name; });
    renderNav();
    if (name === "status") loadStatus();
    if (name === "family") loadFamily();
    if (name === "photos") loadPhotos();
    if (name === "tablet") loadTablet();
    if (name === "settings") loadSettings();
  }

  function startApp() {
    $("app").hidden = false;
    const wanted = location.hash.slice(1);
    $("who").textContent = fmt(t.logged_as, { name: info.user });
    $("brand-sub").textContent = t.admin + (info.senior ? " · " + info.senior : "");
    go(shown().some(([n]) => n === wanted) ? wanted : "status");
  }

  // ------------------------------------------------------------------ status
  async function loadStatus() {
    $("status-refresh").disabled = true;
    try {
      const r = await api("GET", "status");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      renderStatus(r.data);
    } catch (e) {
      if (e.message !== "login") $("status-sub").textContent = e.message;
    } finally {
      $("status-refresh").disabled = false;
    }
  }

  function fact(state, text) {
    const li = el("li", "fact " + state);
    li.append(el("span", "dot", state === "ok" ? "✔" : state === "bad" ? "✕" : "!"), el("span", "", text));
    return li;
  }

  function renderStatus(s) {
    $("status-sub").textContent = fmt(t.status_sub, {
      time: new Date().toLocaleTimeString(info.lang || "en", { hour: "2-digit", minute: "2-digit" })
    });
    // The services: one line while they all answer, opened (each one shown) when one doesn't.
    const ul = $("services");
    ul.replaceChildren();
    s.services.forEach((svc) => {
      const li = el("li", "tile " + (svc.ok ? "ok" : "bad"));
      li.append(el("span", "dot", svc.ok ? "✔" : "✕"));
      const body = el("div");
      body.append(el("strong", "", t["svc_" + svc.name] || svc.name),
        el("small", "", svc.ok ? t.svc_ok
          : svc.code ? fmt(t.svc_code, { code: svc.code }) : t.svc_down));
      li.append(body);
      ul.append(li);
    });
    const down = s.services.filter((svc) => !svc.ok).length;
    const sum = $("services-sum");
    sum.replaceChildren(el("span", "dot " + (down ? "bad" : "ok"), down ? "✕" : "✔"),
      document.createTextNode(" " + (down ? plural("services_bad", down) : plural("services_ok", s.services.length))));
    if (down) $("services-box").open = true;

    const facts = $("facts");
    facts.replaceChildren();
    const tab = s.tablet || {};
    if (tab.ago === null || tab.ago === undefined) facts.append(fact("warn", t.tablet_never));
    else if (tab.ago < 180) facts.append(fact("ok", fmt(t.tablet_seen, { ago: ago(tab.ago) })));
    else facts.append(fact("bad", fmt(t.tablet_old, { ago: ago(tab.ago) })));

    const f = s.family;
    facts.append(f.phones ? fact("ok", plural("phones_line", f.phones)) : fact("bad", t.no_phones));
    facts.append(fact(f.on_tablet ? "ok" : "warn", plural("people_line", f.people, { t: f.on_tablet, p: f.with_photo })));
    if (s.ringing) facts.append(fact("warn", t.ringing));
    facts.append(s.note ? fact("ok", fmt(t.note, { n: s.note })) : fact("warn", t.no_note));
    const p = s.photos || {};
    if (!p.enabled) facts.append(fact("warn", t.photos_off));
    else facts.append(fact(p.count ? "ok" : "warn", plural("photos_line", p.count || 0)));
  }

  // ------------------------------------------------------------------ family
  async function loadFamily() {
    $("family-error").textContent = "";
    $("family-notice").textContent = "";
    try {
      const r = await api("GET", "family");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      familyData = r.data;
      renderFamily();
    } catch (e) {
      if (e.message !== "login") $("family-error").textContent = e.message;
    }
  }

  function initials(name) {
    return name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
  }

  // A face: the person's photo, or their initials (the same component as the tablet's).
  function face(p, cls) {
    const f = el("span", "face " + cls);
    if (p.photo) {
      const img = el("img");
      img.alt = "";
      img.src = "api/family/" + encodeURIComponent(p.id) + "/photo?v=" + p.photo;
      f.append(img);
    } else {
      f.textContent = initials(p.name);
    }
    return f;
  }

  // A miniature of the tablet's "Who do you want to call?" screen, from the ticked people.
  function renderPreview() {
    const box = $("preview");
    box.replaceChildren(el("h2", "", t.preview_title), el("p", "muted", t.preview_help));
    const shown = (familyData.people || []).filter((p) => p.on_tablet);
    if (!shown.length) {
      box.append(el("p", "warnline", t.preview_none));
      return;
    }
    const row = el("div", "mini-tablet");
    const tile = (name, f) => {
      const d = el("div", "mini-tile");
      d.append(f, el("span", "", name));
      return d;
    };
    const fam = el("span", "face everyone");
    fam.append(icon("family"));
    row.append(tile(t.everyone, fam));
    shown.forEach((p) => row.append(tile(p.name, face(p, ""))));
    box.append(row);
  }

  // One card per person: who they are and their phones; on the right the order on the tablet
  // (only for people on it) and a menu with everything else.
  function renderFamily() {
    closeMenu();
    const ul = $("people");
    ul.replaceChildren();
    const people = familyData.people || [];
    if (!people.length) ul.append(el("li", "muted", t.nobody));
    people.forEach((p, i) => {
      const li = el("li", "person" + (p.on_tablet ? "" : " off"));
      const main = el("div", "pmain");
      const title = el("div", "ptitle");
      title.append(el("strong", "", p.name));
      if (p.admin) title.append(el("span", "badge", t.admin_badge));
      if (p.you) title.append(el("span", "badge", t.you));
      if (!p.on_tablet) title.append(el("span", "badge", t.off_tablet));
      main.append(title);
      // The login name, unless it only repeats the name (e.g. both "sam").
      if (p.username && p.username.toLowerCase() !== p.name.toLowerCase()) main.append(el("div", "pmeta", p.username));
      const phones = phoneList(p.phones);
      if (p.phones.length) main.append(phones.list);
      else main.append(el("p", "warnline", t.no_phone));
      const note = el("p", "pnote"); // the photo being sent, or why it wasn't
      note.setAttribute("role", "status");
      main.append(note);

      const box = el("div", "actbox");
      box.hidden = true;
      const actions = el("div", "pactions");
      if (p.on_tablet) actions.append(orderButtons(people, i));
      actions.append(personMenu(p, i, box, note, phones.tests));
      li.append(face(p, "avatar"), main, actions, box);
      ul.append(li);
    });
    renderPreview();
  }

  // The card's menu, behind the three dots. Rename, new password, role and removal then open
  // their form in the card (box).
  let openMenu = null; // { button, menu }

  function closeMenu() {
    if (!openMenu) return;
    openMenu.menu.hidden = true;
    openMenu.button.setAttribute("aria-expanded", "false");
    openMenu = null;
  }

  function personMenu(p, i, box, note, tests) {
    const wrap = el("div", "menu-wrap");
    const menu = el("div", "menu");
    menu.id = "person-menu-" + i;
    menu.hidden = true;
    const button = smallButton("", () => {
      const wasOpen = openMenu && openMenu.menu === menu;
      closeMenu();
      if (wasOpen) return;
      menu.hidden = false;
      button.setAttribute("aria-expanded", "true");
      openMenu = { button, menu };
      menu.scrollIntoView({ block: "nearest" });
    });
    button.append(icon("more"));
    button.classList.add("square");
    button.title = button.ariaLabel = fmt(t.more, { name: p.name });
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-controls", menu.id);

    const item = (what, text, onclick) => { // what: for dev/preview
      const b = el("button", "menuitem", text);
      b.type = "button";
      b.dataset.do = what;
      b.onclick = () => { closeMenu(); button.focus(); onclick(); };
      menu.append(b);
      return b;
    };
    menu.append(tabletSwitch(p));
    item("photo", p.photo ? t.change_photo : t.add_photo, () => {
      photoTarget = { id: p.id, note };
      $("photo-input").value = "";
      $("photo-input").click();
    });
    tests.forEach((test) => item("test", fmt(t.test_phone, { phone: test.name }), test.send));
    // Rename for everyone; the rest for others only, so there is always an administrator left.
    item("rename", t.rename, () => openRename(p, box));
    if (p.you) {
      menu.append(el("p", "menu-help", fmt(t.self_help, { family: familyLink() })));
    } else {
      item("password", t.new_password, () => openPassword(p, box));
      item("role", p.admin ? t.role_take : t.role_give, () => openRole(p, box));
      item("remove", t.remove, () => openRemove(p, box)).classList.add("danger");
    }
    wrap.append(button, menu);
    return wrap;
  }

  // On the tablet's call screen, or not.
  function tabletSwitch(p) {
    const lab = el("label", "switch menuitem");
    const cb = el("input");
    cb.type = "checkbox";
    cb.checked = p.on_tablet;
    cb.onchange = async () => {
      cb.disabled = true;
      try {
        const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/tablet", { show: cb.checked });
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        p.on_tablet = cb.checked;
        renderFamily();
      } catch (e) {
        cb.checked = !cb.checked;
        if (e.message !== "login") $("family-error").textContent = e.message;
      } finally {
        cb.disabled = false;
      }
    };
    lab.title = t.on_tablet_title;
    lab.append(cb, el("span", "", t.on_tablet));
    return lab;
  }

  function smallButton(text, onclick) {
    const b = el("button", "btn ghost small", text);
    b.type = "button";
    b.onclick = onclick;
    return b;
  }

  // The person's phones, and for each the test the menu offers (a notification to that phone
  // only), whose result shows under it.
  function phoneList(phones) {
    const list = el("ul", "phonelist");
    const tests = phones.map((ph) => {
      const li = el("li");
      const note = el("span", "note");
      note.setAttribute("role", "status");
      li.append(icon("phone"), el("span", "", ph.name), note);
      list.append(li);
      let sending = false;
      const send = async () => {
        if (sending) return;
        sending = true;
        note.className = "note muted";
        note.textContent = t.uploading;
        try {
          const r = await api("POST", "family/phone-test", { id: ph.id, lang: info.lang });
          note.className = "note " + (r.ok ? "okline" : "warnline");
          note.textContent = r.ok ? t.test_sent : errorText(r.data, r.status);
        } catch (e) {
          note.textContent = e.message === "login" ? "" : e.message;
        } finally {
          sending = false;
        }
      };
      return { name: ph.name, send };
    });
    return { list, tests };
  }

  // Up / down: the order of the tiles on the tablet's call screen. Only people on the tablet
  // have arrows, and a move skips the others (they have no tile), so every press shows.
  function orderButtons(people, i) {
    const box = el("div", "order");
    const neighbour = (delta) => {
      for (let j = i + delta; j >= 0 && j < people.length; j += delta) {
        if (people[j].on_tablet) return j;
      }
      return -1;
    };
    const move = async (j) => {
      const list = people.slice();
      [list[i], list[j]] = [list[j], list[i]];
      try {
        const r = await api("POST", "family/order", { order: list.map((x) => x.id) });
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        [people[i], people[j]] = [people[j], people[i]];
        renderFamily();
      } catch (e) {
        if (e.message !== "login") $("family-error").textContent = e.message;
      }
    };
    const prev = neighbour(-1);
    const next = neighbour(1);
    const up = smallButton("", () => move(prev));
    const down = smallButton("", () => move(next));
    up.classList.add("square");
    down.classList.add("square");
    up.append(icon("up"));
    down.append(icon("down"));
    up.title = up.ariaLabel = t.move_up;
    down.title = down.ariaLabel = t.move_down;
    up.disabled = prev < 0;
    down.disabled = next < 0;
    box.append(up, down);
    return box;
  }

  function openRename(p, box) {
    box.className = "actbox";
    const input = el("input");
    input.type = "text";
    input.autocomplete = "off";
    input.maxLength = 40;
    input.value = p.name;
    input.setAttribute("aria-label", fmt(t.rename_title, { name: p.name }));
    const err = el("p", "form-error");
    const go = el("button", "btn", t.rename_save);
    go.type = "button";
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.replaceChildren(el("h3", "", fmt(t.rename_title, { name: p.name })),
      el("p", "muted", t.rename_help), input, err, buttons);
    box.hidden = false;
    box.scrollIntoView({ block: "nearest", behavior: "smooth" });
    input.focus();
    input.select();
    const save = async () => {
      go.disabled = true;
      err.textContent = "";
      try {
        const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/rename", { name: input.value });
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        $("family-error").textContent = "";
        await loadFamily();
        $("family-notice").textContent = fmt(t.renamed, { name: r.data.name });
      } catch (e) {
        if (e.message !== "login") err.textContent = e.message;
        go.disabled = false;
      }
    };
    go.onclick = save;
    input.onkeydown = (e) => { if (e.key === "Enter") save(); };
  }

  function openRemove(p, box) {
    box.className = "actbox danger";
    box.replaceChildren(el("h3", "", fmt(t.remove_title, { name: p.name })),
      el("p", "", t.remove_help));
    const err = el("p", "form-error");
    const go = el("button", "btn solid-danger", fmt(t.remove_confirm, { name: p.name }));
    go.type = "button";
    go.onclick = async () => {
      go.disabled = true;
      err.textContent = "";
      try {
        const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/remove", {});
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        $("family-error").textContent = "";
        await loadFamily();
        $("family-notice").textContent = fmt(t.removed, { name: p.name });
      } catch (e) {
        if (e.message !== "login") err.textContent = e.message;
        go.disabled = false;
      }
    };
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.append(err, buttons);
    box.hidden = false;
    box.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  function openRole(p, box) {
    const give = !p.admin;
    box.className = "actbox";
    const err = el("p", "form-error");
    const go = el("button", "btn", give ? t.role_give : t.role_take);
    go.type = "button";
    go.onclick = async () => {
      go.disabled = true;
      err.textContent = "";
      try {
        const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/role", { admin: give });
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        $("family-error").textContent = "";
        await loadFamily();
        $("family-notice").textContent = fmt(give ? t.role_given : t.role_taken, { name: p.name });
      } catch (e) {
        if (e.message !== "login") err.textContent = e.message;
        go.disabled = false;
      }
    };
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.replaceChildren(el("h3", "", fmt(give ? t.role_give_title : t.role_take_title, { name: p.name })),
      el("p", "", give ? t.role_give_help : t.role_take_help), err, buttons);
    box.hidden = false;
    box.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  function familyLink() {
    return (info.hub || location.origin).replace(/\/$/, "") + "/family/";
  }

  async function openPassword(p, box) {
    box.className = "actbox";
    const input = el("input");
    input.type = "text";
    input.autocomplete = "off";
    input.spellcheck = false;
    const err = el("p", "form-error");
    const go = el("button", "btn", t.password_set);
    go.type = "button";
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.replaceChildren(el("h3", "", fmt(t.password_title, { name: p.name })),
      el("p", "muted", t.password_help), input, err, buttons);
    box.hidden = false;
    box.scrollIntoView({ block: "nearest", behavior: "smooth" });
    const r = await api("POST", "family/suggest", { name: "" }).catch(() => null);
    if (r && r.ok && !input.value) input.value = r.data.password;
    input.focus();
    go.onclick = async () => {
      go.disabled = true;
      err.textContent = "";
      try {
        const res = await api("POST", "family/" + encodeURIComponent(p.id) + "/password", { password: input.value });
        if (!res.ok) throw new Error(errorText(res.data, res.status));
        const d = res.data;
        const msg = el("div", "message");
        const text = el("span", "", messageFor(d, true));
        const copy = smallButton(t.copy, () => copyText(text, copy));
        msg.append(copy, text);
        const done = el("div", "buttons");
        done.append(smallButton(t.close, () => { box.hidden = true; }));
        const checks = el("ul", "checks");
        checks.append(fact("ok", fmt(t.password_done, { name: d.name })));
        box.replaceChildren(el("h3", "", fmt(t.password_title, { name: d.name })), checks,
          el("p", "", fmt(t.send_this, { name: d.name })), msg, done);
      } catch (e) {
        if (e.message !== "login") err.textContent = e.message;
        go.disabled = false;
      }
    };
  }

  // The message to send a family member: the whole welcome for a new account, a short one for
  // a new password.
  function messageFor(d, passwordOnly) {
    const vals = {
      name: d.name.split(/\s+/)[0], senior: d.senior, username: d.username,
      password: d.password, family: familyLink()
    };
    vals.photos = d.send ? t.message_photos : "";
    vals.tailscale = info.tailscale && !passwordOnly
      ? fmt(d.invite ? t.message_ts : t.message_ts_nolink, { invite: d.invite }) : "";
    return fmt(passwordOnly ? t.password_message : t.message, vals);
  }

  async function copyText(node, button) {
    try {
      await navigator.clipboard.writeText(node.textContent);
    } catch (e) {
      const range = document.createRange();
      range.selectNodeContents(node);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      document.execCommand("copy");
    }
    const label = button.textContent;
    button.textContent = t.copied;
    setTimeout(() => { button.textContent = label; }, 2000);
  }

  // Square-crop to 512 px JPEG in the browser: small upload, same look on every tablet tile.
  function cropToSquare(file) {
    return new Promise((resolve, reject) => {
      const url = URL.createObjectURL(file);
      const img = new Image();
      img.onload = () => {
        const side = Math.min(img.naturalWidth, img.naturalHeight);
        const size = Math.min(512, side);
        const c = document.createElement("canvas");
        c.width = c.height = size;
        const ctx = c.getContext("2d");
        ctx.fillStyle = "#fff";
        ctx.fillRect(0, 0, size, size);
        ctx.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, size, size);
        URL.revokeObjectURL(url);
        c.toBlob((b) => (b ? resolve(b) : reject(new Error("encode"))), "image/jpeg", 0.88);
      };
      img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("photo_type")); };
      img.src = url;
    });
  }

  async function photoChosen() {
    const file = $("photo-input").files[0];
    const target = photoTarget;
    if (!file || !target) return;
    target.note.className = "pnote muted";
    target.note.textContent = t.uploading;
    $("family-error").textContent = "";
    try {
      const blob = await cropToSquare(file);
      const r = await api("PUT", "family/" + encodeURIComponent(target.id) + "/photo", undefined, blob);
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      await loadFamily();
    } catch (e) {
      if (e.message !== "login") {
        target.note.className = "pnote badline";
        target.note.textContent = fmt(t.photo_failed, { e: t[e.message] || e.message });
      }
    }
  }

  // ------------------------------------------------------------------ add a person
  const FIELDS = ["name", "username", "password"];
  let usernameTouched = false;

  function fieldState(name, state, code) {
    const f = document.querySelector('.field[data-f="' + name + '"]');
    if (!f) return;
    f.classList.remove("ok", "bad", "checking");
    if (state) f.classList.add(state);
    f.querySelector(".status").textContent = state === "ok" ? "✔" : state === "bad" ? "✕" : "";
    f.querySelector(".msg").textContent = code ? t[code] || code : "";
  }

  async function openAdd() {
    $("add-result").hidden = true;
    $("add-form").hidden = false;
    $("add-open").hidden = true;
    $("f-invite-wrap").hidden = !info.tailscale;
    $("f-invite").value = "";
    fieldState("invite", null);
    $("add-intro").textContent = info.photos ? t.add_intro_photos : t.add_intro;
    FIELDS.forEach((n) => { $("f-" + n).value = ""; fieldState(n, null); });
    $("add-error").textContent = "";
    usernameTouched = false;
    const r = await api("POST", "family/suggest", { name: "" }).catch(() => null);
    if (r && r.ok) $("f-password").value = r.data.password;
    $("f-name").focus();
  }

  function closeAdd() {
    $("add-form").hidden = true;
    $("add-open").hidden = false;
  }

  let suggestTimer = null;
  function nameTyped() {
    if (usernameTouched) return;
    clearTimeout(suggestTimer);
    suggestTimer = setTimeout(async () => {
      const r = await api("POST", "family/suggest", { name: $("f-name").value }).catch(() => null);
      if (r && r.ok && !usernameTouched) {
        $("f-username").value = r.data.username;
        if (r.data.username) check("username");
      }
    }, 300);
  }

  async function check(name) {
    const value = $("f-" + name).value;
    if (name === "name") return fieldState("name", value.trim() ? "ok" : null);
    if (name === "password") {
      return fieldState("password", value.length >= 8 && !/\s/.test(value) ? "ok" : "bad",
        value.length >= 8 && !/\s/.test(value) ? null : "password_invalid");
    }
    if (!value.trim()) return fieldState(name, null);
    fieldState(name, "checking");
    const r = await api("POST", "family/check", { field: name, value }).catch(() => null);
    if ($("f-" + name).value !== value) return; // typed on meanwhile
    if (!r || !r.ok) return fieldState(name, null);
    fieldState(name, r.data.state, r.data.code);
  }

  async function submitAdd(ev) {
    ev.preventDefault();
    const btn = $("add-submit");
    btn.disabled = true;
    btn.textContent = t.uploading;
    $("add-error").textContent = "";
    const body = {};
    FIELDS.forEach((n) => { body[n] = $("f-" + n).value; });
    // The invitation link only goes into the message: the server never sees it.
    const invite = info.tailscale ? $("f-invite").value.trim() : "";
    if (invite && !/^https:\/\/\S+$/.test(invite)) {
      fieldState("invite", "bad", "invite_invalid");
      btn.disabled = false;
      btn.textContent = t.add_submit;
      return;
    }
    fieldState("invite", null);
    try {
      const r = await api("POST", "family", body);
      if (r.status === 422) {
        const errs = r.data.errors || {};
        Object.keys(errs).forEach((k) => {
          if (k) fieldState(k, "bad", errs[k]);
          else $("add-error").textContent = t[errs[k]] || errs[k];
        });
        return;
      }
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      showAdded({ ...r.data, invite });
      loadFamily();
    } catch (e) {
      if (e.message !== "login") $("add-error").textContent = e.message;
    } finally {
      btn.disabled = false;
      btn.textContent = t.add_submit;
    }
  }

  function showAdded(d) {
    closeAdd();
    $("add-open").hidden = true;
    $("add-result").hidden = false;
    $("add-result-title").textContent = fmt(t.added_title, { name: d.name });
    const checks = $("add-result-checks");
    checks.replaceChildren();
    checks.append(fact("ok", t.added));
    $("add-result-send").textContent = fmt(t.send_this, { name: d.name });
    $("add-message").textContent = messageFor(d);
  }

  // ------------------------------------------------------------------ tablet
  let tabletData = null;

  async function loadTablet() {
    $("tablet-error").textContent = "";
    $("tablet-refresh").disabled = true;
    try {
      const r = await api("GET", "tablet");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      tabletData = r.data;
      renderTablet();
    } catch (e) {
      if (e.message !== "login") $("tablet-error").textContent = e.message;
    } finally {
      $("tablet-refresh").disabled = false;
    }
  }

  function renderTablet() {
    const d = tabletData;
    $("tablet-sub").textContent = d.ago === null || d.ago === undefined ? t.tablet_never
      : d.ago < 180 ? fmt(t.tablet_seen, { ago: ago(d.ago) }) : fmt(t.tablet_old, { ago: ago(d.ago) });
    if (document.activeElement !== $("note-input")) $("note-input").value = d.note || "";
    $("note-input").maxLength = d.note_max || 255;
    noteCount();
    $("ring-box").hidden = !info.meet;
    $("ring-help").textContent = fmt(t.ring_help, { min: plural("ring_min", d.ring_minutes || 3) });
    // One button: Ring now, or Stop ringing while it rings.
    const ringing = d.ringing;
    $("ring-state").className = "badge " + (ringing ? "warn" : "");
    $("ring-state").textContent = ringing ? t.ring_is_on : t.ring_is_off;
    $("ring-on").hidden = ringing;
    $("ring-off").hidden = !ringing;
    $("ring-on").disabled = $("ring-off").disabled = false;
    $("pair-show").disabled = !d.link;
    if (!d.link) $("tablet-error").textContent = t.no_link;
  }

  function noteCount() {
    $("note-count").textContent = fmt(t.note_count, { n: $("note-input").value.length, max: $("note-input").maxLength });
  }

  async function saveNote(text) {
    $("note-ok").textContent = "";
    $("tablet-error").textContent = "";
    $("note-save").disabled = $("note-clear").disabled = true;
    try {
      const r = await api("POST", "tablet/note", { note: text });
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      $("note-input").value = r.data.note;
      noteCount();
      $("note-ok").textContent = r.data.note ? t.note_saved : t.note_cleared;
    } catch (e) {
      if (e.message !== "login") $("tablet-error").textContent = e.message;
    } finally {
      $("note-save").disabled = $("note-clear").disabled = false;
    }
  }

  async function ring(on) {
    $("tablet-error").textContent = "";
    $("ring-on").disabled = $("ring-off").disabled = true;
    try {
      const r = await api("POST", "tablet/ring", { on });
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      tabletData.ringing = r.data.ringing;
    } catch (e) {
      if (e.message !== "login") $("tablet-error").textContent = e.message;
    }
    renderTablet();
  }

  function showPairing(show) {
    $("pair-box").hidden = !show;
    $("pair-show").hidden = show;
    if (show) {
      $("pair-link").textContent = tabletData.link;
      $("pair-qr").src = "api/tablet/qr.svg?t=" + Date.now();
    } else {
      $("pair-link").textContent = "";
      $("pair-qr").removeAttribute("src");
    }
  }

  // ------------------------------------------------------------------ settings
  let settingsData = null;

  async function loadSettings() {
    $("settings-error").textContent = "";
    $("settings-ok").textContent = "";
    try {
      const r = await api("GET", "settings");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      settingsData = r.data;
      renderSettings();
    } catch (e) {
      if (e.message !== "login") $("settings-error").textContent = e.message;
    }
  }

  function option(value, text) {
    const o = el("option", "", text);
    o.value = String(value);
    return o;
  }

  function renderSettings() {
    const d = settingsData;
    const v = d.values;
    $("set-name").value = v.senior_name;
    $("set-name").placeholder = d.setup.senior_name || "";
    $("set-name-help").textContent = fmt(t.set_name_help, { setup: d.setup.senior_name || "—" });
    const lang = $("set-lang");
    lang.replaceChildren(option("", fmt(t.set_lang_setup, { lang: LANG_NAMES[d.setup.lang] || d.setup.lang })));
    Object.entries(LANG_NAMES).forEach(([code, name]) => lang.append(option(code, name)));
    lang.value = v.tablet_lang;
    [["call", d.meet, v.show_call], ["photos", d.photos, v.show_photos]].forEach(([k, on, shown]) => {
      $("set-" + k).checked = on && shown;
      $("set-" + k).disabled = !on;
      $("set-" + k + "-off").textContent = on ? "" : t.set_not_setup;
    });
    const size = $("set-note-size");
    size.replaceChildren(...["normal", "large", "larger"].map((s) => option(s, t["size_" + s])));
    size.value = v.note_size;
    $("set-photos-box").hidden = !d.photos;
    [["mode", ["auto", "arrows", "both", "frame"]], ["arrows", ["small", "normal", "large"]], ["transition", ["fade", "slide"]]].forEach(([k, choices]) => {
      const list = $("set-photo-" + k);
      list.replaceChildren(...choices.map((c) => option(c, t["photo_" + k + "_" + c])));
      list.value = v["photo_" + k];
    });
    const wait = $("set-photo-wait");
    wait.replaceChildren(...(d.photo_waits || [5]).map((n) => option(n, plural("ring_min", n))));
    wait.value = String(v.photo_wait);
    $("set-photo-random").checked = v.photo_random;
    renderPhotoMode();
    $("set-ring-box").hidden = !d.meet;
    const ring = $("set-ring");
    ring.replaceChildren();
    for (let n = 1; n <= (d.ring_max || 10); n++) ring.append(option(n, plural("ring_min", n)));
    ring.value = String(d.ring_minutes);
    const answered = $("set-answered");
    answered.replaceChildren(...["everyone", "ringer"].map((s) => option(s, t["answered_" + s])));
    answered.value = v.answered_to;
  }

  // What the chosen way to play the photos does; the long wait is only for the arrows,
  // and the photo frame is always in random order.
  function renderPhotoMode() {
    const mode = $("set-photo-mode").value;
    $("set-photo-mode-help").textContent = t["photo_help_" + mode] +
      (mode === "arrows" || mode === "frame" ? " " + t.photo_help_idle : "");
    $("set-photo-wait-box").hidden = mode !== "arrows";
    $("set-photo-arrows-box").hidden = mode !== "arrows" && mode !== "both";
    $("set-photo-random-box").hidden = mode === "frame";
  }

  async function saveSettings(ev) {
    ev.preventDefault();
    const d = settingsData;
    if (!d) return;
    $("settings-error").textContent = "";
    $("settings-ok").textContent = "";
    const body = {
      senior_name: $("set-name").value, tablet_lang: $("set-lang").value, note_size: $("set-note-size").value
    };
    // A feature that isn't set up keeps its saved choice.
    if (d.meet) body.show_call = $("set-call").checked;
    if (d.photos) {
      body.show_photos = $("set-photos").checked;
      body.photo_mode = $("set-photo-mode").value;
      body.photo_transition = $("set-photo-transition").value;
      body.photo_arrows = $("set-photo-arrows").value;
      body.photo_random = $("set-photo-random").checked;
      body.photo_wait = Number($("set-photo-wait").value);
    }
    if (d.meet) {
      body.ring_minutes = Number($("set-ring").value);
      body.answered_to = $("set-answered").value;
    }
    $("settings-save").disabled = true;
    try {
      const r = await api("POST", "settings", body);
      if (!r.ok) {
        const errs = (r.data && r.data.errors) || {};
        const code = Object.values(errs)[0];
        throw new Error(code ? t[code] || fmt(t.error, { e: code }) : errorText(r.data, r.status));
      }
      settingsData = r.data;
      // The name is in the dashboard's texts too.
      info.senior = r.data.senior;
      t = textsFor(info.lang);
      translate();
      $("brand-sub").textContent = t.admin + (info.senior ? " · " + info.senior : "");
      renderSettings();
      $("settings-ok").textContent = t.settings_saved;
    } catch (e) {
      if (e.message !== "login") $("settings-error").textContent = e.message;
    } finally {
      $("settings-save").disabled = false;
    }
  }

  // ------------------------------------------------------------------ photos
  function size(bytes) {
    if (bytes >= 1e9) return (bytes / 1e9).toFixed(1) + " GB";
    if (bytes >= 1e6) return Math.round(bytes / 1e6) + " MB";
    return Math.max(1, Math.round(bytes / 1e3)) + " kB";
  }

  // Asks the server; returns its answer, or null once the problem is shown.
  async function photoApi(method, path, body) {
    $("photos-error").textContent = "";
    try {
      const r = await api(method, path, body);
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      return r.data;
    } catch (e) {
      if (e.message !== "login") $("photos-error").textContent = e.message;
      return null;
    }
  }

  let grid = null; // photogrid.js, made once

  async function loadPhotos() {
    grid = grid || window.photoGrid($("photos-grid"), {
      fetch: async (n) => {
        const d = await photoApi("GET", "photos?page=" + n);
        if (d) renderPhotos(d);
        return d;
      },
      remove: async (ids) => !!(await photoApi("POST", "photos/delete", { ids })),
      lang: () => info.lang, senior: () => info.senior || "Nonna",
      ago: (at) => ago(Math.max(0, Math.round(Date.now() / 1000 - at)))
    });
    $("photos-refresh").disabled = true;
    await grid.load();
    $("photos-refresh").disabled = false;
  }

  function renderPhotos(d) {
    const sub = [plural("photos_count", d.total) + (d.total ? " \u00b7 " + size(d.bytes || 0) : "")];
    if (d.free !== null && d.free !== undefined) sub.push(fmt(t.photos_free, { size: size(d.free) }));
    $("photos-sub").textContent = sub.join(" \u00b7 ");
    $("send-help").textContent = fmt(t.send_help, { senior: info.senior || "Nonna" });
    $("send-link").textContent = d.send_url || "";
    $("photos-none").hidden = d.total > 0;
  }

  // ------------------------------------------------------------------ start
  async function init() {
    let r = null;
    try { r = await api("GET", "session"); } catch (e) { /* shown below */ }
    info = (r && r.data) || {};
    fillLangMenus();
    const chosen = savedLang();
    setLang(TEXTS[chosen] ? chosen : info.lang);
    $("login-form").addEventListener("submit", submitLogin);
    // A link or a typed address with another #page, while the dashboard is already open.
    window.addEventListener("hashchange", () => {
      const wanted = location.hash.slice(1);
      if (!$("app").hidden && wanted !== page && shown().some(([n]) => n === wanted)) go(wanted);
    });
    $("logout").onclick = async () => { await api("POST", "logout", {}).catch(() => {}); location.reload(); };
    $("status-refresh").onclick = loadStatus;
    $("add-open").onclick = openAdd;
    $("add-cancel").onclick = closeAdd;
    $("add-form").addEventListener("submit", submitAdd);
    $("add-result-close").onclick = () => { $("add-result").hidden = true; $("add-open").hidden = false; };
    $("copy-message").onclick = () => copyText($("add-message"), $("copy-message"));
    $("photo-input").addEventListener("change", photoChosen);
    $("tablet-refresh").onclick = loadTablet;
    $("photos-refresh").onclick = loadPhotos;
    $("send-copy").onclick = () => copyText($("send-link"), $("send-copy"));
    $("note-form").addEventListener("submit", (ev) => { ev.preventDefault(); saveNote($("note-input").value); });
    $("note-clear").onclick = () => saveNote("");
    $("note-input").addEventListener("input", noteCount);
    $("ring-on").onclick = () => ring(true);
    $("ring-off").onclick = () => ring(false);
    $("pair-show").onclick = () => showPairing(true);
    $("pair-hide").onclick = () => showPairing(false);
    $("settings-form").addEventListener("submit", saveSettings);
    $("set-photo-mode").addEventListener("change", renderPhotoMode);
    // A card's menu closes with a click elsewhere, or Escape.
    document.addEventListener("click", (e) => { if (openMenu && !openMenu.menu.parentNode.contains(e.target)) closeMenu(); });
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape" || !openMenu) return;
      openMenu.button.focus();
      closeMenu();
    });
    $("pair-copy").onclick = () => copyText($("pair-link"), $("pair-copy"));
    $("f-name").addEventListener("input", nameTyped);
    $("f-username").addEventListener("input", () => { usernameTouched = true; });
    FIELDS.forEach((n) => $("f-" + n).addEventListener("change", () => check(n)));
    if (info.user) startApp(); else showLogin();
    // Keep the status fresh while it is shown.
    setInterval(() => {
      if ($("app").hidden || document.hidden) return;
      if (page === "status") loadStatus();
      if (page === "tablet") loadTablet();
    }, 30000);
  }

  init();
})();
