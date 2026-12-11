from typing import Literal
from pydantic import BaseModel, Field

class ExportRequest(BaseModel):
    anio: int = Field(..., ge=2000, le=2099, description="Año del informe (2000–2099)")
    trimestre: Literal["T1", "T2", "T3", "T4"] = Field(..., description="Trimestre del informe")
    formato: Literal["pdf", "excel"] = Field(..., description="Formato de exportación: 'pdf' o 'excel'")
