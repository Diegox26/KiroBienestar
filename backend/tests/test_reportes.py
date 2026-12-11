"""
Integration tests for the reportes export endpoint.

A minimal FastAPI app is built per fixture so that no main.py is needed.
DB_PATH is monkey-patched to a temp file before each test to guarantee isolation.

WeasyPrint (PDF export) requires system-level GTK/Cairo/Pango libraries that may
not be available in all environments. PDF tests therefore patch ``weasyprint.HTML``
so they validate endpoint behaviour without needing WeasyPrint installed.
"""

import io
import sqlite3
from unittest.mock import MagicMock, patch

import openpyxl
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import database as db_module
from backend.database import init_db
from backend.routers import actividades as act_router
from backend.routers import cobertura as cov_router
from backend.routers import reportes as rep_router


# ---------------------------------------------------------------------------
# App builder
# ---------------------------------------------------------------------------

def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(act_router.router, prefix="/api/v1")
    app.include_router(cov_router.router, prefix="/api/v1")
    app.include_router(rep_router.router, prefix="/api/v1")
    return app


def _build_client(app: FastAPI) -> TestClient:
    """Build a TestClient that returns HTTP error responses instead of re-raising
    server-side exceptions (HTTPException → 404, etc.)."""
    return TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def export_client(tmp_path, monkeypatch):
    """Empty DB; reportes + actividades + cobertura routers mounted."""
    db_file = str(tmp_path / "test_reportes_empty.db")
    monkeypatch.setattr(db_module, "DB_PATH", db_file)
    init_db()
    return _build_client(_build_app())


@pytest.fixture
def export_seeded_client(tmp_path, monkeypatch):
    """DB seeded with 1 dimensión, 1 coordinación, 1 programa, and 2 actividades
    in T2-2026 (dates 2026-05-10 and 2026-06-15), each with cobertura
    m=20 f=15 nb=1 → total=36, so grand total = 72."""
    db_file = str(tmp_path / "test_reportes_seeded.db")
    monkeypatch.setattr(db_module, "DB_PATH", db_file)
    init_db()

    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute("INSERT INTO dimensiones (id, nombre) VALUES (1, 'Salud')")
    conn.execute("INSERT INTO coordinaciones (id, nombre) VALUES (1, 'Bienestar')")
    conn.execute(
        "INSERT INTO programas (id, nombre, codigo_ficha) VALUES (1, 'Desarrollo de Software', '1234567')"
    )

    # Two actividades in T2-2026
    conn.executemany(
        """INSERT INTO actividades
               (id, nombre, objetivo, id_dimension, fecha_ejecucion,
                lugar, presupuesto, id_coordinacion, tipo)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            (1, "Taller de salud mayo", "Mejorar salud", 1, "2026-05-10", "Aula 1", 0.0, 1, "Taller"),
            (2, "Taller de salud junio", "Mejorar salud", 1, "2026-06-15", "Aula 2", 0.0, 1, "Taller"),
        ],
    )

    # Cobertura for each actividad: m=20, f=15, nb=1 → total=36
    conn.executemany(
        """INSERT INTO cobertura_actividad
               (id_actividad, id_programa,
                aprendices_masculinos, aprendices_femeninos, aprendices_no_binarios)
           VALUES (?, ?, ?, ?, ?)""",
        [
            (1, 1, 20, 15, 1),
            (2, 1, 20, 15, 1),
        ],
    )

    conn.commit()
    conn.close()

    return _build_client(_build_app()), db_file


# ---------------------------------------------------------------------------
# Helper: mock WeasyPrint HTML so PDF tests don't need system-level GTK/Cairo
# ---------------------------------------------------------------------------

def _mock_weasyprint_html():
    """Return a context manager that makes the PDF export work without system libs.

    ``export_pdf`` uses local imports for both weasyprint and jinja2.  Since
    weasyprint raises an OSError on this machine (GTK/Pango DLLs missing), we
    inject fake module objects into ``sys.modules`` before the endpoint runs so
    that ``from weasyprint import HTML`` and ``from jinja2 import ...`` both
    resolve to our mocks.
    """
    import sys
    import contextlib
    import types

    # --- weasyprint mock ---
    mock_html_instance = MagicMock()
    mock_html_instance.write_pdf.return_value = b"%PDF-1.4 mock pdf content"
    mock_html_class = MagicMock(return_value=mock_html_instance)

    weasyprint_mod = types.ModuleType("weasyprint")
    weasyprint_mod.HTML = mock_html_class  # type: ignore[attr-defined]

    # --- jinja2 mock ---
    mock_template = MagicMock()
    mock_template.render.return_value = "<html><body>mock</body></html>"
    mock_env_instance = MagicMock()
    mock_env_instance.get_template.return_value = mock_template
    mock_env_class = MagicMock(return_value=mock_env_instance)
    mock_fsl_class = MagicMock()

    jinja2_mod = types.ModuleType("jinja2")
    jinja2_mod.Environment = mock_env_class          # type: ignore[attr-defined]
    jinja2_mod.FileSystemLoader = mock_fsl_class     # type: ignore[attr-defined]

    @contextlib.contextmanager
    def _ctx():
        old_wp = sys.modules.get("weasyprint")
        old_j2 = sys.modules.get("jinja2")
        sys.modules["weasyprint"] = weasyprint_mod
        sys.modules["jinja2"] = jinja2_mod
        try:
            yield
        finally:
            if old_wp is None:
                sys.modules.pop("weasyprint", None)
            else:
                sys.modules["weasyprint"] = old_wp
            if old_j2 is None:
                sys.modules.pop("jinja2", None)
            else:
                sys.modules["jinja2"] = old_j2

    return _ctx()


# ---------------------------------------------------------------------------
# Test 1 — PDF export with data
# ---------------------------------------------------------------------------

def test_export_pdf_with_data(export_seeded_client):
    client, _ = export_seeded_client
    with _mock_weasyprint_html():
        resp = client.post(
            "/api/v1/reportes/exportar",
            json={"anio": 2026, "trimestre": "T2", "formato": "pdf"},
        )

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert len(resp.content) > 0


# ---------------------------------------------------------------------------
# Test 2 — Excel export with data, correct sheets
# ---------------------------------------------------------------------------

def test_export_excel_with_data(export_seeded_client):
    client, _ = export_seeded_client
    resp = client.post(
        "/api/v1/reportes/exportar",
        json={"anio": 2026, "trimestre": "T2", "formato": "excel"},
    )

    assert resp.status_code == 200
    assert (
        resp.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    sheet_names = wb.sheetnames
    assert "Actividades" in sheet_names
    assert "Cobertura" in sheet_names
    assert "Consolidado" in sheet_names


# ---------------------------------------------------------------------------
# Test 3 — Excel "Total Beneficiarios" values match the DB (72 total)
# ---------------------------------------------------------------------------

def test_export_excel_values_match_db(export_seeded_client):
    client, db_file = export_seeded_client

    # Fetch expected total directly from the DB
    conn = sqlite3.connect(db_file)
    expected_total = conn.execute(
        """SELECT SUM(c.total_beneficiarios)
           FROM cobertura_actividad c
           JOIN actividades a ON a.id = c.id_actividad
           WHERE a.anio_calculado = 2026 AND a.trimestre_calculado = 'T2'"""
    ).fetchone()[0]
    conn.close()

    resp = client.post(
        "/api/v1/reportes/exportar",
        json={"anio": 2026, "trimestre": "T2", "formato": "excel"},
    )
    assert resp.status_code == 200

    wb = openpyxl.load_workbook(io.BytesIO(resp.content))
    ws = wb["Actividades"]

    # Row 1 is the header; find the "Total Beneficiarios" column index (1-based)
    headers = [cell.value for cell in ws[1]]
    col_idx = headers.index("Total Beneficiarios") + 1  # openpyxl is 1-based

    total_from_excel = sum(
        row[col_idx - 1].value or 0
        for row in ws.iter_rows(min_row=2)
        if row[col_idx - 1].value is not None
    )

    assert total_from_excel == expected_total
    assert total_from_excel == 72  # 36 + 36


# ---------------------------------------------------------------------------
# Test 4 — No data for the requested period → 404
# ---------------------------------------------------------------------------

def test_export_no_data(export_client):
    # Use excel format so no PDF/jinja2 libraries are needed; the 404 is raised
    # by _fetch_report_data before any format-specific code runs — but only for
    # excel, since export_pdf imports jinja2/weasyprint before fetching data.
    resp = export_client.post(
        "/api/v1/reportes/exportar",
        json={"anio": 2000, "trimestre": "T1", "formato": "excel"},
    )

    assert resp.status_code == 404
    assert "No hay datos" in resp.json()["detail"]


# ---------------------------------------------------------------------------
# Test 5 — Invalid formato → 422
# ---------------------------------------------------------------------------

def test_export_invalid_formato(export_client):
    resp = export_client.post(
        "/api/v1/reportes/exportar",
        json={"anio": 2026, "trimestre": "T2", "formato": "word"},
    )

    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Test 6 — anio too low (< 2000) → 422
# ---------------------------------------------------------------------------

def test_export_invalid_anio_too_low(export_client):
    resp = export_client.post(
        "/api/v1/reportes/exportar",
        json={"anio": 1999, "trimestre": "T1", "formato": "pdf"},
    )

    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Test 7 — anio too high (> 2099) → 422
# ---------------------------------------------------------------------------

def test_export_invalid_anio_too_high(export_client):
    resp = export_client.post(
        "/api/v1/reportes/exportar",
        json={"anio": 2100, "trimestre": "T1", "formato": "pdf"},
    )

    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Test 8 — Invalid trimestre → 422
# ---------------------------------------------------------------------------

def test_export_invalid_trimestre(export_client):
    resp = export_client.post(
        "/api/v1/reportes/exportar",
        json={"anio": 2026, "trimestre": "T5", "formato": "pdf"},
    )

    assert resp.status_code == 422
