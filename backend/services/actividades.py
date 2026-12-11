import sqlite3

from fastapi import HTTPException

from backend.models.actividad import ActividadCreate, ActividadResponse
from backend.models.cobertura import CoberturaCreate, CoberturaResponse


class ActividadesService:

    # ------------------------------------------------------------------
    # Actividades
    # ------------------------------------------------------------------

    def create_actividad(
        self, db: sqlite3.Connection, payload: ActividadCreate
    ) -> ActividadResponse:
        # 1. Validate dimension
        row = db.execute(
            "SELECT id FROM dimensiones WHERE id = ?", (payload.id_dimension,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Dimensión con id={payload.id_dimension} no encontrada",
            )

        # 2. Validate coordinacion
        row = db.execute(
            "SELECT id FROM coordinaciones WHERE id = ?", (payload.id_coordinacion,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Coordinación con id={payload.id_coordinacion} no encontrada",
            )

        # 3. Insert actividad
        cursor = db.execute(
            """
            INSERT INTO actividades
                (nombre, objetivo, id_dimension, fecha_ejecucion, lugar,
                 presupuesto, id_coordinacion, tipo, descripcion)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.nombre,
                payload.objetivo,
                payload.id_dimension,
                payload.fecha_ejecucion.isoformat(),
                payload.lugar,
                payload.presupuesto,
                payload.id_coordinacion,
                payload.tipo,
                payload.descripcion,
            ),
        )
        db.commit()

        # 4. Retrieve the new row (including generated columns)
        row = db.execute(
            "SELECT * FROM actividades WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()

        # 5. Return response with no cobertura
        return ActividadResponse.model_validate({**dict(row), "cobertura": None})

    def list_actividades(
        self, db: sqlite3.Connection, skip: int = 0, limit: int = 20
    ) -> list[ActividadResponse]:
        rows = db.execute(
            "SELECT * FROM actividades ORDER BY fecha_ejecucion DESC LIMIT ? OFFSET ?",
            (limit, skip),
        ).fetchall()
        return [
            ActividadResponse.model_validate({**dict(r), "cobertura": None})
            for r in rows
        ]

    def get_actividad(
        self, db: sqlite3.Connection, actividad_id: int
    ) -> ActividadResponse:
        # 1. Fetch actividad
        row = db.execute(
            "SELECT * FROM actividades WHERE id = ?", (actividad_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Actividad no encontrada")

        # 2. Fetch related cobertura rows
        cobertura_rows = db.execute(
            "SELECT * FROM cobertura_actividad WHERE id_actividad = ?", (actividad_id,)
        ).fetchall()

        # 3. Build and return response
        cobertura = [CoberturaResponse.model_validate(dict(r)) for r in cobertura_rows]
        return ActividadResponse.model_validate({**dict(row), "cobertura": cobertura})

    # ------------------------------------------------------------------
    # Cobertura
    # ------------------------------------------------------------------

    def create_cobertura(
        self,
        db: sqlite3.Connection,
        id_actividad: int,
        payload: CoberturaCreate,
    ) -> CoberturaResponse:
        # 1. Check actividad exists
        row = db.execute(
            "SELECT id FROM actividades WHERE id = ?", (id_actividad,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Actividad no encontrada")

        # 2. Check programa exists
        row = db.execute(
            "SELECT id FROM programas WHERE id = ?", (payload.id_programa,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Programa no encontrado")

        # 3. Validate total beneficiarios
        total = (
            payload.aprendices_masculinos
            + payload.aprendices_femeninos
            + payload.aprendices_no_binarios
        )
        if total == 0:
            raise HTTPException(
                status_code=422,
                detail="El total de beneficiarios debe ser mayor que cero",
            )

        # 4. Insert cobertura
        try:
            cursor = db.execute(
                """
                INSERT INTO cobertura_actividad
                    (id_actividad, id_programa,
                     aprendices_masculinos, aprendices_femeninos, aprendices_no_binarios)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    id_actividad,
                    payload.id_programa,
                    payload.aprendices_masculinos,
                    payload.aprendices_femeninos,
                    payload.aprendices_no_binarios,
                ),
            )
            db.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=409,
                detail="Ya existe cobertura para este programa en esta actividad",
            )

        # 5. Retrieve new row (including generated total_beneficiarios)
        row = db.execute(
            "SELECT * FROM cobertura_actividad WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()

        return CoberturaResponse.model_validate(dict(row))

    def list_cobertura(
        self, db: sqlite3.Connection, id_actividad: int
    ) -> list[CoberturaResponse]:
        # 1. Check actividad exists
        row = db.execute(
            "SELECT id FROM actividades WHERE id = ?", (id_actividad,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Actividad no encontrada")

        # 2. Fetch and return cobertura rows
        rows = db.execute(
            "SELECT * FROM cobertura_actividad WHERE id_actividad = ?", (id_actividad,)
        ).fetchall()
        return [CoberturaResponse.model_validate(dict(r)) for r in rows]


# Module-level singleton for router imports
actividades_service = ActividadesService()
