import pytest

INITIALES = [
    {"id": 1, "titre": "Apprendre Express", "faite": False},
    {"id": 2, "titre": "Créer une API", "faite": False},
]
INTROUVABLE = {"erreur": "Tâche introuvable"}


def test_lister(client):
    reponse = client.get("/api/taches")
    assert reponse.status_code == 200
    assert reponse.get_json() == INITIALES


def test_obtenir(client):
    reponse = client.get("/api/taches/2")
    assert reponse.status_code == 200
    assert reponse.get_json() == INITIALES[1]


@pytest.mark.parametrize("tache_id", ["99", "abc", "-1"])
def test_obtenir_inconnue(client, tache_id):
    reponse = client.get(f"/api/taches/{tache_id}")
    assert reponse.status_code == 404
    assert reponse.get_json() == INTROUVABLE


def test_creer(client):
    reponse = client.post("/api/taches", json={"titre": "Nouvelle"})
    assert reponse.status_code == 201
    assert reponse.get_json() == {"id": 3, "titre": "Nouvelle", "faite": False}
    assert len(client.get("/api/taches").get_json()) == 3


@pytest.mark.parametrize("corps", [{}, {"titre": ""}, {"titre": 5}, {"titre": None}, []])
def test_creer_sans_titre_valide(client, corps):
    reponse = client.post("/api/taches", json=corps)
    assert reponse.status_code == 400
    assert reponse.get_json() == {"erreur": 'Le champ "titre" est requis'}


def test_creer_sans_json(client):
    assert client.post("/api/taches", data="titre=x").status_code == 400


@pytest.mark.parametrize("brut", ["{pas du json", '"texte"'])
def test_json_invalide(client, brut):
    reponse = client.post("/api/taches", data=brut, content_type="application/json")
    assert reponse.status_code == 500
    assert reponse.get_json() == {"erreur": "Erreur interne du serveur"}


def test_modifier(client):
    reponse = client.patch("/api/taches/1", json={"faite": True, "titre": "Modifiée"})
    assert reponse.status_code == 200
    assert reponse.get_json() == {"id": 1, "titre": "Modifiée", "faite": True}
    assert client.get("/api/taches/1").get_json() == reponse.get_json()


def test_modifier_ignore_les_mauvais_types(client):
    reponse = client.patch("/api/taches/1", json={"faite": "oui", "titre": 3})
    assert reponse.get_json() == INITIALES[0]


def test_modifier_inconnue(client):
    reponse = client.patch("/api/taches/99", json={"faite": True})
    assert reponse.status_code == 404
    assert reponse.get_json() == INTROUVABLE


def test_supprimer(client):
    reponse = client.delete("/api/taches/1")
    assert reponse.status_code == 204
    assert reponse.data == b""
    assert client.get("/api/taches").get_json() == INITIALES[1:]


def test_supprimer_inconnue(client):
    reponse = client.delete("/api/taches/99")
    assert reponse.status_code == 404
    assert reponse.get_json() == INTROUVABLE


def test_identifiant_non_reutilise(client):
    client.post("/api/taches", json={"titre": "a"})
    client.delete("/api/taches/3")
    assert client.post("/api/taches", json={"titre": "b"}).get_json()["id"] == 4


def test_page_accueil(client):
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "Mes tâches" in reponse.get_data(as_text=True)
    reponse.close()


@pytest.mark.parametrize(
    "methode, url",
    [("get", "/inconnu"), ("put", "/api/taches/1"), ("delete", "/api/taches")],
)
def test_route_introuvable(client, methode, url):
    reponse = getattr(client, methode)(url)
    assert reponse.status_code == 404
    assert reponse.get_json() == {"erreur": "Route introuvable"}
