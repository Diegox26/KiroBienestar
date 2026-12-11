import io
import sqlite3
from pathlib import Path

from fastapi import HTTPException
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment


class ReportGeneratorService:

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _fetch_report_data(
        self, db: sqlite3.Connection, anio: int, trimestre: str
    ) -> dict:
        """Build the data dict used by both export methods."""

        # Query 1 — actividades for the period
        rows = db.execute(
            """
            SELECT a.id, a.nombre, a.objetivo, a.lugar, a.fecha_ejecucion,
                   a.presupuesto, a.tipo, a.descripcion,
                   d.nombre AS dimension, co.nombre AS coordinacion
            FROM actividades a
            JOIN dimensiones d  ON d.id  = a.id_dimension
            JOIN coordinaciones co ON co.id = a.id_coordinacion
            WHERE a.anio_calculado = ? AND a.trimestre_calculado = ?
            ORDER BY a.fecha_ejecucion
            """,
            (anio, trimestre),
        ).fetchall()

        if not rows:
            raise HTTPException(
                status_code=404,
                detail="No hay datos para el período solicitado",
            )

        actividades = []
        total_beneficiarios_global = 0
        por_dimension: dict[str, dict] = {}

        for row in rows:
            act = dict(row)

            # Query 2 — cobertura per actividad
            cob_rows = db.execute(
                """
                SELECT c.aprendices_masculinos AS masculinos,
                       c.aprendices_femeninos  AS femeninos,
                       c.aprendices_no_binarios AS no_binarios,
                       c.total_beneficiarios   AS total,
                       p.nombre                AS programa,
                       p.codigo_ficha
                FROM cobertura_actividad c
                JOIN programas p ON p.id = c.id_programa
                WHERE c.id_actividad = ?
                ORDER BY p.nombre
                """,
                (act["id"],),
            ).fetchall()

            cobertura = [dict(r) for r in cob_rows]
            act_total = sum(r["total"] for r in cobertura)

            act["cobertura"] = cobertura
            act["total_beneficiarios"] = act_total

            actividades.append(act)
            total_beneficiarios_global += act_total

            # Aggregate por_dimension
            dim = act["dimension"]
            if dim not in por_dimension:
                por_dimension[dim] = {"actividades": 0, "beneficiarios": 0}
            por_dimension[dim]["actividades"] += 1
            por_dimension[dim]["beneficiarios"] += act_total

        consolidado = {
            "total_actividades": len(actividades),
            "total_beneficiarios": total_beneficiarios_global,
            "por_dimension": por_dimension,
        }

        return {
            "anio": anio,
            "trimestre": trimestre,
            "actividades": actividades,
            "consolidado": consolidado,
        }

    # ------------------------------------------------------------------
    # Method 1 — PDF export
    # ------------------------------------------------------------------

    def export_pdf(
        self, db: sqlite3.Connection, anio: int, trimestre: str
    ) -> bytes:
        from jinja2 import Environment, FileSystemLoader
        from weasyprint import HTML

        data = self._fetch_report_data(db, anio, trimestre)

        templates_dir = Path(__file__).parent.parent / "templates"
        env = Environment(loader=FileSystemLoader(str(templates_dir)))
        template = env.get_template("reporte_trimestral.html")

        html_content = template.render(data)
        pdf_bytes = HTML(string=html_content).write_pdf()
        return pdf_bytes

    # ------------------------------------------------------------------
    # Method 2 — Excel export
    # ------------------------------------------------------------------

    def export_excel(
        self, db: sqlite3.Connection, anio: int, trimestre: str
    ) -> bytes:
        data = self._fetch_report_data(db, anio, trimestre)

        wb = openpyxl.Workbook()

        # Shared header style helpers
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(
            fill_type="solid", fgColor="2D6FA6"
        )
        header_alignment = Alignment(horizontal="center", vertical="center")

        def apply_header(ws, columns: list[str]) -> None:
            ws.append(columns)
            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment

        def autofit(ws) -> None:
            for col in ws.columns:
                max_len = 0
                col_letter = col[0].column_letter
                for cell in col:
                    try:
                        cell_len = len(str(cell.value)) if cell.value is not None else 0
                        max_len = max(max_len, cell_len)
                    except Exception:
                        pass
                ws.column_dimensions[col_letter].width = max(max_len + 2, 10)

        # ---- Sheet 1: Actividades ----
        ws1 = wb.active
        ws1.title = "Actividades"
        apply_header(
            ws1,
            [
                "ID",
                "Nombre",
                "Dimensión",
                "Coordinación",
                "Fecha",
                "Lugar",
                "Presupuesto",
                "Tipo",
                "Total Beneficiarios",
            ],
        )
        for act in data["actividades"]:
            ws1.append(
                [
                    act["id"],
                    act["nombre"],
                    act["dimension"],
                    act["coordinacion"],
                    act["fecha_ejecucion"],
                    act["lugar"],
                    act["presupuesto"],
                    act["tipo"],
                    act["total_beneficiarios"],
                ]
            )
        autofit(ws1)

        # ---- Sheet 2: Cobertura ----
        ws2 = wb.create_sheet("Cobertura")
        apply_header(
            ws2,
            [
                "ID Actividad",
                "Nombre Actividad",
                "Programa",
                "Ficha",
                "Masculinos",
                "Femeninos",
                "No Binarios",
                "Total",
            ],
        )
        for act in data["actividades"]:
            for cob in act["cobertura"]:
                ws2.append(
                    [
                        act["id"],
                        act["nombre"],
                        cob["programa"],
                        cob["codigo_ficha"],
                        cob["masculinos"],
                        cob["femeninos"],
                        cob["no_binarios"],
                        cob["total"],
                    ]
                )
        autofit(ws2)

        # ---- Sheet 3: Consolidado ----
        ws3 = wb.create_sheet("Consolidado")
        consolidado = data["consolidado"]

        # Summary rows
        ws3.append(["Período", f"{data['anio']} - {data['trimestre']}"])
        ws3.append(["Total Actividades", consolidado["total_actividades"]])
        ws3.append(["Total Beneficiarios", consolidado["total_beneficiarios"]])
        ws3.append([])  # blank separator

        # por_dimension table header
        apply_header(ws3, ["Dimensión", "Actividades", "Beneficiarios"])
        for dim_name, dim_data in consolidado["por_dimension"].items():
            ws3.append(
                [dim_name, dim_data["actividades"], dim_data["beneficiarios"]]
            )
        autofit(ws3)

        # Save to BytesIO and return bytes
        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()


# Module-level singleton for router imports
report_service = ReportGeneratorService()
