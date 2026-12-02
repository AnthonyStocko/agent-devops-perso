"""Configuration de l'agent devops autonome, fournie par l'agent chef (plus de variables dans env/agent-devops.env).

Seulement pour le serveur HTTP autonome (app.py) : quand l'agent chef utilise la bibliothèque agent_devops dans son
propre processus, elle lit la configuration de l'agent chef, qui la tient déjà de son coffre.

Au démarrage, GET {HUB_URL}/agent/config avec le jeton AGENT_TOKEN : l'agent chef garde la configuration chiffrée et
ne donne à l'agent devops que la sienne (plus HUB_TOKEN). Les valeurs passent dans os.environ, en mémoire seulement ;
AGENT_TOKEN est retiré de l'environnement après lecture. Le serveur restant en GET seul, il n'y a pas de route de
rechargement : la configuration est relue toutes les RELECTURE secondes (les réglages sont lus à chaque appel,
dans agent_devops/config.py). C'est une lecture (GET) vers l'agent chef, aucune écriture.

Si l'agent chef ne répond pas, l'agent démarre avec son environnement seul, comme avant.
"""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

CABLAGE = {"HUB_URL", "AGENT_TOKEN", "PORT", "DEVOPS_ETAT", "DEVOPS_DEMANDES", "PATH", "HOME", "PYTHONPATH", "TZ"}
NOM_VALIDE = re.compile(r"[A-Z][A-Z0-9_]{1,63}")
ESSAIS, PAUSE, RELECTURE = 12, 5, 300

# Réglages attendus, servis sans valeur par GET /agent/config/schema (l'agent chef en tire son formulaire)
SCHEMA = {
    "agent": "devops",
    "description": ("Réglages de l'agent devops autonome (lecture seule). Restent dans l'environnement du conteneur : "
                    "HUB_URL, AGENT_TOKEN, PORT. HUB_TOKEN est fourni d'office par l'agent chef."),
    "champs": {
        "DEV_GITHUB_TOKEN": {"libelle": "Jeton GitHub de lecture (dépôts privés, limite de l'API)", "secret": True},
        "DEVOPS_DEV_TOKEN": {"libelle": "Jeton de l'agent développeur (tâches deploiements et journaux)", "secret": True,
                             "aide": "Distinct de HUB_TOKEN ; même valeur que chez agent-dev."},
    },
}

_jeton = {"valeur": ""}
etat = {"source": "environnement", "charges": 0, "erreur": ""}


def _demander(url, jeton, timeout=10):
    req = urllib.request.Request(url.rstrip("/") + "/agent/config", headers={
        "Authorization": "Bearer " + jeton, "User-Agent": "agent-devops/config"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _appliquer(valeurs):
    n = 0
    for nom, valeur in valeurs.items():
        if NOM_VALIDE.fullmatch(str(nom)) and nom not in CABLAGE and isinstance(valeur, str):
            os.environ[nom] = valeur
            n += 1
    return n


def charger(essais=ESSAIS, pause=PAUSE, demander=_demander):
    """Place la configuration de l'agent chef dans os.environ. Renvoie le nombre de valeurs chargées."""
    url = (os.environ.get("HUB_URL") or "").strip()
    _jeton["valeur"] = (os.environ.pop("AGENT_TOKEN", "") or "").strip() or _jeton["valeur"]
    if not url or not _jeton["valeur"]:
        etat.update(source="environnement", erreur="HUB_URL ou AGENT_TOKEN absent : configuration de l'environnement.")
        return 0
    derniere = ""
    for i in range(max(1, essais)):
        try:
            donnees = demander(url, _jeton["valeur"])
            valeurs = donnees.get("valeurs") if isinstance(donnees, dict) else None
            if not isinstance(valeurs, dict):
                raise ValueError("réponse illisible")
            n = _appliquer(valeurs)
            etat.update(source="agent chef", charges=n, erreur="")
            return n
        except urllib.error.HTTPError as e:
            derniere = f"refusée par l'agent chef ({e.code})"
            if e.code in (401, 403, 404):
                break
        except Exception as e:
            derniere = type(e).__name__
        if i + 1 < essais:
            time.sleep(pause)
    etat.update(source="environnement" if not etat["charges"] else etat["source"],
                erreur=f"Configuration de l'agent chef indisponible ({derniere}).")
    return 0


def surveiller(intervalle=RELECTURE):
    """Relit la configuration régulièrement (pas de route de rechargement : le serveur reste en GET seul)."""
    def boucle():
        while True:
            time.sleep(intervalle)
            charger(essais=1)
    threading.Thread(target=boucle, daemon=True, name="config-chef").start()
