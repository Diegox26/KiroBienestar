from datetime import datetime
from pydantic import BaseModel, Field


class CoberturaCreate(BaseModel):
    id_programa: int = Field(..., gt=0)
    aprendices_masculinos: int = Field(..., ge=0)
    aprendices_femeninos: int = Field(..., ge=0)
    aprendices_no_binarios: int = Field(..., ge=0)


class CoberturaResponse(BaseModel):
    id: int
    id_actividad: int
    id_programa: int
    aprendices_masculinos: int
    aprendices_femeninos: int
    aprendices_no_binarios: int
    total_beneficiarios: int
    creado_en: datetime

    model_config = {"from_attributes": True}
