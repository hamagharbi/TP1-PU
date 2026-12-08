from datetime import datetime

import pytest

from app.domain.enums import EtatVehicule, StatutReservation, TypeVehicule
from app.domain.erreurs import CreneauDansLePasse
from app.models import Client, Reservation, Vehicule
from app.services.disponibilite_service import DisponibiliteService
from tests.constantes import MAINTENANT
from tests.fakes import FausseUniteDeTravail


def h(heure: int) -> datetime:
    return datetime(2026, 10, 8, heure, 0)


@pytest.fixture
def uow():
    return FausseUniteDeTravail(
        clients=[Client(id=1, nom="Alice", email="a@x.fr")],
        vehicules=[
            Vehicule(id=1, type=TypeVehicule.VELO, station="Gare", etat=EtatVehicule.DISPONIBLE),
            Vehicule(id=2, type=TypeVehicule.TROTTINETTE, station="Campus", etat=EtatVehicule.DISPONIBLE),
            Vehicule(id=3, type=TypeVehicule.VELO, station="Gare", etat=EtatVehicule.EN_MAINTENANCE),
        ],
    )


@pytest.fixture
def service(uow):
    return DisponibiliteService(uow, horloge=lambda: MAINTENANT)


def _reserver(uow, vehicule_id, statut=StatutReservation.CONFIRMEE):
    uow.reservations.ajouter(
        Reservation(
            client_id=1, vehicule_id=vehicule_id, debut=h(10), fin=h(12),
            statut=statut, montant_estime_centimes=400,
        )
    )


def ids(vehicules):
    return [v.id for v in vehicules]


def test_liste_les_vehicules_libres(service):
    assert ids(service.vehicules_disponibles(h(10), h(12))) == [1, 2]


def test_exclut_vehicule_en_maintenance(service):
    assert 3 not in ids(service.vehicules_disponibles(h(10), h(12)))


def test_exclut_vehicule_deja_reserve(service, uow):
    _reserver(uow, 1)
    assert ids(service.vehicules_disponibles(h(11), h(13))) == [2]


def test_reservation_annulee_ne_masque_pas(service, uow):
    _reserver(uow, 1, StatutReservation.ANNULEE)
    assert ids(service.vehicules_disponibles(h(10), h(12))) == [1, 2]


def test_filtre_par_station(service):
    assert ids(service.vehicules_disponibles(h(10), h(12), station="Gare")) == [1]


def test_creneau_passe_refuse(service):
    with pytest.raises(CreneauDansLePasse):
        service.vehicules_disponibles(datetime(2026, 10, 7, 7, 0), datetime(2026, 10, 7, 9, 0))
