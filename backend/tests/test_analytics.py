"""
Integration tests for the analytics endpoints.

A minimal FastAPI app is built per test fixture so that no main.py is needed.
DB_PATH is monkey-patched to a temp file before each test to guarantee isolation.
"""

import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.database import init_db
from backend.routers import analytics as analytics_router
from backend import database as db_module


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(analytics_router.router, prefix="/api/v1")
    return app


def _seed_db(db_file: str) -> None:
    """Insert 2 dimensiones, 2 coordinaciones, 2 programas, 4 actividades,
    and cobertura for each actividad (one per trimestre in 2026)."""
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")

    # Catalogues
    conn.execute("INSERT INTO dimensiones (id, nombre) VALUES (1, 'Salud')")
    conn.execute("INSERT INTO dimensiones (id, nombre) VALUES (2, 'Cultura')")
    conn.execute("INSERT INTO coordinaciones (id, nombre) VALUES (1, 'Bienestar')")
    conn.execute("INSERT INTO coordinaciones (id, nombre) VALUES (2, 'Académica')")
    conn.execute(
        "INSERT INTO programas (id, nombre, codigo_ficha) VALUES (1, 'Desarrollo de Software', '1234567')"
    )
    conn.execute(
        "INSERT INTO programas (id, nombre, codigo_ficha) VALUES (2, 'Contabilidad', '7654321')"
    )

    # 4 actividades — one per trimestre
    actividades = [
        (1, "Actividad T1", "Obj 1", 1, "2026-02-10", "Sala A", 0.0, 1, "Taller"),
        (2, "Actividad T2", "Obj 2", 1, "2026-05-20", "Sala B", 0.0, 1, "Taller"),
        (3, "Actividad T3", "Obj 3", 2, "2026-08-15", "Sala C", 0.0, 2, "Taller"),
        (4, "Actividad T4", "Obj 4", 2, "2026-11-05", "Sala D", 0.0, 2, "Taller"),
    ]
    conn.executemany(
        """INSERT INTO actividades
               (id, nombre, objetivo, id_dimension, fecha_ejecucion,
                lugar, presupuesto, id_coordinacion, tipo)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        actividades,
    )

    # cobertura: m=20 f=15 nb=1 → 36 | m=10 f=12 nb=0 → 22 |
    #            m=8  f=18 nb=2 → 28 | m=15 f=10 nb=1 → 26
    coberturas = [
        (1, 1, 20, 15, 1),
        (2, 1, 10, 12, 0),
        (3, 2,  8, 18, 2),
        (4, 2, 15, 10, 1),
    ]
    conn.executemany(
        """INSERT INTO cobertura_actividad
               (id_actividad, id_programa,
                aprendices_masculinos, aprendices_femeninos, aprendices_no_binarios)
           VALUES (?, ?, ?, ?, ?)""",
        coberturas,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def analytics_client(tmp_path, monkeypatch):
    """Empty DB, analytics router mounted at /api/v1."""
    db_file = str(tmp_path / "test_analytics.db")
    monkeypatch.setattr(db_module, "DB_PATH", db_file)
    init_db()
    return TestClient(_build_app())


@pytest.fixture
def analytics_seeded_client(tmp_path, monkeypatch):
    """Seeded DB (4 actividades across 4 trimestres), analytics router mounted."""
    db_file = str(tmp_path / "test_analytics_seeded.db")
    monkeypatch.setattr(db_module, "DB_PATH", db_file)
    init_db()
    _seed_db(db_file)
    return TestClient(_build_app())


# ---------------------------------------------------------------------------
# Dashboard tests
# ---------------------------------------------------------------------------

def test_dashboard_empty_db(analytics_client):
    """Empty database → 200 with zero KPIs and empty lists."""
    resp = analytics_client.get("/api/v1/analytics/dashboard")
    assert resp.status_code == 200
    data = resp.json()

    assert data["kpis"]["total_actividades"] == 0
    assert data["kpis"]["total_beneficiarios"] == 0
    assert data["por_dimension"] == []
    assert data["por_trimestre"] == []
    assert data["ranking_actividades"] == []


def test_dashboard_with_data(analytics_seeded_client):
    """Seeded data → correct aggregate KPIs and correct list lengths."""
    resp = analytics_seeded_client.get("/api/v1/analytics/dashboard")
    assert resp.status_code == 200
    data = resp.json()

    assert data["kpis"]["total_actividades"] == 4
    assert data["kpis"]["total_beneficiarios"] == 112  # 36+22+28+26
    assert len(data["por_dimension"]) == 2
    assert len(data["por_trimestre"]) == 4


def test_dashboard_filter_by_year(analytics_seeded_client):
    """Filtering by the same year that holds all data returns the full result."""
    resp = analytics_seeded_client.get("/api/v1/analytics/dashboard?anio=2026")
    assert resp.status_code == 200
    data = resp.json()

    assert data["kpis"]["total_actividades"] == 4
    assert data["kpis"]["total_beneficiarios"] == 112
    assert len(data["por_dimension"]) == 2
    assert len(data["por_trimestre"]) == 4


def test_dashboard_filter_by_nonexistent_year(analytics_seeded_client):
    """Filtering by a year with no data → 200 with zero actividades."""
    resp = analytics_seeded_client.get("/api/v1/analytics/dashboard?anio=1999")
    assert resp.status_code == 200
    data = resp.json()

    assert data["kpis"]["total_actividades"] == 0


# ---------------------------------------------------------------------------
# Indicadores tests
# ---------------------------------------------------------------------------

def test_indicadores_no_filters(analytics_seeded_client):
    """No filters → all 4 actividades and all 112 beneficiarios returned."""
    resp = analytics_seeded_client.get("/api/v1/analytics/indicadores")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_actividades"] == 4
    assert data["total_beneficiarios"] == 112
    assert len(data["por_dimension"]) == 2


def test_indicadores_filter_trimestre(analytics_seeded_client):
    """T2 filter → only the one actividad in May (22 beneficiarios)."""
    resp = analytics_seeded_client.get("/api/v1/analytics/indicadores?anio=2026&trimestre=T2")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_actividades"] == 1
    assert data["total_beneficiarios"] == 22


def test_indicadores_filter_dimension(analytics_seeded_client):
    """Dimension=1 (Salud) → actividades T1+T2 → 2 actividades, 58 beneficiarios."""
    resp = analytics_seeded_client.get("/api/v1/analytics/indicadores?dimension=1")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_actividades"] == 2
    assert data["total_beneficiarios"] == 58  # 36+22


def test_indicadores_combined_filters(analytics_seeded_client):
    """T2 + dimension=1 → exactly the May actividad (22 beneficiarios)."""
    resp = analytics_seeded_client.get(
        "/api/v1/analytics/indicadores?anio=2026&trimestre=T2&dimension=1"
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_actividades"] == 1
    assert data["total_beneficiarios"] == 22


def test_indicadores_nonexistent_entity(analytics_seeded_client):
    """Dimension=999 matches nothing → zeros and empty por_dimension."""
    resp = analytics_seeded_client.get("/api/v1/analytics/indicadores?dimension=999")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_actividades"] == 0
    assert data["total_beneficiarios"] == 0
    assert data["por_dimension"] == []


def test_indicadores_response_has_filtros_aplicados(analytics_seeded_client):
    """filtros_aplicados in the response mirrors the query params sent."""
    resp = analytics_seeded_client.get(
        "/api/v1/analytics/indicadores?anio=2026&trimestre=T1"
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["filtros_aplicados"]["anio"] == 2026
    assert data["filtros_aplicados"]["trimestre"] == "T1"
