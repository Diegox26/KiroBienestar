import sqlite3

from fastapi import APIRouter, Depends

from backend.database import get_db
from backend.models.cobertura import CoberturaCreate, CoberturaResponse
from backend.services.actividades import actividades_service

router = APIRouter(prefix="/actividades", tags=["cobertura"])


@router.post("/{id_actividad}/cobertura", response_model=CoberturaResponse, status_code=201)
def create_cobertura(
    id_actividad: int,
    payload: CoberturaCreate,
    db: sqlite3.Connection = Depends(get_db),
):
    return actividades_service.create_cobertura(db, id_actividad, payload)


@router.get("/{id_actividad}/cobertura", response_model=list[CoberturaResponse])
def list_cobertura(
    id_actividad: int, db: sqlite3.Connection = Depends(get_db)
):
    return actividades_service.list_cobertura(db, id_actividad)
