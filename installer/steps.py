"""NonnaHub setup steps: each one knows whether it is done (check) and how to do it (run).

Used by `wizard.py step <name>` and `wizard.py status`. Every run() is safe to repeat: it skips
what is already done. Steps talk to Docker, so they need the host's Python (not the container
fallback of the launchers). Pure standard library.

The user interface goes through a small `ui` object (say / ask / secret / ok / warn).
"""

import getpass
import hashlib
import ipaddress
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import socket
import ssl
import time
import unicodedata
import urllib.error
import urllib.request
from http.client import HTTPConnection, HTTPSConnection

import forms
import wizard
from forms import Field, Form

TEXTS = {
    "en": {
        "ha_title": "Home Assistant (owner account, token, reverse proxy, dashboard)",
        "ha_down": "Home Assistant is not running (./INSTALL.sh status)",
        "ha_no_owner": "no owner account yet",
        "ha_token_missing": "the installer has no Home Assistant token",
        "ha_token_refused": "the Home Assistant token was refused",
        "ha_not_admin": "the token's account is not an administrator",
        "ha_proxy": "the care link is not allowed through the proxy yet",
        "ha_dashboard": "the NonnaHub dashboard is not the default yet",
        "admin_down": "the admin dashboard does not answer (see: ./INSTALL.sh logs admin; restart it: ./INSTALL.sh step services)",
        "ha_admin_stale": "the admin dashboard is not using the current Home Assistant token: redo this step (./INSTALL.sh step homeassistant)",
        "ha_waiting": "Waiting for Home Assistant",
        "ha_owner_intro": "Create the Home Assistant owner account (you, the person who manages NonnaHub).\n"
                          "  Family members get their own accounts later.",
        "ha_owner_name": "Your name",
        "ha_username": "Username (lowercase, no spaces)",
        "ha_password": "Password (at least 8 characters, not shown)",
        "ha_password2": "Same password again",
        "ha_login_password": "Password (not shown)",
        "ha_password_short": "At least 8 characters, please.",
        "ha_password_mismatch": "The two passwords differ, try again.",
        "ha_login_intro": "Home Assistant already has an owner. Log in with an administrator account (the installer\n"
                          "  then creates its own token), or paste a long-lived token.",
        "ha_login_bad": "Wrong username or password.",
        "ha_mfa": "Two-factor code from your authenticator app",
        "ha_not_admin_login": "This account is not an administrator. Log in with the owner account.",
        "ha_paste_intro": "In Home Assistant: your name (bottom-left) > Security > Long-lived access tokens >\n"
                          "  Create token. Paste it here (Enter to skip).",
        "ha_token": "Token",
        "ha_owner_ok": "Owner account created; Home Assistant's welcome screens are done.",
        "ha_token_ok": "Token saved: the tablet can now show the family note.",
        "ha_gave_up": "Home Assistant step not finished. Redo it with: ./INSTALL.sh step homeassistant",
        "ha_failed": "Home Assistant refused",
        "ph_title": "Photos (Immich admin account, API key, tablet album)",
        "ph_down": "Immich (photos) is not answering (./INSTALL.sh status)",
        "ph_no_admin": "no Immich admin account yet",
        "ph_key_missing": "the installer has no Immich API key",
        "ph_key_refused": "the Immich API key was refused",
        "ph_not_admin": "the key's account is not the Immich administrator",
        "ph_album": "the tablet album is not set up yet",
        "ph_ml": "Immich's machine learning setting does not match ENABLE_PHOTOS_ML in docker/.env",
        "ph_ml_off": "Immich machine learning turned off (not used by the tablet; ENABLE_PHOTOS_ML=1 turns it on)",
        "ph_ml_on": "Immich machine learning turned on",
        "ph_admin_stale": "the admin dashboard is not using the current Immich key or album: redo this step (./INSTALL.sh step photos)",
        "ph_waiting": "Waiting for Immich",
        "ph_admin_intro": "Create the Immich administrator account (you). It also manages the photos of\n"
                          "  family members, who get their own accounts later.",
        "ph_email": "Email (used to log in to Immich; no email is sent)",
        "ph_email_login": "Immich administrator email",
        "ph_login_intro": "Immich already has an administrator. Log in with it (the installer then creates its own\n"
                          "  API key), or paste an API key.",
        "ph_login_bad": "Wrong email or password.",
        "ph_paste_intro": "In Immich: Account settings > API Keys > New API Key (all permissions). Paste it\n"
                          "  here (Enter to skip).",
        "ph_key": "API key",
        "ph_admin_ok": "Immich administrator created; its welcome screens are done.",
        "ph_key_ok": "Immich API key saved.",
        "ph_gave_up": "Photos step not finished. Redo it with: ./INSTALL.sh step photos",
        "ph_failed": "Immich refused",
        "not_used": "not used (photos are turned off)",
        "fa_title": "Family (Home Assistant and Immich accounts, tablet album)",
        "fa_none": "no family member yet",
        "fa_not_in_album": "no access to the tablet album yet: {}",
        "fa_needs": "do these steps first: {}",
        "fa_current": "Family now:",
        "fa_nobody": "  (nobody yet)",
        "fa_shared": "Tablet album shared with {}.",
        "fa_add": "Add a family member?",
        "fa_add_more": "Add another family member?",
        "fa_intro": "Each person gets a Home Assistant account (alerts, the note, ringing the tablet)\n"
                    "  and an Immich account (photos for the tablet), with the same initial password.",
        "fa_intro_ha": "Each person gets a Home Assistant account (alerts, the note, ringing the tablet).",
        "fa_name": "Their name, as the family calls them (e.g. Julie)",
        "fa_username": "Home Assistant username (lowercase, no spaces)",
        "fa_username_taken": "That username is already used.",
        "fa_email": "Email for Immich (only to log in; no email is sent)",
        "fa_email_taken": "That email already has an Immich account.",
        "fa_password": "Initial password (at least 8 characters; Enter keeps the one shown)",
        "fa_ha_ok": "Home Assistant account created for {}.",
        "fa_im_ok": "Immich account created for {}, with access to the tablet album.",
        "fa_failed": "Not created",
        "fa_send": "Send this to {} (by message, or read it to them):",
        "fa_message": (
            "Hello {name}! Here is how to help {senior} with NonnaHub.\n"
            "{tailscale}"
            "1. Install the \"Home Assistant\" app. Server: {care}\n"
            "   Username: {username}   Password: {password}\n"
            "   Allow notifications: that is how you get {senior}'s alerts and calls.\n"
            "{photos}"
            "You can change your password in each app (your profile)."),
        "fa_message_photos": (
            "2. Install the \"Immich\" app. Server: {photos}\n"
            "   Email: {email}   Password: {password}\n"
            "   Add photos to the album \"{album}\": they appear on {senior}'s tablet.\n"),
        "ba_title": "Basics (language, name shown on the tablet, time zone)",
        "ac_title": "Access (how the family reaches NonnaHub, domain and DNS)",
        "fe_title": "Features (photos, video calls, data folder)",
        "sv_title": "Services (download, start, health checks)",
        "px_title": "Links (Caddy serves them over HTTPS)",
        "apply_hint": "Saved. Apply it with: ./INSTALL.sh step services",
        "apply_hint_access": "Saved. Apply it with: ./INSTALL.sh step services, then ./INSTALL.sh step proxy",
        "sv_pull": "Downloading images (the first time can take several minutes)",
        "sv_up": "Starting NonnaHub",
        "sv_port": "A port is already used by another program. Change the matching *_PORT in docker/.env, or stop the other program, then retry.",
        "sv_up_failed": "Docker could not start the stack (see above).",
        "sv_ml_removed": "Removed Immich machine learning (container, image, model cache): not used by the tablet",
        "sv_removed": "Removed the containers of features that are off: {what}",
        "sv_old_images": "Removed {n} previous NonnaHub image(s): {size} freed",
        "sv_disk_low": "Only {free} free for Docker: downloading new images may fail (Home Assistant alone is about 3.5 GB). NonnaHub's previous images are removed after the update.",
        "sv_down": "{what} does not answer at {url}",
        "sv_ok": "{what} answers ({url})",
        "sv_edge": "the bundled Caddy (edge) is not running",
        "sv_stop": "Some services are not running: fix this first (./INSTALL.sh logs), then run ./INSTALL.sh again.",
        "px_bad": "{url}: {why}",
        "px_no_answer": "no answer (DNS, firewall, or Caddy not serving it yet)",
        "px_cert": "certificate problem ({e})",
        "px_status": "answers {code}",
        "px_local": "{url} answers on this server ({code}); check it from outside too (your router may not loop back)",
        "px_waiting": "Waiting for the links (Caddy may be getting certificates)",
        "px_no_caddyfile": "No /etc/caddy/Caddyfile here: copy docker/caddy/generated/edge.Caddyfile into your proxy's config yourself, then reload it.",
        "px_enter": "Press Enter when your proxy is reloaded",
        "px_copy": "Copy the NonnaHub config to {dest} and reload Caddy now (uses sudo)?",
        "px_copied": "Copied to {dest}",
        "px_import": "Add this line to {main}, and delete older blocks for the same names:",
        "px_import_wait": "Press Enter when done (or type 'skip')",
        "px_reloaded": "Caddy reloaded",
        "px_reload_failed": "Reload failed. See: sudo journalctl -u caddy --since '5 min ago'",
        "px_invalid": "Caddy rejected the configuration (often a duplicate site block). Details:",
        "start_now": "Start NonnaHub now?",
        "later": "Run ./INSTALL.sh again when ready.",
        "all_done": "Done. Next: set up the tablet (docs/*/02-*). Add family members later with: ./INSTALL.sh step family",
        "step_done": "Step done.",
        # forms
        "run": "Run",
        "run_again": "Run again",
        "save": "Save",
        "saved": "Saved.",
        "form_changed": "The situation changed meanwhile: check the questions again.",
        "tz_unknown": "Unknown time zone: check the spelling (e.g. Europe/Paris).",
        "ba_intro": "The tablet's language, the name it greets, and the time zone used for the clock and alerts.",
        "ba_name_help": "Shown on the tablet's home screen. Leave empty for no name.",
        "ac_intro": "How the family's phones and the tablet reach this server.",
        "ac_domain_help": "Create DNS records for it and for its care., photos., slideshow. and meet. sub-domains (or one wildcard), pointing to this server.",
        "ac_proxy_help": "Yes if this server already runs Caddy for other websites: NonnaHub then adds its sites to it.",
        "ts_ready": "Tailscale is ready on this server: {host} ({ip}).",
        "ts_missing": "Tailscale is not installed on this server (see https://tailscale.com/download/linux, then: sudo tailscale up).",
        "ts_install": "Install it now with Tailscale's official script? (uses sudo)",
        "ts_down": "Tailscale is installed, but this server is not connected to a Tailscale account.",
        "ts_up": "Connect it now? A link appears: open it on any device and log in, or create a free account (uses sudo)",
        "ts_no_dns": "MagicDNS is off in your Tailscale account. Turn it on at https://login.tailscale.com/admin/dns",
        "ts_no_https": "HTTPS certificates are off in your Tailscale account. At https://login.tailscale.com/admin/dns, under HTTPS Certificates, click Enable HTTPS.",
        "ts_again": "Press Enter to check again (or type skip to enter the name yourself)",
        "ts_name_tip": "The family's links will start with https://{host}. For shorter ones, rename this machine now, before the family installs the apps (their saved addresses would break later): at https://login.tailscale.com/admin/machines, open the ... menu of {name}, choose Edit machine name (e.g. nonna), then run ./INSTALL.sh step access again. The {tailnet} part can be swapped for a friendlier name at https://login.tailscale.com/admin/dns (Rename tailnet).",
        "ts_expiry": "This server's Tailscale login expires on {date}, and NonnaHub would then stop answering. At https://login.tailscale.com/admin/machines, open the ... menu of {name} and choose Disable key expiry.",
        "fa_message_ts": "First install the \"Tailscale\" app, then open this link to join NonnaHub's private network: {invite}\n"
                         "   Keep Tailscale on: the apps below reach NonnaHub through it.\n",
        "fa_message_ts_nolink": "First install the \"Tailscale\" app, open the invitation link I am sending you, and keep Tailscale on: the apps below reach NonnaHub through it.\n",
        "fa_invite": "Tailscale invitation link for them (Enter to skip; Tailscale admin console > Machines > ... of this server > Share...)",
        "fa_invite_help": "NonnaHub is only reachable through Tailscale: the link goes into the message to send them.",
        "fe_intro": "What the tablet offers, and where NonnaHub keeps its data.",
        "fe_photos_help": "The family adds photos with the Immich app; the tablet shows them as a slideshow.",
        "fe_meet_help": "Jitsi video calls between the family and the tablet.",
        "fe_data_help": "Photos, Home Assistant settings and history. Back this folder up.",
        "sv_intro": "Downloads NonnaHub's programs (a few minutes the first time), starts them, and checks that each one answers.",
        "sv_run": "Download and start",
        "px_intro": "Starts the bundled Caddy, which serves every link (over HTTPS with a domain or Tailscale), then checks each link.",
        "px_intro_host": "Gives NonnaHub's config to the Caddy already running on this server and reloads it, then checks each link.",
        "px_run": "Set up the links",
        "ha_down_form": "Home Assistant is not answering yet. Do the Services step first; the button below waits up to 2 minutes for it.",
        "ha_create": "Create the account",
        "ha_method": "How to connect the installer to Home Assistant",
        "ha_method_login": "Log in with the administrator account",
        "ha_method_token": "Paste a long-lived token",
        "ha_username_login": "Administrator username",
        "ha_mfa_optional": "Two-factor code (only if you turned it on)",
        "ha_mfa_needed": "This account uses two-factor authentication: type the code from your app.",
        "ha_mfa_bad": "Wrong two-factor code.",
        "ha_paste_help": "In Home Assistant: your name (bottom-left) > Security > Long-lived access tokens > Create token.",
        "ha_login_submit": "Connect",
        "ha_all_set": "The owner account and the installer's token are in place. Run again to re-apply the proxy setting and the NonnaHub dashboard.",
        "ph_down_form": "Immich is not answering yet (it can take a few minutes after the Services step). The button below waits up to 4 minutes for it.",
        "ph_create": "Create the administrator",
        "ph_method": "How to connect the installer to Immich",
        "ph_method_login": "Log in with the administrator account",
        "ph_method_key": "Paste an API key",
        "ph_paste_help": "In Immich: Account settings > API Keys > New API Key (all permissions).",
        "ph_login_submit": "Connect",
        "ph_all_set": "The administrator and the installer's API key are in place. Run again to check the tablet album.",
        "fa_password_help": "Easy to read aloud. They can change it in each app.",
        "fa_add_submit": "Add this person",
        "done": "done",
        "todo": "to do",
        "status_title": "NonnaHub setup",
        "redo": "Do or redo a step: ./INSTALL.sh step <name>",
    },
    "fr": {
        "ha_title": "Home Assistant (compte propriétaire, jeton, reverse proxy, tableau de bord)",
        "ha_down": "Home Assistant ne tourne pas (./INSTALL.sh status)",
        "ha_no_owner": "pas encore de compte propriétaire",
        "ha_token_missing": "l'installateur n'a pas de jeton Home Assistant",
        "ha_token_refused": "le jeton Home Assistant est refusé",
        "ha_not_admin": "le compte du jeton n'est pas administrateur",
        "ha_proxy": "le lien aidants n'est pas encore autorisé via le proxy",
        "ha_dashboard": "le tableau de bord NonnaHub n'est pas encore celui par défaut",
        "admin_down": "le tableau de bord d'administration ne répond pas (voir : ./INSTALL.sh logs admin ; le relancer : ./INSTALL.sh step services)",
        "ha_admin_stale": "le tableau de bord d'administration n'utilise pas le jeton Home Assistant actuel : refaites cette étape (./INSTALL.sh step homeassistant)",
        "ha_waiting": "Attente de Home Assistant",
        "ha_owner_intro": "Créez le compte propriétaire Home Assistant (vous, qui gérez NonnaHub).\n"
                          "  Les membres de la famille auront leur propre compte ensuite.",
        "ha_owner_name": "Votre nom",
        "ha_username": "Nom d'utilisateur (minuscules, sans espaces)",
        "ha_password": "Mot de passe (8 caractères minimum, non affiché)",
        "ha_password2": "Le même mot de passe",
        "ha_login_password": "Mot de passe (non affiché)",
        "ha_password_short": "8 caractères minimum, s'il vous plaît.",
        "ha_password_mismatch": "Les deux mots de passe diffèrent, réessayez.",
        "ha_login_intro": "Home Assistant a déjà un propriétaire. Connectez-vous avec un compte administrateur\n"
                          "  (l'installateur crée alors son propre jeton), ou collez un jeton longue durée.",
        "ha_login_bad": "Nom d'utilisateur ou mot de passe incorrect.",
        "ha_mfa": "Code à deux facteurs de votre application d'authentification",
        "ha_not_admin_login": "Ce compte n'est pas administrateur. Connectez-vous avec le compte propriétaire.",
        "ha_paste_intro": "Dans Home Assistant : votre nom (en bas à gauche) > Sécurité > Jetons d'accès longue\n"
                          "  durée > Créer un jeton. Collez-le ici (Entrée pour passer).",
        "ha_token": "Jeton",
        "ha_owner_ok": "Compte propriétaire créé ; les écrans d'accueil de Home Assistant sont faits.",
        "ha_token_ok": "Jeton enregistré : la tablette peut afficher le mot de la famille.",
        "ha_gave_up": "Étape Home Assistant non terminée. Refaites-la avec : ./INSTALL.sh step homeassistant",
        "ha_failed": "Home Assistant a refusé",
        "ph_title": "Photos (compte administrateur Immich, clé API, album de la tablette)",
        "ph_down": "Immich (photos) ne répond pas (./INSTALL.sh status)",
        "ph_no_admin": "pas encore de compte administrateur Immich",
        "ph_key_missing": "l'installateur n'a pas de clé API Immich",
        "ph_key_refused": "la clé API Immich est refusée",
        "ph_not_admin": "le compte de la clé n'est pas l'administrateur Immich",
        "ph_album": "l'album de la tablette n'est pas encore prêt",
        "ph_ml": "le réglage d'apprentissage automatique d'Immich ne correspond pas à ENABLE_PHOTOS_ML dans docker/.env",
        "ph_ml_off": "Apprentissage automatique d'Immich désactivé (inutile pour la tablette ; ENABLE_PHOTOS_ML=1 le réactive)",
        "ph_ml_on": "Apprentissage automatique d'Immich activé",
        "ph_admin_stale": "le tableau de bord d'administration n'utilise pas la clé ou l'album Immich actuels : refaites cette étape (./INSTALL.sh step photos)",
        "ph_waiting": "Attente d'Immich",
        "ph_admin_intro": "Créez le compte administrateur Immich (vous). Il gère aussi les photos de la\n"
                          "  famille, dont chaque membre aura son propre compte ensuite.",
        "ph_email": "E-mail (pour se connecter à Immich ; aucun e-mail n'est envoyé)",
        "ph_email_login": "E-mail de l'administrateur Immich",
        "ph_login_intro": "Immich a déjà un administrateur. Connectez-vous avec lui (l'installateur crée alors sa\n"
                          "  propre clé API), ou collez une clé API.",
        "ph_login_bad": "E-mail ou mot de passe incorrect.",
        "ph_paste_intro": "Dans Immich : Paramètres du compte > Clés API > Nouvelle clé API (toutes les\n"
                          "  permissions). Collez-la ici (Entrée pour passer).",
        "ph_key": "Clé API",
        "ph_admin_ok": "Administrateur Immich créé ; ses écrans d'accueil sont faits.",
        "ph_key_ok": "Clé API Immich enregistrée.",
        "ph_gave_up": "Étape Photos non terminée. Refaites-la avec : ./INSTALL.sh step photos",
        "ph_failed": "Immich a refusé",
        "not_used": "non utilisée (photos désactivées)",
        "fa_title": "Famille (comptes Home Assistant et Immich, album de la tablette)",
        "fa_none": "pas encore de membre de la famille",
        "fa_not_in_album": "pas encore accès à l'album de la tablette : {}",
        "fa_needs": "faites d'abord ces étapes : {}",
        "fa_current": "La famille aujourd'hui :",
        "fa_nobody": "  (personne pour l'instant)",
        "fa_shared": "Album de la tablette partagé avec {}.",
        "fa_add": "Ajouter un membre de la famille ?",
        "fa_add_more": "Ajouter un autre membre de la famille ?",
        "fa_intro": "Chaque personne reçoit un compte Home Assistant (alertes, mot du jour, faire sonner la\n"
                    "  tablette) et un compte Immich (photos de la tablette), avec le même mot de passe initial.",
        "fa_intro_ha": "Chaque personne reçoit un compte Home Assistant (alertes, mot du jour, faire sonner la tablette).",
        "fa_name": "Son prénom, comme la famille l'appelle (ex. Julie)",
        "fa_username": "Nom d'utilisateur Home Assistant (minuscules, sans espaces)",
        "fa_username_taken": "Ce nom d'utilisateur est déjà pris.",
        "fa_email": "E-mail pour Immich (seulement pour se connecter ; aucun e-mail n'est envoyé)",
        "fa_email_taken": "Cet e-mail a déjà un compte Immich.",
        "fa_password": "Mot de passe initial (8 caractères minimum ; Entrée garde celui affiché)",
        "fa_ha_ok": "Compte Home Assistant créé pour {}.",
        "fa_im_ok": "Compte Immich créé pour {}, avec accès à l'album de la tablette.",
        "fa_failed": "Non créé",
        "fa_send": "Envoyez ceci à {} (par message, ou lisez-le-lui) :",
        "fa_message": (
            "Bonjour {name} ! Voici comment aider {senior} avec NonnaHub.\n"
            "{tailscale}"
            "1. Installez l'application « Home Assistant ». Serveur : {care}\n"
            "   Nom d'utilisateur : {username}   Mot de passe : {password}\n"
            "   Autorisez les notifications : c'est ainsi que vous recevez les alertes et appels de {senior}.\n"
            "{photos}"
            "Vous pouvez changer votre mot de passe dans chaque application (votre profil)."),
        "fa_message_photos": (
            "2. Installez l'application « Immich ». Serveur : {photos}\n"
            "   E-mail : {email}   Mot de passe : {password}\n"
            "   Ajoutez des photos à l'album « {album} » : elles s'affichent sur la tablette de {senior}.\n"),
        "ba_title": "Bases (langue, prénom affiché sur la tablette, fuseau horaire)",
        "ac_title": "Accès (comment la famille rejoint NonnaHub, domaine et DNS)",
        "fe_title": "Fonctions (photos, appels vidéo, dossier des données)",
        "sv_title": "Services (téléchargement, démarrage, vérifications)",
        "px_title": "Liens (Caddy les sert en HTTPS)",
        "apply_hint": "Enregistré. Appliquez avec : ./INSTALL.sh step services",
        "apply_hint_access": "Enregistré. Appliquez avec : ./INSTALL.sh step services, puis ./INSTALL.sh step proxy",
        "sv_pull": "Téléchargement des images (la première fois peut prendre plusieurs minutes)",
        "sv_up": "Démarrage de NonnaHub",
        "sv_port": "Un port est déjà utilisé par un autre programme. Changez le *_PORT correspondant dans docker/.env, ou arrêtez l'autre programme, puis réessayez.",
        "sv_up_failed": "Docker n'a pas pu démarrer l'ensemble (voir ci-dessus).",
        "sv_ml_removed": "Apprentissage automatique d'Immich supprimé (conteneur, image, modèles) : inutile pour la tablette",
        "sv_removed": "Conteneurs des fonctions désactivées supprimés : {what}",
        "sv_old_images": "{n} ancienne(s) image(s) de NonnaHub supprimée(s) : {size} libérés",
        "sv_disk_low": "Seulement {free} libres pour Docker : le téléchargement des nouvelles images peut échouer (Home Assistant seul fait environ 3,5 Go). Les anciennes images de NonnaHub sont supprimées après la mise à jour.",
        "sv_down": "{what} ne répond pas à {url}",
        "sv_ok": "{what} répond ({url})",
        "sv_edge": "le Caddy intégré (edge) ne tourne pas",
        "sv_stop": "Des services ne tournent pas : réglez d'abord ce problème (./INSTALL.sh logs), puis relancez ./INSTALL.sh.",
        "px_bad": "{url} : {why}",
        "px_no_answer": "pas de réponse (DNS, pare-feu, ou Caddy ne le sert pas encore)",
        "px_cert": "problème de certificat ({e})",
        "px_status": "répond {code}",
        "px_local": "{url} répond sur ce serveur ({code}) ; vérifiez aussi depuis l'extérieur (votre box peut ne pas boucler)",
        "px_waiting": "Attente des liens (Caddy obtient peut-être les certificats)",
        "px_no_caddyfile": "Pas de /etc/caddy/Caddyfile ici : copiez docker/caddy/generated/edge.Caddyfile dans la config de votre proxy, puis rechargez-le.",
        "px_enter": "Appuyez sur Entrée une fois votre proxy rechargé",
        "px_copy": "Copier la config NonnaHub dans {dest} et recharger Caddy maintenant (utilise sudo) ?",
        "px_copied": "Copié dans {dest}",
        "px_import": "Ajoutez cette ligne à {main}, et supprimez les anciens blocs pour les mêmes noms :",
        "px_import_wait": "Appuyez sur Entrée une fois fait (ou tapez 'skip')",
        "px_reloaded": "Caddy rechargé",
        "px_reload_failed": "Échec du rechargement. Voir : sudo journalctl -u caddy --since '5 min ago'",
        "px_invalid": "Caddy a refusé la configuration (souvent un bloc de site en double). Détails :",
        "start_now": "Démarrer NonnaHub maintenant ?",
        "later": "Relancez ./INSTALL.sh quand vous serez prêt.",
        "all_done": "Terminé. Ensuite : installez la tablette (docs/*/02-*). Ajoutez la famille plus tard avec : ./INSTALL.sh step family",
        "step_done": "Étape terminée.",
        "run": "Lancer",
        "run_again": "Relancer",
        "save": "Enregistrer",
        "saved": "Enregistré.",
        "form_changed": "La situation a changé entre-temps : vérifiez à nouveau les questions.",
        "tz_unknown": "Fuseau horaire inconnu : vérifiez l'orthographe (ex. Europe/Paris).",
        "ba_intro": "La langue de la tablette, le prénom qu'elle accueille, et le fuseau horaire de l'horloge et des alertes.",
        "ba_name_help": "Affiché sur l'écran d'accueil de la tablette. Laissez vide pour ne pas afficher de prénom.",
        "ac_intro": "Comment les téléphones de la famille et la tablette joignent ce serveur.",
        "ac_domain_help": "Créez des enregistrements DNS pour ce domaine et ses sous-domaines care., photos., slideshow. et meet. (ou un joker), vers ce serveur.",
        "ac_proxy_help": "Oui si ce serveur fait déjà tourner Caddy pour d'autres sites : NonnaHub y ajoute alors les siens.",
        "ts_ready": "Tailscale est prêt sur ce serveur : {host} ({ip}).",
        "ts_missing": "Tailscale n'est pas installé sur ce serveur (voir https://tailscale.com/download/linux, puis : sudo tailscale up).",
        "ts_install": "L'installer maintenant avec le script officiel de Tailscale ? (utilise sudo)",
        "ts_down": "Tailscale est installé, mais ce serveur n'est relié à aucun compte Tailscale.",
        "ts_up": "Le relier maintenant ? Un lien s'affiche : ouvrez-le sur n'importe quel appareil et connectez-vous, ou créez un compte gratuit (utilise sudo)",
        "ts_no_dns": "MagicDNS est désactivé dans votre compte Tailscale. Activez-le sur https://login.tailscale.com/admin/dns",
        "ts_no_https": "Les certificats HTTPS sont désactivés dans votre compte Tailscale. Sur https://login.tailscale.com/admin/dns, rubrique HTTPS Certificates, cliquez sur Enable HTTPS.",
        "ts_again": "Appuyez sur Entrée pour vérifier à nouveau (ou tapez skip pour saisir le nom vous-même)",
        "ts_name_tip": "Les liens de la famille commenceront par https://{host}. Pour des liens plus courts, renommez cette machine maintenant, avant que la famille installe les applis (leurs adresses enregistrées ne marcheraient plus ensuite) : sur https://login.tailscale.com/admin/machines, ouvrez le menu ... de {name}, choisissez Edit machine name (par exemple nonna), puis relancez ./INSTALL.sh step access. La partie {tailnet} peut être remplacée par un nom plus parlant sur https://login.tailscale.com/admin/dns (Rename tailnet).",
        "ts_expiry": "La connexion Tailscale de ce serveur expire le {date}, et NonnaHub ne répondrait alors plus. Sur https://login.tailscale.com/admin/machines, ouvrez le menu ... de {name} et choisissez Disable key expiry.",
        "fa_message_ts": "Installez d'abord l'application « Tailscale », puis ouvrez ce lien pour rejoindre le réseau privé de NonnaHub : {invite}\n"
                         "   Laissez Tailscale activé : les applications ci-dessous passent par lui pour joindre NonnaHub.\n",
        "fa_message_ts_nolink": "Installez d'abord l'application « Tailscale », ouvrez le lien d'invitation que je vous envoie, et laissez Tailscale activé : les applications ci-dessous passent par lui pour joindre NonnaHub.\n",
        "fa_invite": "Lien d'invitation Tailscale pour cette personne (Entrée pour passer ; console d'administration Tailscale > Machines > ... de ce serveur > Share...)",
        "fa_invite_help": "NonnaHub n'est joignable que par Tailscale : le lien est ajouté au message à lui envoyer.",
        "fe_intro": "Ce que propose la tablette, et où NonnaHub range ses données.",
        "fe_photos_help": "La famille ajoute des photos avec l'appli Immich ; la tablette les montre en diaporama.",
        "fe_meet_help": "Appels vidéo Jitsi entre la famille et la tablette.",
        "fe_data_help": "Photos, réglages et historique de Home Assistant. Sauvegardez ce dossier.",
        "sv_intro": "Télécharge les programmes de NonnaHub (quelques minutes la première fois), les démarre, et vérifie que chacun répond.",
        "sv_run": "Télécharger et démarrer",
        "px_intro": "Démarre le Caddy fourni, qui sert tous les liens (en HTTPS avec un domaine ou Tailscale), puis vérifie chaque lien.",
        "px_intro_host": "Donne la config de NonnaHub au Caddy qui tourne déjà sur ce serveur et le recharge, puis vérifie chaque lien.",
        "px_run": "Mettre en place les liens",
        "ha_down_form": "Home Assistant ne répond pas encore. Faites d'abord l'étape Services ; le bouton ci-dessous l'attend jusqu'à 2 minutes.",
        "ha_create": "Créer le compte",
        "ha_method": "Comment relier l'installateur à Home Assistant",
        "ha_method_login": "Me connecter avec le compte administrateur",
        "ha_method_token": "Coller un jeton longue durée",
        "ha_username_login": "Nom d'utilisateur administrateur",
        "ha_mfa_optional": "Code à deux facteurs (seulement si vous l'avez activé)",
        "ha_mfa_needed": "Ce compte utilise la double authentification : tapez le code de votre appli.",
        "ha_mfa_bad": "Code à deux facteurs incorrect.",
        "ha_paste_help": "Dans Home Assistant : votre nom (en bas à gauche) > Sécurité > Jetons d'accès longue durée > Créer un jeton.",
        "ha_login_submit": "Se connecter",
        "ha_all_set": "Le compte propriétaire et le jeton de l'installateur sont en place. Relancez pour réappliquer le réglage du proxy et le tableau de bord NonnaHub.",
        "ph_down_form": "Immich ne répond pas encore (cela peut prendre quelques minutes après l'étape Services). Le bouton ci-dessous l'attend jusqu'à 4 minutes.",
        "ph_create": "Créer l'administrateur",
        "ph_method": "Comment relier l'installateur à Immich",
        "ph_method_login": "Me connecter avec le compte administrateur",
        "ph_method_key": "Coller une clé API",
        "ph_paste_help": "Dans Immich : Paramètres du compte > Clés API > Nouvelle clé API (toutes les permissions).",
        "ph_login_submit": "Se connecter",
        "ph_all_set": "L'administrateur et la clé API de l'installateur sont en place. Relancez pour vérifier l'album de la tablette.",
        "fa_password_help": "Facile à lire à voix haute. Ils peuvent le changer dans chaque appli.",
        "fa_add_submit": "Ajouter cette personne",
        "done": "fait",
        "todo": "à faire",
        "status_title": "Installation NonnaHub",
        "redo": "Faire ou refaire une étape : ./INSTALL.sh step <nom>",
    },
}


def texts(v):
    return TEXTS.get(v.get("NONNA_LANG"), TEXTS["en"])


# --------------------------------------------------------------------------- terminal UI
class TerminalUI:

    def __init__(self):
        self.errors = {}  # field -> message, from the last apply()

    def field_error(self, name, text):
        """An answer was refused while applying (e.g. a wrong password): the step asks again.
        name "" = not about one field (nothing to ask again); "*" = the form changed."""
        self.errors[name] = text
        if text:
            self.warn(text)

    def message(self, title, text):
        """A text to pass on (e.g. to a family member)."""
        self.say("\n  " + title)
        self.say("\n".join("  | " + line for line in text.splitlines()) + "\n")

    def say(self, text):
        print(text, flush=True)

    def ok(self, text):
        print(f"  ✔ {text}", flush=True)

    def warn(self, text):
        print(f"  ! {text}", flush=True)

    def ask(self, label, default="", validate=None):
        return wizard.term_ask(label, default, validate)

    def ask_yes(self, label, default=True):
        return wizard.term_ask_yes(label, default)

    def choose(self, title, options, default):
        return wizard.term_choice(title, options, default)

    def secret(self, label):
        try:
            return getpass.getpass(f"? {label}: ").strip()
        except EOFError:
            return ""

    def run(self, cmd, cwd=None):
        """A long command whose output the user should see (e.g. image downloads)."""
        return subprocess.run(cmd, cwd=cwd).returncode

    def wait(self, label, ready, timeout):
        """Calls ready() every 3 s until it is true or timeout seconds pass; returns the last result."""
        end = time.time() + timeout
        print(f"  \u2026 {label} ", end="", flush=True)
        while not ready() and time.time() < end:
            print(".", end="", flush=True)
            time.sleep(3)
        print("\r", end="")
        return ready()


# --------------------------------------------------------------------------- docker helpers
def compose(*args):
    return subprocess.run(["docker", "compose", *args], cwd=wizard.DOCKER_DIR,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


PROJECT = "nonna-hub"  # `name:` in docker/docker-compose.yml


def project_image_ids():
    """Image IDs of NonnaHub's containers (running or not)."""
    p = subprocess.run(["docker", "ps", "-aq", "--filter", f"label=com.docker.compose.project={PROJECT}"],
                       capture_output=True, text=True)
    return container_image_ids(p.stdout.split()) if p.returncode == 0 else set()


def container_image_ids(containers):
    if not containers:
        return set()
    p = subprocess.run(["docker", "inspect", "-f", "{{.Image}}", *containers], capture_output=True, text=True)
    return set(p.stdout.split())


def remove_unused_images(before):
    """Remove the images NonnaHub's containers used before an update and that no container on this
    server uses any more (`docker image prune -a` would also take other stacks' images).
    (how many, bytes freed: the layers no other image shares, as Docker counts them)."""
    p = subprocess.run(["docker", "ps", "-aq"], capture_output=True, text=True)
    unused = before - container_image_ids(p.stdout.split()) if p.returncode == 0 else set()
    if not unused:
        return 0, 0
    unique = {}
    df = subprocess.run(["docker", "system", "df", "-v", "--format", "{{json .Images}}"], capture_output=True, text=True)
    try:
        unique = {i["ID"]: docker_size(i.get("UniqueSize", "")) for i in json.loads(df.stdout or "[]")}
    except (ValueError, TypeError, KeyError):
        pass
    removed = freed = 0
    for image in unused:  # without -f: refused (and kept) if it is tagged twice or still needed
        if subprocess.run(["docker", "image", "rm", image], capture_output=True).returncode == 0:
            removed, freed = removed + 1, freed + unique.get(image, 0)
    return removed, freed


def docker_size(text):
    """Docker's human sizes ("577MB", "1.2GB", "12.3kB") in bytes; 0 if unreadable."""
    m = re.fullmatch(r"([\d.]+)\s*([kMGT]?B)", text.strip())
    units = {"B": 1, "kB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12}
    return int(float(m[1]) * units[m[2]]) if m else 0


def give_back_admin_files(v):
    """The admin container used to run as root: hand its files (data/admin, data/photos) to
    NONNA_UID, once, through Docker (no sudo needed). Before `up`, so it can write them."""
    uid, gid = v.get("NONNA_UID", ""), v.get("NONNA_GID", "")
    if not uid.isdigit() or not gid.isdigit() or uid == "0":
        return
    data = (wizard.DOCKER_DIR / (v.get("DATA_DIR") or "../data")).resolve()
    dirs = [data / "admin", data / "photos"]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    if all(os.stat(os.path.join(root, f)).st_uid == int(uid)
           for d in dirs for root, subdirs, files in os.walk(d) for f in [*files, *subdirs]):
        return
    compose("run", "--rm", "--no-deps", "--user", "0:0", "--entrypoint", "chown", "admin",
            "-R", f"{uid}:{gid}", "/data", "/photos")


def docker_free_bytes():
    """Free space where Docker keeps its images (its folder itself is often root-only)."""
    p = subprocess.run(["docker", "info", "-f", "{{.DockerRootDir}}|{{.OperatingSystem}}"],
                       capture_output=True, text=True)
    path, _, system = p.stdout.strip().partition("|") if p.returncode == 0 else ("", "", "")
    if not path or "Docker Desktop" in system:  # the images live inside its VM
        return None
    while path and path != os.path.dirname(path):
        try:
            return shutil.disk_usage(path).free
        except OSError:
            path = os.path.dirname(path)
    return None


def gigabytes(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


def container_running(name):
    p = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", name],
                       capture_output=True, text=True)
    return p.returncode == 0 and p.stdout.strip() == "true"


HA_CONTAINER = os.environ.get("NONNA_HA_CONTAINER") or "nonna-homeassistant"  # override: tests only
HA_API = wizard.ROOT / "installer" / "ha_api.py"


def ha_api(cmd, *args, env=None, capture=False):
    """Run installer/ha_api.py inside the HA container. Secrets go through the environment and
    are passed to docker by name only, so they never show on a command line.
    Returns (exit code, parsed @@result or None)."""
    env = {k: val for k, val in (env or {}).items() if val is not None}
    names = [a for k in env for a in ("-e", k)]
    full_env = {**os.environ, **env}
    # Its output is shown as it comes (some commands wait for Home Assistant to restart).
    p = subprocess.Popen(["docker", "exec", "-i", *names, HA_CONTAINER, "python3", "-", cmd, *args],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=full_env)
    p.stdin.write(HA_API.read_bytes())
    p.stdin.close()
    res = None
    for raw in p.stdout:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line.startswith("@@result "):
            res = json.loads(line[len("@@result "):])
        else:
            wizard.say(line)
    return p.wait(), (res if capture else None)


# --------------------------------------------------------------------------- steps
class Step:
    name = ""

    def used(self, v):
        """False when the user turned this feature off: the step is then skipped."""
        return True

    def title(self, v):
        raise NotImplementedError

    def check(self, v):
        """(done, [reasons it is not done])"""
        raise NotImplementedError

    def form(self, v, values=None):
        """The questions (installer/forms.py). No fields: the step is a single button."""
        return Form(submit=texts(v)["run"])

    def validate(self, v, values, name):
        """Check one answer beyond its format: None, or (ok|warn|bad, message[, {field: value}])."""
        return None

    def apply(self, v, values, ui):
        """Do whatever is missing with these answers; return True when the step is done.
        Refused answers are reported with ui.field_error(name, message)."""
        raise NotImplementedError

    def run(self, v, ui):
        """Terminal: ask the visible fields one by one, then apply. Asked again (up to 3 times)
        when an answer is refused while applying, e.g. a wrong password."""
        values = {}
        for _ in range(3):
            form = self.form(v, values)
            if form.fields:
                if form.intro:
                    ui.say("\n  " + form.intro)
                values = forms.fill_terminal(self, v, ui, values)
            ui.errors = {}
            if self.apply(v, values, ui):
                return True
            if not any(ui.errors):  # a failure that asking again wouldn't fix
                return False
        return False


# --------------------------------------------------------------------------- configuration steps
# `wizard.py configure` asks these three forms in a row (also in the container fallback).
def slug(name):
    """A username suggested from a name: "Élise Martin" -> "elise.martin"."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9._-]", "", plain.casefold().strip().replace(" ", "."))


def is_username(x):
    return bool(re.fullmatch(r"[a-z0-9._@-]+", x))


def is_name(x):
    return bool(x.strip()) and wizard.is_safe_text(x)


def is_email(x):
    return bool(EMAIL_RE.match(x.strip()))


def lower(x):
    return x.strip().lower()


def casefold(x):
    return x.strip().casefold()


def timezones():
    """Time zone names for the page's suggestions; empty where Python has no time zone data."""
    try:
        import zoneinfo
        names = zoneinfo.available_timezones()
    except Exception:
        return []
    skip = ("Etc/", "SystemV/", "posix/", "right/", "US/", "Canada/", "Mexico/", "Brazil/", "Chile/")
    return sorted(n for n in names if "/" in n and not n.startswith(skip))


class ConfigStep(Step):
    missing = None
    hint = "apply_hint"

    def check(self, v):
        reasons = type(self).missing(v)
        return not reasons, reasons

    def store(self, v, values):
        raise NotImplementedError

    def apply(self, v, values, ui):
        v = wizard.load_values()
        wizard.use_language(v)
        self.store(v, forms.normalized(self.form(v, values), values))
        wizard.use_language(v)
        if self.name == "features":
            wizard.derive(v)
            wizard.port_checks(v)
        wizard.save(v)
        reasons = type(self).missing(v)
        for r in reasons:
            ui.warn(r)
        if not reasons and container_running(HA_CONTAINER):
            ui.say("  " + texts(v)[self.hint])
        elif not reasons:
            ui.ok(texts(v)["saved"])
        return not reasons


class BasicsStep(ConfigStep):
    name = "basics"
    missing = staticmethod(wizard.basics_missing)

    def title(self, v):
        return texts(v)["ba_title"]

    def form(self, v, values=None):
        values = values or {}
        lang = values.get("NONNA_LANG") or v.get("NONNA_LANG") or "fr"
        wizard.use_language({"NONNA_LANG": lang})
        T, t = wizard.T, texts({"NONNA_LANG": lang})
        return Form([
            Field("NONNA_LANG", "Language / Langue", "select", default=v.get("NONNA_LANG") or "fr",
                  options=[("fr", "Français"), ("en", "English")], reload=True,
                  term_label="Language / Langue (fr/en)", terminal="text"),
            Field("welcome", "", "info", term_text="\n" + T["welcome"] + "\n", terminal="only"),
            Field("SENIOR_NAME", T["name"], default=v.get("SENIOR_NAME", ""), valid=wizard.is_safe_text,
                  optional=True, help=t["ba_name_help"]),
            Field("TZ", T["tz"], default=v.get("TZ") or wizard.default_timezone(), valid=wizard.is_timezone,
                  suggestions=timezones(), live=True),
        ], intro=t["ba_intro"], submit=t["save"])

    def validate(self, v, values, name):
        if name == "TZ":
            known = timezones()
            if known and values["TZ"] not in known:
                return "warn", texts(values)["tz_unknown"]
            return "ok", ""
        return None

    def store(self, v, values):
        v["NONNA_LANG"] = values["NONNA_LANG"]
        v["SENIOR_NAME"] = values.get("SENIOR_NAME", "")
        v["TZ"] = values["TZ"]


class AccessStep(ConfigStep):
    name = "access"
    missing = staticmethod(wizard.access_missing)
    hint = "apply_hint_access"

    def title(self, v):
        return texts(v)["ac_title"]

    def form(self, v, values=None):
        wizard.use_language(v)
        T, t = wizard.T, texts(v)
        linux = wizard.HOST_OS == "linux"
        here = "" if wizard.IN_CONTAINER else wizard.local_ip()

        def public_ip(vals):
            guess = "" if here and ipaddress.ip_address(here).is_private else here
            saved = v.get("JVB_ADVERTISE_IPS") if v.get("NONNA_MODE") == "public" else ""  # not a Tailscale address
            return saved or guess or wizard.resolve(vals.get("BASE_DOMAIN", ""))

        public, ts = {"NONNA_MODE": ["public"]}, {"NONNA_MODE": ["tailscale"]}
        return Form([
            Field("NONNA_MODE", T["mode_title"], "choice",
                  default=v["NONNA_MODE"] if v.get("NONNA_MODE") in wizard.MODES else "public",
                  options=[("public", T["mode_public"]),
                           ("tailscale", T["mode_tailscale"] + ("" if linux else " " + T["mode_tailscale_linux"]),
                            "" if linux else T["mode_tailscale_linux"])]),
            Field("BASE_DOMAIN", T["domain"], default=v.get("BASE_DOMAIN", ""), show_if=public,
                  valid=wizard.is_domain, normalize=lower, live=True, term_check=True,
                  confirm=T["dns_keep"], retry_default="", help=t["ac_domain_help"]),
            Field("PROXY", T["proxy"], "yesno", default="1" if v.get("PROXY_MODE") == "host" else "0",
                  show_if=public, help=t["ac_proxy_help"]),
            Field("PUBLIC_IP", T["public_ip"], default=public_ip, show_if=public, valid=wizard.is_ip, live=True),
            Field("TAILSCALE_HOST", T["ts_host"], default=v.get("TAILSCALE_HOST", ""), show_if=ts,
                  valid=wizard.is_ts_host, normalize=lower, live=True,
                  before=lambda vals, ui: self.tailscale_ready(v, ui)),
            Field("TS_IP", T["ts_ip"], default=lambda vals: (v.get("JVB_ADVERTISE_IPS") if v.get("NONNA_MODE") == "tailscale"
                  else "") or wizard.resolve(vals.get("TAILSCALE_HOST", "")), show_if=ts, valid=wizard.is_ip),
        ], intro=t["ac_intro"], submit=t["save"])

    @staticmethod
    def tailscale_ready(v, ui):
        """Terminal, before asking the Tailscale name: install Tailscale, log in, or say what to
        turn on in the Tailscale account, until it is ready; then its name and IP are the answers'
        defaults. Without the tailscale command (a container, not Linux) the user types them."""
        t = texts(v)
        while True:
            info = wizard.tailscale_info()
            if info["state"] == "ready":
                ui.ok(t["ts_ready"].format(host=info["host"], ip=info["ip"]))
                if info["expiry"]:
                    ui.warn(t["ts_expiry"].format(date=info["expiry"], name=info["host"].split(".")[0]))
                if not v.get("TAILSCALE_HOST"):  # first setup only: renaming later breaks the family's apps
                    labels = info["host"].split(".")
                    ui.say("  " + t["ts_name_tip"].format(host=info["host"], name=labels[0],
                                                          tailnet=".".join(labels[1:])))
                return {"TAILSCALE_HOST": info["host"], "TS_IP": info["ip"]}
            if wizard.IN_CONTAINER or wizard.HOST_OS != "linux":
                return {}
            ui.warn(t["ts_" + info["state"]])
            if info["state"] == "missing" and ui.ask_yes(t["ts_install"], True):
                ui.run(["sh", "-c", "curl -fsSL https://tailscale.com/install.sh | sh"])
                continue
            if info["state"] == "down" and ui.ask_yes(t["ts_up"], True):
                ui.run(["sudo", "tailscale", "up"])
                continue
            if ui.ask(t["ts_again"]).strip().lower() == "skip":
                return {}

    def validate(self, v, values, name):
        T = wizard.T
        if name == "BASE_DOMAIN":
            state, ip = wizard.dns_state(values["BASE_DOMAIN"])
            d = values["BASE_DOMAIN"]
            if state == "none":
                return "warn", T["dns_none"].format(d=d)
            if state == "other":
                here = wizard.local_ip()
                return "warn", T["dns_other"].format(d=d, ip=ip, here=here), {"PUBLIC_IP": ip}
            return "ok", T["dns_ok"].format(d=d, ip=ip), {"PUBLIC_IP": ip}
        if name == "TAILSCALE_HOST":
            ip = wizard.resolve(values["TAILSCALE_HOST"])
            if not ip:
                return "warn", T["dns_none"].format(d=values["TAILSCALE_HOST"])
            return "ok", T["dns_ok"].format(d=values["TAILSCALE_HOST"], ip=ip), {"TS_IP": ip}
        if name == "PUBLIC_IP" and values.get("BASE_DOMAIN"):
            ip = wizard.resolve(values["BASE_DOMAIN"])
            if ip and ip != values["PUBLIC_IP"]:
                return "warn", T["dns_other"].format(d=values["BASE_DOMAIN"], ip=ip, here=values["PUBLIC_IP"])
            return "ok", ""
        return None

    def store(self, v, values):
        mode = values["NONNA_MODE"]
        v["NONNA_MODE"] = mode
        if mode == "public":
            v["BASE_DOMAIN"] = values["BASE_DOMAIN"]
            v["PROXY_MODE"] = "host" if values.get("PROXY") == "1" else "bundled"
            v["JVB_ADVERTISE_IPS"] = values["PUBLIC_IP"]
        elif mode == "tailscale":
            v["PROXY_MODE"] = "bundled"
            v["TAILSCALE_HOST"] = values["TAILSCALE_HOST"]
            v["JVB_ADVERTISE_IPS"] = values["TS_IP"]


class FeaturesStep(ConfigStep):
    name = "features"
    missing = staticmethod(wizard.features_missing)

    def title(self, v):
        return texts(v)["fe_title"]

    def form(self, v, values=None):
        wizard.use_language(v)
        T, t = wizard.T, texts(v)
        return Form([
            Field("ENABLE_PHOTOS", T["photos"], "yesno", default=v.get("ENABLE_PHOTOS", "1"),
                  help=t["fe_photos_help"]),
            Field("ENABLE_MEET", T["meet"], "yesno", default=v.get("ENABLE_MEET", "1"),
                  help=t["fe_meet_help"]),
            Field("DATA_DIR", T["data_dir"], default=v.get("DATA_DIR") or "../data",
                  help=t["fe_data_help"]),
        ], intro=t["fe_intro"], submit=t["save"])

    def store(self, v, values):
        v["ENABLE_PHOTOS"] = values["ENABLE_PHOTOS"]
        v["ENABLE_MEET"] = values.get("ENABLE_MEET", "1")
        v["DATA_DIR"] = values.get("DATA_DIR") or "../data"


# --------------------------------------------------------------------------- services
def fingerprint(secret):
    """Same as admin/server.py: a short one-way tag, to compare secrets without sending them."""
    return hashlib.sha256(secret.encode()).hexdigest()[:12] if secret else ""


def admin_health(v, tries=5):
    """What the admin dashboard (admin/server.py, `api/health`) sees of Home Assistant and Immich,
    asked through the hub's loopback port with the tablet key; None if it doesn't answer. Retried
    a few seconds: a step may have just recreated the container."""
    req = urllib.request.Request(f"http://127.0.0.1:{v.get('HUB_PORT') or 8100}/admin/api/health",
                                 headers={"Cookie": f"nonna_key={v.get('TABLET_KEY', '')}"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 401:  # it has another tablet key: started before .env changed, so stale too
                return {}
            if i < tries - 1:
                time.sleep(2)
        except (OSError, ValueError):
            if i < tries - 1:
                time.sleep(2)
    return None


def admin_problems(v, state_key, fp_key, secret, stale_text, album=None):
    """Reasons (texts) why the admin dashboard can't use the service with the current secrets.
    The `admin` container reads them at start-up only, so a stale one means it was not recreated
    after the secret changed (redoing the step does that)."""
    t = texts(v)
    h = admin_health(v)
    if h is None:
        return [t["admin_down"]]
    stale = h.get(state_key) != "ok" or h.get(fp_key) != fingerprint(secret)
    if album is not None and h.get("album") != fingerprint(album):
        stale = True
    return [t[stale_text]] if stale else []


def http_code(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError, ValueError):
        return None


class ServicesStep(Step):
    """docker compose pull + up, then each service's health URL (on the loopback ports)."""

    name = "services"

    def title(self, v):
        return texts(v)["sv_title"]

    @staticmethod
    def targets(v):
        """(name, URL, seconds to wait at start-up)"""
        profiles = v.get("COMPOSE_PROFILES", "").split(",")
        out = [("Tablet hub", f"http://127.0.0.1:{v.get('HUB_PORT')}/config.json", 60),
               ("Admin dashboard", f"http://127.0.0.1:{v.get('HUB_PORT')}/admin/", 60),
               ("Home Assistant", f"http://127.0.0.1:{v.get('HA_PORT')}/", 180)]
        if "photos" in profiles:
            out.append(("Immich (photos)", f"http://127.0.0.1:{v.get('PHOTOS_PORT')}/api/server/ping", 240))
        if "meet" in profiles:
            out.append(("Jitsi (video)", f"http://127.0.0.1:{v.get('MEET_PORT')}/", 120))
        return out

    @staticmethod
    def answers(url):
        code = http_code(url)
        return code is not None and 200 <= code < 500

    def check(self, v):
        t = texts(v)
        reasons = [t["sv_down"].format(what=w, url=u) for w, u, _ in self.targets(v) if not self.answers(u)]
        if "edge" in v.get("COMPOSE_PROFILES", "").split(",") and not container_running("nonna-edge"):
            reasons.append(t["sv_edge"])
        return not reasons, reasons

    def form(self, v, values=None):
        t = texts(v)
        return Form(intro=t["sv_intro"], submit=t["sv_run"])

    def apply(self, v, values, ui):
        t = texts(v)
        free = docker_free_bytes()
        if free is not None and free < 5e9:
            ui.warn(t["sv_disk_low"].format(free=gigabytes(free)))
        before = project_image_ids()  # to remove the ones this update replaces
        give_back_admin_files(v)
        ui.say("  " + t["sv_pull"])
        ui.run(["docker", "compose", "pull"], cwd=wizard.DOCKER_DIR)
        ui.say("  " + t["sv_up"])
        p = subprocess.run(["docker", "compose", "up", "-d", "--remove-orphans"], cwd=wizard.DOCKER_DIR,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if p.returncode != 0:
            ui.say(p.stdout)
            busy = re.search(r"port is already allocated|address already in use", p.stdout, re.I)
            ui.warn(t["sv_port"] if busy else t["sv_up_failed"])
            return False
        ui.say("\n".join(p.stdout.strip().splitlines()[-5:]))
        if "photos-ml" not in v.get("COMPOSE_PROFILES", "").split(",") and self.remove_ml():
            ui.ok(t["sv_ml_removed"])
        if gone := self.remove_inactive():
            ui.ok(t["sv_removed"].format(what=", ".join(gone)))
        removed, freed = remove_unused_images(before)
        if removed:
            ui.ok(t["sv_old_images"].format(n=removed, size=gigabytes(freed)))
        for what, url, timeout in self.targets(v):
            if ui.wait(what, lambda: self.answers(url), timeout):
                ui.ok(t["sv_ok"].format(what=what, url=url))
            else:
                ui.warn(t["sv_down"].format(what=what, url=url))
        done, reasons = self.check(v)
        return done

    @staticmethod
    def remove_inactive():
        """Containers of services whose profile is off (photos, meet or edge turned off): `up
        --remove-orphans` keeps them, and an old edge would keep ports 80/443. Volumes and data stay."""
        active = subprocess.run(["docker", "compose", "config", "--services"], cwd=wizard.DOCKER_DIR,
                                capture_output=True, text=True)
        if active.returncode != 0:
            return []
        running = subprocess.run(["docker", "ps", "-a", "--filter", f"label=com.docker.compose.project={PROJECT}",
                                  "--format", '{{.Label "com.docker.compose.service"}}'],
                                 capture_output=True, text=True)
        gone = sorted(set(running.stdout.split()) - set(active.stdout.split()) - {"immich-machine-learning"})
        if gone and running.returncode == 0:
            compose("rm", "-sf", *gone)
            return gone
        return []

    @staticmethod
    def remove_ml():
        """Machine learning is opt-in (profile photos-ml): `up --remove-orphans` keeps the container
        of a profile that was turned off, so remove it here, with its image and model cache."""
        p = subprocess.run(["docker", "inspect", "-f",
                            '{{.Config.Image}}{{range .Mounts}}{{if eq .Type "volume"}} {{.Name}}{{end}}{{end}}',
                            "nonna-immich-ml"], capture_output=True, text=True)
        if p.returncode != 0:
            return False
        image, *volumes = p.stdout.split()
        compose("rm", "-sf", "immich-machine-learning")
        for what in (["image", "rm", image], ["volume", "rm", *volumes] if volumes else None):
            if what:  # refused when something else still uses it: fine
                subprocess.run(["docker", *what], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True


# --------------------------------------------------------------------------- proxy (links)
HOST_CADDY_MAIN = "/etc/caddy/Caddyfile"


def fetch_status(url, local=False):
    """HTTP status of url, or an exception. local=True connects to this server (127.0.0.1) while
    still asking for the real name, for routers that don't loop a server's own address back."""
    from urllib.parse import urlsplit
    u = urlsplit(url)
    path = (u.path or "/") + (f"?{u.query}" if u.query else "")
    host = "127.0.0.1" if local else u.hostname
    if u.scheme == "https":
        ctx = ssl.create_default_context()
        conn = HTTPSConnection(host, u.port or 443, timeout=6, context=ctx)
        if local:  # TLS for the real name over a socket to ourselves
            sock = socket.create_connection((host, u.port or 443), timeout=6)
            conn.sock = ctx.wrap_socket(sock, server_hostname=u.hostname)
    else:
        conn = HTTPConnection(host, u.port or 80, timeout=6)
    try:
        conn.request("GET", path, headers={"Host": u.netloc, "User-Agent": "NonnaHub installer"})
        return conn.getresponse().status
    finally:
        conn.close()


class ProxyStep(Step):
    """The links, as the family will open them: through Caddy (the host's or the bundled one)."""

    name = "proxy"

    def title(self, v):
        return texts(v)["px_title"]

    def problems(self, v):
        """(reasons the links fail, notes about links only checked from this server)"""
        t = texts(v)
        urls = wizard.build_urls(v)
        reasons, notes = [], []
        for name, url in urls.items():
            target = url + ("/config.json" if name == "hub" else "/")
            try:
                code, how = fetch_status(target), ""
            except ssl.SSLError as e:
                reasons.append(t["px_bad"].format(url=url, why=t["px_cert"].format(e=getattr(e, "reason", e))))
                continue
            except OSError:
                if not url.startswith("https://"):
                    reasons.append(t["px_bad"].format(url=url, why=t["px_no_answer"]))
                    continue
                try:
                    code, how = fetch_status(target, local=True), "local"
                except (OSError, ssl.SSLError):
                    reasons.append(t["px_bad"].format(url=url, why=t["px_no_answer"]))
                    continue
            ok = code == 200 if name == "hub" else code < 500
            if not ok:
                reasons.append(t["px_bad"].format(url=url, why=t["px_status"].format(code=code)))
            elif how == "local":
                notes.append(t["px_local"].format(url=url, code=code))
        return reasons, notes

    def check(self, v):
        if not wizard.access_complete(v):
            return False, [texts(v)["fa_needs"].format("access")]
        reasons, _ = self.problems(v)
        return not reasons, reasons

    def form(self, v, values=None):
        t = texts(v)
        return Form(intro=t["px_intro_host" if v.get("PROXY_MODE") == "host" else "px_intro"], submit=t["px_run"])

    def apply(self, v, values, ui):
        t = texts(v)
        if not wizard.access_complete(v):
            ui.warn(t["fa_needs"].format("access"))
            return False
        self.give_config(v, ui)
        # A first certificate can take a minute or two.
        ui.say(f"  \u2026 {t['px_waiting']}")
        end = time.time() + 150
        while True:
            reasons, notes = self.problems(v)
            if not reasons or time.time() > end:
                break
            time.sleep(5)
        for n in notes:
            ui.warn(n)
        for r in reasons:
            ui.warn(r)
        return not reasons

    def give_config(self, v, ui):
        """Give the generated config to Caddy: the host's (copy + reload) or the bundled edge."""
        if v.get("PROXY_MODE") == "host":
            self.host_caddy(v, ui)
        else:
            compose("up", "-d", "edge")

    def host_caddy(self, v, ui):
        """A Caddy already installed on the host: it runs as the `caddy` user, which usually can't
        read files in a home folder, so the generated file is copied into /etc/caddy."""
        t = texts(v)
        dest, main, src = wizard.HOST_CADDY_COPY, HOST_CADDY_MAIN, wizard.EDGE_CADDYFILE
        if not os.path.exists(main) or not shutil_which("caddy"):
            ui.warn(t["px_no_caddyfile"])
            ui.ask(t["px_enter"])
            return
        import_re = re.compile(r"^\s*import\s+" + re.escape(dest) + r"\s*$", re.M)

        def imported():
            try:
                with open(main, encoding="utf-8") as f:
                    return bool(import_re.search(f.read()))
            except OSError:
                return False

        same = os.path.exists(dest) and open(dest, "rb").read() == src.read_bytes()
        if same and imported():
            return  # nothing to change: the links check follows
        if not same:
            if not ui.ask_yes(t["px_copy"].format(dest=dest), True):
                return
            if subprocess.run(["sudo", "install", "-m", "644", str(src), dest]).returncode != 0:
                return
            ui.ok(t["px_copied"].format(dest=dest))
        while not imported():
            ui.warn(t["px_import"].format(main=main))
            ui.say(f"    import {dest}")
            if ui.ask(t["px_import_wait"]).strip() == "skip":
                return
        validate = ["caddy", "validate", "--config", main, "--adapter", "caddyfile"]
        ok = subprocess.run(["sudo", "-u", "caddy", *validate], capture_output=True).returncode == 0 \
            or subprocess.run(["sudo", *validate], capture_output=True).returncode == 0
        if not ok:
            ui.warn(t["px_invalid"])
            out = subprocess.run(["sudo", *validate], capture_output=True, text=True)
            lines = [line for line in (out.stdout + out.stderr).splitlines() if re.search("error|ambiguous", line, re.I)]
            ui.say("\n".join(lines[-5:]))
            return
        if subprocess.run(["sudo", "systemctl", "reload", "caddy"]).returncode == 0:
            ui.ok(t["px_reloaded"])
        else:
            ui.warn(t["px_reload_failed"])


def shutil_which(cmd):
    import shutil
    return shutil.which(cmd)


class HomeAssistantStep(Step):
    """Owner account and long-lived token (no HA UI needed), reverse-proxy setting, dashboard."""

    name = "homeassistant"

    def title(self, v):
        return texts(v)["ha_title"]

    def status(self, v):
        if not container_running(HA_CONTAINER):
            return None
        _, res = ha_api("status", env={"HA_TOKEN": v.get("HA_TOKEN", "")}, capture=True)
        return res

    def check(self, v):
        t = texts(v)
        st = self.status(v)
        if st is None:
            return False, [t["ha_down"]]
        reasons = []
        if st["onboarding"] == "no_owner":
            reasons.append(t["ha_no_owner"])
        elif st["token"] != "ok":
            reasons.append(t["ha_token_missing" if st["token"] == "missing" else "ha_token_refused"])
        elif not st["admin"]:
            reasons.append(t["ha_not_admin"])
        else:
            if not st["reverse_proxy"]:
                reasons.append(t["ha_proxy"])
            if not st["dashboard"]:
                reasons.append(t["ha_dashboard"])
            reasons += admin_problems(v, "ha", "ha_token", v.get("HA_TOKEN", ""), "ha_admin_stale")
        return not reasons, reasons

    def form(self, v, values=None):
        t = texts(v)
        st = self.status(v)
        if st is None:
            return Form(intro=t["ha_down_form"], submit=t["run"])
        if st["onboarding"] == "no_owner":
            return Form([
                Field("name", t["ha_owner_name"], valid=is_name),
                Field("username", t["ha_username"], default=lambda vals: slug(vals.get("name", "")),
                      derive="name", valid=is_username, normalize=casefold),
                Field("password", t["ha_password"], "password", min_length=8, invalid=t["ha_password_short"]),
                Field("password2", t["ha_password2"], "password", match="password",
                      invalid=t["ha_password_mismatch"]),
            ], intro=t["ha_owner_intro"], submit=t["ha_create"])
        if st["token"] != "ok" or not st["admin"]:
            login = {"method": ["login"]}
            return Form([
                Field("method", t["ha_method"], "choice", default="login",
                      options=[("login", t["ha_method_login"]), ("token", t["ha_method_token"])]),
                Field("username", t["ha_username_login"], show_if=login, normalize=casefold),
                Field("password", t["ha_login_password"], "password", show_if=login),
                Field("mfa", t["ha_mfa_optional"], show_if=login, optional=True,
                      valid=lambda x: x.strip().isdigit()),
                Field("token", t["ha_token"], "password", show_if={"method": ["token"]}, help=t["ha_paste_help"],
                      valid=lambda x: bool(re.fullmatch(r"[A-Za-z0-9._\-]+", x.strip()))),
            ], intro=t["ha_login_intro"], submit=t["ha_login_submit"])
        return Form(intro=t["ha_all_set"], submit=t["run_again"])

    def apply(self, v, values, ui):
        t = texts(v)
        ui.say(f"  \u2026 {t['ha_waiting']}")  # ha_api waits up to 2 minutes for HA to start
        st = self.status(v)
        if st is None:
            ui.warn(t["ha_down"])
            return False
        if st["token"] != "ok" or not st["admin"]:
            token = self.get_token(v, values, ui, st)
            if not token:
                return False
            wizard.cmd_set("HA_TOKEN", token)
            v["HA_TOKEN"] = token
            ui.ok(t["ha_token_ok"])
        # Both read the token at start-up. A no-op when they already run with it; otherwise
        # Compose recreates them (e.g. the admin container started before the token existed).
        compose("up", "-d", "hub", "admin")
        # Only after the owner exists: until then HA's onboarding API needs no login, and
        # refusing proxied requests is what keeps it out of reach from the internet.
        env = {"HA_TOKEN": v["HA_TOKEN"]}
        ha_api("reverse-proxy", wizard.build_urls(v).get("care", ""), env=env)
        ha_api("default-dashboard", env=env)
        ha_api("entity-names", v.get("NONNA_LANG", "en"), env=env)
        done, reasons = self.check(v)
        for r in reasons:
            ui.warn(r)
        return done

    # -- token ------------------------------------------------------------
    def token_call(self, v, **fields):
        env = {
            "HA_OWNER_NAME": fields.get("name"),
            "HA_USERNAME": fields.get("username"),
            "HA_PASSWORD": fields.get("password"),
            "HA_MFA_CODE": fields.get("mfa"),
            "HA_LANGUAGE": v.get("NONNA_LANG") or "en",
            "HA_TIME_ZONE": v.get("TZ"),
        }
        _, res = ha_api("token", env=env, capture=True)
        return res or {"ok": False, "error": "no_answer"}

    def get_token(self, v, values, ui, st):
        """A token from the answers: new owner, administrator login, or a pasted token."""
        t = texts(v)
        if st["onboarding"] == "no_owner":
            if not values.get("password"):
                ui.field_error("*", t["form_changed"])
                return None
            res = self.token_call(v, name=values["name"].strip(), username=casefold(values["username"]),
                                  password=values["password"])
            if res.get("ok"):
                ui.ok(t["ha_owner_ok"])
                return res["token"]
            ui.field_error("username" if res.get("error") == "invalid_username" else "",
                           f"{t['ha_failed']}: {res.get('message') or res.get('error')}")
            return None
        if values.get("method") == "token":
            token = (values.get("token") or "").strip()
            st2 = (ha_api("status", env={"HA_TOKEN": token}, capture=True)[1] or {}) if token else {}
            if st2.get("token") != "ok":
                ui.field_error("token", t["ha_token_refused"])
                return None
            if not st2.get("admin"):
                ui.field_error("token", t["ha_not_admin"])
                return None
            return token
        if not values.get("password"):
            ui.field_error("*", t["form_changed"])
            return None
        res = self.token_call(v, username=casefold(values.get("username", "")), password=values["password"],
                              mfa=(values.get("mfa") or "").strip() or None)
        if res.get("ok"):
            return res["token"]
        err = res.get("error")
        if err == "mfa_required":
            ui.field_error("mfa", t["ha_mfa_needed"])
        elif err == "invalid_code":
            ui.field_error("mfa", t["ha_mfa_bad"])
        elif err == "invalid_auth":
            ui.field_error("password", t["ha_login_bad"])
        elif err == "not_admin":
            ui.field_error("username", t["ha_not_admin_login"])
        else:
            ui.field_error("", f"{t['ha_failed']}: {res.get('message') or err}")
        return None


# --------------------------------------------------------------------------- photos (Immich)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PhotosStep(Step):
    """Immich admin account and API key (no Immich UI needed), then the tablet album.

    Immich's API, from its v3.4 source: `GET /api/server/config` says whether an admin exists
    (`isInitialized`); `POST /api/auth/admin-sign-up` needs no login and works only until the
    first admin exists; `POST /api/auth/login` gives a session token; `POST /api/api-keys` makes
    the key. All plain HTTP, so this runs on the host against the published loopback port."""

    name = "photos"

    def used(self, v):
        return "photos" in v.get("COMPOSE_PROFILES", "").split(",")

    def title(self, v):
        return texts(v)["ph_title"]

    @staticmethod
    def call(v, method, path, body=None, key=None, bearer=None):
        """(HTTP status, JSON body or None); status None when Immich can't be reached."""
        base = f"http://127.0.0.1:{v.get('PHOTOS_PORT') or 2283}/api"
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if key:
            headers["x-api-key"] = key
        if bearer:
            headers["Authorization"] = f"Bearer {bearer}"
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read() or b"null")
            except ValueError:
                return e.code, None
        except (urllib.error.URLError, OSError, ValueError):
            return None, None

    def state(self, v, key=None):
        key = v.get("IMMICH_API_KEY", "") if key is None else key
        code, conf = self.call(v, "GET", "/server/config")
        if code != 200:
            return None
        st = {"initialized": bool(conf.get("isInitialized")), "key": "missing", "admin": False, "album": False}
        if key:
            code, me = self.call(v, "GET", "/users/me", key=key)
            st["key"] = "ok" if code == 200 else "refused"
            st["admin"] = code == 200 and bool(me.get("isAdmin"))
            album = v.get("IMMICH_ALBUM_ID")
            if st["key"] == "ok" and album:
                st["album"] = self.call(v, "GET", f"/albums/{album}?withoutAssets=true", key=key)[0] == 200
            if st["admin"]:
                st["ml"] = self.ml_enabled(v, key)
        return st

    @staticmethod
    def ml_wanted(v):
        return "photos-ml" in v.get("COMPOSE_PROFILES", "").split(",")

    def ml_enabled(self, v, key):
        """Immich's machine learning switch (system config), or None when it can't be read."""
        code, conf = self.call(v, "GET", "/system-config", key=key)
        ml = conf.get("machineLearning") if code == 200 and isinstance(conf, dict) else None
        return bool(ml.get("enabled")) if isinstance(ml, dict) else None

    def set_ml(self, v, key, on):
        """Without the container, Immich's smart search, face and OCR jobs would keep failing
        against it, so the setting follows ENABLE_PHOTOS_ML. PUT takes the whole config back."""
        code, conf = self.call(v, "GET", "/system-config", key=key)
        if code != 200 or not isinstance(conf, dict) or not isinstance(conf.get("machineLearning"), dict):
            return False
        conf["machineLearning"]["enabled"] = on
        return self.call(v, "PUT", "/system-config", conf, key=key)[0] == 200

    def check(self, v):
        t = texts(v)
        st = self.state(v)
        if st is None:
            return False, [t["ph_down"]]
        if not st["initialized"]:
            return False, [t["ph_no_admin"]]
        if st["key"] != "ok":
            return False, [t["ph_key_missing" if st["key"] == "missing" else "ph_key_refused"]]
        if not st["admin"]:
            return False, [t["ph_not_admin"]]
        if not st["album"]:
            return False, [t["ph_album"]]
        if st.get("ml") is not None and st["ml"] != self.ml_wanted(v):
            return False, [t["ph_ml"]]
        reasons = admin_problems(v, "photos", "immich_key", v.get("IMMICH_API_KEY", ""), "ph_admin_stale",
                                 album=v.get("IMMICH_ALBUM_ID", ""))
        return not reasons, reasons

    def wait_until_up(self, v, ui, timeout=240):
        end = time.time() + timeout
        ui.say(f"  \u2026 {texts(v)['ph_waiting']}")
        while time.time() < end:
            if self.call(v, "GET", "/server/ping")[0] == 200:
                return True
            time.sleep(3)
        return False

    def form(self, v, values=None):
        t = texts(v)
        st = self.state(v)
        if st is None:
            return Form(intro=t["ph_down_form"], submit=t["run"])
        if not st["initialized"]:
            return Form([
                Field("name", t["ha_owner_name"], valid=is_name),
                Field("email", t["ph_email"], "email", valid=is_email, normalize=lower),
                Field("password", t["ha_password"], "password", min_length=8, invalid=t["ha_password_short"]),
                Field("password2", t["ha_password2"], "password", match="password",
                      invalid=t["ha_password_mismatch"]),
            ], intro=t["ph_admin_intro"], submit=t["ph_create"])
        if st["key"] != "ok" or not st["admin"]:
            login = {"method": ["login"]}
            return Form([
                Field("method", t["ph_method"], "choice", default="login",
                      options=[("login", t["ph_method_login"]), ("key", t["ph_method_key"])]),
                Field("email", t["ph_email_login"], "email", show_if=login, valid=is_email, normalize=lower),
                Field("password", t["ha_login_password"], "password", show_if=login),
                Field("key", t["ph_key"], "password", show_if={"method": ["key"]}, help=t["ph_paste_help"],
                      valid=lambda x: bool(re.fullmatch(r"[A-Za-z0-9._\-]+", x.strip()))),
            ], intro=t["ph_login_intro"], submit=t["ph_login_submit"])
        return Form(intro=t["ph_all_set"], submit=t["run_again"])

    def apply(self, v, values, ui):
        t = texts(v)
        if not self.wait_until_up(v, ui) or (st := self.state(v)) is None:
            ui.warn(t["ph_down"])
            return False
        if st["key"] != "ok" or not st["admin"]:
            key = self.get_key(v, values, ui, st)
            if not key:
                return False
            wizard.cmd_set("IMMICH_API_KEY", key)
            v["IMMICH_API_KEY"] = key
            ui.ok(t["ph_key_ok"])
        wizard.immich_album()  # finds or creates the album and saves IMMICH_ALBUM_ID
        on = self.ml_wanted(v)
        if self.ml_enabled(v, v["IMMICH_API_KEY"]) not in (None, on) and self.set_ml(v, v["IMMICH_API_KEY"], on):
            ui.ok(t["ph_ml_on" if on else "ph_ml_off"])
        compose("up", "-d", "slideshow", "hub", "admin")  # they read the key and album at start-up
        done, reasons = self.check(wizard.read_env(wizard.ENV_FILE))
        for r in reasons:
            ui.warn(r)
        return done

    def get_key(self, v, values, ui, st):
        """An API key from the answers: new administrator, administrator login, or a pasted key."""
        t = texts(v)
        if not st["initialized"]:
            if not values.get("password"):
                ui.field_error("*", t["form_changed"])
                return None
            email, password = lower(values["email"]), values["password"]
            code, res = self.call(v, "POST", "/auth/admin-sign-up",
                                  {"email": email, "password": password, "name": values["name"].strip()})
            if code not in (200, 201):
                message = (res or {}).get("message") if isinstance(res, dict) else None
                # 400 = Immich refused an answer; otherwise (e.g. an admin was created meanwhile) give up
                retry = code == 400 and "not available" not in str(message)
                ui.field_error("email" if retry else "", f"{t['ph_failed']}: {message or code}")
                return None
            res = self.login(v, email, password)
            key = self.key_from_session(v, res["accessToken"], first_admin=True) if res else None
            if key:
                ui.ok(t["ph_admin_ok"])
            else:
                ui.field_error("", t["ph_failed"])
            return key
        if values.get("method") == "key":
            key = (values.get("key") or "").strip()
            st2 = (self.state(v, key) or {}) if key else {}
            if st2.get("key") != "ok":
                ui.field_error("key", t["ph_key_refused"])
                return None
            if not st2.get("admin"):
                ui.field_error("key", t["ph_not_admin"])
                return None
            return key
        if not values.get("password"):
            ui.field_error("*", t["form_changed"])
            return None
        res = self.login(v, lower(values.get("email", "")), values["password"])
        if not res:
            ui.field_error("password", t["ph_login_bad"])
            return None
        if not res.get("isAdmin"):
            self.call(v, "POST", "/auth/logout", {}, bearer=res["accessToken"])
            ui.field_error("email", t["ph_not_admin"])
            return None
        key = self.key_from_session(v, res["accessToken"])
        if not key:
            ui.field_error("", t["ph_failed"])
        return key

    # -- key --------------------------------------------------------------
    def key_from_session(self, v, token, first_admin=False):
        """Create the installer's API key with a login session, then end the session."""
        try:
            if first_admin:  # skip Immich's welcome screens; every setting stays reachable later
                self.call(v, "POST", "/system-metadata/admin-onboarding", {"isOnboarded": True}, bearer=token)
                self.call(v, "PUT", "/users/me/onboarding", {"isOnboarded": True}, bearer=token)
            name = "NonnaHub installer " + time.strftime("%Y-%m-%d %H:%M:%S")
            code, res = self.call(v, "POST", "/api-keys", {"name": name, "permissions": ["all"]}, bearer=token)
            return res.get("secret") if code in (200, 201) and res else None
        finally:
            self.call(v, "POST", "/auth/logout", {}, bearer=token)

    def login(self, v, email, password):
        code, res = self.call(v, "POST", "/auth/login", {"email": email, "password": password})
        if code in (200, 201) and res and res.get("accessToken"):
            return res
        return None


# --------------------------------------------------------------------------- family
def readable_password():
    """Easy to read aloud or type on a phone: 3 groups of 4, no look-alike characters."""
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3))


class FamilyStep(Step):
    """Accounts for each family member: Home Assistant (non-admin) and Immich, plus the tablet album.
    Redoable to add people later. The apps are the list: nothing about the family is stored here."""

    name = "family"

    def title(self, v):
        return texts(v)["fa_title"]

    @staticmethod
    def photos_used(v):
        return PhotosStep().used(v)

    def ha_family(self, v):
        _, res = ha_api("family-list", env={"HA_TOKEN": v.get("HA_TOKEN", "")}, capture=True)
        return res if res and res.get("ok") else None

    def immich_family(self, v):
        """(non-admin users, IDs of users who can open the tablet album), or None."""
        key, album = v.get("IMMICH_API_KEY"), v.get("IMMICH_ALBUM_ID")
        code, users = PhotosStep.call(v, "GET", "/admin/users", key=key)
        code2, info = PhotosStep.call(v, "GET", f"/albums/{album}?withoutAssets=true", key=key)
        if code != 200 or code2 != 200:
            return None
        members = {au["user"]["id"] for au in info.get("albumUsers", [])}
        return [u for u in users if not u.get("isAdmin") and not u.get("deletedAt")], members

    def prerequisites(self, v):
        """Names of the steps that must be done first (their access is reused here)."""
        st = HomeAssistantStep().status(v) or {}
        missing = [] if st.get("token") == "ok" and st.get("admin") else ["homeassistant"]
        if self.photos_used(v) and not PhotosStep().check(v)[0]:
            missing.append("photos")
        return missing

    def check(self, v):
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            return False, [t["fa_needs"].format(", ".join(missing))]
        ha = self.ha_family(v)
        if ha is None:
            return False, [t["ha_down"]]
        reasons = []
        people = len(ha["family"])
        if self.photos_used(v):
            im = self.immich_family(v)
            if im is None:
                return False, [t["ph_down"]]
            users, members = im
            people += len(users)
            outside = [u["name"] for u in users if u["id"] not in members]
            if outside:
                reasons.append(t["fa_not_in_album"].format(", ".join(outside)))
        if not people:
            reasons.append(t["fa_none"])
        return not reasons, reasons

    def taken(self, v):
        """(Home Assistant usernames, Immich emails) already used; cached a few seconds for the
        page's live checks."""
        now = time.time()
        if getattr(self, "_taken", None) and now - self._taken[0] < 10:
            return self._taken[1]
        ha = self.ha_family(v) or {}
        users = set(ha.get("usernames", []))
        emails = set()
        if self.photos_used(v):
            emails = {u["email"].lower() for u in PhotosStep.call(
                v, "GET", "/admin/users", key=v.get("IMMICH_API_KEY"))[1] or []}
        self._taken = (now, (users, emails))
        return users, emails

    def form(self, v, values=None):
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            return Form(intro=t["fa_needs"].format(", ".join(missing)))
        photos = self.photos_used(v)
        ha = self.ha_family(v) or {"family": []}
        users = (self.immich_family(v) or ([], set()))[0] if photos else []
        names = sorted({p["name"] for p in ha["family"]} | {u["name"] for u in users}, key=str.casefold)
        typed = {"name": "*"}
        fields = [
            Field("current", t["fa_current"] + " " + (", ".join(names) if names else t["fa_nobody"].strip()),
                  "info"),
            Field("name", t["fa_name"], valid=is_name),
            Field("username", t["fa_username"], default=lambda vals: slug(vals.get("name", "")), derive="name",
                  valid=is_username, normalize=casefold, show_if=typed, live=True, term_check=True),
        ]
        if photos:
            fields.append(Field("email", t["fa_email"], "email", valid=is_email, normalize=lower, show_if=typed,
                                live=True, term_check=True))
        fields.append(Field("password", t["fa_password"], default=lambda vals: readable_password(),
                            valid=lambda x: len(x) >= 8 and " " not in x, show_if=typed,
                            help=t["fa_password_help"]))
        if v.get("NONNA_MODE") == "tailscale":
            fields.append(Field("ts_invite", t["fa_invite"], optional=True, show_if=typed,
                                valid=lambda x: bool(re.fullmatch(r"https://\S+", x)), help=t["fa_invite_help"]))
        return Form(fields, intro=t["fa_intro" if photos else "fa_intro_ha"], submit=t["fa_add_submit"])

    def validate(self, v, values, name):
        t = texts(v)
        users, emails = self.taken(v)
        if name == "username":
            return ("bad", t["fa_username_taken"]) if values["username"] in users else ("ok", "")
        if name == "email":
            return ("bad", t["fa_email_taken"]) if values["email"] in emails else ("ok", "")
        return None

    def share_outsiders(self, v, ui):
        """Everyone with an Immich account should see the tablet album (added by hand, too).
        Returns (Home Assistant family, Immich users), or None when an app can't be reached."""
        t = texts(v)
        photos = self.photos_used(v)
        ha = self.ha_family(v)
        im = self.immich_family(v) if photos else ([], set())
        if ha is None or im is None:
            ui.warn(t["ha_down"] if ha is None else t["ph_down"])
            return None
        users, members = im
        outside = [u for u in users if u["id"] not in members]
        if outside and self.share_album(v, [u["id"] for u in outside]):
            ui.ok(t["fa_shared"].format(", ".join(u["name"] for u in outside)))
        return ha, users

    def apply(self, v, values, ui):
        """The page: share the album with anyone missing, then add the person typed in (if any)."""
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            ui.warn(t["fa_needs"].format(", ".join(missing)))
            return False
        if self.share_outsiders(v, ui) is None:
            return False
        if (values.get("name") or "").strip() and not self.add_person(v, values, ui):
            return False
        done, reasons = self.check(v)
        for r in reasons:
            ui.warn(r)
        return done

    def run(self, v, ui):
        """The terminal: the people already there, then "add someone?" until the answer is no."""
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            ui.warn(t["fa_needs"].format(", ".join(missing)))
            return False
        found = self.share_outsiders(v, ui)
        if found is None:
            return False
        ha, users = found
        photos = self.photos_used(v)
        ui.say("\n  " + t["fa_current"])
        names = sorted({p["name"] for p in ha["family"]} | {u["name"] for u in users}, key=str.casefold)
        ui.say("\n".join(f"    - {n}" for n in names) if names else t["fa_nobody"])
        first = True
        while ui.ask_yes(t["fa_add"] if first and not names else t["fa_add_more"], default=not names and first):
            first = False
            ui.say("  " + t["fa_intro" if photos else "fa_intro_ha"])
            self._taken = None
            self.add_person(v, forms.fill_terminal(self, v, ui), ui)
        done, reasons = self.check(v)
        for r in reasons:
            ui.warn(r)
        return done

    def share_album(self, v, user_ids):
        code, _ = PhotosStep.call(v, "PUT", f"/albums/{v['IMMICH_ALBUM_ID']}/users",
                                  {"albumUsers": [{"userId": i, "role": "editor"} for i in user_ids]},
                                  key=v.get("IMMICH_API_KEY"))
        return code == 200

    def add_person(self, v, values, ui):
        t = texts(v)
        photos = self.photos_used(v)
        name = values["name"].strip()
        username = casefold(values.get("username", ""))
        email = lower(values.get("email", "")) if photos else ""
        password = values.get("password", "")
        self._taken = None
        users, emails = self.taken(v)
        if username in users:
            ui.field_error("username", t["fa_username_taken"])
            return False
        if photos and email in emails:
            ui.field_error("email", t["fa_email_taken"])
            return False

        _, res = ha_api("family-add", env={"HA_TOKEN": v["HA_TOKEN"], "FAM_NAME": name,
                                           "FAM_USERNAME": username, "FAM_PASSWORD": password}, capture=True)
        if not (res and res.get("ok")):
            ui.field_error("", f"{t['fa_failed']}: {(res or {}).get('message') or (res or {}).get('error')}")
            return False
        self._taken = None
        ui.ok(t["fa_ha_ok"].format(name))

        photos_part = ""
        if photos:
            # No forced password change: the same password works in both apps, and the message
            # tells them how to change it. Immich's minimum (8) is checked by the form.
            code, user = PhotosStep.call(v, "POST", "/admin/users", {
                "email": email, "password": password, "name": name, "shouldChangePassword": False,
            }, key=v["IMMICH_API_KEY"])
            if code in (200, 201) and user and self.share_album(v, [user["id"]]):
                ui.ok(t["fa_im_ok"].format(name))
                code, info = PhotosStep.call(v, "GET", f"/albums/{v['IMMICH_ALBUM_ID']}?withoutAssets=true",
                                             key=v["IMMICH_API_KEY"])
                album = (info or {}).get("albumName", "")
                photos_part = t["fa_message_photos"].format(
                    photos=wizard.build_urls(v).get("photos", ""), email=email, password=password,
                    album=album, senior=v.get("SENIOR_NAME") or "Nonna")
            else:
                ui.warn(f"{t['fa_failed']} (Immich): {(user or {}).get('message') if isinstance(user, dict) else code}")

        message = t["fa_message"].format(
            name=name.split()[0], senior=v.get("SENIOR_NAME") or "Nonna", care=wizard.build_urls(v).get("care", ""),
            username=username, password=password, photos=photos_part,
            tailscale="" if v.get("NONNA_MODE") != "tailscale" else
            t["fa_message_ts"].format(invite=values["ts_invite"]) if (values.get("ts_invite") or "").strip()
            else t["fa_message_ts_nolink"])
        ui.message(t["fa_send"].format(name), message)
        return True


STEPS = [BasicsStep(), AccessStep(), FeaturesStep(), ServicesStep(), ProxyStep(),
         HomeAssistantStep(), PhotosStep(), FamilyStep()]
BY_NAME = {s.name: s for s in STEPS}


# --------------------------------------------------------------------------- commands
def use_language(v):
    wizard.T = wizard.TEXTS.get(v.get("NONNA_LANG"), wizard.TEXTS["en"])  # the wizard's prompt texts


def cmd_step(name):
    v = wizard.read_env(wizard.ENV_FILE)
    use_language(v)
    step = BY_NAME.get(name)
    if step is None:
        print("Steps: " + ", ".join(BY_NAME))
        return 2
    print(f"\n\033[1m{step.title(v)}\033[0m")
    if not step.used(v):
        print("  " + texts(v)["not_used"])
        return 0
    ui = TerminalUI()
    if not step.run(v, ui):
        return 1
    ui.ok(texts(wizard.read_env(wizard.ENV_FILE))["step_done"])  # the language may just have changed
    return 0


def cmd_install():
    """The whole installation, step by step. Every step is safe to repeat, so re-running
    ./INSTALL.sh is safe too: previous answers become the defaults."""
    wizard.configure()  # basics, access and features: all the questions in one go
    v = wizard.read_env(wizard.ENV_FILE)
    use_language(v)
    t, ui = texts(v), TerminalUI()
    if not ui.ask_yes(t["start_now"], True):
        ui.say(t["later"])
        return 0

    def run(step):
        v = wizard.read_env(wizard.ENV_FILE)  # earlier steps may have saved new values
        print(f"\n\033[1m{step.title(v)}\033[0m")
        return step.run(v, ui) if step.used(v) else True

    if not run(BY_NAME["services"]):
        ui.warn(t["sv_stop"])
        return 1
    wizard.summary(v)
    run(BY_NAME["proxy"])
    for name in ("homeassistant", "photos", "family"):
        run(BY_NAME[name])
    cmd_status()
    wizard.links(wizard.read_env(wizard.ENV_FILE))  # the recap, last, so it doesn't scroll away
    print(f"\n\033[1m{t['all_done']}\033[0m")
    return 0


def cmd_status(as_json=False):
    v = wizard.read_env(wizard.ENV_FILE)
    t = texts(v)
    rows = []
    for step in STEPS:
        if not step.used(v):
            rows.append({"step": step.name, "title": step.title(v), "done": True, "used": False,
                         "reasons": [t["not_used"]]})
            continue
        done, reasons = step.check(v)
        rows.append({"step": step.name, "title": step.title(v), "done": done, "used": True, "reasons": reasons})
    if as_json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        print(f"\n\033[1m{t['status_title']}\033[0m")
        for r in rows:
            mark = "-" if not r["used"] else "\033[32m✔\033[0m" if r["done"] else "\033[31m✘\033[0m"
            print(f"  {mark} {r['step']:<14} {r['title']}")
            for reason in r["reasons"]:
                print(f"      - {reason}")
        if not all(r["done"] for r in rows):
            print("  " + t["redo"])
    return 0 if all(r["done"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(cmd_status())
