from pydantic import BaseModel
from typing import Optional, List

# --- Dashboard models ---

class KPIs(BaseModel):
    total_actividades: int
    total_beneficiarios: int
    dimensiones_activas: int
    coordinaciones_activas: int

class BeneficiariosPorDimension(BaseModel):
    dimension: str
    total_beneficiarios: int

class ActividadesPorTrimestre(BaseModel):
    trimestre: str
    actividades: int
    beneficiarios: int

class RankingActividad(BaseModel):
    id: int
    nombre: str
    total_beneficiarios: int

class DashboardResponse(BaseModel):
    kpis: KPIs
    por_dimension: List[BeneficiariosPorDimension]
    por_trimestre: List[ActividadesPorTrimestre]
    ranking_actividades: List[RankingActividad]

# --- Indicadores models ---

class FiltrosAplicados(BaseModel):
    anio: Optional[int] = None
    trimestre: Optional[str] = None
    dimension: Optional[int] = None
    coordinacion: Optional[int] = None

class DesgloseItem(BaseModel):
    id: int
    nombre: str
    actividades: int
    beneficiarios: int

class IndicadoresResponse(BaseModel):
    filtros_aplicados: FiltrosAplicados
    total_actividades: int
    total_beneficiarios: int
    por_dimension: List[DesgloseItem]
    por_coordinacion: List[DesgloseItem]

# --- Filter input (used by AnalyticsService, not a request body) ---

class IndicadoresFiltros(BaseModel):
    anio: Optional[int] = None
    trimestre: Optional[str] = None
    dimension: Optional[int] = None
    coordinacion: Optional[int] = None
