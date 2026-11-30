"""Tâches devops. Chaque tâche est une fonction `executer(params) -> dict` enregistrée dans TACHES :
pour en ajouter une (santé, redémarrage, erreurs 502...), créer un module ici et l'ajouter au registre."""
from agent_devops.taches import deploiements, echecs, journaux_conteneurs

TACHES = {
    "deploiements": deploiements.executer,
    "echecs": echecs.executer,
    "journaux": journaux_conteneurs.executer,
}
# Tâches ouvertes à l'agent développeur (jeton DEVOPS_DEV_TOKEN) : état des déploiements et journaux du serveur
TACHES_DEV = ("deploiements", "journaux")
