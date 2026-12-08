from collections.abc import Callable
from datetime import datetime

from app.domain.creneau import Creneau, maintenant_utc
from app.domain.enums import EtatVehicule
from app.domain.erreurs import CreneauDansLePasse
from app.models import Vehicule
from app.services.ports import UniteDeTravail


class DisponibiliteService:
    """UC1 : véhicules qu'un client peut réserver sur un créneau."""

    def __init__(self, uow: UniteDeTravail, horloge: Callable[[], datetime] = maintenant_utc) -> None:
        self._uow = uow
        self._horloge = horloge

    def vehicules_disponibles(
        self, debut: datetime, fin: datetime, station: str | None = None
    ) -> list[Vehicule]:
        creneau = Creneau(debut, fin)  # R1
        if creneau.debut <= self._horloge():  # R2
            raise CreneauDansLePasse("Le créneau doit commencer dans le futur.")
        with self._uow as uow:
            reserves = uow.reservations.vehicules_reserves(creneau)
            return [
                vehicule
                for vehicule in uow.vehicules.lister(station)
                if vehicule.etat == EtatVehicule.DISPONIBLE and vehicule.id not in reserves
            ]
