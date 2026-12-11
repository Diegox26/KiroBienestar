"""
seed.py — Populate bienestar.db with initial reference and sample data.

Safe to run multiple times: every INSERT uses INSERT OR IGNORE so existing
rows are left untouched.

Usage:
    python -m backend.seed          # from project root
    python backend/seed.py          # from project root
"""

import sqlite3

from backend.database import DB_PATH, init_db


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

DIMENSIONES = [
    (1, "Salud",          "Actividades de promoción de la salud y prevención de enfermedades"),
    (2, "Cultura",        "Actividades culturales y artísticas"),
    (3, "Deporte",        "Actividades deportivas y recreativas"),
    (4, "Socioeconómica", "Apoyo socioeconómico a aprendices"),
    (5, "Medio Ambiente", "Conciencia y cuidado del medio ambiente"),
]

COORDINACIONES = [
    (1, "Coordinación Académica",      "Ana Martínez"),
    (2, "Coordinación de Bienestar",   "Carlos Rodríguez"),
    (3, "Coordinación Administrativa", "Laura Gómez"),
]

PROGRAMAS = [
    (1, "Tecnología en Desarrollo de Software", "2978631"),
    (2, "Administración de Empresas",           "2756890"),
    (3, "Contabilidad y Finanzas",              "2834512"),
    (4, "Diseño Gráfico",                       "2901234"),
    (5, "Gestión Logística",                    "2645789"),
]

USUARIOS = [
    (1, "María Torres",     "maria.torres@sena.edu.co",     "profesional"),
    (2, "Pedro Vargas",     "pedro.vargas@sena.edu.co",     "coordinador"),
    (3, "Lucía Hernández",  "lucia.hernandez@sena.edu.co",  "directivo"),
]

ACTIVIDADES = [
    # (id, nombre, objetivo, id_dimension, fecha_ejecucion, lugar, presupuesto, id_coordinacion, tipo)
    (1, "Jornada de Salud Preventiva",  "Promover chequeos médicos",          1, "2026-02-15", "Auditorio Principal",    450000, 2, "Jornada"),
    (2, "Torneo de Fútbol Sala",        "Fomentar la actividad física",        3, "2026-03-10", "Polideportivo",          200000, 2, "Torneo"),
    (3, "Muestra Cultural SENA",        "Expresión artística de aprendices",   2, "2026-05-20", "Plaza Principal",        800000, 1, "Muestra"),
    (4, "Jornada de Salud Mental",      "Promover el autocuidado emocional",   1, "2026-06-08", "Sala de Conferencias",   350000, 2, "Taller"),
    (5, "Campaña Ambiental",            "Concientizar sobre reciclaje",        5, "2026-08-12", "Zonas Verdes",           150000, 3, "Campaña"),
    (6, "Apoyo Socioeconómico Q4",      "Gestionar subsidios de transporte",   4, "2026-10-25", "Oficina de Bienestar", 1200000, 2, "Gestión"),
]

COBERTURA = [
    # (id_actividad, id_programa, masculinos, femeninos, no_binarios)
    (1, 1, 25, 18, 2),
    (1, 2, 10, 22, 1),
    (2, 3, 30, 15, 0),
    (3, 1, 20, 25, 3),
    (3, 4, 12, 28, 1),
    (4, 2, 15, 20, 2),
    (5, 5, 18, 12, 1),
    (6, 3, 22, 18, 0),
]


# ---------------------------------------------------------------------------
# Seed logic
# ---------------------------------------------------------------------------

def run_seed(db: sqlite3.Connection) -> None:
    """Insert reference and sample data into the database using an existing
    connection.  Every INSERT uses INSERT OR IGNORE so the function is safe
    to call multiple times without duplicating rows."""

    # -- dimensiones -----------------------------------------------------------
    db.executemany(
        "INSERT OR IGNORE INTO dimensiones (id, nombre, descripcion) VALUES (?, ?, ?)",
        DIMENSIONES,
    )

    # -- coordinaciones --------------------------------------------------------
    db.executemany(
        "INSERT OR IGNORE INTO coordinaciones (id, nombre, responsable) VALUES (?, ?, ?)",
        COORDINACIONES,
    )

    # -- programas -------------------------------------------------------------
    db.executemany(
        "INSERT OR IGNORE INTO programas (id, nombre, codigo_ficha) VALUES (?, ?, ?)",
        PROGRAMAS,
    )

    # -- usuarios --------------------------------------------------------------
    db.executemany(
        "INSERT OR IGNORE INTO usuarios (id, nombre, email, rol) VALUES (?, ?, ?, ?)",
        USUARIOS,
    )

    # -- actividades -----------------------------------------------------------
    # anio_calculado and trimestre_calculado are GENERATED columns; omit them.
    db.executemany(
        """INSERT OR IGNORE INTO actividades
           (id, nombre, objetivo, id_dimension, fecha_ejecucion,
            lugar, presupuesto, id_coordinacion, tipo)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        ACTIVIDADES,
    )

    # -- cobertura_actividad ---------------------------------------------------
    # total_beneficiarios is GENERATED; omit it.
    db.executemany(
        """INSERT OR IGNORE INTO cobertura_actividad
           (id_actividad, id_programa,
            aprendices_masculinos, aprendices_femeninos, aprendices_no_binarios)
           VALUES (?, ?, ?, ?, ?)""",
        COBERTURA,
    )

    db.commit()
    print("Seed completed successfully.\n")


def seed() -> None:
    """Standalone seed: initialises the DB, opens its own connection, calls
    run_seed, then prints a row-count summary."""
    # 1. Ensure all tables exist before inserting any data.
    init_db()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        run_seed(conn)
    finally:
        conn.close()

    # -- Summary ---------------------------------------------------------------
    conn = sqlite3.connect(DB_PATH)
    try:
        tables = [
            "dimensiones",
            "coordinaciones",
            "programas",
            "usuarios",
            "actividades",
            "cobertura_actividad",
        ]
        print(f"{'Table':<25} {'Rows':>6}")
        print("-" * 33)
        for table in tables:
            (count,) = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
            print(f"{table:<25} {count:>6}")
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    seed()
