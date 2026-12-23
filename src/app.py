"""Application to-do : API REST + front-end statique en Python (Flask)."""

import json
import logging
import os
import re
import sys
import threading
from pathlib import Path

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
TAILLE_MAX = 100 * 1024  # taille maximale du corps de requête

logger = logging.getLogger("mon-app")
logger.setLevel(logging.INFO)
if not logger.handlers:
    logger.addHandler(logging.StreamHandler(sys.stdout))


class DepotTaches:
    """ "Base de données" en mémoire, protégée contre les accès concurrents."""

    def __init__(self):
        self._verrou = threading.Lock()
        self._taches = [
            {"id": 1, "titre": "Apprendre Express", "faite": False},
            {"id": 2, "titre": "Créer une API", "faite": False},
        ]
        self._prochain_id = 3

    def _chercher(self, tache_id):
        return next((t for t in self._taches if t["id"] == tache_id), None)

    def lister(self):
        with self._verrou:
            return [dict(t) for t in self._taches]

    def obtenir(self, tache_id):
        with self._verrou:
            tache = self._chercher(tache_id)
            return dict(tache) if tache else None

    def creer(self, titre):
        with self._verrou:
            tache = {"id": self._prochain_id, "titre": titre, "faite": False}
            self._prochain_id += 1
            self._taches.append(tache)
            return dict(tache)

    def modifier(self, tache_id, champs):
        with self._verrou:
            tache = self._chercher(tache_id)
            if tache is None:
                return None
            if isinstance(champs.get("faite"), bool):
                tache["faite"] = champs["faite"]
            if isinstance(champs.get("titre"), str):
                tache["titre"] = champs["titre"]
            return dict(tache)

    def supprimer(self, tache_id):
        with self._verrou:
            tache = self._chercher(tache_id)
            if tache is None:
                return False
            self._taches.remove(tache)
            return True


def lire_id(valeur):
    """Convertit l'identifiant de l'URL ; None s'il n'est pas un entier."""
    return int(valeur) if re.fullmatch(r"[0-9]{1,15}", valeur) else None


def lire_corps():
    """Corps JSON de la requête, sous forme de dictionnaire.

    Un JSON invalide lève une exception, qui donne une réponse 500.
    """
    if not request.is_json:
        return {}
    brut = request.get_data()
    if not brut:
        return {}
    if len(brut) > TAILLE_MAX:
        raise ValueError("Corps de requête trop volumineux")
    corps = json.loads(brut)
    if not isinstance(corps, (dict, list)):
        raise ValueError("Le corps JSON doit être un objet ou un tableau")
    return corps if isinstance(corps, dict) else {}


def erreur(message, statut):
    return jsonify(erreur=message), statut


def create_app():
    """Construit l'application, avec sa propre liste de tâches."""
    app = Flask(__name__, static_folder=str(PUBLIC_DIR), static_url_path="")
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    app.url_map.strict_slashes = False
    depot = DepotTaches()

    @app.before_request
    def journaliser():
        if request.endpoint not in ("static", "accueil"):
            logger.info("%s %s", request.method, request.full_path.rstrip("?"))

    @app.get("/")
    def accueil():
        return app.send_static_file("index.html")

    @app.get("/api/taches")
    def lister():
        return jsonify(depot.lister())

    @app.get("/api/taches/<tache_id>")
    def obtenir(tache_id):
        tache = depot.obtenir(lire_id(tache_id))
        if tache is None:
            return erreur("Tâche introuvable", 404)
        return jsonify(tache)

    @app.post("/api/taches")
    def creer():
        titre = lire_corps().get("titre")
        if not titre or not isinstance(titre, str):
            return erreur('Le champ "titre" est requis', 400)
        return jsonify(depot.creer(titre)), 201

    @app.patch("/api/taches/<tache_id>")
    def modifier(tache_id):
        champs = lire_corps()
        tache = depot.modifier(lire_id(tache_id), champs)
        if tache is None:
            return erreur("Tâche introuvable", 404)
        return jsonify(tache)

    @app.delete("/api/taches/<tache_id>")
    def supprimer(tache_id):
        if not depot.supprimer(lire_id(tache_id)):
            return erreur("Tâche introuvable", 404)
        return "", 204

    # Une méthode non prévue est traitée comme une route introuvable.
    @app.errorhandler(404)
    @app.errorhandler(405)
    def route_introuvable(_):
        return erreur("Route introuvable", 404)

    @app.errorhandler(Exception)
    def erreur_interne(exc):
        if isinstance(exc, HTTPException):
            return exc
        logger.exception(exc)
        return erreur("Erreur interne du serveur", 500)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT") or 3000)
    logger.info("Serveur démarré sur http://localhost:%s", port)
    app.run(host="0.0.0.0", port=port)
