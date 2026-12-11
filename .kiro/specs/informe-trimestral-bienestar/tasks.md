# Implementation Plan: Sistema de Informes Trimestrales de Bienestar

## Overview

Implementación en seis fases secuenciales: infraestructura de base de datos y proyecto → modelos y CRUD de actividades/cobertura → motor analítico → motor de exportación PDF/Excel → ensamblaje del backend y frontend → verificación de pruebas de aceptación PA-01 a PA-06.

## Tasks

- [ ] 1. Configuración inicial del proyecto y persistencia
  - [ ] 1.1 Crear estructura de carpetas `backend/`, `backend/models/`, `backend/routers/`, `backend/services/`, `backend/templates/`, `frontend/`, `frontend/css/`, `frontend/js/`
    _Requirements: 1.1_
  - [ ] 1.2 Crear `backend/requirements.txt` con dependencias: `fastapi`, `uvicorn[standard]`, `pydantic`, `weasyprint`, `openpyxl`, `pytest`, `httpx`, `pytest-mock`
    _Requirements: 1.1, 3.1, 3.2_
  - [ ] 1.3 Implementar `backend/database.py`: función `get_db()` que abre conexión SQLite a `bienestar.db`, ejecuta `PRAGMA foreign_keys = ON` y `PRAGMA journal_mode = WAL`, y expone `init_db()` que crea todas las tablas con el DDL completo (6 tablas + índices)
    _Requirements: 1.1, 2.1_
  - [ ] 1.4 Validar con pytest que `init_db()` crea las 6 tablas, que las columnas `anio_calculado` y `trimestre_calculado` existen en `actividades`, y que `total_beneficiarios` existe en `cobertura_actividad`
    _Requirements: 1.1, 1.2, 2.2_
  - [ ] 1.5 Implementar `backend/seed.py`: insertar al menos 3 dimensiones, 2 coordinaciones, 3 programas y 1 usuario por rol; script ejecutable con `python seed.py`
    _Requirements: 6.1, 6.2, 6.3_

- [ ] 2. Modelos Pydantic y servicios CRUD de actividades y cobertura
  - [ ] 2.1 Implementar `backend/models/actividad.py`: clases `ActividadCreate` y `ActividadResponse` con todos los campos según el contrato de API; usar `date` para `fecha_ejecucion`
    _Requirements: 1.1, 1.6_
  - [ ] 2.2 Implementar `backend/models/cobertura.py`: clases `CoberturaCreate` y `CoberturaResponse`
    _Requirements: 2.1, 2.4_
  - [ ] 2.3 Implementar `backend/services/actividades.py` — `ActividadesService`:
    - `create_actividad`: validar existencia de `id_dimension` e `id_coordinacion`; insertar en DB; retornar `ActividadResponse` con campos GENERATED leídos post-insert
    - `list_actividades`: consulta paginada ordenada por `fecha_ejecucion DESC`
    - `get_actividad`: retorna actividad + cobertura; lanza 404 si no existe
    - `create_cobertura`: validar que `total = m + f + nb > 0` antes de INSERT; validar FK de `id_programa`
    - `list_cobertura`: lanza 404 si actividad no existe
    _Requirements: 1.1, 1.6, 1.7, 1.8, 1.9, 1.10, 2.1, 2.3, 2.4, 2.5, 2.6, 2.7_
  - [ ] 2.4 Implementar `backend/routers/actividades.py` y `backend/routers/cobertura.py`: montar los 5 endpoints de actividades y 2 de cobertura; inyectar `ActividadesService`
    _Requirements: 1.1, 1.8, 1.9, 2.1, 2.7_
  - [ ] 2.5 Implementar `backend/routers/catalogos.py`: tres endpoints `GET /api/v1/catalogos/dimensiones`, `/coordinaciones`, `/programas`; retornar `[]` si tabla vacía
    _Requirements: 6.1, 6.2, 6.3, 6.5_
  - [ ] 2.6 Escribir tests de integración (pytest + TestClient con SQLite in-memory) para:
    - POST actividad con campos válidos → 201 + `trimestre_calculado` correcto (cubrir T1, T2, T3, T4)
    - POST actividad con campo faltante → 422
    - POST actividad con `id_dimension` inexistente → 404
    - POST cobertura con `total = 0` → 422
    - POST cobertura con valores negativos → 422
    - GET catálogos vacíos → 200 con `[]`
    _Requirements: 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 2.3, 2.4, 2.5, 6.5_

- [ ] 3. Motor analítico — AnalyticsService y endpoints de indicadores/dashboard
  - [ ] 3.1 Implementar `backend/models/analytics.py`: modelos Pydantic `DashboardResponse`, `IndicadoresResponse`, `IndicadoresFiltros`
    _Requirements: 4.1, 5.1_
  - [ ] 3.2 Implementar `backend/services/analytics.py` — `AnalyticsService`:
    - `get_dashboard(db, anio=None)`: consultas SQL de agregación para KPIs, agrupación por dimensión, evolución por trimestre, ranking top 5
    - `get_indicadores(db, filtros)`: construcción dinámica de WHERE con los filtros opcionales `anio`, `trimestre`, `dimension`, `coordinacion`
    _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 5.1, 5.2, 5.3, 5.4_
  - [ ] 3.3 Implementar `backend/routers/analytics.py`: endpoints `GET /api/v1/analytics/dashboard` y `GET /api/v1/analytics/indicadores`
    _Requirements: 4.1, 5.1_
  - [ ] 3.4 Escribir tests de integración para:
    - Dashboard sin datos → estructura válida con ceros y listas vacías
    - Dashboard con datos → KPIs, arrays por dimensión/trimestre y ranking presentes
    - Indicadores con filtros combinados → solo datos del período/dimensión solicitados
    - Indicadores con filtro de entidad inexistente → 200 con ceros
    _Requirements: 4.5, 4.6, 5.5_

- [ ] 4. Motor de exportación — PDF y Excel
  - [ ] 4.1 Crear `backend/templates/reporte_trimestral.html`: plantilla HTML con tabla de actividades, cobertura por ficha, totales por actividad y consolidado general; diseño limpio imprimible
    _Requirements: 3.3_
  - [ ] 4.2 Implementar `backend/services/reports.py` — `ReportGeneratorService`:
    - `export_pdf(db, anio, trimestre) → bytes`: consultar datos de DB, renderizar plantilla HTML con los datos, convertir a PDF con WeasyPrint
    - `export_excel(db, anio, trimestre) → bytes`: construir workbook OpenPyXL con una hoja por sección (actividades, cobertura, consolidado), retornar bytes del archivo
    - Ambos métodos lanzan 404 si no hay datos para el período
    _Requirements: 3.1, 3.2, 3.3, 3.4, 3.7_
  - [ ] 4.3 Implementar `backend/models/reporte.py`: modelo `ExportRequest` con validaciones `anio ∈ [2000,2099]` y `trimestre ∈ Literal["T1","T2","T3","T4"]` y `formato ∈ Literal["pdf","excel"]`
    _Requirements: 3.5, 3.6_
  - [ ] 4.4 Implementar `backend/routers/reportes.py`: endpoint `POST /api/v1/reportes/exportar` usando `StreamingResponse` con Content-Type y Content-Disposition correctos
    _Requirements: 3.1, 3.2_
  - [ ] 4.5 Escribir tests de exportación:
    - POST exportar PDF con datos → response 200, Content-Type `application/pdf`, bytes no vacíos
    - POST exportar Excel con datos → response 200, Content-Type correcto, archivo `.xlsx` abre sin errores con OpenPyXL
    - POST exportar sin datos → 404
    - POST exportar formato inválido → 422
    - POST exportar `anio` fuera de rango → 422
    _Requirements: 3.1, 3.2, 3.4, 3.5, 3.6_

- [ ] 5. Ensamblaje del backend y vistas HTML/Bootstrap/JS
  - [ ] 5.1 Implementar `backend/main.py`: crear app FastAPI, configurar `CORSMiddleware` para `localhost`, registrar los 5 routers (`catalogos`, `actividades`, `cobertura`, `analytics`, `reportes`), llamar `init_db()` en startup
    _Requirements: 1.1_
  - [ ] 5.2 Implementar `frontend/js/api.js`: función `apiFetch(path, options)` con manejo de errores HTTP (lanza Error con mensaje del body)
    _Requirements: 5.6_
  - [ ] 5.3 Implementar `frontend/index.html` + `frontend/js/dashboard.js`:
    - Spinner en cada tarjeta KPI y canvas al iniciar
    - Fetch a `GET /api/v1/analytics/dashboard`
    - Renderizar 4 tarjetas KPI con valores del backend
    - Renderizar gráfico de barras Chart.js (beneficiarios por dimensión)
    - Renderizar gráfico de líneas Chart.js (actividades y beneficiarios por trimestre)
    - Renderizar tabla ranking top 5
    - Estado vacío: ocultar canvas, mostrar alerta "Sin datos disponibles"
    - Estado error: mostrar alerta sin exponer detalle técnico
    - Selector de año que actualiza el dashboard sin recarga
    _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8_
  - [ ] 5.4 Implementar `frontend/actividades.html` + `frontend/js/actividades.js`:
    - Poblar selectores de dimensión y coordinación desde `GET /api/v1/catalogos/*`
    - Formulario de registro con validación HTML5
    - POST a `/api/v1/actividades` y mostrar confirmación o error
    - Tabla listado de actividades paginada
    _Requirements: 1.1, 1.6, 1.8, 6.1, 6.2_
  - [ ] 5.5 Implementar `frontend/cobertura.html` + `frontend/js/cobertura.js`:
    - Selector de actividad (cargado desde API)
    - Poblar selector de programas desde `GET /api/v1/catalogos/programas`
    - POST a `/api/v1/actividades/{id}/cobertura` y mostrar confirmación o error
    _Requirements: 2.1, 2.3, 2.4, 6.3_
  - [ ] 5.6 Implementar `frontend/indicadores.html` + `frontend/js/indicadores.js`:
    - Formulario de filtros (año, trimestre, dimensión, coordinación) poblados desde catálogos
    - Fetch dinámico a `GET /api/v1/analytics/indicadores` con params
    - Tabla de resultados con desglose por dimensión y coordinación
    _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_
  - [ ] 5.7 Implementar `frontend/reportes.html` + `frontend/js/reportes.js`:
    - Formulario con selectores de año, trimestre y formato
    - POST a `/api/v1/reportes/exportar` y forzar descarga del archivo con `URL.createObjectURL`
    - Manejo de errores 404 y 422 con mensajes amigables
    _Requirements: 3.1, 3.2, 3.4, 3.5, 3.6_
  - [ ] 5.8 Implementar `frontend/css/styles.css`: overrides Bootstrap 5 para tarjetas KPI, spinner, alertas de estado vacío/error
    _Requirements: 5.5, 5.6, 5.8_

- [ ] 6. Verificación de pruebas de aceptación (PA-01 a PA-06)
  - [ ] 6.1 Implementar fixture de datos semilla compartida para todos los tests PA (dimensiones, coordinaciones, programas, actividades en T1, T2, T3, T4 de 2026, coberturas con distintas combinaciones de género)
    _Requirements: 1.1, 2.1_
  - [ ] 6.2 PA-01 — Test: registrar actividad con `fecha_ejecucion = "2026-05-15"` → validar `trimestre_calculado = "T2"`, `anio_calculado = 2026`, HTTP 201
    _Requirements: 1.1, 1.3_
  - [ ] 6.3 PA-02 — Test: cobertura válida (m=5, f=3, nb=0) → HTTP 201, `total_beneficiarios = 8`; cobertura inválida (m=0, f=0, nb=0) → HTTP 422
    _Requirements: 2.1, 2.2, 2.3_
  - [ ] 6.4 PA-03 — Test: exportar PDF para T2-2026 con datos existentes → HTTP 200, Content-Type `application/pdf`, bytes contienen valor del total de beneficiarios
    _Requirements: 3.1, 3.3, 3.7_
  - [ ] 6.5 PA-04 — Test: exportar Excel para T2-2026 → HTTP 200, Content-Type correcto, abrir con OpenPyXL y verificar que los totales de celda coincidan con los de la DB
    _Requirements: 3.2, 3.3, 3.7_
  - [ ] 6.6 PA-05 — Test unitario de `AnalyticsService.get_dashboard` con DB vacía → estructura de respuesta válida, `total_actividades = 0`, listas vacías
    _Requirements: 5.5_
  - [ ] 6.7 PA-06 — Test: `GET /api/v1/analytics/indicadores?anio=2026&trimestre=T2&dimension=1` → solo datos T2-2026-dimensión1; comparar contra consulta directa a DB
    _Requirements: 4.5_

## Notes

- Las tareas 1.x deben completarse antes de cualquier tarea 2.x; la base de datos debe existir antes de implementar servicios.
- Las subtareas de testing (2.6, 3.4, 4.5, 6.x) se pueden correr en paralelo con las subtareas de implementación de la siguiente fase una vez que sus dependencias estén listas.
- Para ejecutar el backend: `uvicorn backend.main:app --reload` desde la raíz del proyecto.
- Para ejecutar los tests: `pytest backend/tests/ -v` desde la raíz del proyecto.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3"] },
    { "id": 2, "tasks": ["1.4", "1.5"] },
    { "id": 3, "tasks": ["2.1", "2.2"] },
    { "id": 4, "tasks": ["2.3"] },
    { "id": 5, "tasks": ["2.4", "2.5", "3.1"] },
    { "id": 6, "tasks": ["2.6", "3.2", "4.3"] },
    { "id": 7, "tasks": ["3.3", "4.1", "4.2"] },
    { "id": 8, "tasks": ["3.4", "4.4", "5.1"] },
    { "id": 9, "tasks": ["4.5", "5.2"] },
    { "id": 10, "tasks": ["5.3", "5.4", "5.5", "5.6", "5.7", "5.8"] },
    { "id": 11, "tasks": ["6.1"] },
    { "id": 12, "tasks": ["6.2", "6.3", "6.4", "6.5", "6.6", "6.7"] }
  ]
}
```
