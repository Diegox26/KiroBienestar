from pydantic import BaseModel
from typing import Optional


class DimensionResponse(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str] = None
    model_config = {"from_attributes": True}


class CoordinacionResponse(BaseModel):
    id: int
    nombre: str
    responsable: Optional[str] = None
    model_config = {"from_attributes": True}


class ProgramaResponse(BaseModel):
    id: int
    nombre: str
    codigo_ficha: str
    model_config = {"from_attributes": True}
