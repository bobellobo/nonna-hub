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
      set_buttons: "Buttons on the tablet", set_buttons_help: "Emergency is always there. Without the Video call button, the family can still ring the tablet.",
      set_call: "Video call", set_photos: "Photos", set_not_setup: "(not set up on this server)",
      set_note_size: "Size of the family note", size_normal: "Normal", size_large: "Large", size_larger: "Very large",
      set_ring: "Ring duration", set_ring_help: "How long the tablet rings when the family rings it, before it stops and tells the family nobody answered.",
      ring_min: { one: "{n} minute", other: "{n} minutes" },
      ring_restart: "Home Assistant doesn't have this setting yet. On the server, run: ./INSTALL.sh update",
      ring_unknown: "Home Assistant did not answer: the ring duration can't be changed right now.",
      settings_save: "Save", settings_saved: "Saved. The tablet applies it within two minutes.",
      invalid: "This value isn't accepted.",
      admin: "Admin", login_intro: "Log in with a Home Assistant administrator account (the one created during setup).",
      username: "Username", password: "Password", mfa_code: "Two-factor code", login: "Log in", logout: "Log out",
      invalid_auth: "Wrong username or password.", invalid_code: "Wrong two-factor code.",
      mfa_required: "This account uses two-factor authentication: enter the code from your app.",
      not_admin: "This account is not a Home Assistant administrator.",
      throttled: "Too many attempts. Try again in {s} seconds.", login_failed: "Home Assistant could not log you in right now.",
      unreachable: "Home Assistant or Immich did not answer. Is the server running? (./INSTALL.sh status)",
      ha_token: "The installer's Home Assistant token was refused. On the server, run: ./INSTALL.sh step homeassistant",
      error: "Something went wrong ({e}).",
      logged_as: "Logged in as {name}", login_ok: "Logged in. Opening the dashboard…",
      status: "Status", family: "Family", refresh: "Refresh",
      status_sub: "Checked at {time}",
      services_ok: { one: "The service is running", other: "All {n} services are running" },
      services_bad: { one: "{n} service is not answering", other: "{n} services are not answering" },
      svc_hub: "Tablet page", svc_homeassistant: "Home Assistant (alerts, notes, family app)",
      svc_photos: "Immich (family photos)", svc_slideshow: "Slideshow", svc_meet: "Video calls (Jitsi)",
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
      no_phones: "No phone gets the alerts yet: family members must log in to the Home Assistant app.",
      note: "Family note: “{n}”", no_note: "No family note on the tablet.", ringing: "The tablet is ringing right now.",
      photos_line: { one: "{n} photo in the tablet album", other: "{n} photos in the tablet album" },
      photos_unreachable: "Immich did not answer: the photos can't be counted right now.",
      photos_off: "Photos are turned off.",
      photos_key_missing: "The dashboard has no Immich key. On the server, run: ./INSTALL.sh step photos",
      photos_key_refused: "The Immich key was refused. On the server, run: ./INSTALL.sh step photos",
      ago_s: "{n} s ago", ago_m: "{n} min ago", ago_h: "{n} h ago", ago_d: { one: "{n} day ago", other: "{n} days ago" },
      family_sub: "Who {senior} can call from the tablet, and whose phone gets the alerts.",
      add_person: "Add a family member", add_intro_photos: "Creates their Home Assistant account (alerts and calls on their phone) and their Immich account (photos), and gives them the tablet album.",
      add_intro_ha: "Creates their Home Assistant account (alerts and calls on their phone).",
      f_name: "Name (as shown on the tablet)", f_username: "Home Assistant username", f_email: "Email (Immich login)",
      f_password: "Initial password (both apps)", f_password_help: "Suggested: easy to type on a phone. They can change it in each app.",
      f_invite: "Tailscale invitation link (optional)", f_invite_help: "NonnaHub is only reachable through Tailscale. In the Tailscale admin console, open Machines, then the ⋯ menu of this server > Share…, and paste the link here: it goes into the message to send them.", invite_invalid: "Paste the whole link, starting with https://",
      add_submit: "Create the accounts", cancel: "Cancel", close: "Close", copy: "Copy", copied: "Copied",
      name_invalid: "Enter a name (40 characters at most, no quotes or braces).",
      username_invalid: "Lower-case letters, digits and . _ - @ only.", username_taken: "Already used in Home Assistant.",
      email_invalid: "Not a valid email address.", email_taken: "Already used in Immich.",
      password_invalid: "At least 8 characters, no spaces.", photos_down: "Immich did not answer: try again in a moment.",
      ha_failed: "Home Assistant refused to create the account.",
      added_title: "{name} has been added", added_ha: "Home Assistant account and person created",
      added_ha_noperson: "Home Assistant account created (but not the person: add one in Home Assistant > Settings > People)",
      added_immich: "Immich account created, with the tablet album", added_immich_failed: "Immich account NOT created ({d})",
      send_this: "Send this to {name} (by message, or read it to them):",
      message_ts: "First install the \"Tailscale\" app, then open this link to join NonnaHub's private network: {invite}\n   Keep Tailscale on: the apps below reach NonnaHub through it.\n",
      message_ts_nolink: "First install the \"Tailscale\" app, open the invitation link I am sending you, and keep Tailscale on: the apps below reach NonnaHub through it.\n",
      message: "Hello {name}! Here is how to help {senior} with NonnaHub.\n{tailscale}1. Install the \"Home Assistant\" app. Server: {care}\n   Username: {username}   Password: {password}\n   Allow notifications: that is how you get {senior}'s alerts and calls.\n{photos}You can change your password in each app (your profile).",
      message_photos: "2. Install the \"Immich\" app. Server: {photos}\n   Email: {email}   Password: {password}\n   Add photos to the album \"{album}\": they appear on {senior}'s tablet.\n",
      password_message: "Hello {name}! Your NonnaHub password has changed.\nHome Assistant app ({care}): username {username}, password {password}\n{photos}A phone that is already logged in stays logged in.",
      password_message_photos: "Immich app ({photos}): email {email}, same password\n",
      nobody: "Nobody yet: add the first family member.",
      preview_title: "The tablet's call screen",
      preview_help: "When {senior} presses Video call, the tablet shows these tiles. Calling one person alerts only their phones; everyone still gets the emergency alerts.",
      preview_none: "Nobody can be called on their own: the Video call button calls the whole family straight away.",
      everyone: "Everyone",
      owner: "Owner", admin_badge: "Administrator", no_account: "No login, so they can't be called from the tablet.",
      no_phone: "No phone yet: until they log in to the Home Assistant app, a call to them alerts everyone.",
      on_tablet: "Can be called from the tablet", on_tablet_title: "{senior} can call this person on their own, from the tablet's call screen",
      add_photo: "Add a photo", change_photo: "Change photo", uploading: "Sending…",
      photo_failed: "The photo could not be saved ({e}).", photo_type: "Use a JPEG or PNG picture.",
      loose_title: "Other phones", loose_help: "They get every alert and the calls to everyone. To call one of them on their own, log in to the Home Assistant app on it with that person's account.",
      immich_title: "Photo accounts linked to nobody", immich_help: "Immich accounts that match no one above (for example renamed in Immich or Home Assistant). Link each one to its person.", immich_down: "Immich did not answer.",
      link_to: "Whose account is it?", link: "Link", linked: "{email} is now {name}'s photo account.",
      in_album: "Can add photos to the tablet album", not_in_album: "Not in the tablet album yet",
      share_all: "Give everyone the tablet album",
      shared: { one: "Done: {n} account added to the album.", other: "Done: {n} accounts added to the album." },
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
      rename_help: "The name {senior} sees on the tablet, also changed in Home Assistant{immich}.",
      rename_help_immich: " and in Immich ({email})", renamed: "Renamed: {name}.",
      renamed_immich_failed: "Renamed {name} in Home Assistant, but Immich did not take the new name: change it in Immich (Administration > Users).",
      remove_title: "Remove {name}?", remove_help: "Their Home Assistant account and person are deleted, and their phones ({n}) stop getting alerts. {senior} can no longer call them.",
      remove_immich: "Also delete their photo account ({email}) and the photos they added. Immich waits a few days before deleting it for good (Administration > Users can restore it until then).",
      remove_confirm: "Remove {name}", removed: "{name} has been removed.",
      removed_immich_failed: "{name} has been removed from Home Assistant, but Immich did not delete their photo account: delete it in Immich (Administration > Users).",
      remove_admin: "Administrators are managed in Home Assistant (Settings > People).",
      password_title: "New password for {name}", password_help: "Replaces their password in Home Assistant{immich}. Phones already logged in stay logged in.",
      password_help_immich: " and in Immich ({email})", password_set: "Set this password", password_done: "New password set for {name}",
      password_immich_failed: "Immich did not take the new password: change it in Immich (Administration > Users).",
      password_admin: "Administrators change their own password in Home Assistant (their profile).",
    },
    fr: {
      language: "Langue",
      settings: "Réglages", settings_sub: "Ce que montre la tablette. La tablette applique un changement d'ici deux minutes.",
      set_name: "Nom affiché sur la tablette",
      set_name_help: "Dans la salutation (« Bonjour {senior} ! »), dans les appels vidéo et dans ce tableau de bord. Laissez vide pour le nom choisi à l'installation ({setup}).",
      set_lang: "Langue de la tablette", set_lang_help: "La langue de ce tableau de bord se choisit dans son menu Langue, à côté de Se déconnecter.",
      set_lang_setup: "Celle de l'installation ({lang})",
      set_buttons: "Boutons de la tablette", set_buttons_help: "Le bouton Urgence est toujours là. Sans le bouton Appel vidéo, la famille peut toujours faire sonner la tablette.",
      set_call: "Appel vidéo", set_photos: "Photos", set_not_setup: "(non installé sur ce serveur)",
      set_note_size: "Taille du mot de la famille", size_normal: "Normale", size_large: "Grande", size_larger: "Très grande",
      set_ring: "Durée de la sonnerie", set_ring_help: "Combien de temps la tablette sonne quand la famille la fait sonner, avant de s'arrêter et de prévenir la famille que personne n'a répondu.",
      ring_min: { one: "{n} minute", other: "{n} minutes" },
      ring_restart: "Home Assistant n'a pas encore ce réglage. Sur le serveur, lancez : ./INSTALL.sh update",
      ring_unknown: "Home Assistant n'a pas répondu : la durée de la sonnerie ne peut pas être modifiée pour l'instant.",
      settings_save: "Enregistrer", settings_saved: "Enregistré. La tablette l'applique d'ici deux minutes.",
      invalid: "Cette valeur n'est pas acceptée.",
      admin: "Administration", login_intro: "Connectez-vous avec un compte administrateur de Home Assistant (celui créé pendant l'installation).",
      username: "Nom d'utilisateur", password: "Mot de passe", mfa_code: "Code à deux facteurs", login: "Se connecter", logout: "Se déconnecter",
      invalid_auth: "Nom d'utilisateur ou mot de passe incorrect.", invalid_code: "Code à deux facteurs incorrect.",
      mfa_required: "Ce compte utilise l'authentification à deux facteurs : saisissez le code de votre application.",
      not_admin: "Ce compte n'est pas administrateur de Home Assistant.",
      throttled: "Trop de tentatives. Réessayez dans {s} secondes.", login_failed: "Home Assistant ne peut pas vous connecter pour le moment.",
      unreachable: "Home Assistant ou Immich n'a pas répondu. Le serveur tourne-t-il ? (./INSTALL.sh status)",
      ha_token: "Le jeton Home Assistant de l'installateur a été refusé. Sur le serveur, lancez : ./INSTALL.sh step homeassistant",
      error: "Un problème est survenu ({e}).",
      logged_as: "Connecté : {name}", login_ok: "Connecté. Ouverture du tableau de bord…",
      status: "État", family: "Famille", refresh: "Actualiser",
      status_sub: "Vérifié à {time}",
      services_ok: { one: "Le service fonctionne", other: "Les {n} services fonctionnent" },
      services_bad: { one: "{n} service ne répond pas", other: "{n} services ne répondent pas" },
      svc_hub: "Page de la tablette", svc_homeassistant: "Home Assistant (alertes, mot, appli de la famille)",
      svc_photos: "Immich (photos de famille)", svc_slideshow: "Diaporama", svc_meet: "Appels vidéo (Jitsi)",
      svc_ok: "En marche", svc_down: "Ne répond pas", svc_code: "Réponse {code}",
      tablet: "Tablette", tablet_seen: "La tablette est allumée (vue {ago})",
      tablet_never: "La tablette ne s'est pas signalée depuis le dernier redémarrage du tableau de bord. Allumée, elle se signale chaque minute.",
      tablet_old: "Tablette vue pour la dernière fois {ago} : est-elle allumée et connectée ?",
      ha_version: "Home Assistant {v}",
      ha_token_missing: "Le tableau de bord n'a pas de jeton Home Assistant. Sur le serveur, lancez : ./INSTALL.sh step homeassistant",
      ha_token_refused: "Le jeton Home Assistant a été refusé. Sur le serveur, lancez : ./INSTALL.sh step homeassistant",
      people_line: { one: "{n} membre de la famille, {t} sur l'écran d'appel de la tablette ({p} avec une photo)",
        other: "{n} membres de la famille, {t} sur l'écran d'appel de la tablette ({p} avec une photo)" },
      phones_line: { one: "{n} téléphone reçoit les alertes", other: "{n} téléphones reçoivent les alertes" },
      no_phones: "Aucun téléphone ne reçoit encore les alertes : la famille doit se connecter à l'appli Home Assistant.",
      note: "Mot de la famille : « {n} »", no_note: "Pas de mot de la famille sur la tablette.", ringing: "La tablette sonne en ce moment.",
      photos_line: { one: "{n} photo dans l'album de la tablette", other: "{n} photos dans l'album de la tablette" },
      photos_unreachable: "Immich n'a pas répondu : impossible de compter les photos pour l'instant.",
      photos_off: "Les photos sont désactivées.",
      photos_key_missing: "Le tableau de bord n'a pas de clé Immich. Sur le serveur, lancez : ./INSTALL.sh step photos",
      photos_key_refused: "La clé Immich a été refusée. Sur le serveur, lancez : ./INSTALL.sh step photos",
      ago_s: "il y a {n} s", ago_m: "il y a {n} min", ago_h: "il y a {n} h", ago_d: { one: "il y a {n} jour", other: "il y a {n} jours" },
      family_sub: "Qui {senior} peut appeler depuis la tablette, et quels téléphones reçoivent les alertes.",
      add_person: "Ajouter un membre de la famille", add_intro_photos: "Crée son compte Home Assistant (alertes et appels sur son téléphone) et son compte Immich (photos), et lui donne l'album de la tablette.",
      add_intro_ha: "Crée son compte Home Assistant (alertes et appels sur son téléphone).",
      f_name: "Prénom (affiché sur la tablette)", f_username: "Nom d'utilisateur Home Assistant", f_email: "E-mail (connexion Immich)",
      f_password: "Mot de passe initial (les deux applis)", f_password_help: "Proposé : facile à taper sur un téléphone. Il pourra être changé dans chaque appli.",
      f_invite: "Lien d'invitation Tailscale (facultatif)", f_invite_help: "NonnaHub n'est joignable que par Tailscale. Dans la console d'administration Tailscale, ouvrez Machines, puis le menu ⋯ de ce serveur > Share…, et collez le lien ici : il est ajouté au message à lui envoyer.", invite_invalid: "Collez le lien entier, qui commence par https://",
      add_submit: "Créer les comptes", cancel: "Annuler", close: "Fermer", copy: "Copier", copied: "Copié",
      name_invalid: "Saisissez un prénom (40 caractères au plus, sans guillemets ni accolades).",
      username_invalid: "Minuscules, chiffres et . _ - @ uniquement.", username_taken: "Déjà utilisé dans Home Assistant.",
      email_invalid: "Adresse e-mail invalide.", email_taken: "Déjà utilisée dans Immich.",
      password_invalid: "Au moins 8 caractères, sans espace.", photos_down: "Immich n'a pas répondu : réessayez dans un instant.",
      ha_failed: "Home Assistant a refusé de créer le compte.",
      added_title: "{name} fait maintenant partie de la famille", added_ha: "Compte et personne Home Assistant créés",
      added_ha_noperson: "Compte Home Assistant créé (mais pas la personne : ajoutez-la dans Home Assistant > Paramètres > Personnes)",
      added_immich: "Compte Immich créé, avec l'album de la tablette", added_immich_failed: "Compte Immich NON créé ({d})",
      send_this: "Envoyez ceci à {name} (par message, ou lisez-le-lui) :",
      message_ts: "Installez d'abord l'application « Tailscale », puis ouvrez ce lien pour rejoindre le réseau privé de NonnaHub : {invite}\n   Laissez Tailscale activé : les applications ci-dessous passent par lui pour joindre NonnaHub.\n",
      message_ts_nolink: "Installez d'abord l'application « Tailscale », ouvrez le lien d'invitation que je vous envoie, et laissez Tailscale activé : les applications ci-dessous passent par lui pour joindre NonnaHub.\n",
      message: "Bonjour {name} ! Voici comment aider {senior} avec NonnaHub.\n{tailscale}1. Installez l'application « Home Assistant ». Serveur : {care}\n   Nom d'utilisateur : {username}   Mot de passe : {password}\n   Autorisez les notifications : c'est ainsi que vous recevez les alertes et appels de {senior}.\n{photos}Vous pouvez changer votre mot de passe dans chaque application (votre profil).",
      message_photos: "2. Installez l'application « Immich ». Serveur : {photos}\n   E-mail : {email}   Mot de passe : {password}\n   Ajoutez des photos à l'album « {album} » : elles s'affichent sur la tablette de {senior}.\n",
      password_message: "Bonjour {name} ! Votre mot de passe NonnaHub a changé.\nAppli Home Assistant ({care}) : nom d'utilisateur {username}, mot de passe {password}\n{photos}Un téléphone déjà connecté le reste.",
      password_message_photos: "Appli Immich ({photos}) : e-mail {email}, même mot de passe\n",
      nobody: "Personne pour l'instant : ajoutez le premier membre de la famille.",
      preview_title: "L'écran d'appel de la tablette",
      preview_help: "Quand {senior} appuie sur Appel vidéo, la tablette montre ces vignettes. Appeler une personne ne prévient que ses téléphones ; tout le monde reçoit toujours les alertes d'urgence.",
      preview_none: "Personne n'est joignable seul : le bouton Appel vidéo appelle directement toute la famille.",
      everyone: "Toute la famille",
      owner: "Propriétaire", admin_badge: "Administrateur", no_account: "Sans compte, cette personne ne peut pas être appelée depuis la tablette.",
      no_phone: "Pas encore de téléphone : tant que la personne ne s'est pas connectée à l'appli Home Assistant, l'appeler prévient tout le monde.",
      on_tablet: "Joignable depuis la tablette", on_tablet_title: "{senior} peut appeler cette personne seule, depuis l'écran d'appel de la tablette",
      add_photo: "Ajouter une photo", change_photo: "Changer la photo", uploading: "Envoi…",
      photo_failed: "La photo n'a pas pu être enregistrée ({e}).", photo_type: "Utilisez une image JPEG ou PNG.",
      loose_title: "Autres téléphones", loose_help: "Ils reçoivent toutes les alertes et les appels à toute la famille. Pour appeler l'un d'eux seul, connectez-y l'appli Home Assistant avec le compte de la personne.",
      immich_title: "Comptes photos reliés à personne", immich_help: "Des comptes Immich qui ne correspondent à personne ci-dessus (par exemple renommés dans Immich ou Home Assistant). Reliez chacun à sa personne.", immich_down: "Immich n'a pas répondu.",
      link_to: "À qui est ce compte ?", link: "Relier", linked: "{email} est maintenant le compte photos de {name}.",
      in_album: "Peut ajouter des photos à l'album de la tablette", not_in_album: "Pas encore dans l'album de la tablette",
      share_all: "Donner l'album de la tablette à tous",
      shared: { one: "C'est fait : {n} compte ajouté à l'album.", other: "C'est fait : {n} comptes ajoutés à l'album." },
      tablet_sub: "Ce que montre la tablette de {senior}, et comment installer une tablette.",
      note_title: "Mot de la famille", note_help: "Affiché en haut de l'écran d'accueil de la tablette, d'ici une minute.",
      note_label: "Mot", note_save: "Afficher sur la tablette", note_clear: "Retirer le mot",
      note_saved: "Enregistré : la tablette l'affiche d'ici une minute.", note_cleared: "Retiré : la tablette ne l'affiche plus d'ici une minute.",
      note_count: "{n} / {max} caractères", note_long: "Le mot est trop long (255 caractères au plus).",
      ring_title: "Faire sonner la tablette", ring_help: "La tablette sonne avec un grand bouton Répondre, pendant {min} au plus. Quand {senior} répond, toute la famille est prévenue pour rejoindre l'appel vidéo.",
      ring_on: "Sonner maintenant", ring_off: "Arrêter la sonnerie", ring_is_on: "Sonne en ce moment", ring_is_off: "Ne sonne pas",
      pair_title: "Installer une tablette", pair_help: "Pour une nouvelle tablette, ou une tablette réinitialisée.",
      pair_show: "Afficher le lien de démarrage et le QR code", pair_hide: "Masquer",
      pair_steps: "Sur la tablette, scannez ce QR code avec l'appareil photo, ou saisissez le lien comme page de démarrage de Fully Kiosk (Start URL). L'ouvrir une fois suffit.",
      pair_secret: "Ce lien permet à n'importe qui d'utiliser la page de la tablette (envoyer des alertes, voir le mot et les photos) : ne le mettez que sur la tablette de {senior}.",
      no_link: "Pas de lien de démarrage : le tableau de bord ne connaît pas l'adresse du hub ou la clé de la tablette. Sur le serveur, lancez : ./INSTALL.sh update",
      test_phone: "Envoyer un test", test_sent: "Envoyé : regardez le téléphone.", phone_unknown: "Home Assistant n'a pas pu joindre ce téléphone (l'appli est-elle toujours connectée ?).",
      move_up: "Monter", move_down: "Descendre", more: "Plus", remove: "Retirer", new_password: "Nouveau mot de passe",
      rename: "Renommer", rename_title: "Renommer {name}", rename_save: "Enregistrer le nom",
      rename_help: "Le nom que {senior} voit sur la tablette, changé aussi dans Home Assistant{immich}.",
      rename_help_immich: " et dans Immich ({email})", renamed: "Nouveau nom : {name}.",
      renamed_immich_failed: "{name} est renommé dans Home Assistant, mais Immich n'a pas pris le nouveau nom : changez-le dans Immich (Administration > Utilisateurs).",
      remove_title: "Retirer {name} ?", remove_help: "Son compte et sa personne Home Assistant sont supprimés, et ses téléphones ({n}) ne reçoivent plus les alertes. {senior} ne peut plus l'appeler.",
      remove_immich: "Supprimer aussi son compte photos ({email}) et les photos ajoutées avec. Immich attend quelques jours avant de le supprimer définitivement (on peut le restaurer d'ici là dans Administration > Utilisateurs).",
      remove_confirm: "Retirer {name}", removed: "{name} ne fait plus partie de la famille.",
      removed_immich_failed: "{name} a été retiré de Home Assistant, mais Immich n'a pas supprimé son compte photos : supprimez-le dans Immich (Administration > Utilisateurs).",
      remove_admin: "Les administrateurs se gèrent dans Home Assistant (Paramètres > Personnes).",
      password_title: "Nouveau mot de passe pour {name}", password_help: "Remplace son mot de passe dans Home Assistant{immich}. Les téléphones déjà connectés le restent.",
      password_help_immich: " et dans Immich ({email})", password_set: "Utiliser ce mot de passe", password_done: "Nouveau mot de passe pour {name}",
      password_immich_failed: "Immich n'a pas pris le nouveau mot de passe : changez-le dans Immich (Administration > Utilisateurs).",
      password_admin: "Les administrateurs changent leur mot de passe dans Home Assistant (leur profil).",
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
  const SECTIONS = [["status", "status"], ["family", "family"], ["tablet", "tablet"], ["settings", "settings"]];

  function renderNav() {
    const ol = $("sections");
    ol.replaceChildren();
    SECTIONS.forEach(([name, iconName]) => {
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
    if (name === "tablet") loadTablet();
    if (name === "settings") loadSettings();
  }

  function startApp() {
    $("app").hidden = false;
    const wanted = location.hash.slice(1);
    $("who").textContent = fmt(t.logged_as, { name: info.user });
    $("brand-sub").textContent = t.admin + (info.senior ? " · " + info.senior : "");
    go(SECTIONS.some(([n]) => n === wanted) ? wanted : "status");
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
        facts.append(h.phones ? fact("ok", plural("phones_line", h.phones)) : fact("bad", t.no_phones));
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
    else if (p.key === "missing") facts.append(fact("bad", t.photos_key_missing));
    else if (p.key === "refused") facts.append(fact("bad", t.photos_key_refused));
    else if (p.album_photos === undefined || p.album_photos === null) facts.append(fact("bad", t.photos_unreachable));
    else facts.append(fact(p.album_photos ? "ok" : "warn", plural("photos_line", p.album_photos)));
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
    if (!people.length) ul.append(el("li", "muted", t.nobody));
    people.forEach((p, i) => {
      const li = el("li", "person" + (p.on_tablet ? "" : " off"));
      const main = el("div", "pmain");
      const title = el("div", "ptitle");
      title.append(el("strong", "", p.name));
      if (p.owner) title.append(el("span", "badge", t.owner));
      else if (p.admin) title.append(el("span", "badge", t.admin_badge));
      main.append(title);
      // The login name, unless it only repeats the name (e.g. both "sam").
      if (p.username && p.username.toLowerCase() !== p.name.toLowerCase()) main.append(el("div", "pmeta", p.username));
      if (!p.account) main.append(el("p", "warnline", t.no_account));
      else if (p.phones.length) main.append(phoneList(p.phones));
      else main.append(el("p", "warnline", t.no_phone));
      if (p.immich) main.append(el("p", p.immich.in_album === false ? "warnline" : "okline",
        p.immich.in_album === false ? t.not_in_album : t.in_album));

      const actions = el("div", "pactions");
      const photoBtn = smallButton(p.photo ? t.change_photo : t.add_photo, () => {
        photoTarget = { id: p.id, button: photoBtn };
        $("photo-input").value = "";
        $("photo-input").click();
      });
      actions.append(photoBtn);
      if (p.account) {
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
        // Rename for everyone; a new password and removal only for family members (administrators
        // are managed in Home Assistant).
        const row = el("div", "more-row");
        row.hidden = true;
        row.append(smallButton(t.rename, () => openRename(p, box)));
        if (p.account && !p.admin) {
          const rm = smallButton(t.remove, () => openRemove(p, box));
          rm.className = "btn danger small";
          row.append(smallButton(t.new_password, () => openPassword(p, box)), rm);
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

    // Immich: the album status is in each person's card; listed here only the photo accounts
    // that match nobody, and one button for whoever is not in the album yet.
    const im = $("immich");
    im.replaceChildren();
    const ph = familyData.photos || {};
    if (!ph.enabled) return;
    if (!ph.reachable) {
      im.append(el("p", "warnline", t.immich_down));
      return;
    }
    const linked = new Set(people.filter((p) => p.immich).map((p) => p.immich.email));
    const users = ph.users || [];
    const others = users.filter((u) => !linked.has(u.email));
    if (others.length) {
      im.append(el("h2", "", t.immich_title), el("p", "muted", t.immich_help));
      const l = el("ul", "plain");
      const free = people.filter((p) => p.account && !p.immich);
      others.forEach((u) => {
        const li = el("li");
        li.append(el("strong", "", u.name + " "), el("small", "muted", u.email + " · "),
          el("small", u.in_album ? "okline" : "warnline", u.in_album ? t.in_album : t.not_in_album));
        if (free.length) li.append(linkControl(u, free));
        l.append(li);
      });
      im.append(l);
    }
    if (users.some((u) => !u.in_album)) {
      const b = el("button", "btn small", t.share_all);
      b.type = "button";
      b.onclick = async () => {
        b.disabled = true;
        const r = await api("POST", "family/share-album", {}).catch(() => null);
        if (r && r.ok) {
          await loadFamily();
          $("family-notice").textContent = plural("shared", r.data.shared || 0);
        } else { b.disabled = false; $("family-error").textContent = r ? errorText(r.data, r.status) : ""; }
      };
      const p = el("div", "buttons");
      p.append(b);
      im.append(p);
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
    const extra = p.immich ? fmt(t.rename_help_immich, { email: p.immich.email }) : "";
    const err = el("p", "form-error");
    const go = el("button", "btn", t.rename_save);
    go.type = "button";
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.replaceChildren(el("h3", "", fmt(t.rename_title, { name: p.name })),
      el("p", "muted", fmt(t.rename_help, { immich: extra })), input, err, buttons);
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
        $("family-notice").textContent = fmt(r.data.immich === false ? t.renamed_immich_failed : t.renamed, { name: r.data.name });
      } catch (e) {
        if (e.message !== "login") err.textContent = e.message;
        go.disabled = false;
      }
    };
    go.onclick = save;
    input.onkeydown = (e) => { if (e.key === "Enter") save(); };
  }

  // An Immich account that matches nobody: pick its person, then Link.
  function linkControl(u, free) {
    const box = el("div", "link-row");
    const sel = el("select");
    sel.setAttribute("aria-label", t.link_to + " " + u.email);
    const first = el("option", "", t.link_to);
    first.value = "";
    sel.append(first);
    free.forEach((p) => {
      const o = el("option", "", p.name);
      o.value = p.id;
      sel.append(o);
    });
    const go = el("button", "btn small", t.link);
    go.type = "button";
    go.disabled = true;
    sel.onchange = () => { go.disabled = !sel.value; };
    go.onclick = async () => {
      const p = free.find((x) => x.id === sel.value);
      if (!p) return;
      go.disabled = sel.disabled = true;
      const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/immich", { immich_id: u.id }).catch(() => null);
      if (r && r.ok) {
        await loadFamily();
        $("family-notice").textContent = fmt(t.linked, { email: u.email, name: p.name });
      } else {
        go.disabled = sel.disabled = false;
        if (r) $("family-error").textContent = errorText(r.data, r.status);
      }
    };
    box.append(sel, go);
    return box;
  }

  function openRemove(p, box) {
    box.className = "actbox danger";
    box.replaceChildren(el("h3", "", fmt(t.remove_title, { name: p.name })),
      el("p", "", fmt(t.remove_help, { n: p.phones.length })));
    let cb = null;
    if (p.immich) {
      const lab = el("label", "switch");
      cb = el("input");
      cb.type = "checkbox";
      lab.append(cb, el("span", "", fmt(t.remove_immich, { email: p.immich.email })));
      box.append(lab);
    }
    const err = el("p", "form-error");
    const go = el("button", "btn solid-danger", fmt(t.remove_confirm, { name: p.name }));
    go.type = "button";
    go.onclick = async () => {
      go.disabled = true;
      err.textContent = "";
      try {
        const r = await api("POST", "family/" + encodeURIComponent(p.id) + "/remove", { immich: !!(cb && cb.checked) });
        if (!r.ok) throw new Error(errorText(r.data, r.status));
        $("family-error").textContent = "";
        await loadFamily();
        $("family-notice").textContent = fmt(r.data.immich === false ? t.removed_immich_failed : t.removed, { name: p.name });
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

  async function openPassword(p, box) {
    box.className = "actbox";
    const input = el("input");
    input.type = "text";
    input.autocomplete = "off";
    input.spellcheck = false;
    const extra = p.immich ? fmt(t.password_help_immich, { email: p.immich.email }) : "";
    const err = el("p", "form-error");
    const go = el("button", "btn", t.password_set);
    go.type = "button";
    const buttons = el("div", "buttons");
    buttons.append(go, smallButton(t.cancel, () => { box.hidden = true; }));
    box.replaceChildren(el("h3", "", fmt(t.password_title, { name: p.name })),
      el("p", "muted", fmt(t.password_help, { immich: extra })), input, err, buttons);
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
        if (d.immich === false) checks.append(fact("bad", t.password_immich_failed));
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
      password: d.password, email: d.email || "", photos: d.photos || "", album: d.album || ""
    };
    vals.photos = d.immich ? fmt(passwordOnly ? t.password_message_photos : t.message_photos, vals) : "";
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
  const FIELDS = ["name", "username", "email", "password"];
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
    $("f-email-wrap").hidden = !info.photos;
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
    if ("immich" in d) {
      checks.append(d.immich ? fact("ok", t.added_immich) : fact("bad", fmt(t.added_immich_failed, { d: d.immich_detail || "?" })));
    }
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
      if (!$("app").hidden && wanted !== page && SECTIONS.some(([n]) => n === wanted)) go(wanted);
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
