// NonnaHub admin dashboard (admin/server.py). Plain JS, no build step, no inline script (strict CSP).
(function () {
  "use strict";

  // A text is a string, or {one, other} for a count (picked by plural(), with Intl.PluralRules).
  const TEXTS = {
    en: {
      language: "Language",
      settings: "Settings", settings_sub: "What the tablet shows. The tablet applies a change within two minutes.",
      set_name: "Name shown on the tablet",
      set_name_help: "In the greeting (“Good morning {senior}!”), in video calls and in this dashboard. Leave empty for the name chosen at setup ({setup}).",
      set_lang: "Tablet language", set_lang_help: "This dashboard's own language is chosen in its Language menu, next to Log out.",
      set_lang_setup: "As at setup ({lang})",
      set_buttons: "Buttons on the tablet", set_buttons_help: "Without the Video call button, the family can still ring the tablet.",
      set_call: "Video call", set_photos: "Photos", set_not_setup: "(not set up on this server)",
      set_note_size: "Size of the family note", size_normal: "Normal", size_large: "Large", size_larger: "Very large",
      set_ring: "Ring duration", set_ring_help: "How long the tablet rings when the family rings it, before it stops and tells the family nobody answered.",
      ring_min: { one: "{n} minute", other: "{n} minutes" },
      ring_restart: "Home Assistant doesn't have this setting yet. On the server, run: ./INSTALL.sh update",
      ring_unknown: "Home Assistant did not answer: the ring duration can't be changed right now.",
      settings_save: "Save", settings_saved: "Saved. The tablet applies it within two minutes.",
      invalid: "This value isn't accepted.",
      admin: "Admin", login_intro: "Log in with an administrator account (the one created during setup).",
      username: "Username", password: "Password", mfa_code: "Two-factor code", login: "Log in", logout: "Log out",
      invalid_auth: "Wrong username or password.", invalid_code: "Wrong two-factor code.",
      mfa_required: "This account uses two-factor authentication: enter the code from your app.",
      not_admin: "This account is not an administrator.",
      throttled: "Too many attempts. Try again in {s} seconds.", login_failed: "Home Assistant could not log you in right now.",
      unreachable: "Home Assistant did not answer. Is the server running? (./INSTALL.sh status)",
      ha_token: "The installer's Home Assistant token was refused. On the server, run: ./INSTALL.sh step homeassistant",
      error: "Something went wrong ({e}).",
      logged_as: "Logged in as {name}", login_ok: "Logged in. Opening the dashboard…",
      status: "Status", family: "Family", refresh: "Refresh",
      photos: "Photos", photos_count: { one: "{n} photo", other: "{n} photos" }, photos_free: "{size} free on the server",
      photos_all: "Photos on the tablet", photos_none: "No photos yet: send the link above to the family.",
      send_title: "How the family sends photos",
      send_help: "Each family member opens this link on their phone and logs in with their own account (the one from their invitation message). Photos appear on {senior}'s tablet within a few minutes.",
      photo_from: "From {name}", photo_delete: "Delete",
      photo_delete_confirm: "Delete this photo from {senior}'s slideshow? This can't be undone.",
      status_sub: "Checked at {time}",
      services_ok: { one: "The service is running", other: "All {n} services are running" },
      services_bad: { one: "{n} service is not answering", other: "{n} services are not answering" },
      svc_hub: "Tablet page", svc_homeassistant: "Home Assistant (alerts, notes, family app)",
      svc_meet: "Video calls (Jitsi)",
      svc_ok: "Running", svc_down: "Not answering", svc_code: "Answered {code}",
      tablet: "Tablet", tablet_seen: "The tablet is on (last seen {ago})",
      tablet_never: "The tablet hasn't checked in since the dashboard last restarted. It checks in every minute while it is on.",
      tablet_old: "The tablet was last seen {ago}: is it on, and connected?",
      ha_version: "Home Assistant {v}",
      ha_token_missing: "The dashboard has no Home Assistant token. On the server, run: ./INSTALL.sh step homeassistant",
      ha_token_refused: "The Home Assistant token was refused. On the server, run: ./INSTALL.sh step homeassistant",
      people_line: { one: "{n} family member, {t} on the tablet's call screen ({p} with a photo)",
        other: "{n} family members, {t} on the tablet's call screen ({p} with a photo)" },
      phones_line: { one: "{n} phone gets the alerts", other: "{n} phones get the alerts" },
      no_phones: "No phone gets the alerts yet: each person turns on notifications in the family app (Settings).",
      note: "Family note: “{n}”", no_note: "No family note on the tablet.", ringing: "The tablet is ringing right now.",
      photos_off: "Photos are turned off.", photos_line: { one: "{n} photo on the tablet", other: "{n} photos on the tablet" },
      ago_s: "{n} s ago", ago_m: "{n} min ago", ago_h: "{n} h ago", ago_d: { one: "{n} day ago", other: "{n} days ago" },
      family_sub: "Who {senior} can call from the tablet, and whose phone gets the alerts.",
      add_person: "Add a family member", add_intro_photos: "Creates their account: calls and alerts on their phone, messages and photos for the tablet.",
      add_intro_ha: "Creates their account: calls and alerts on their phone, messages for the tablet.",
      f_name: "Name (as shown on the tablet)", f_username: "Username",
      f_password: "Initial password", f_password_help: "Suggested: easy to type on a phone. They can change it in the family app.",
      f_invite: "Tailscale invitation link (optional)", f_invite_help: "NonnaHub is only reachable through Tailscale. In the Tailscale admin console, open Machines, then the ⋯ menu of this server > Share…, and paste the link here: it goes into the message to send them.", invite_invalid: "Paste the whole link, starting with https://",
      add_submit: "Create the account", cancel: "Cancel", close: "Close", copy: "Copy", copied: "Copied",
      name_invalid: "Enter a name (40 characters at most, no quotes or braces).",
      username_invalid: "Lower-case letters, digits and . _ - @ only.", username_taken: "Already used.",
      password_invalid: "At least 8 characters, no spaces.",
      ha_failed: "Home Assistant refused to create the account.",
      added_title: "{name} has been added", added_ha: "Account created",
      added_ha_noperson: "Account created, but Home Assistant has no person for it: a call to them alone may ring everyone.",
      send_this: "Send this to {name} (by message, or read it to them):",
      message_ts: "First install the \"Tailscale\" app, then open this link to join NonnaHub's private network: {invite}\n   Keep Tailscale on: the apps below reach NonnaHub through it.\n",
      message_ts_nolink: "First install the \"Tailscale\" app, open the invitation link I am sending you, and keep Tailscale on: the apps below reach NonnaHub through it.\n",
      message: "Hello {name}! Here is how to help {senior} with NonnaHub.\n{tailscale}1. Install the \"Home Assistant\" app. Server: {care}\n   Username: {username}   Password: {password}\n   Allow notifications: that is how you get {senior}'s alerts and calls.\n{fam}To change your password: {family}, Settings.",
      message_family: "2. Open {family} on your phone, log in with the same username and password, and add the page to your home screen. In it: call {senior}, change the message on the tablet{photos}. In Settings, turn on notifications.\n", message_photos: ", send photos",
      password_message: "Hello {name}! Your NonnaHub password has changed.\nUsername: {username}   Password: {password}\nLog in again on {family}. The Home Assistant app stays logged in.",
      nobody: "Nobody yet: add the first family member.",
      preview_title: "The tablet's call screen",
      preview_help: "When {senior} presses Video call, the tablet shows these tiles. Calling one person alerts only their phones.",
      preview_none: "Nobody can be called on their own: the Video call button calls the whole family straight away.",
      everyone: "Everyone",
      admin_badge: "Administrator",
      no_phone: "No phone yet: until they turn on notifications in the family app, a call to them alerts everyone.",
      you: "You", waiting: "Hasn't logged in to NonnaHub since it has its own accounts. Until then their password is still Home Assistant's: ask them to log in once, or give them a new password.",
      app_phones: { one: "{n} phone with the family app's notifications", other: "{n} phones with the family app's notifications" },
      ha_silent: "Home Assistant doesn't answer: its phones aren't shown, and people can't be added, renamed or removed right now.",
      self_help: "To change your own password, use the family app ({family}, Settings). Only another administrator can remove you or change your role.",
      role_give: "Make administrator", role_take: "No longer administrator",
      role_give_title: "Make {name} an administrator?", role_give_help: "They will be able to use this dashboard: add and remove people, give new passwords, see the tablet's start link. Several administrators are a good idea: one can help another who is locked out.",
      role_take_title: "Remove {name}'s administrator role?", role_take_help: "They keep their account and the family app, but can no longer open this dashboard. If they are also an administrator in Home Assistant, that doesn't change.",
      role_given: "{name} is now an administrator.", role_taken: "{name} is no longer an administrator.",
      refused_self: "Another administrator must do this for you.", refused_last_admin: "There must always be an administrator.",
      refused_ha_owner: "This account owns Home Assistant, which NonnaHub still needs: it can't be removed for now.",
      on_tablet: "Can be called from the tablet", on_tablet_title: "{senior} can call this person on their own, from the tablet's call screen",
      add_photo: "Add a photo", change_photo: "Change photo", uploading: "Sending…",
      photo_failed: "The photo could not be saved ({e}).", photo_type: "Use a JPEG or PNG picture.",
      loose_title: "Other phones", loose_help: "They get every alert and the calls to everyone. To call one of them on their own, log in to the Home Assistant app on it with that person's account.",
      tablet_sub: "What {senior}'s tablet shows, and how to set up a tablet.",
      note_title: "Family note", note_help: "Shown at the top of the tablet's home screen, within a minute.",
      note_label: "Note", note_save: "Show on the tablet", note_clear: "Remove the note",
      note_saved: "Saved: the tablet shows it within a minute.", note_cleared: "Removed: the tablet stops showing it within a minute.",
      note_count: "{n} / {max} characters", note_long: "The note is too long (255 characters at most).",
      ring_title: "Ring the tablet", ring_help: "The tablet rings with a big Answer button, for up to {min}. When {senior} answers, the whole family is told to join the video call.",
      ring_on: "Ring now", ring_off: "Stop ringing", ring_is_on: "Ringing now", ring_is_off: "Not ringing",
      pair_title: "Set up a tablet", pair_help: "For a new tablet, or one that was reset.",
      pair_show: "Show the start link and QR code", pair_hide: "Hide",
      pair_steps: "On the tablet, scan this QR code with the camera, or enter the link as Fully Kiosk's start page (Start URL). Opening it once is enough.",
      pair_secret: "This link lets anyone use the tablet page (send alerts, see the note and photos): only put it on {senior}'s tablet.",
      no_link: "No start link: the dashboard does not know the hub address or the tablet key. On the server, run: ./INSTALL.sh update",
      test_phone: "Send a test", test_sent: "Sent: check the phone.", phone_unknown: "Home Assistant could not reach this phone (is the app still logged in?).",
      move_up: "Move up", move_down: "Move down", more: "More", remove: "Remove", new_password: "New password",
      rename: "Rename", rename_title: "Rename {name}", rename_save: "Save the name",
      rename_help: "The name {senior} sees on the tablet. The username stays the same.",
      renamed: "Renamed: {name}.",
      remove_title: "Remove {name}?", remove_help: "Their account is deleted, in Home Assistant too, and their phones stop getting alerts. {senior} can no longer call them. The photos they sent stay on the tablet.",
      remove_confirm: "Remove {name}", removed: "{name} has been removed.",
      password_title: "New password for {name}", password_help: "Replaces their password, in Home Assistant too. They must log in to the family app again; phones in the Home Assistant app stay logged in.",
      password_set: "Set this password", password_done: "New password set for {name}",
    },
    fr: {
      language: "Langue",
      settings: "Réglages", settings_sub: "Ce que montre la tablette. La tablette s'actualise automatiquement toutes les 2 minutes.",
      set_name: "Nom affiché sur la tablette",
      set_name_help: "S'affiche dans le message d'accueil (« Bonjour {senior} ! »), dans les appels vidéo et dans ce tableau de bord. \nLaissez vide pour le nom choisi lors de l'installation ({setup}).",
      set_lang: "Langue de la tablette", set_lang_help: "La langue du tableau de bord se choisit dans le menu Langue en bas à gauche de l'écran.",
      set_lang_setup: "Langue d'installation ({lang})",
      set_buttons: "Boutons de la tablette", set_buttons_help: "Sans le bouton Appel vidéo, la famille peut toujours faire sonner la tablette depuis Home Assistant.",
      set_call: "Appel vidéo", set_photos: "Photos", set_not_setup: "(non installé sur ce serveur)",
      set_note_size: "Taille du message de la famille", size_normal: "Normale", size_large: "Grande", size_larger: "Très grande",
      set_ring: "Durée de la sonnerie", set_ring_help: "Le temps pendant lequel la tablette sonne quand la famille la fait sonner. Passé ce délai la sonnerie s'arrête et la famille est prévenue que personne n'a répondu.",
      ring_min: { one: "{n} minute", other: "{n} minutes" },
      ring_restart: "Home Assistant n'a pas encore ce réglage. Sur le serveur, lancez : ./INSTALL.sh update",
      ring_unknown: "Home Assistant n'a pas répondu : la durée de la sonnerie ne peut pas être modifiée pour l'instant.",
      settings_save: "Enregistrer", settings_saved: "Enregistré. La tablette l'applique d'ici deux minutes.",
      invalid: "Cette valeur n'est pas acceptée.",
      admin: "Administration", login_intro: "Connectez-vous avec un compte administrateur (celui créé pendant l'installation).",
      username: "Nom d'utilisateur", password: "Mot de passe", mfa_code: "Code à deux facteurs", login: "Se connecter", logout: "Se déconnecter",
      invalid_auth: "Nom d'utilisateur ou mot de passe incorrect.", invalid_code: "Code à deux facteurs incorrect.",
      mfa_required: "Ce compte utilise l'authentification à deux facteurs : saisissez le code de votre application.",
      not_admin: "Ce compte n'est pas administrateur.",
      throttled: "Trop de tentatives. Réessayez dans {s} secondes.", login_failed: "Home Assistant ne peut pas vous connecter pour le moment.",
      unreachable: "Home Assistant n'a pas répondu. Le serveur tourne-t-il ? (./INSTALL.sh status)",
      ha_token: "Le jeton Home Assistant de l'installateur a été refusé. Sur le serveur, lancez : ./INSTALL.sh step homeassistant",
      error: "Un problème est survenu ({e}).",
      logged_as: "Connecté : {name}", login_ok: "Connecté. Ouverture du tableau de bord…",
      status: "État", family: "Famille", refresh: "Actualiser",
      photos: "Photos", photos_count: { one: "{n} photo", other: "{n} photos" }, photos_free: "{size} libres sur le serveur",
      photos_all: "Photos disponibles", photos_none: "Pas encore de photos : utilisez le lien ci-dessus pour en ajouter.",
      send_title: "Comment envoyer des photos",
      send_help: "Chaque membre de la famille ouvre ce lien sur son téléphone et se connecte avec son propre compte. Les photos apparaissent sur la tablette de {senior} en quelques minutes.",
      photo_from: "De {name}", photo_delete: "Supprimer",
      photo_delete_confirm: "Supprimer cette photo du diaporama de {senior} ? C'est définitif.",
      status_sub: "Vérifié à {time}",
      services_ok: { one: "Le service fonctionne", other: "Les {n} services fonctionnent" },
      services_bad: { one: "{n} service ne répond pas", other: "{n} services ne répondent pas" },
      svc_hub: "Page de la tablette", svc_homeassistant: "Home Assistant (alertes, mot, appli de la famille)",
      svc_meet: "Appels vidéo (Jitsi)",
      svc_ok: "En marche", svc_down: "Ne répond pas", svc_code: "Réponse {code}",
      tablet: "Tablette", tablet_seen: "La tablette est en marche (vue {ago})",
      tablet_never: "La tablette ne s'est pas signalée depuis le dernier redémarrage du tableau de bord. Allumée, elle se signale chaque minute.",
      tablet_old: "Tablette vue pour la dernière fois {ago} : est-elle allumée et connectée ?",
      ha_version: "Home Assistant {v}",
      ha_token_missing: "Le tableau de bord n'a pas de jeton Home Assistant. Sur le serveur, lancez : ./INSTALL.sh step homeassistant",
      ha_token_refused: "Le jeton Home Assistant a été refusé. Sur le serveur, lancez : ./INSTALL.sh step homeassistant",
      people_line: { one: "{n} membre de la famille, {t} sur l'écran d'appel de la tablette ({p} avec une photo)",
        other: "{n} membres de la famille, {t} sur l'écran d'appel de la tablette ({p} avec une photo)" },
      phones_line: { one: "{n} téléphone reçoit les alertes", other: "{n} téléphones reçoivent les alertes" },
      no_phones: "Aucun téléphone ne reçoit encore les alertes : chacun active les notifications dans l'appli de la famille (Réglages).",
      note: "Message de la famille : « {n} »", no_note: "Pas de message sur la tablette.", ringing: "La tablette sonne en ce moment.",
      photos_off: "Les photos sont désactivées.", photos_line: { one: "{n} photo sur la tablette", other: "{n} photos sur la tablette" },
      ago_s: "il y a {n} s", ago_m: "il y a {n} min", ago_h: "il y a {n} h", ago_d: { one: "il y a {n} jour", other: "il y a {n} jours" },
      family_sub: "Qui {senior} peut appeler depuis la tablette, et quels téléphones reçoivent les alertes.",
      add_person: "Ajouter un utilisateur", add_intro_photos: "Crée son compte : appels et alertes sur son téléphone, messages et photos pour la tablette.",
      add_intro_ha: "Crée son compte : appels et alertes sur son téléphone, messages pour la tablette.",
      f_name: "Prénom (affiché sur la tablette)", f_username: "Nom d'utilisateur",
      f_password: "Mot de passe initial", f_password_help: "Proposé : facile à taper sur un téléphone. Il pourra être changé dans l'appli de la famille.",
      f_invite: "Lien d'invitation Tailscale (facultatif)", f_invite_help: "NonnaHub n'est joignable que par Tailscale. Dans la console d'administration Tailscale, ouvrez Machines, puis le menu ⋯ de ce serveur > Share…, et collez le lien ici : il est ajouté au message à lui envoyer.", invite_invalid: "Collez le lien entier, qui commence par https://",
      add_submit: "Créer le compte", cancel: "Annuler", close: "Fermer", copy: "Copier", copied: "Copié",
      name_invalid: "Saisissez un prénom (40 caractères au plus, sans guillemets ni accolades).",
      username_invalid: "Minuscules, chiffres et . _ - @ uniquement.", username_taken: "Déjà utilisé.",
      password_invalid: "Au moins 8 caractères, sans espace.",
      ha_failed: "Home Assistant a refusé de créer le compte.",
      added_title: "{name} fait maintenant partie de la famille", added_ha: "Compte créé",
      added_ha_noperson: "Compte créé, mais Home Assistant n'a pas de personne pour ce compte : l'appeler peut faire sonner tout le monde.",
      send_this: "Envoyez ceci à {name} (par message, ou lisez-le-lui) :",
      message_ts: "Installez d'abord l'application « Tailscale », puis ouvrez ce lien pour rejoindre le réseau privé de NonnaHub : {invite}\n   Laissez Tailscale activé : les applications ci-dessous passent par lui pour joindre NonnaHub.\n",
      message_ts_nolink: "Installez d'abord l'application « Tailscale », ouvrez le lien d'invitation que je vous envoie, et laissez Tailscale activé : les applications ci-dessous passent par lui pour joindre NonnaHub.\n",
      message: "Bonjour {name} ! Voici comment aider {senior} avec NonnaHub.\n{tailscale}1. Installez l'application « Home Assistant ». Serveur : {care}\n   Nom d'utilisateur : {username}   Mot de passe : {password}\n   Autorisez les notifications : c'est ainsi que vous recevez les alertes et appels de {senior}.\n{fam}Pour changer votre mot de passe : {family}, Réglages.",
      message_family: "2. Ouvrez {family} sur votre téléphone, connectez-vous avec le même nom d'utilisateur et mot de passe, et ajoutez la page à l'écran d'accueil. Vous pourrez y appeler {senior}, changer le message de la tablette{photos}. Dans les Réglages, activez les notifications.\n", message_photos: ", envoyer des photos",
      password_message: "Bonjour {name} ! Votre mot de passe NonnaHub a changé.\nNom d'utilisateur : {username}   Mot de passe : {password}\nReconnectez-vous sur {family}. L'appli Home Assistant reste connectée.",
      nobody: "Personne pour l'instant : ajoutez le premier membre de la famille.",
      preview_title: "Ecran d'appel de la tablette",
      preview_help: "Quand {senior} appuie sur Appel vidéo, la tablette montre ces vignettes. \nAppeler une personne ne fait sonner que son téléphone.",
      preview_none: "Personne n'est joignable seul : le bouton Appel vidéo appelle directement toute la famille.",
      everyone: "Toute la famille",
      admin_badge: "Administrateur",
      no_phone: "Pas encore de téléphone : tant que la personne n'a pas activé les notifications dans l'appli de la famille, l'appeler lance un appel à toute la famille.",
      you: "Vous", waiting: "Aucune connexion à NonnaHub depuis qu'il a ses propres comptes. D'ici là, son mot de passe reste celui de Home Assistant : demandez-lui de se connecter une fois, ou donnez-lui un nouveau mot de passe.",
      app_phones: { one: "{n} téléphone avec les notifications de l'appli de la famille", other: "{n} téléphones avec les notifications de l'appli de la famille" },
      ha_silent: "Home Assistant ne répond pas : ses téléphones ne sont pas affichés, et on ne peut pas ajouter, renommer ou retirer quelqu'un pour l'instant.",
      self_help: "Pour changer votre propre mot de passe, utilisez l'appli de la famille ({family}, Réglages). Seul un autre administrateur peut vous retirer ou changer votre rôle.",
      role_give: "Nommer administrateur", role_take: "Retirer le rôle d'administrateur",
      role_give_title: "Nommer {name} administrateur ?", role_give_help: "Cette personne pourra utiliser ce tableau de bord : ajouter et retirer des personnes, donner de nouveaux mots de passe, voir le lien de démarrage de la tablette. Avoir plusieurs administrateurs est utile : l'un peut aider l'autre s'il ne peut plus se connecter.",
      role_take_title: "Retirer le rôle d'administrateur à {name} ?", role_take_help: "Cette personne garde son compte et l'appli de la famille, mais ne peut plus ouvrir ce tableau de bord. Si elle est aussi administratrice dans Home Assistant, cela n'y change rien.",
      role_given: "{name} fait maintenant partie des administrateurs.", role_taken: "{name} ne fait plus partie des administrateurs.",
      refused_self: "Un autre administrateur doit le faire pour vous.", refused_last_admin: "Il faut toujours un administrateur.",
      refused_ha_owner: "Ce compte est propriétaire de Home Assistant, dont NonnaHub a encore besoin : il ne peut pas être retiré pour l'instant.",
      on_tablet: "Joignable depuis la tablette", on_tablet_title: "{senior} peut appeler cette personne seule, depuis l'écran d'appel de la tablette",
      add_photo: "Ajouter une photo", change_photo: "Changer la photo", uploading: "Envoi…",
      photo_failed: "La photo n'a pas pu être enregistrée ({e}).", photo_type: "Utilisez une image JPEG ou PNG.",
      loose_title: "Autres téléphones", loose_help: "Ils reçoivent toutes les alertes et les appels à toute la famille. Pour appeler l'un d'eux seul, connectez-y l'appli Home Assistant avec le compte de la personne.",
      tablet_sub: "Ce que montre la tablette de {senior}, et comment installer une tablette.",
      note_title: "Message de la famille", note_help: "Affiché en haut de l'écran d'accueil de la tablette.",
      note_label: "Message", note_save: "Afficher sur la tablette", note_clear: "Retirer le mot",
      note_saved: "Enregistré : la tablette l'affichera d'ici une minute.", note_cleared: "Retiré : la tablette ne l'affichera plus d'ici une minute.",
      note_count: "{n} / {max} caractères", note_long: "Le mot est trop long (255 caractères au plus).",
      ring_title: "Faire sonner la tablette", ring_help: "La tablette sonne avec un grand bouton Répondre, pendant {min} au plus. \nQuand {senior} répond, toute la famille est prévenue par une notification Home Assistant pour rejoindre l'appel.",
      ring_on: "Sonner maintenant", ring_off: "Arrêter la sonnerie", ring_is_on: "Sonne en ce moment", ring_is_off: "Ne sonne pas",
      pair_title: "Installer une tablette", pair_help: "Pour une nouvelle tablette, ou une tablette réinitialisée.",
      pair_show: "Afficher le lien de démarrage et le QR code", pair_hide: "Masquer",
      pair_steps: "Sur la tablette, scannez ce QR code avec l'appareil photo, ou saisissez le lien comme page de démarrage de Fully Kiosk (Start URL). \nCe lien d'activation n'est à utiliser qu'une seule fois.",
      pair_secret: "Ce lien permet à n'importe qui d'utiliser la page de la tablette (envoyer des alertes, voir le message de la famille et les photos) : ne le mettez que sur la tablette de {senior}.",
      no_link: "Pas de lien de démarrage : le tableau de bord ne connaît pas l'adresse du hub ou la clé de la tablette. Sur le serveur, lancez : ./INSTALL.sh update",
      test_phone: "Envoyer un test", test_sent: "Envoyé : regardez le téléphone.", phone_unknown: "Home Assistant n'a pas pu joindre ce téléphone (l'appli est-elle toujours connectée ?).",
      move_up: "Monter", move_down: "Descendre", more: "Plus", remove: "Retirer", new_password: "Nouveau mot de passe",
      rename: "Renommer", rename_title: "Renommer {name}", rename_save: "Enregistrer le nom",
      rename_help: "Le nom que {senior} voit sur la tablette. Le nom d'utilisateur ne change pas.",
      renamed: "Nouveau nom : {name}.",
      remove_title: "Retirer {name} ?", remove_help: "Son compte est supprimé, dans Home Assistant aussi, et ses téléphones ne reçoivent plus les alertes. {senior} ne peut plus l'appeler. Les photos envoyées restent sur la tablette.",
      remove_confirm: "Retirer {name}", removed: "{name} ne fait plus partie de la famille.",
      password_title: "Nouveau mot de passe pour {name}", password_help: "Remplace son mot de passe, dans Home Assistant aussi. Il faudra se reconnecter à l'appli de la famille ; les téléphones de l'appli Home Assistant restent connectés.",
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
    const code = (data && data.error) || "HTTP " + status;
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
        username: $("lg-user").value, password: $("lg-pass").value, code: $("lg-code").value
      });
      if (r.ok) {
        // Say it worked, then open the dashboard (the login box is replaced, not left above it).
        info.user = r.data.user;
        $("lg-pass").value = "";
        $("lg-code").value = "";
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
      if (r.data.error === "mfa_required") {
        $("lg-code-wrap").hidden = false;
        $("lg-code").focus();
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

    const h = s.ha || {};
    if (h.token === "missing") facts.append(fact("bad", t.ha_token_missing));
    else if (h.token === "refused") facts.append(fact("bad", t.ha_token_refused));
    else {
      if (h.version) facts.append(fact("ok", fmt(t.ha_version, { v: h.version })));
      if (h.people !== undefined) {
        facts.append(h.phones ? fact("ok", plural("phones_line", h.phones)) : h.app_phones ? fact("ok", plural("app_phones", h.app_phones)) : fact("bad", t.no_phones));
        facts.append(fact(h.on_tablet ? "ok" : "warn",
          plural("people_line", h.people, { t: h.on_tablet, p: h.with_photo })));
      }
      if (h.ringing === "on") facts.append(fact("warn", t.ringing));
      const note = (h.note || "").trim();
      facts.append(note && note !== "unknown" && note !== "unavailable"
        ? fact("ok", fmt(t.note, { n: note })) : fact("warn", t.no_note));
      if (h.error) facts.append(fact("bad", t.unreachable));
    }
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

  // One card per person: who they are, their phones and photo account, then what can be done:
  // photo, on the tablet or not, the order on the tablet (only for people on it), and behind
  // "More" the rarer, riskier actions (new password, remove).
  function renderFamily() {
    const ul = $("people");
    ul.replaceChildren();
    const people = familyData.people || [];
    if (!familyData.ha) ul.append(el("li", "warnline", t.ha_silent));
    if (!people.length) ul.append(el("li", "muted", t.nobody));
    people.forEach((p, i) => {
      const li = el("li", "person" + (p.on_tablet ? "" : " off"));
      const main = el("div", "pmain");
      const title = el("div", "ptitle");
      title.append(el("strong", "", p.name));
      if (p.admin) title.append(el("span", "badge", t.admin_badge));
      if (p.you) title.append(el("span", "badge", t.you));
      main.append(title);
      // The login name, unless it only repeats the name (e.g. both "sam").
      if (p.username && p.username.toLowerCase() !== p.name.toLowerCase()) main.append(el("div", "pmeta", p.username));
      if (p.app_phones) main.append(el("p", "okline", plural("app_phones", p.app_phones)));
      if (p.phones.length) main.append(phoneList(p.phones));
      else if (!p.app_phones && familyData.ha) main.append(el("p", "warnline", t.no_phone));
      if (p.login === "waiting") main.append(el("p", "warnline", t.waiting));

      const actions = el("div", "pactions");
      const photoBtn = smallButton(p.photo ? t.change_photo : t.add_photo, () => {
        photoTarget = { id: p.id, button: photoBtn };
        $("photo-input").value = "";
        $("photo-input").click();
      });
      actions.append(photoBtn);
      {
        const lab = el("label", "switch");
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
        actions.append(lab);
        if (p.on_tablet) actions.append(orderButtons(people, i));
      }
      li.append(face(p, "avatar"), main, actions);

      const box = el("div", "actbox");
      box.hidden = true;
      {
        // Rename for everyone; the rest for others only, so there is always an administrator left.
        const row = el("div", "more-row");
        row.hidden = true;
        row.append(smallButton(t.rename, () => openRename(p, box)));
        if (p.you) {
          row.append(el("p", "muted", fmt(t.self_help, { family: familyLink() })));
        } else {
          row.append(smallButton(t.new_password, () => openPassword(p, box)),
            smallButton(p.admin ? t.role_take : t.role_give, () => openRole(p, box)));
          if (!p.ha_owner) {
            const rm = smallButton(t.remove, () => openRemove(p, box));
            rm.className = "btn danger small";
            row.append(rm);
          }
        }
        const more = smallButton(t.more + " ▾", () => {
          row.hidden = !row.hidden;
          more.setAttribute("aria-expanded", String(!row.hidden));
          if (row.hidden) box.hidden = true;
        });
        more.setAttribute("aria-expanded", "false");
        actions.append(more);
        li.append(row);
      }
      li.append(box);
      ul.append(li);
    });
    renderPreview();

    const loose = $("loose");
    loose.replaceChildren();
    if ((familyData.loose_phones || []).length) {
      loose.append(el("h2", "", t.loose_title), el("p", "muted", t.loose_help));
      loose.append(phoneList(familyData.loose_phones));
    }
  }

  function smallButton(text, onclick) {
    const b = el("button", "btn ghost small", text);
    b.type = "button";
    b.onclick = onclick;
    return b;
  }

  // Each phone with a "Send a test" button (a notification to that phone only).
  function phoneList(phones) {
    const ul = el("ul", "phonelist");
    phones.forEach((ph) => {
      const li = el("li");
      const note = el("span", "note");
      const b = smallButton(t.test_phone, async () => {
        b.disabled = true;
        note.className = "note muted";
        note.textContent = t.uploading;
        try {
          const r = await api("POST", "family/phone-test", { entity: ph.entity, lang: info.lang });
          note.className = "note " + (r.ok ? "okline" : "warnline");
          note.textContent = r.ok ? t.test_sent : errorText(r.data, r.status);
        } catch (e) {
          note.textContent = e.message === "login" ? "" : e.message;
        } finally {
          b.disabled = false;
        }
      });
      li.append(icon("phone"), el("span", "", ph.name), b, note);
      ul.append(li);
    });
    return ul;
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
      name: d.name.split(/\s+/)[0], senior: d.senior, care: d.care || "", username: d.username,
      password: d.password, family: familyLink()
    };
    vals.photos = d.send ? t.message_photos : "";
    vals.fam = fmt(t.message_family, vals);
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
    const btn = target.button;
    const label = btn.textContent;
    btn.disabled = true;
    btn.textContent = t.uploading;
    $("family-error").textContent = "";
    try {
      const blob = await cropToSquare(file);
      const r = await api("PUT", "family/" + encodeURIComponent(target.id) + "/photo", undefined, blob);
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      await loadFamily();
    } catch (e) {
      if (e.message !== "login") {
        $("family-error").textContent = fmt(t.photo_failed, { e: t[e.message] || e.message });
        btn.textContent = label;
        btn.disabled = false;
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
    $("add-intro").textContent = info.photos ? t.add_intro_photos : t.add_intro_ha;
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
    checks.append(fact(d.person ? "ok" : "warn", d.person ? t.added_ha : t.added_ha_noperson));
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
    const ringing = d.ringing === "on";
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
    $("set-ring-box").hidden = !d.meet;
    const ring = $("set-ring");
    ring.replaceChildren();
    for (let n = 1; n <= (d.ring_max || 10); n++) ring.append(option(n, plural("ring_min", n)));
    ring.value = String(d.ring_minutes || 3);
    ring.disabled = d.ring_minutes === null;
    $("set-ring-note").textContent = d.meet && d.ring_minutes === null ? t.ring_unknown : "";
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
    if (d.photos) body.show_photos = $("set-photos").checked;
    if (d.meet && d.ring_minutes !== null) body.ring_minutes = Number($("set-ring").value);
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

  async function loadPhotos() {
    $("photos-error").textContent = "";
    $("photos-refresh").disabled = true;
    try {
      const r = await api("GET", "photos");
      if (!r.ok) throw new Error(errorText(r.data, r.status));
      renderPhotos(r.data);
    } catch (e) {
      if (e.message !== "login") $("photos-error").textContent = e.message;
    } finally {
      $("photos-refresh").disabled = false;
    }
  }

  function renderPhotos(d) {
    const list = d.photos || [];
    const sub = [plural("photos_count", list.length) + (list.length ? " \u00b7 " + size(d.bytes || 0) : "")];
    if (d.free !== null && d.free !== undefined) sub.push(fmt(t.photos_free, { size: size(d.free) }));
    $("photos-sub").textContent = sub.join(" \u00b7 ");
    $("send-help").textContent = fmt(t.send_help, { senior: info.senior || "Nonna" });
    $("send-link").textContent = d.send_url || "";
    $("photos-none").hidden = list.length > 0;
    const grid = $("photos-grid");
    grid.replaceChildren();
    list.forEach((p) => {
      const li = el("li");
      const img = el("img");
      img.alt = "";
      img.loading = "lazy";
      img.src = "api/photos/" + encodeURIComponent(p.id) + "/thumb";
      const meta = el("div", "meta");
      meta.append(el("strong", null, p.name ? fmt(t.photo_from, { name: p.name }) : "\u2014"),
        el("span", "muted", ago(Math.max(0, Math.round(Date.now() / 1000 - p.at)))));
      const b = el("button", "btn danger small", t.photo_delete);
      b.type = "button";
      b.onclick = async () => {
        if (!confirm(fmt(t.photo_delete_confirm, { senior: info.senior || "Nonna" }))) return;
        b.disabled = true;
        const res = await api("POST", "photos/" + encodeURIComponent(p.id) + "/delete", {}).catch(() => null);
        if (res && res.ok) loadPhotos();
        else {
          b.disabled = false;
          $("photos-error").textContent = res ? errorText(res.data, res.status) : fmt(t.error, { e: "network" });
        }
      };
      meta.append(b);
      li.append(img, meta);
      grid.append(li);
    });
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
