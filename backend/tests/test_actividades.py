"""
Integration tests for the actividades, cobertura, and catalogos endpoints.

A minimal in-memory FastAPI app is built per test so that no main.py is needed.
DB_PATH is monkey-patched to a temp file before each test to guarantee isolation.
"""

import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.database import init_db
from backend.routers import actividades as act_router
from backend.routers import cobertura as cov_router
from backend.routers import catalogos as cat_router
from backend import database as db_module


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def test_db(tmp_path, monkeypatch):
    """Patch DB_PATH to a temp file, initialize schema."""
    db_file = str(tmp_path / "test.db")
    monkeypatch.setattr(db_module, "DB_PATH", db_file)
    init_db()
    return db_file


@pytest.fixture
def client(test_db):
    app = FastAPI()
    app.include_router(act_router.router, prefix="/api/v1")
    app.include_router(cov_router.router, prefix="/api/v1")
    app.include_router(cat_router.router, prefix="/api/v1")
    return TestClient(app)


@pytest.fixture
def seeded_client(test_db):
    """Insert one dimensión, coordinación, and programa, then return a TestClient."""
    conn = sqlite3.connect(test_db)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO dimensiones (id, nombre) VALUES (1, 'Salud')"
    )
    conn.execute(
        "INSERT INTO coordinaciones (id, nombre) VALUES (1, 'Bienestar')"
    )
    conn.execute(
        "INSERT INTO programas (id, nombre, codigo_ficha) VALUES (1, 'Desarrollo de Software', '1234567')"
    )
    conn.commit()
    conn.close()

    app = FastAPI()
    app.include_router(act_router.router, prefix="/api/v1")
    app.include_router(cov_router.router, prefix="/api/v1")
    app.include_router(cat_router.router, prefix="/api/v1")
    return TestClient(app)


# ---------------------------------------------------------------------------
# Helper: minimal valid actividad payload (requires seeded dimension + coord)
# ---------------------------------------------------------------------------

def _actividad_payload(**overrides) -> dict:
    base = {
        "nombre": "Taller de salud",
        "objetivo": "Mejorar el bienestar",
        "id_dimension": 1,
        "fecha_ejecucion": "2026-02-01",
        "lugar": "Aula 101",
        "presupuesto": 100.0,
        "id_coordinacion": 1,
        "tipo": "Taller",
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# POST /api/v1/actividades — trimestre calculation tests
# ---------------------------------------------------------------------------

def test_create_actividad_t1(seeded_client):
    """T1 = January–March."""
    resp = seeded_client.post("/api/v1/actividades/", json=_actividad_payload(fecha_ejecucion="2026-02-01"))
    assert resp.status_code == 201
    data = resp.json()
    assert data["trimestre_calculado"] == "T1"
    assert data["anio_calculado"] == 2026


def test_create_actividad_t2(seeded_client):
    """T2 = April–June."""
    resp = seeded_client.post("/api/v1/actividades/", json=_actividad_payload(fecha_ejecucion="2026-05-15"))
    assert resp.status_code == 201
    assert resp.json()["trimestre_calculado"] == "T2"


def test_create_actividad_t3(seeded_client):
    """T3 = July–September."""
    resp = seeded_client.post("/api/v1/actividades/", json=_actividad_payload(fecha_ejecucion="2026-08-20"))
    assert resp.status_code == 201
    assert resp.json()["trimestre_calculado"] == "T3"


def test_create_actividad_t4(seeded_client):
    """T4 = October–December."""
    resp = seeded_client.post("/api/v1/actividades/", json=_actividad_payload(fecha_ejecucion="2026-11-10"))
    assert resp.status_code == 201
    assert resp.json()["trimestre_calculado"] == "T4"


def test_create_actividad_missing_field(seeded_client):
    """Omitting required field 'nombre' must return 422."""
    payload = _actividad_payload()
    payload.pop("nombre")
    resp = seeded_client.post("/api/v1/actividades/", json=payload)
    assert resp.status_code == 422


def test_create_actividad_invalid_date(seeded_client):
    """Non-date string for fecha_ejecucion must return 422."""
    resp = seeded_client.post("/api/v1/actividades/", json=_actividad_payload(fecha_ejecucion="not-a-date"))
    assert resp.status_code == 422


def test_create_actividad_invalid_dimension(seeded_client):
    """Referencing a non-existent dimensión id must return 404."""
    resp = seeded_client.post("/api/v1/actividades/", json=_actividad_payload(id_dimension=999))
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/v1/actividades
# ---------------------------------------------------------------------------

def test_list_actividades_empty(client):
    """Empty database → 200 with empty list."""
    resp = client.get("/api/v1/actividades/")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_actividades_with_data(seeded_client):
    """After inserting one actividad, list returns exactly one item."""
    seeded_client.post("/api/v1/actividades/", json=_actividad_payload())
    resp = seeded_client.get("/api/v1/actividades/")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


# ---------------------------------------------------------------------------
# POST /api/v1/actividades/{id}/cobertura
# ---------------------------------------------------------------------------

def test_create_cobertura_valid(seeded_client):
    """Valid cobertura: total_beneficiarios = m + f + nb."""
    # Create actividad first
    act = seeded_client.post("/api/v1/actividades/", json=_actividad_payload()).json()
    act_id = act["id"]

    resp = seeded_client.post(
        f"/api/v1/actividades/{act_id}/cobertura",
        json={"id_programa": 1, "aprendices_masculinos": 5, "aprendices_femeninos": 3, "aprendices_no_binarios": 0},
    )
    assert resp.status_code == 201
    assert resp.json()["total_beneficiarios"] == 8


def test_create_cobertura_zero_total(seeded_client):
    """All-zero counts must be rejected with 422 and mention 'mayor que cero'."""
    act = seeded_client.post("/api/v1/actividades/", json=_actividad_payload()).json()
    act_id = act["id"]

    resp = seeded_client.post(
        f"/api/v1/actividades/{act_id}/cobertura",
        json={"id_programa": 1, "aprendices_masculinos": 0, "aprendices_femeninos": 0, "aprendices_no_binarios": 0},
    )
    assert resp.status_code == 422
    assert "mayor que cero" in resp.json()["detail"]


def test_create_cobertura_negative_values(seeded_client):
    """Negative aprendices_masculinos must be rejected with 422."""
    act = seeded_client.post("/api/v1/actividades/", json=_actividad_payload()).json()
    act_id = act["id"]

    resp = seeded_client.post(
        f"/api/v1/actividades/{act_id}/cobertura",
        json={"id_programa": 1, "aprendices_masculinos": -1, "aprendices_femeninos": 0, "aprendices_no_binarios": 0},
    )
    assert resp.status_code == 422


def test_create_cobertura_invalid_actividad(seeded_client):
    """Non-existent actividad id must return 404."""
    resp = seeded_client.post(
        "/api/v1/actividades/999/cobertura",
        json={"id_programa": 1, "aprendices_masculinos": 1, "aprendices_femeninos": 0, "aprendices_no_binarios": 0},
    )
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/v1/catalogos/dimensiones
# ---------------------------------------------------------------------------

def test_catalogos_empty(client):
    """Empty database → 200 with empty list."""
    resp = client.get("/api/v1/catalogos/dimensiones")
    assert resp.status_code == 200
    assert resp.json() == []


def test_catalogos_with_data(seeded_client):
    """Seeded database has at least one dimensión."""
    resp = seeded_client.get("/api/v1/catalogos/dimensiones")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
