import io
import sqlite3
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from backend.database import get_db
from backend.models.reporte import ExportRequest
from backend.services.reports import report_service

router = APIRouter(prefix="/reportes", tags=["reportes"])


@router.post("/exportar")
def exportar_informe(request: ExportRequest, db: sqlite3.Connection = Depends(get_db)):
    if request.formato == "pdf":
        content = report_service.export_pdf(db, request.anio, request.trimestre)
        media_type = "application/pdf"
        filename = f"informe_{request.trimestre}_{request.anio}.pdf"
    else:  # excel
        content = report_service.export_excel(db, request.anio, request.trimestre)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = f"informe_{request.trimestre}_{request.anio}.xlsx"

    return StreamingResponse(
        io.BytesIO(content),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
