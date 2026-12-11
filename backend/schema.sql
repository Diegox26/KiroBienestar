-- schema.sql — KiroBienestar database schema (documentation copy)
-- This file is kept in sync with the DDL executed by backend/database.py:init_db().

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
