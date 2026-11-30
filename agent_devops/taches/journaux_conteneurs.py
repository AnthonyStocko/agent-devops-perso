"""Lignes utiles des journaux des conteneurs du serveur P2 (lecture seule).

Le serveur (`etat.py journaux` du dépôt serveur-agents) publie toutes les 5 minutes, dans le dossier d'état
monté en lecture seule, les erreurs, avertissements, traces d'exception et requêtes en échec de chaque conteneur,
déjà masqués. Cette tâche les relit et les masque de nouveau (défense en profondeur) ; l'agent devops n'a
toujours aucun accès à Docker.

Servie à l'agent développeur pendant une demande (jeton DEVOPS_DEV_TOKEN) pour enquêter sur une panne.
"""
import os

from agent_devops import config, journaux

MAX_LIGNES = 300
MAX_LIGNE = 300


def dossier():
    return os.path.join(os.path.dirname(config.fichier_etat()), "journaux")


def lire(agent):
    """{agent, service, entete, lignes} pour une clé de config.AGENTS ; {"erreur": …} sinon."""
    entree = config.AGENTS.get(str(agent or "").strip())
    if not entree:
        return {"erreur": "Agent inconnu.", "agents_possibles": sorted(config.AGENTS)}
    chemin = os.path.join(dossier(), entree["service"] + ".log")
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            contenu = f.read(2_000_000)
    except OSError:
        return {"erreur": "Journal pas encore publié par le serveur (etat.py journaux).", "agent": agent}
    lignes = contenu.splitlines()
    entete = lignes[0] if lignes and lignes[0].startswith("#") else ""
    utiles = [journaux.masquer(l)[:MAX_LIGNE] for l in lignes[1 if entete else 0:]][-MAX_LIGNES:]
    return {"agent": agent, "service": entree["service"], "entete": entete, "lignes": utiles}


def executer(params):
    """Tâche du serveur HTTP. params : `agent` (une clé de config.AGENTS, obligatoire)."""
    return lire(params.get("agent"))
