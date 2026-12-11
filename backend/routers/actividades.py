import sqlite3

from fastapi import APIRouter, Depends

from backend.database import get_db
from backend.models.actividad import ActividadCreate, ActividadResponse
from backend.services.actividades import actividades_service

router = APIRouter(prefix="/actividades", tags=["actividades"])


@router.post("/", response_model=ActividadResponse, status_code=201)
def create_actividad(
    payload: ActividadCreate, db: sqlite3.Connection = Depends(get_db)
):
    return actividades_service.create_actividad(db, payload)


@router.get("/", response_model=list[ActividadResponse])
def list_actividades(
    skip: int = 0, limit: int = 20, db: sqlite3.Connection = Depends(get_db)
):
    return actividades_service.list_actividades(db, skip, limit)


@router.get("/{actividad_id}", response_model=ActividadResponse)
def get_actividad(
    actividad_id: int, db: sqlite3.Connection = Depends(get_db)
):
    return actividades_service.get_actividad(db, actividad_id)
