from datetime import datetime

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict

from app.domain.enums import TypeVehicule
from app.repositories.unite_de_travail import SqlUniteDeTravail
from app.services.disponibilite_service import DisponibiliteService

router = APIRouter(prefix="/vehicules", tags=["Véhicules"])


class VehiculeLu(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: TypeVehicule
    station: str


def service_disponibilite(request: Request) -> DisponibiliteService:
    return DisponibiliteService(
        SqlUniteDeTravail(request.app.state.fabrique_sessions), horloge=request.app.state.horloge
    )


@router.get("/disponibles", response_model=list[VehiculeLu])
def vehicules_disponibles(
    debut: datetime,
    fin: datetime,
    station: str | None = None,
    service: DisponibiliteService = Depends(service_disponibilite),
):
    # Une station vide (« Toutes les stations ») ne filtre pas.
    return service.vehicules_disponibles(debut, fin, station or None)
