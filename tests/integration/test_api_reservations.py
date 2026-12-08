CRENEAU_DEMAIN = {"debut": "2026-10-08T10:00:00", "fin": "2026-10-08T12:00:00"}


def test_reserver_creneau_libre_puis_conflit(client_http):
    premiere = client_http.post(
        "/reservations", json={"client_id": 1, "vehicule_id": 1, **CRENEAU_DEMAIN}
    )
    assert premiere.status_code == 201
    assert premiere.json()["statut"] == "CONFIRMEE"

    seconde = client_http.post(
        "/reservations", json={"client_id": 2, "vehicule_id": 1, **CRENEAU_DEMAIN}
    )
    assert seconde.status_code == 409
    assert seconde.json()["erreur"] == "CONFLIT_RESERVATION"


def test_scenario_nominal_reserver_puis_consulter(client_http):
    reponse = client_http.post(
        "/reservations",
        json={"client_id": 1, "vehicule_id": 2, "debut": "2026-10-08T10:00:00", "fin": "2026-10-08T11:30:00"},
    )
    assert reponse.status_code == 201
    reservation = reponse.json()
    assert reservation == {
        "id": 1,
        "client_id": 1,
        "vehicule_id": 2,
        "debut": "2026-10-08T10:00:00Z",
        "fin": "2026-10-08T11:30:00Z",
        "statut": "CONFIRMEE",
        "montant_estime_centimes": 600,
    }

    consultee = client_http.get(f"/reservations/{reservation['id']}")
    assert consultee.status_code == 200
    assert consultee.json() == reservation


def test_consulter_reservation_inconnue(client_http):
    reponse = client_http.get("/reservations/999")
    assert reponse.status_code == 404
    assert reponse.json()["erreur"] == "RESERVATION_INTROUVABLE"


def test_vehicule_en_maintenance(client_http):
    reponse = client_http.post("/reservations", json={"client_id": 1, "vehicule_id": 3, **CRENEAU_DEMAIN})
    assert reponse.status_code == 409
    assert reponse.json()["erreur"] == "VEHICULE_INDISPONIBLE"


def test_creneau_dans_le_passe(client_http):
    reponse = client_http.post(
        "/reservations",
        json={"client_id": 1, "vehicule_id": 1, "debut": "2026-10-06T10:00:00", "fin": "2026-10-06T11:00:00"},
    )
    assert reponse.status_code == 422
    assert reponse.json()["erreur"] == "CRENEAU_DANS_LE_PASSE"


def test_date_avec_fuseau_convertie_en_utc_et_conflit_detecte(client_http):
    reponse = client_http.post(
        "/reservations",
        json={"client_id": 1, "vehicule_id": 1, "debut": "2026-10-08T10:00:00+02:00", "fin": "2026-10-08T12:00:00+02:00"},
    )
    assert reponse.status_code == 201
    assert reponse.json()["debut"] == "2026-10-08T08:00:00Z"

    conflit = client_http.post(
        "/reservations",
        json={"client_id": 2, "vehicule_id": 1, "debut": "2026-10-08T09:00:00Z", "fin": "2026-10-08T09:30:00Z"},
    )
    assert conflit.status_code == 409
    assert conflit.json()["erreur"] == "CONFLIT_RESERVATION"


def test_identifiants_hors_limites_refuses_sans_erreur_serveur(client_http):
    trop_grand = 2**63
    reponse = client_http.post(
        "/reservations", json={"client_id": trop_grand, "vehicule_id": 1, **CRENEAU_DEMAIN}
    )
    assert reponse.status_code == 422
    assert client_http.get(f"/reservations/{trop_grand}").status_code == 422


def test_date_extreme_avec_fuseau_refusee_sans_erreur_serveur(client_http):
    reponse = client_http.post(
        "/reservations",
        json={"client_id": 1, "vehicule_id": 1, "debut": "9999-12-31T22:00:00-05:00", "fin": "9999-12-31T23:00:00-05:00"},
    )
    assert reponse.status_code == 422
    assert reponse.json()["erreur"] == "CRENEAU_INVALIDE"


def _reserver(client_http, vehicule_id=1):
    reponse = client_http.post(
        "/reservations", json={"client_id": 1, "vehicule_id": vehicule_id, **CRENEAU_DEMAIN}
    )
    assert reponse.status_code == 201
    return reponse.json()["id"]


def test_annuler_puis_consulter(client_http):
    reservation_id = _reserver(client_http)

    reponse = client_http.post(f"/reservations/{reservation_id}/annulation")
    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "ANNULEE"

    assert client_http.get(f"/reservations/{reservation_id}").json()["statut"] == "ANNULEE"


def test_annuler_reservation_inconnue(client_http):
    reponse = client_http.post("/reservations/999/annulation")
    assert reponse.status_code == 404
    assert reponse.json()["erreur"] == "RESERVATION_INTROUVABLE"


def test_annuler_deux_fois(client_http):
    reservation_id = _reserver(client_http)
    client_http.post(f"/reservations/{reservation_id}/annulation")

    reponse = client_http.post(f"/reservations/{reservation_id}/annulation")
    assert reponse.status_code == 409
    assert reponse.json()["erreur"] == "RESERVATION_DEJA_ANNULEE"


def test_annuler_reservation_commencee(client_http, app):
    from datetime import datetime

    reservation_id = _reserver(client_http)
    app.state.horloge = lambda: datetime(2026, 10, 8, 10, 30)

    reponse = client_http.post(f"/reservations/{reservation_id}/annulation")
    assert reponse.status_code == 409
    assert reponse.json()["erreur"] == "RESERVATION_COMMENCEE"
    assert client_http.get(f"/reservations/{reservation_id}").json()["statut"] == "CONFIRMEE"
