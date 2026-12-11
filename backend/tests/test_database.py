"""
test_database.py — pytest tests for backend/database.py

All tests use a SQLite in-memory database via tmp_path so the real
bienestar.db is never touched.
"""

import sqlite3
import importlib
import pytest

import backend.database as db_module


# ---------------------------------------------------------------------------
# Fixture: patch DB_PATH and return an initialised in-memory connection
# ---------------------------------------------------------------------------

@pytest.fixture()
def mem_db(tmp_path, monkeypatch):
    """Redirect DB_PATH to a temporary file, call init_db(), and return a
    live sqlite3.Connection to that temporary database."""
    tmp_file = str(tmp_path / "test_bienestar.db")
    monkeypatch.setattr(db_module, "DB_PATH", tmp_file)
    db_module.init_db()
    conn = sqlite3.connect(tmp_file)
    conn.row_factory = sqlite3.Row
    yield conn
    conn.close()


# ---------------------------------------------------------------------------
# 1. All six tables are created
# ---------------------------------------------------------------------------

def test_init_db_creates_all_six_tables(mem_db):
    rows = mem_db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    table_names = {row["name"] for row in rows}
    expected = {
        "usuarios",
        "dimensiones",
        "coordinaciones",
        "programas",
        "actividades",
        "cobertura_actividad",
    }
    assert expected.issubset(table_names), (
        f"Missing tables: {expected - table_names}"
    )


# ---------------------------------------------------------------------------
# 2. actividades has generated columns anio_calculado and trimestre_calculado
# ---------------------------------------------------------------------------

def test_actividades_has_generated_columns(mem_db):
    # PRAGMA table_info omits STORED generated columns in modern SQLite;
    # table_xinfo includes them (hidden=3 means stored-generated).
    rows = mem_db.execute("PRAGMA table_xinfo(actividades)").fetchall()
    col_names = {row["name"] for row in rows}
    assert "anio_calculado" in col_names
    assert "trimestre_calculado" in col_names


# ---------------------------------------------------------------------------
# 3. cobertura_actividad has generated column total_beneficiarios
# ---------------------------------------------------------------------------

def test_cobertura_has_total_beneficiarios_generated(mem_db):
    rows = mem_db.execute("PRAGMA table_xinfo(cobertura_actividad)").fetchall()
    col_names = {row["name"] for row in rows}
    assert "total_beneficiarios" in col_names


# ---------------------------------------------------------------------------
# Helpers shared by tests 4 and 5
# ---------------------------------------------------------------------------

def _insert_dimension_and_coordinacion(conn):
    conn.execute(
        "INSERT INTO dimensiones (nombre) VALUES ('Salud')"
    )
    conn.execute(
        "INSERT INTO coordinaciones (nombre) VALUES ('Coord General')"
    )
    conn.commit()
    dim_id = conn.execute(
        "SELECT id FROM dimensiones WHERE nombre='Salud'"
    ).fetchone()["id"]
    coord_id = conn.execute(
        "SELECT id FROM coordinaciones WHERE nombre='Coord General'"
    ).fetchone()["id"]
    return dim_id, coord_id


def _insert_actividad(conn, fecha, dim_id, coord_id):
    conn.execute(
        """INSERT INTO actividades
               (nombre, objetivo, id_dimension, fecha_ejecucion,
                lugar, presupuesto, id_coordinacion, tipo)
           VALUES (?, 'objetivo', ?, ?, 'sala', 0.0, ?, 'taller')""",
        (f"act_{fecha}", dim_id, fecha, coord_id),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# 4. trimestre_calculado values for each quarter + anio_calculado
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("fecha, expected_trimestre", [
    ("2026-02-01", "T1"),
    ("2026-05-15", "T2"),
    ("2026-08-20", "T3"),
    ("2026-11-10", "T4"),
])
def test_trimestre_calculado_values(mem_db, fecha, expected_trimestre):
    dim_id, coord_id = _insert_dimension_and_coordinacion(mem_db)
    _insert_actividad(mem_db, fecha, dim_id, coord_id)
    row = mem_db.execute(
        "SELECT anio_calculado, trimestre_calculado FROM actividades "
        "WHERE fecha_ejecucion = ?",
        (fecha,),
    ).fetchone()
    assert row is not None, f"No row found for fecha_ejecucion={fecha}"
    assert row["trimestre_calculado"] == expected_trimestre, (
        f"{fecha}: expected {expected_trimestre}, got {row['trimestre_calculado']}"
    )
    assert row["anio_calculado"] == 2026, (
        f"{fecha}: expected anio_calculado=2026, got {row['anio_calculado']}"
    )


# ---------------------------------------------------------------------------
# 5. total_beneficiarios is sum of the three aprendices columns
# ---------------------------------------------------------------------------

def test_total_beneficiarios_generated(mem_db):
    dim_id, coord_id = _insert_dimension_and_coordinacion(mem_db)
    _insert_actividad(mem_db, "2026-03-01", dim_id, coord_id)
    act_id = mem_db.execute(
        "SELECT id FROM actividades WHERE fecha_ejecucion='2026-03-01'"
    ).fetchone()["id"]

    # Insert a programa so the FK is satisfied
    mem_db.execute(
        "INSERT INTO programas (nombre, codigo_ficha) VALUES ('Prog A', 'P001')"
    )
    mem_db.commit()
    prog_id = mem_db.execute(
        "SELECT id FROM programas WHERE codigo_ficha='P001'"
    ).fetchone()["id"]

    mem_db.execute(
        """INSERT INTO cobertura_actividad
               (id_actividad, id_programa,
                aprendices_masculinos, aprendices_femeninos, aprendices_no_binarios)
           VALUES (?, ?, 5, 3, 2)""",
        (act_id, prog_id),
    )
    mem_db.commit()

    row = mem_db.execute(
        "SELECT total_beneficiarios FROM cobertura_actividad WHERE id_actividad=?",
        (act_id,),
    ).fetchone()
    assert row["total_beneficiarios"] == 10


# ---------------------------------------------------------------------------
# 6. Foreign-key enforcement on actividades
# ---------------------------------------------------------------------------

def test_foreign_key_enforcement(mem_db):
    mem_db.execute("PRAGMA foreign_keys = ON")
    with pytest.raises(sqlite3.IntegrityError):
        mem_db.execute(
            """INSERT INTO actividades
                   (nombre, objetivo, id_dimension, fecha_ejecucion,
                    lugar, presupuesto, id_coordinacion, tipo)
               VALUES ('x', 'y', 9999, '2026-01-01', 'sala', 0.0, 9999, 'taller')"""
        )
        mem_db.commit()


# ---------------------------------------------------------------------------
# 7. CHECK constraint rejects negative aprendices
# ---------------------------------------------------------------------------

def test_check_constraint_negative_aprendices(mem_db):
    # We need a valid actividad and programa first
    dim_id, coord_id = _insert_dimension_and_coordinacion(mem_db)
    _insert_actividad(mem_db, "2026-06-01", dim_id, coord_id)
    act_id = mem_db.execute(
        "SELECT id FROM actividades WHERE fecha_ejecucion='2026-06-01'"
    ).fetchone()["id"]

    mem_db.execute(
        "INSERT INTO programas (nombre, codigo_ficha) VALUES ('Prog B', 'P002')"
    )
    mem_db.commit()
    prog_id = mem_db.execute(
        "SELECT id FROM programas WHERE codigo_ficha='P002'"
    ).fetchone()["id"]

    with pytest.raises(sqlite3.IntegrityError):
        mem_db.execute(
            """INSERT INTO cobertura_actividad
                   (id_actividad, id_programa,
                    aprendices_masculinos, aprendices_femeninos, aprendices_no_binarios)
               VALUES (?, ?, -1, 0, 0)""",
            (act_id, prog_id),
        )
        mem_db.commit()
