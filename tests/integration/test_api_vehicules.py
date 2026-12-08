CRENEAU = {"debut": "2026-10-08T10:00:00", "fin": "2026-10-08T12:00:00"}


def test_disponibilites_nominal(client_http):
    reponse = client_http.get("/vehicules/disponibles", params=CRENEAU)
    assert reponse.status_code == 200
    assert reponse.json() == [
        {"id": 1, "type": "VELO", "station": "Gare"},
        {"id": 2, "type": "TROTTINETTE", "station": "Campus"},
    ]


def test_disponibilites_par_station(client_http):
    reponse = client_http.get("/vehicules/disponibles", params={**CRENEAU, "station": "Campus"})
    assert [v["id"] for v in reponse.json()] == [2]


def test_disponibilites_apres_reservation(client_http):
    client_http.post("/reservations", json={"client_id": 1, "vehicule_id": 1, **CRENEAU})
    reponse = client_http.get("/vehicules/disponibles", params=CRENEAU)
    assert [v["id"] for v in reponse.json()] == [2]


def test_disponibilites_creneau_invalide(client_http):
    reponse = client_http.get(
        "/vehicules/disponibles", params={"debut": "2026-10-08T12:00:00", "fin": "2026-10-08T10:00:00"}
    )
    assert reponse.status_code == 422
    assert reponse.json()["erreur"] == "CRENEAU_INVALIDE"


def test_station_vide_liste_toutes_les_stations(client_http):
    reponse = client_http.get("/vehicules/disponibles", params={**CRENEAU, "station": ""})
    assert [v["id"] for v in reponse.json()] == [1, 2]


def test_disponibilites_creneau_passe(client_http):
    reponse = client_http.get(
        "/vehicules/disponibles", params={"debut": "2026-10-06T10:00:00", "fin": "2026-10-06T11:00:00"}
    )
    assert reponse.status_code == 422
    assert reponse.json()["erreur"] == "CRENEAU_DANS_LE_PASSE"
