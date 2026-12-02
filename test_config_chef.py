"""Configuration de l'agent devops autonome, fournie par l'agent chef.

Lancement : python -m unittest test_config_chef -v
"""
import json
import os
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from agent_devops import config_chef
from agent_devops.serveur import Gestionnaire


class ConfigChefTest(unittest.TestCase):
    def setUp(self):
        config_chef._jeton["valeur"] = ""

    def test_charge_garde_le_jeton_hors_environnement(self):
        with mock.patch.dict(os.environ, {"HUB_URL": "http://agent-manager:8770", "AGENT_TOKEN": "agt_devops_x",
                                          "DEVOPS_ETAT": "/etat/d.json"}):
            n = config_chef.charger(demander=lambda u, j: {"valeurs": {"HUB_TOKEN": "h", "DEVOPS_ETAT": "/ailleurs"}})
            self.assertEqual(n, 1)
            self.assertEqual((os.environ["HUB_TOKEN"], os.environ["DEVOPS_ETAT"]), ("h", "/etat/d.json"))
            self.assertNotIn("AGENT_TOKEN", os.environ)
            # relecture périodique : le jeton gardé en mémoire sert encore
            vus = []
            config_chef.charger(essais=1, demander=lambda u, j: vus.append(j) or {"valeurs": {}})
            self.assertEqual(vus, ["agt_devops_x"])

    def test_sans_jeton(self):
        with mock.patch.dict(os.environ, {"HUB_URL": "http://x"}):
            os.environ.pop("AGENT_TOKEN", None)
            self.assertEqual(config_chef.charger(demander=lambda *a: self.fail("appel inattendu")), 0)

    def test_schema_servi_en_get_sans_valeur(self):
        serveur = ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{serveur.server_port}/agent/config/schema", timeout=5) as r:
                schema = json.loads(r.read())
        finally:
            serveur.shutdown()
        self.assertEqual(schema["agent"], "devops")
        for nom, champ in schema["champs"].items():
            self.assertNotIn(nom, config_chef.CABLAGE)
            self.assertNotIn("valeur", champ)


if __name__ == "__main__":
    unittest.main()
