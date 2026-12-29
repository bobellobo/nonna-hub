"""NonnaHub setup steps: each one knows whether it is done (check) and how to do it (run).

Used by `wizard.py step <name>` and `wizard.py status`. Every run() is safe to repeat: it skips
what is already done. Steps talk to Docker, so they need the host's Python (not the container
fallback of the launchers). Pure standard library.

The user interface goes through a small `ui` object (say / ask / secret / ok / warn).
"""

import datetime
import getpass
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
        "am_title": "Administrator (your account)",
        "am_none": "no administrator account yet",
        "admin_down": "the admin dashboard does not answer (see: ./INSTALL.sh logs admin; restart it: ./INSTALL.sh step services)",
        "am_intro": "Create the administrator account (you, the person who manages NonnaHub).\n"
                          "  Family members get their own accounts later.",
        "am_name": "Your name",
        "am_username": "Username (lowercase, no spaces)",
        "am_password": "Password (at least 8 characters, not shown)",
        "am_password2": "Same password again",
        "am_password_short": "At least 8 characters and no spaces, please.",
        "am_password_mismatch": "The two passwords differ, try again.",
        "am_ok": "Administrator account created: it opens the dashboard and the family app.",
        "not_used": "not used (photos are turned off)",
        "fa_title": "Family (an account for each person)",
        "fa_none": "no family member yet",
        "fa_needs": "do these steps first: {}",
        "fa_current": "Family now:",
        "fa_nobody": "  (nobody yet)",
        "fa_add": "Add a family member?",
        "fa_add_more": "Add another family member?",
        "fa_intro": "Each person gets an account (calls and alerts, the message, ringing the tablet,\n"
                       "  sending photos to the tablet).",
        "fa_name": "Their name, as the family calls them (e.g. Julie)",
        "fa_username": "Username (lowercase, no spaces)",
        "fa_username_taken": "That username is already used.",
        "fa_password": "Initial password (at least 8 characters; Enter keeps the one shown)",
        "fa_ok": "Account created for {}.",
        "fa_failed": "Not created",
        "fa_send": "Send this to {} (by message, or read it to them):",
        "fa_message": (
            "Hello {name}! Here is how to help {senior} with NonnaHub.\n"
            "{tailscale}"
            "1. Open {family} on your phone and log in.\n"
            "   Username: {username}   Password: {password}\n"
            "2. Add the page to your home screen, and open it from there.\n"
            "3. In its Settings, turn on notifications: that is how you get {senior}'s calls.\n"
            "There you can also call {senior} and change the message on the tablet.{photos}\n"
            "Your password can be changed in Settings."),
        "fa_message_photos": " You can send photos too.",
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
        "sv_old_data": "Programs that NonnaHub no longer uses ({what}) left their data behind. Delete it?",
        "sv_old_data_done": "Old data deleted: {what}",
        "sv_old_data_kept": "Kept. Delete it later by running ./INSTALL.sh update again.",
        "sv_removed": "Removed the containers of features that are off: {what}",
        "sv_old_images": "Removed {n} previous NonnaHub image(s): {size} freed",
        "sv_disk_low": "Only {free} free for Docker: downloading new images may fail. NonnaHub's previous images are removed after the update.",
        "sv_down": "{what} does not answer at {url}",
        "sv_ok": "{what} answers ({url})",
        "sv_edge": "the bundled Caddy (edge) is not running",
        "vc_title": "Video calls: do devices reach the video server?",
        "vc_ok": "yes, in the last call ({when})",
        "vc_unknown": "not known yet: no call of two people in the last 14 days. Make one with the phone on mobile data, then check again.",
        "vc_bad": "NO in the last call ({when}): people may see only themselves. Open UDP port {port} to this server in the firewall (on a VPS also in the provider's cloud firewall, at home on the router), then call again with the phone on mobile data. Port already open? That network (an office Wi-Fi, for example) may block it.",
        "vc_bad_ts": "NO in the last call ({when}): people may see only themselves. Check that Tailscale is connected on the tablet and on the phone, then call again.",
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
        "pw_title": "NonnaHub accounts",
        "pw_admin": "administrator",
        "pw_family": "family",
        "pw_how": "New password: ./INSTALL.sh password USERNAME",
        "pw_unknown": "No account is called {name}.",
        "pw_which": "Several accounts are called {name}: use the username.",
        "pw_down": "The admin container does not answer. Check with: ./INSTALL.sh status",
        "pw_new": "New password for {name} (username {username}):",
        # forms
        "run": "Run",
        "run_again": "Run again",
        "save": "Save",
        "saved": "Saved.",
        "form_changed": "The situation changed meanwhile: check the questions again.",
        "tz_unknown": "Unknown time zone: check the spelling (e.g. Europe/Paris).",
        "ba_intro": "The tablet's language, the name it greets, and this server's time zone (the tablet and the phones show their own time).",
        "ba_name_help": "Shown on the tablet's home screen. Leave empty for no name.",
        "ac_intro": "How the family's phones and the tablet reach this server.",
        "ac_domain_help": "Create DNS records for it and for its meet. sub-domain, pointing to this server.",
        "ac_proxy_help": "Yes if this server already runs Caddy for other websites: NonnaHub then adds its sites to it.",
        "ts_ready": "Tailscale is ready on this server: {host} ({ip}).",
        "ts_missing": "Tailscale is not installed on this server (see https://tailscale.com/download/linux, then: sudo tailscale up).",
        "ts_install": "Install it now with Tailscale's official script? (uses sudo)",
        "ts_down": "Tailscale is installed, but this server is not connected to a Tailscale account.",
        "ts_up": "Connect it now? A link appears: open it on any device and log in, or create a free account (uses sudo)",
        "ts_no_dns": "MagicDNS is off in your Tailscale account. Turn it on at https://login.tailscale.com/admin/dns",
        "ts_no_https": "HTTPS certificates are off in your Tailscale account. At https://login.tailscale.com/admin/dns, under HTTPS Certificates, click Enable HTTPS.",
        "ts_again": "Press Enter to check again (or type skip to enter the name yourself)",
        "ts_name_tip": "The family's links will start with https://{host}. For shorter ones, rename this machine now, before the family sets up their phones (their saved addresses would break later): at https://login.tailscale.com/admin/machines, open the ... menu of {name}, choose Edit machine name (e.g. nonna), then run ./INSTALL.sh step access again. The {tailnet} part can be swapped for a friendlier name at https://login.tailscale.com/admin/dns (Rename tailnet).",
        "ts_expiry": "This server's Tailscale login expires on {date}, and NonnaHub would then stop answering. At https://login.tailscale.com/admin/machines, open the ... menu of {name} and choose Disable key expiry.",
        "fa_message_ts": "First install the \"Tailscale\" app, then open this link to join NonnaHub's private network: {invite}\n"
                         "   Keep Tailscale on: the page below is only reachable through it.\n",
        "fa_message_ts_nolink": "First install the \"Tailscale\" app, open the invitation link I am sending you, and keep Tailscale on: the page below is only reachable through it.\n",
        "fa_invite": "Tailscale invitation link for them (Enter to skip; Tailscale admin console > Machines > ... of this server > Share...)",
        "fa_invite_help": "NonnaHub is only reachable through Tailscale: the link goes into the message to send them.",
        "fe_intro": "What the tablet offers, and where NonnaHub keeps its data.",
        "fe_photos_help": "The family sends photos from their phones (a web page, no app); the tablet shows them as a slideshow.",
        "fe_meet_help": "Jitsi video calls between the family and the tablet.",
        "fe_data_help": "Photos, accounts and settings. Back this folder up.",
        "sv_intro": "Downloads NonnaHub's programs (a few minutes the first time), starts them, and checks that each one answers.",
        "sv_run": "Download and start",
        "px_intro": "Starts the bundled Caddy, which serves every link (over HTTPS with a domain or Tailscale), then checks each link.",
        "px_intro_host": "Gives NonnaHub's config to the Caddy already running on this server and reloads it, then checks each link.",
        "px_run": "Set up the links",
        "am_create": "Create the account",
        "am_all_set": "There is already an administrator account.",
        "fa_password_help": "Easy to read aloud. They can change it in the family app.",
        "fa_add_submit": "Add this person",
        "done": "done",
        "todo": "to do",
        "status_title": "NonnaHub setup",
        "redo": "Do or redo a step: ./INSTALL.sh step <name>",
    },
    "fr": {
        "am_title": "Administrateur (votre compte)",
        "am_none": "pas encore de compte administrateur",
        "admin_down": "le tableau de bord d'administration ne répond pas (voir : ./INSTALL.sh logs admin ; le relancer : ./INSTALL.sh step services)",
        "am_intro": "Créez le compte administrateur (vous, qui gérez NonnaHub).\n"
                          "  Les membres de la famille auront leur propre compte ensuite.",
        "am_name": "Votre nom",
        "am_username": "Nom d'utilisateur (minuscules, sans espaces)",
        "am_password": "Mot de passe (8 caractères minimum, non affiché)",
        "am_password2": "Le même mot de passe",
        "am_password_short": "8 caractères minimum et pas d'espace, s'il vous plaît.",
        "am_password_mismatch": "Les deux mots de passe diffèrent, réessayez.",
        "am_ok": "Compte administrateur créé : il ouvre le tableau de bord et l'appli de la famille.",
        "not_used": "non utilisée (photos désactivées)",
        "fa_title": "Famille (un compte par personne)",
        "fa_none": "pas encore de membre de la famille",
        "fa_needs": "faites d'abord ces étapes : {}",
        "fa_current": "La famille aujourd'hui :",
        "fa_nobody": "  (personne pour l'instant)",
        "fa_add": "Ajouter un membre de la famille ?",
        "fa_add_more": "Ajouter un autre membre de la famille ?",
        "fa_intro": "Chaque personne reçoit un compte (appels et alertes, message, faire sonner la\n"
                       "  tablette, envoyer des photos à la tablette).",
        "fa_name": "Son prénom, comme la famille l'appelle (ex. Julie)",
        "fa_username": "Nom d'utilisateur (minuscules, sans espaces)",
        "fa_username_taken": "Ce nom d'utilisateur est déjà pris.",
        "fa_password": "Mot de passe initial (8 caractères minimum ; Entrée garde celui affiché)",
        "fa_ok": "Compte créé pour {}.",
        "fa_failed": "Non créé",
        "fa_send": "Envoyez ceci à {} (par message, ou lisez-le-lui) :",
        "fa_message": (
            "Bonjour {name} ! Voici comment aider {senior} avec NonnaHub.\n"
            "{tailscale}"
            "1. Ouvrez {family} sur votre téléphone et connectez-vous.\n"
            "   Nom d'utilisateur : {username}   Mot de passe : {password}\n"
            "2. Ajoutez la page à l'écran d'accueil, et ouvrez-la depuis là.\n"
            "3. Dans ses Réglages, activez les notifications : c'est ainsi que vous recevez les appels de {senior}.\n"
            "Vous pouvez aussi y appeler {senior} et changer le message de la tablette.{photos}\n"
            "Le mot de passe se change dans les Réglages."),
        "fa_message_photos": " Vous pouvez y envoyer des photos.",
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
        "sv_old_data": "Des programmes que NonnaHub n'utilise plus ({what}) ont laissé leurs données. Les supprimer ?",
        "sv_old_data_done": "Anciennes données supprimées : {what}",
        "sv_old_data_kept": "Gardées. Pour les supprimer plus tard, relancez ./INSTALL.sh update.",
        "sv_removed": "Conteneurs des fonctions désactivées supprimés : {what}",
        "sv_old_images": "{n} ancienne(s) image(s) de NonnaHub supprimée(s) : {size} libérés",
        "sv_disk_low": "Seulement {free} libres pour Docker : le téléchargement des nouvelles images peut échouer. Les anciennes images de NonnaHub sont supprimées après la mise à jour.",
        "sv_down": "{what} ne répond pas à {url}",
        "sv_ok": "{what} répond ({url})",
        "sv_edge": "le Caddy intégré (edge) ne tourne pas",
        "vc_title": "Appels vidéo : les appareils joignent-ils le serveur vidéo ?",
        "vc_ok": "oui, au dernier appel ({when})",
        "vc_unknown": "pas encore connu : aucun appel à deux ces 14 derniers jours. Faites-en un avec le téléphone en 4G/5G, puis revérifiez.",
        "vc_bad": "NON au dernier appel ({when}) : chacun risque de ne voir que lui-même. Ouvrez le port UDP {port} vers ce serveur dans le pare-feu (sur un VPS aussi dans le pare-feu cloud de l'hébergeur, à la maison sur la box), puis rappelez avec le téléphone en 4G/5G. Port déjà ouvert ? Ce réseau (le Wi-Fi d'un bureau, par exemple) le bloque peut-être.",
        "vc_bad_ts": "NON au dernier appel ({when}) : chacun risque de ne voir que lui-même. Vérifiez que Tailscale est connecté sur la tablette et sur le téléphone, puis rappelez.",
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
        "pw_title": "Comptes NonnaHub",
        "pw_admin": "administrateur",
        "pw_family": "famille",
        "pw_how": "Nouveau mot de passe : ./INSTALL.sh password NOM_UTILISATEUR",
        "pw_unknown": "Aucun compte ne s'appelle {name}.",
        "pw_which": "Plusieurs comptes s'appellent {name} : utilisez le nom d'utilisateur.",
        "pw_down": "Le conteneur admin ne répond pas. Vérifiez avec : ./INSTALL.sh status",
        "pw_new": "Nouveau mot de passe de {name} (nom d'utilisateur {username}) :",
        "run": "Lancer",
        "run_again": "Relancer",
        "save": "Enregistrer",
        "saved": "Enregistré.",
        "form_changed": "La situation a changé entre-temps : vérifiez à nouveau les questions.",
        "tz_unknown": "Fuseau horaire inconnu : vérifiez l'orthographe (ex. Europe/Paris).",
        "ba_intro": "La langue de la tablette, le prénom qu'elle accueille, et le fuseau horaire de ce serveur (la tablette et les téléphones affichent leur propre heure).",
        "ba_name_help": "Affiché sur l'écran d'accueil de la tablette. Laissez vide pour ne pas afficher de prénom.",
        "ac_intro": "Comment les téléphones de la famille et la tablette joignent ce serveur.",
        "ac_domain_help": "Créez des enregistrements DNS pour ce domaine et son sous-domaine meet., vers ce serveur.",
        "ac_proxy_help": "Oui si ce serveur fait déjà tourner Caddy pour d'autres sites : NonnaHub y ajoute alors les siens.",
        "ts_ready": "Tailscale est prêt sur ce serveur : {host} ({ip}).",
        "ts_missing": "Tailscale n'est pas installé sur ce serveur (voir https://tailscale.com/download/linux, puis : sudo tailscale up).",
        "ts_install": "L'installer maintenant avec le script officiel de Tailscale ? (utilise sudo)",
        "ts_down": "Tailscale est installé, mais ce serveur n'est relié à aucun compte Tailscale.",
        "ts_up": "Le relier maintenant ? Un lien s'affiche : ouvrez-le sur n'importe quel appareil et connectez-vous, ou créez un compte gratuit (utilise sudo)",
        "ts_no_dns": "MagicDNS est désactivé dans votre compte Tailscale. Activez-le sur https://login.tailscale.com/admin/dns",
        "ts_no_https": "Les certificats HTTPS sont désactivés dans votre compte Tailscale. Sur https://login.tailscale.com/admin/dns, rubrique HTTPS Certificates, cliquez sur Enable HTTPS.",
        "ts_again": "Appuyez sur Entrée pour vérifier à nouveau (ou tapez skip pour saisir le nom vous-même)",
        "ts_name_tip": "Les liens de la famille commenceront par https://{host}. Pour des liens plus courts, renommez cette machine maintenant, avant que la famille configure ses téléphones (leurs adresses enregistrées ne marcheraient plus ensuite) : sur https://login.tailscale.com/admin/machines, ouvrez le menu ... de {name}, choisissez Edit machine name (par exemple nonna), puis relancez ./INSTALL.sh step access. La partie {tailnet} peut être remplacée par un nom plus parlant sur https://login.tailscale.com/admin/dns (Rename tailnet).",
        "ts_expiry": "La connexion Tailscale de ce serveur expire le {date}, et NonnaHub ne répondrait alors plus. Sur https://login.tailscale.com/admin/machines, ouvrez le menu ... de {name} et choisissez Disable key expiry.",
        "fa_message_ts": "Installez d'abord l'application « Tailscale », puis ouvrez ce lien pour rejoindre le réseau privé de NonnaHub : {invite}\n"
                         "   Laissez Tailscale activé : la page ci-dessous n'est joignable que par lui.\n",
        "fa_message_ts_nolink": "Installez d'abord l'application « Tailscale », ouvrez le lien d'invitation que je vous envoie, et laissez Tailscale activé : la page ci-dessous n'est joignable que par lui.\n",
        "fa_invite": "Lien d'invitation Tailscale pour cette personne (Entrée pour passer ; console d'administration Tailscale > Machines > ... de ce serveur > Share...)",
        "fa_invite_help": "NonnaHub n'est joignable que par Tailscale : le lien est ajouté au message à lui envoyer.",
        "fe_intro": "Ce que propose la tablette, et où NonnaHub range ses données.",
        "fe_photos_help": "La famille envoie des photos depuis son téléphone (une page web, sans appli) ; la tablette les montre en diaporama.",
        "fe_meet_help": "Appels vidéo Jitsi entre la famille et la tablette.",
        "fe_data_help": "Photos, comptes et réglages. Sauvegardez ce dossier.",
        "sv_intro": "Télécharge les programmes de NonnaHub (quelques minutes la première fois), les démarre, et vérifie que chacun répond.",
        "sv_run": "Télécharger et démarrer",
        "px_intro": "Démarre le Caddy fourni, qui sert tous les liens (en HTTPS avec un domaine ou Tailscale), puis vérifie chaque lien.",
        "px_intro_host": "Donne la config de NonnaHub au Caddy qui tourne déjà sur ce serveur et le recharge, puis vérifie chaque lien.",
        "px_run": "Mettre en place les liens",
        "am_create": "Créer le compte",
        "am_all_set": "Il y a déjà un compte administrateur.",
        "fa_password_help": "Facile à lire à voix haute. Il pourra être changé dans l'appli de la famille.",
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


ADMIN_CONTAINER = os.environ.get("NONNA_ADMIN_CONTAINER") or "nonna-admin"  # override: tests only


def admin_people(cmd, *args, password=None):
    """Run admin/people.py (the accounts) inside the admin container; its result, or None. A
    password goes through the environment, never on the command line."""
    extra = ["-e", "NONNA_NEW_PASSWORD"] if password else []
    env = {**os.environ, **({"NONNA_NEW_PASSWORD": password} if password else {})}
    p = subprocess.run(["docker", "exec", *extra, ADMIN_CONTAINER, "python", "/app/people.py", cmd, *args],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", env=env)
    line = next((x for x in p.stdout.splitlines() if x.startswith("@@result ")), None)
    return json.loads(line[len("@@result "):]) if line else None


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


def lower(x):
    return x.strip().lower()


def casefold(x):
    return x.strip().casefold()


def timezones():
    """Known time zone names; empty where Python has no time zone data."""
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
        if not reasons and container_running(ADMIN_CONTAINER):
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
def http_code(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError, ValueError):
        return None


# Nothing on this server can tell whether UDP 10000 is open from outside (the provider's firewall
# comes first), so the check reads what happened in real calls: the video bridge's log says when a
# device reaches it (ICE "Completed") or gives up.
JVB_CONTAINER = "nonna-jitsi-jvb"
ICE_RE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\S* .*?confId=(\w+).*?local_ufrag=(\w+).*"
                    r"ICE state changed from (\w+) to (\w+)")
ICE_GIVES_UP = 10  # seconds; a shorter failed attempt may just be someone hanging up


def last_call_media(lines):
    """(reached, UTC time) for the last call that tells, or None. reached: at least one device
    connected to the bridge (one that didn't is then its own network's problem)."""
    started, calls = {}, {}  # attempt -> start; call -> [reached, time], in order
    for line in lines:
        m = ICE_RE.match(line)
        if not m:
            continue
        at = datetime.datetime.strptime(m[1], "%Y-%m-%dT%H:%M:%S")
        conf, attempt, old, new = m[2], m[3], m[4], m[5]
        if new == "Running":
            started[attempt] = at
        elif new in ("Connected", "Completed"):
            calls.pop(conf, None)
            calls[conf] = [True, at]
        elif old == "Running" and attempt in started and (at - started[attempt]).total_seconds() >= ICE_GIVES_UP:
            calls.setdefault(conf, [False, at])
    return tuple(list(calls.values())[-1]) if calls else None


def call_media(v):
    """The status line about video calls: (True, False or None when not known, text)."""
    t = texts(v)
    p = subprocess.run(["docker", "logs", "-t", "--since", "336h", JVB_CONTAINER], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    last = last_call_media(p.stdout.splitlines()) if p.returncode == 0 else None
    if not last:
        return None, t["vc_unknown"]
    reached, at = last
    when = at.replace(tzinfo=datetime.timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    text = "vc_ok" if reached else "vc_bad_ts" if v.get("NONNA_MODE") == "tailscale" else "vc_bad"
    return reached, t[text].format(when=when, port=v.get("JVB_PORT") or "10000")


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
               ("Admin dashboard", f"http://127.0.0.1:{v.get('HUB_PORT')}/admin/", 60)]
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
        self.remove_old_data(v, ui)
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
        """Containers of services whose profile is off (meet or edge turned off): `up
        --remove-orphans` keeps them, and an old edge would keep ports 80/443. Volumes and data stay."""
        active = subprocess.run(["docker", "compose", "config", "--services"], cwd=wizard.DOCKER_DIR,
                                capture_output=True, text=True)
        if active.returncode != 0:
            return []
        running = subprocess.run(["docker", "ps", "-a", "--filter", f"label=com.docker.compose.project={PROJECT}",
                                  "--format", '{{.Label "com.docker.compose.service"}}'],
                                 capture_output=True, text=True)
        gone = sorted(set(running.stdout.split()) - set(active.stdout.split()))
        if gone and running.returncode == 0:
            compose("rm", "-sf", *gone)
            return gone
        return []

    @staticmethod
    def remove_old_data(v, ui):
        """Immich (photos, until 2026-12-22) and Home Assistant (until 2026-12-27) are gone from
        docker-compose.yml, so `up --remove-orphans` removed their containers and the images go with
        the old ones. Left: Immich's volumes, and their folders in DATA_DIR. Asked, never silent."""
        p = subprocess.run(["docker", "volume", "ls", "-q", "--filter", f"name=^{PROJECT}_immich-"],
                           capture_output=True, text=True)
        volumes = p.stdout.split() if p.returncode == 0 else []
        data = (wizard.DOCKER_DIR / (v.get("DATA_DIR") or "../data")).resolve()
        folders = [x for x in ("immich", "homeassistant") if (data / x).is_dir()]
        what = ["Immich"] if volumes or "immich" in folders else []
        what += ["Home Assistant"] if "homeassistant" in folders else []
        if not what:
            return
        t, what = texts(v), ", ".join(what)
        if not ui.ask_yes(t["sv_old_data"].format(what=what), True):
            ui.say("  " + t["sv_old_data_kept"])
            return
        if volumes:
            subprocess.run(["docker", "volume", "rm", *volumes], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if folders:  # written as root: deleted through Docker (no sudo)
            image = subprocess.run(["docker", "inspect", "-f", "{{.Config.Image}}", ADMIN_CONTAINER],
                                   capture_output=True, text=True).stdout.strip()
            if image:
                subprocess.run(["docker", "run", "--rm", "--user", "0:0", "-v", f"{data}:/d", "--entrypoint", "rm",
                                image, "-rf", *(f"/d/{x}" for x in folders)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if any((data / x).is_dir() for x in folders):
            ui.say("  " + t["sv_old_data_kept"])
            return
        ui.ok(t["sv_old_data_done"].format(what=what))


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


# --------------------------------------------------------------------------- accounts
def account_list():
    """Every account ({name, username, admin}), or None when the admin container is silent."""
    res = admin_people("list")
    return res["accounts"] if res and res.get("ok") else None


def account_error(res):
    return (res or {}).get("message") or (res or {}).get("error") or "?"


class AccountStep(Step):
    """The first administrator: whoever installs NonnaHub. More can be named in the dashboard."""

    name = "account"

    def title(self, v):
        return texts(v)["am_title"]

    def check(self, v):
        t, accounts = texts(v), account_list()
        if accounts is None:
            return False, [t["admin_down"]]
        return (True, []) if any(a["admin"] for a in accounts) else (False, [t["am_none"]])

    def form(self, v, values=None):
        t = texts(v)
        if self.check(v)[0]:
            return Form(intro=t["am_all_set"], submit=t["run_again"])
        return Form([
            Field("name", t["am_name"], valid=is_name),
            Field("username", t["am_username"], default=lambda vals: slug(vals.get("name", "")),
                  derive="name", valid=is_username, normalize=casefold),
            Field("password", t["am_password"], "password", min_length=8, valid=lambda x: " " not in x,
                  invalid=t["am_password_short"]),
            Field("password2", t["am_password2"], "password", match="password",
                  invalid=t["am_password_mismatch"]),
        ], intro=t["am_intro"], submit=t["am_create"])

    def run(self, v, ui):
        accounts = account_list()
        if accounts is None:  # nothing to ask yet
            ui.warn(texts(v)["admin_down"])
            return False
        return super().run(v, ui)

    def apply(self, v, values, ui):
        t = texts(v)
        if (values.get("name") or "").strip():
            res = admin_people("admin", values["name"].strip(), casefold(values["username"]),
                               password=values["password"])
            if not (res and res.get("ok")):
                taken = (res or {}).get("error") == "username_taken"
                ui.field_error("username" if taken else "",
                               t["fa_username_taken"] if taken else f"{t['fa_failed']}: {account_error(res)}")
                return False
            ui.ok(t["am_ok"])
        done, reasons = self.check(v)
        for r in reasons:
            ui.warn(r)
        return done


# --------------------------------------------------------------------------- family
def readable_password():
    """Easy to read aloud or type on a phone: 3 groups of 4, no look-alike characters."""
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3))


class FamilyStep(Step):
    """An account for each family member: calls and alerts, the message, ringing the tablet, photos.
    Redoable to add people later. The admin container keeps the list (admin/people.py)."""

    name = "family"

    def title(self, v):
        return texts(v)["fa_title"]

    def prerequisites(self, v):
        """Names of the steps that must be done first."""
        return [] if AccountStep().check(v)[0] else ["account"]

    def check(self, v):
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            return False, [t["fa_needs"].format(", ".join(missing))]
        accounts = account_list()
        if accounts is None:
            return False, [t["admin_down"]]
        return (True, []) if any(not a["admin"] for a in accounts) else (False, [t["fa_none"]])

    def taken(self, v):
        """Usernames already used; cached a few seconds."""
        now = time.time()
        if getattr(self, "_taken", None) and now - self._taken[0] < 10:
            return self._taken[1]
        users = {a["username"] for a in account_list() or []}
        self._taken = (now, users)
        return users

    def form(self, v, values=None):
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            return Form(intro=t["fa_needs"].format(", ".join(missing)))
        names = sorted({a["name"] for a in account_list() or [] if not a["admin"]}, key=str.casefold)
        typed = {"name": "*"}
        fields = [
            Field("current", t["fa_current"] + " " + (", ".join(names) if names else t["fa_nobody"].strip()),
                  "info"),
            Field("name", t["fa_name"], valid=is_name),
            Field("username", t["fa_username"], default=lambda vals: slug(vals.get("name", "")), derive="name",
                  valid=is_username, normalize=casefold, show_if=typed, live=True, term_check=True),
            Field("password", t["fa_password"], default=lambda vals: readable_password(),
                  valid=lambda x: len(x) >= 8 and " " not in x, show_if=typed, help=t["fa_password_help"]),
        ]
        if v.get("NONNA_MODE") == "tailscale":
            fields.append(Field("ts_invite", t["fa_invite"], optional=True, show_if=typed,
                                valid=lambda x: bool(re.fullmatch(r"https://\S+", x)), help=t["fa_invite_help"]))
        return Form(fields, intro=t["fa_intro"], submit=t["fa_add_submit"])

    def validate(self, v, values, name):
        t = texts(v)
        if name == "username":
            return ("bad", t["fa_username_taken"]) if values["username"] in self.taken(v) else ("ok", "")
        return None

    def apply(self, v, values, ui):
        """Add the person given in values (if any). The terminal goes through run() instead."""
        t = texts(v)
        missing = self.prerequisites(v)
        if missing:
            ui.warn(t["fa_needs"].format(", ".join(missing)))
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
        accounts = account_list()
        if accounts is None:
            ui.warn(t["admin_down"])
            return False
        ui.say("\n  " + t["fa_current"])
        names = sorted({a["name"] for a in accounts if not a["admin"]}, key=str.casefold)
        ui.say("\n".join(f"    - {n}" for n in names) if names else t["fa_nobody"])
        first = True
        while ui.ask_yes(t["fa_add"] if first and not names else t["fa_add_more"], default=not names and first):
            first = False
            ui.say("  " + t["fa_intro"])
            self._taken = None
            self.add_person(v, forms.fill_terminal(self, v, ui), ui)
        done, reasons = self.check(v)
        for r in reasons:
            ui.warn(r)
        return done

    def add_person(self, v, values, ui):
        t = texts(v)
        name = values["name"].strip()
        username = casefold(values.get("username", ""))
        password = values.get("password", "")
        self._taken = None
        if username in self.taken(v):
            ui.field_error("username", t["fa_username_taken"])
            return False
        res = admin_people("add", name, username, password=password)
        if not (res and res.get("ok")):
            ui.field_error("", f"{t['fa_failed']}: {account_error(res)}")
            return False
        self._taken = None
        ui.ok(t["fa_ok"].format(name))
        urls = wizard.build_urls(v)
        senior = v.get("SENIOR_NAME") or "Nonna"
        family = urls["hub"].rstrip("/") + "/family/"
        message = t["fa_message"].format(
            name=name.split()[0], senior=senior, username=username, password=password, family=family,
            photos=t["fa_message_photos"] if v.get("ENABLE_PHOTOS") == "1" else "",
            tailscale="" if v.get("NONNA_MODE") != "tailscale" else
            t["fa_message_ts"].format(invite=values["ts_invite"]) if (values.get("ts_invite") or "").strip()
            else t["fa_message_ts_nolink"])
        ui.message(t["fa_send"].format(name), message)
        return True


STEPS = [BasicsStep(), AccessStep(), FeaturesStep(), ServicesStep(), ProxyStep(),
         AccountStep(), FamilyStep()]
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
    for name in ("account", "family"):
        run(BY_NAME[name])
    cmd_status()
    wizard.links(wizard.read_env(wizard.ENV_FILE))  # the recap, last, so it doesn't scroll away
    print(f"\n\033[1m{t['all_done']}\033[0m")
    return 0


def cmd_password(name=None):
    """./INSTALL.sh password: the accounts, or a new password for one of them (admin/people.py).
    The way back in for an administrator who forgot theirs."""
    v = wizard.read_env(wizard.ENV_FILE)
    use_language(v)
    t, ui = texts(v), TerminalUI()
    res = admin_people("reset", name) if name else admin_people("list")
    if not res:
        ui.warn(t["pw_down"])
        return 1
    if "password" in res:
        print(f"\n\033[1m{t['pw_new'].format(**res)}\033[0m\n\n    {res['password']}\n")
        return 0
    if not res["ok"]:
        ui.warn(t["pw_" + res["error"]].format(name=name))
    print(f"\n\033[1m{t['pw_title']}\033[0m")
    for a in res["accounts"]:
        print(f"  {a['username']:<20} {a['name']} ({t['pw_admin' if a['admin'] else 'pw_family']})")
    print("  " + t["pw_how"])
    return 0 if res["ok"] else 1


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
    # Not a step: redoing one wouldn't open a firewall, so it never makes one "not done".
    video = call_media(v) if "meet" in v.get("COMPOSE_PROFILES", "").split(",") else None
    if as_json:
        if video:
            next(r for r in rows if r["step"] == "services")["video"] = {"reached": video[0], "text": video[1]}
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
        if video:
            mark = {True: "\033[32m✔\033[0m", False: "\033[31m✘\033[0m", None: "-"}[video[0]]
            print(f"\n  {mark} {t['vc_title']}\n      {video[1]}")
    return 0 if all(r["done"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(cmd_status())
