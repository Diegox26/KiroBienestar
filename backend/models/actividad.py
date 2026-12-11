from datetime import date, datetime
from typing import Optional, List

from pydantic import BaseModel, Field


class ActividadCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=200)
    objetivo: str = Field(..., min_length=1)
    id_dimension: int = Field(..., gt=0)
    fecha_ejecucion: date          # Pydantic validates YYYY-MM-DD automatically
    lugar: str = Field(..., min_length=1)
    presupuesto: float = Field(default=0.0, ge=0)
    id_coordinacion: int = Field(..., gt=0)
    tipo: str = Field(..., min_length=1)
    descripcion: Optional[str] = None


class ActividadResponse(BaseModel):
    id: int
    nombre: str
    objetivo: str
    id_dimension: int
    fecha_ejecucion: date
    lugar: str
    presupuesto: float
    id_coordinacion: int
    tipo: str
    descripcion: Optional[str]
    anio_calculado: int
    trimestre_calculado: str
    creado_en: datetime
    cobertura: Optional[List] = None   # List[CoberturaResponse] — forward ref, set to List to avoid circular import

    model_config = {"from_attributes": True}


# Type alias — not a class
ActividadListResponse = List[ActividadResponse]
