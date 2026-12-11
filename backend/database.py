"""
database.py — SQLite connection management and schema initialisation.

Exports:
    DB_PATH  – pathlib.Path to bienestar.db at the project root
    get_db   – FastAPI dependency (generator) that yields a sqlite3.Connection
    init_db  – creates all tables and indexes using CREATE … IF NOT EXISTS
"""

import sqlite3
from pathlib import Path
from typing import Generator

# One level above backend/ → project root
DB_PATH: Path = Path(__file__).parent.parent / "bienestar.db"

_DDL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS usuarios (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL,
    email           TEXT    NOT NULL UNIQUE,
    rol             TEXT    NOT NULL CHECK (rol IN ('profesional', 'coordinador', 'directivo')),
    creado_en       TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS dimensiones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL UNIQUE,
    descripcion     TEXT
);

CREATE TABLE IF NOT EXISTS coordinaciones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL UNIQUE,
    responsable     TEXT
);

CREATE TABLE IF NOT EXISTS programas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL,
    codigo_ficha    TEXT    NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS actividades (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre               TEXT    NOT NULL,
    objetivo             TEXT    NOT NULL,
    id_dimension         INTEGER NOT NULL REFERENCES dimensiones(id) ON DELETE RESTRICT,
    fecha_ejecucion      TEXT    NOT NULL,
    lugar                TEXT    NOT NULL,
    presupuesto          REAL    NOT NULL DEFAULT 0.0 CHECK (presupuesto >= 0),
    id_coordinacion      INTEGER NOT NULL REFERENCES coordinaciones(id) ON DELETE RESTRICT,
    tipo                 TEXT    NOT NULL,
    descripcion          TEXT,
    anio_calculado       INTEGER GENERATED ALWAYS AS (CAST(substr(fecha_ejecucion, 1, 4) AS INTEGER)) STORED,
    trimestre_calculado  TEXT    GENERATED ALWAYS AS (
                             CASE
                                 WHEN CAST(substr(fecha_ejecucion, 6, 2) AS INTEGER) BETWEEN 1  AND 3  THEN 'T1'
                                 WHEN CAST(substr(fecha_ejecucion, 6, 2) AS INTEGER) BETWEEN 4  AND 6  THEN 'T2'
                                 WHEN CAST(substr(fecha_ejecucion, 6, 2) AS INTEGER) BETWEEN 7  AND 9  THEN 'T3'
                                 WHEN CAST(substr(fecha_ejecucion, 6, 2) AS INTEGER) BETWEEN 10 AND 12 THEN 'T4'
                             END
                         ) STORED,
    creado_en            TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cobertura_actividad (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    id_actividad            INTEGER NOT NULL REFERENCES actividades(id) ON DELETE CASCADE,
    id_programa             INTEGER NOT NULL REFERENCES programas(id)  ON DELETE RESTRICT,
    aprendices_masculinos   INTEGER NOT NULL DEFAULT 0 CHECK (aprendices_masculinos   >= 0),
    aprendices_femeninos    INTEGER NOT NULL DEFAULT 0 CHECK (aprendices_femeninos    >= 0),
    aprendices_no_binarios  INTEGER NOT NULL DEFAULT 0 CHECK (aprendices_no_binarios  >= 0),
    total_beneficiarios     INTEGER GENERATED ALWAYS AS (
                                aprendices_masculinos + aprendices_femeninos + aprendices_no_binarios
                            ) STORED,
    creado_en               TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (id_actividad, id_programa)
);

CREATE INDEX IF NOT EXISTS idx_actividades_anio_trimestre
    ON actividades (anio_calculado, trimestre_calculado);

CREATE INDEX IF NOT EXISTS idx_actividades_dimension
    ON actividades (id_dimension);

CREATE INDEX IF NOT EXISTS idx_actividades_coordinacion
    ON actividades (id_coordinacion);

CREATE INDEX IF NOT EXISTS idx_cobertura_actividad
    ON cobertura_actividad (id_actividad);
"""


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """FastAPI dependency. Yields a configured sqlite3.Connection and closes it
    in the finally block so the connection is released even on exceptions."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create all tables and indexes.  Safe to call multiple times thanks to
    CREATE … IF NOT EXISTS guards.  Called once at application startup."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(_DDL)
        conn.commit()
    finally:
        conn.close()
