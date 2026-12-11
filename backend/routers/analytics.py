import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends

from backend.database import get_db
from backend.models.analytics import DashboardResponse, IndicadoresResponse, IndicadoresFiltros
from backend.services.analytics import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(anio: Optional[int] = None, db: sqlite3.Connection = Depends(get_db)):
    return analytics_service.get_dashboard(db, anio)


@router.get("/indicadores", response_model=IndicadoresResponse)
def get_indicadores(
    anio: Optional[int] = None,
    trimestre: Optional[str] = None,
    dimension: Optional[int] = None,
    coordinacion: Optional[int] = None,
    db: sqlite3.Connection = Depends(get_db),
):
    filtros = IndicadoresFiltros(
        anio=anio,
        trimestre=trimestre,
        dimension=dimension,
        coordinacion=coordinacion,
    )
    return analytics_service.get_indicadores(db, filtros)
