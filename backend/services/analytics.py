import sqlite3
from typing import Optional
from backend.models.analytics import (
    DashboardResponse, KPIs, BeneficiariosPorDimension,
    ActividadesPorTrimestre, RankingActividad,
    IndicadoresResponse, IndicadoresFiltros, FiltrosAplicados, DesgloseItem
)


class AnalyticsService:

    def get_dashboard(
        self, db: sqlite3.Connection, anio: Optional[int] = None
    ) -> DashboardResponse:
        db.row_factory = sqlite3.Row
        where = "WHERE a.anio_calculado = ?" if anio is not None else ""
        params = [anio] if anio is not None else []

        # Query 1 — KPIs
        kpi_row = db.execute(
            f"""
            SELECT
                COUNT(DISTINCT a.id)                    AS total_actividades,
                COALESCE(SUM(c.total_beneficiarios), 0) AS total_beneficiarios,
                COUNT(DISTINCT a.id_dimension)          AS dimensiones_activas,
                COUNT(DISTINCT a.id_coordinacion)       AS coordinaciones_activas
            FROM actividades a
            LEFT JOIN cobertura_actividad c ON c.id_actividad = a.id
            {where}
            """,
            params,
        ).fetchone()

        kpis = KPIs(
            total_actividades=kpi_row["total_actividades"] or 0,
            total_beneficiarios=kpi_row["total_beneficiarios"] or 0,
            dimensiones_activas=kpi_row["dimensiones_activas"] or 0,
            coordinaciones_activas=kpi_row["coordinaciones_activas"] or 0,
        )

        # Query 2 — Por dimensión
        dim_rows = db.execute(
            f"""
            SELECT d.nombre AS dimension,
                   COALESCE(SUM(c.total_beneficiarios), 0) AS total_beneficiarios
            FROM actividades a
            JOIN dimensiones d ON d.id = a.id_dimension
            LEFT JOIN cobertura_actividad c ON c.id_actividad = a.id
            {where}
            GROUP BY d.id, d.nombre
            ORDER BY total_beneficiarios DESC
            """,
            params,
        ).fetchall()

        por_dimension = [
            BeneficiariosPorDimension(
                dimension=row["dimension"],
                total_beneficiarios=row["total_beneficiarios"],
            )
            for row in dim_rows
        ]

        # Query 3 — Por trimestre
        trim_rows = db.execute(
            f"""
            SELECT a.trimestre_calculado AS trimestre,
                   COUNT(DISTINCT a.id) AS actividades,
                   COALESCE(SUM(c.total_beneficiarios), 0) AS beneficiarios
            FROM actividades a
            LEFT JOIN cobertura_actividad c ON c.id_actividad = a.id
            {where}
            GROUP BY a.trimestre_calculado
            ORDER BY a.trimestre_calculado
            """,
            params,
        ).fetchall()

        por_trimestre = [
            ActividadesPorTrimestre(
                trimestre=row["trimestre"],
                actividades=row["actividades"],
                beneficiarios=row["beneficiarios"],
            )
            for row in trim_rows
        ]

        # Query 4 — Ranking top 5
        rank_rows = db.execute(
            f"""
            SELECT a.id, a.nombre,
                   COALESCE(SUM(c.total_beneficiarios), 0) AS total_beneficiarios
            FROM actividades a
            LEFT JOIN cobertura_actividad c ON c.id_actividad = a.id
            {where}
            GROUP BY a.id, a.nombre
            ORDER BY total_beneficiarios DESC
            LIMIT 5
            """,
            params,
        ).fetchall()

        ranking_actividades = [
            RankingActividad(
                id=row["id"],
                nombre=row["nombre"],
                total_beneficiarios=row["total_beneficiarios"],
            )
            for row in rank_rows
        ]

        return DashboardResponse(
            kpis=kpis,
            por_dimension=por_dimension,
            por_trimestre=por_trimestre,
            ranking_actividades=ranking_actividades,
        )

    def get_indicadores(
        self, db: sqlite3.Connection, filtros: IndicadoresFiltros
    ) -> IndicadoresResponse:
        db.row_factory = sqlite3.Row

        conditions = []
        params: list = []

        if filtros.anio:
            conditions.append("a.anio_calculado = ?")
            params.append(filtros.anio)
        if filtros.trimestre:
            conditions.append("a.trimestre_calculado = ?")
            params.append(filtros.trimestre)
        if filtros.dimension:
            conditions.append("a.id_dimension = ?")
            params.append(filtros.dimension)
        if filtros.coordinacion:
            conditions.append("a.id_coordinacion = ?")
            params.append(filtros.coordinacion)

        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

        # Main aggregation
        agg_row = db.execute(
            f"""
            SELECT COUNT(DISTINCT a.id)                    AS total_actividades,
                   COALESCE(SUM(c.total_beneficiarios), 0) AS total_beneficiarios
            FROM actividades a
            LEFT JOIN cobertura_actividad c ON c.id_actividad = a.id
            {where_clause}
            """,
            params,
        ).fetchone()

        total_actividades = agg_row["total_actividades"] or 0
        total_beneficiarios = agg_row["total_beneficiarios"] or 0

        # Por dimensión breakdown
        dim_rows = db.execute(
            f"""
            SELECT d.id, d.nombre,
                   COUNT(DISTINCT a.id)                    AS actividades,
                   COALESCE(SUM(c.total_beneficiarios), 0) AS beneficiarios
            FROM actividades a
            JOIN dimensiones d ON d.id = a.id_dimension
            LEFT JOIN cobertura_actividad c ON c.id_actividad = a.id
            {where_clause}
            GROUP BY d.id, d.nombre
            ORDER BY actividades DESC
            """,
            params,
        ).fetchall()

        por_dimension = [
            DesgloseItem(
                id=row["id"],
                nombre=row["nombre"],
                actividades=row["actividades"],
                beneficiarios=row["beneficiarios"],
            )
            for row in dim_rows
        ]

        # Por coordinación breakdown
        coord_rows = db.execute(
            f"""
            SELECT co.id, co.nombre,
                   COUNT(DISTINCT a.id)                    AS actividades,
                   COALESCE(SUM(c.total_beneficiarios), 0) AS beneficiarios
            FROM actividades a
            JOIN coordinaciones co ON co.id = a.id_coordinacion
            LEFT JOIN cobertura_actividad c ON c.id_actividad = a.id
            {where_clause}
            GROUP BY co.id, co.nombre
            ORDER BY actividades DESC
            """,
            params,
        ).fetchall()

        por_coordinacion = [
            DesgloseItem(
                id=row["id"],
                nombre=row["nombre"],
                actividades=row["actividades"],
                beneficiarios=row["beneficiarios"],
            )
            for row in coord_rows
        ]

        return IndicadoresResponse(
            filtros_aplicados=FiltrosAplicados(**filtros.model_dump()),
            total_actividades=total_actividades,
            total_beneficiarios=total_beneficiarios,
            por_dimension=por_dimension,
            por_coordinacion=por_coordinacion,
        )


analytics_service = AnalyticsService()
