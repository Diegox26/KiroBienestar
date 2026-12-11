import sqlite3

from fastapi import APIRouter, Depends

from backend.database import get_db
from backend.models.catalogo import (
    CoordinacionResponse,
    DimensionResponse,
    ProgramaResponse,
)

router = APIRouter(prefix="/catalogos", tags=["catalogos"])


@router.get("/dimensiones", response_model=list[DimensionResponse])
def list_dimensiones(db: sqlite3.Connection = Depends(get_db)):
    cursor = db.execute(
        "SELECT id, nombre, descripcion FROM dimensiones ORDER BY nombre"
    )
    return [DimensionResponse.model_validate(dict(row)) for row in cursor.fetchall()]


@router.get("/coordinaciones", response_model=list[CoordinacionResponse])
def list_coordinaciones(db: sqlite3.Connection = Depends(get_db)):
    cursor = db.execute(
        "SELECT id, nombre, responsable FROM coordinaciones ORDER BY nombre"
    )
    return [CoordinacionResponse.model_validate(dict(row)) for row in cursor.fetchall()]


@router.get("/programas", response_model=list[ProgramaResponse])
def list_programas(db: sqlite3.Connection = Depends(get_db)):
    cursor = db.execute(
        "SELECT id, nombre, codigo_ficha FROM programas ORDER BY nombre"
    )
    return [ProgramaResponse.model_validate(dict(row)) for row in cursor.fetchall()]
