"""Lance l'agent devops comme serveur HTTP autonome : python app.py [port] (PORT sinon 8796).

Le code est dans le paquet agent_devops ; ce fichier ne sert qu'au démarrage. La configuration est d'abord
demandée à l'agent chef (agent_devops/config_chef.py), puis relue toutes les 5 minutes.
"""
from agent_devops import config_chef

if __name__ == "__main__":
    n = config_chef.charger()
    print(f"Configuration : {n} valeur(s) reçue(s) de l'agent chef." if config_chef.etat["source"] == "agent chef"
          else "Configuration : " + config_chef.etat["erreur"], flush=True)
    config_chef.surveiller()

from agent_devops.serveur import Gestionnaire, main  # noqa: E402,F401

if __name__ == "__main__":
    main()
