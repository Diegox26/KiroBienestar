# Design Document

## Overview

El Sistema Automatizado de Consolidación e Informes Trimestrales de Bienestar al Aprendiz se implementa como un **monolito modular en tres capas** desplegable en un único host. El frontend no realiza cálculos de consolidación ni accede directamente a la base de datos; toda la lógica de negocio reside en el backend FastAPI. SQLite actúa como motor de persistencia embebido con integridad referencial habilitada.

### Decisiones clave de arquitectura

| Decisión | Elección | Razón |
|---|---|---|
| Lenguaje backend | Python 3.11 + FastAPI | Desarrollo rápido, validación Pydantic, generación OpenAPI automática |
| Persistencia | SQLite con columnas `GENERATED ALWAYS AS` | Cero configuración de servidor, cálculos automáticos en DB layer |
| Exportación PDF | WeasyPrint | Renderiza plantillas HTML a PDF, alineado con stack web del equipo |
| Exportación Excel | OpenPyXL | Control fino de celdas y formatos; sin dependencia de Pandas |
| Frontend | HTML5 + Bootstrap 5 + Vanilla JS fetch API | Sin build toolchain; cumple restricción de stack del proyecto |
| Gráficos | Chart.js v4 (CDN) | Integración directa con Canvas, sin frameworks adicionales |
| CORS | FastAPI CORSMiddleware | Permite separar servidor de archivos estáticos del servidor API en desarrollo |

---

## Architecture

```mermaid
graph TD
    Browser["Browser\n(HTML5 / Bootstrap 5 / Chart.js)"]
    StaticServer["Static File Server\n(frontend/)"]
    API["FastAPI Application\n(backend/main.py)"]
    ActSvc["ActividadesService\n(backend/services/actividades.py)"]
    AnlSvc["AnalyticsService\n(backend/services/analytics.py)"]
    RptSvc["ReportGeneratorService\n(backend/services/reports.py)"]
    DB[("SQLite\nbienestar.db")]

    Browser -->|HTTP GET static| StaticServer
    Browser -->|fetch /api/v1/*| API
    API --> ActSvc
    API --> AnlSvc
    API --> RptSvc
    ActSvc --> DB
    AnlSvc --> DB
    RptSvc --> DB
```

---

## Project Structure

```
KiroBienestar/
├── backend/
│   ├── main.py                      # FastAPI app factory, CORS, routers
│   ├── database.py                  # SQLite connection, PRAGMA setup, schema init
│   ├── models/
│   │   ├── actividad.py             # Pydantic request/response models actividades
│   │   ├── cobertura.py             # Pydantic models cobertura
│   │   ├── reporte.py               # Pydantic models exportación
│   │   └── analytics.py             # Pydantic models dashboard e indicadores
│   ├── routers/
│   │   ├── catalogos.py             # GET /api/v1/catalogos/*
│   │   ├── actividades.py           # CRUD /api/v1/actividades
│   │   ├── cobertura.py             # /api/v1/actividades/{id}/cobertura
│   │   ├── analytics.py             # /api/v1/analytics/*
│   │   └── reportes.py              # /api/v1/reportes/exportar
│   ├── services/
│   │   ├── actividades.py           # ActividadesService
│   │   ├── analytics.py             # AnalyticsService
│   │   └── reports.py               # ReportGeneratorService
│   ├── templates/
│   │   └── reporte_trimestral.html  # Plantilla HTML para WeasyPrint
│   ├── seed.py                      # Script de datos semilla
│   └── requirements.txt
├── frontend/
│   ├── index.html                   # Dashboard (vista principal)
│   ├── actividades.html             # Formulario registro actividad
│   ├── cobertura.html               # Formulario registro cobertura
│   ├── indicadores.html             # Vista indicadores directivo
│   ├── reportes.html                # Vista exportación informes
│   ├── css/
│   │   └── styles.css               # Overrides Bootstrap 5
│   └── js/
│       ├── api.js                   # Wrapper fetch centralizado (base URL, errores)
│       ├── dashboard.js             # Lógica dashboard + Chart.js
│       ├── actividades.js           # Lógica formulario actividades
│       ├── cobertura.js             # Lógica formulario cobertura
│       ├── indicadores.js           # Lógica indicadores
│       └── reportes.js              # Lógica exportación
└── bienestar.db                     # Generado en runtime por database.py
```

---

## Database Schema (DDL)

```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- Tabla 1: Usuarios del sistema
CREATE TABLE IF NOT EXISTS usuarios (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL,
    email           TEXT    NOT NULL UNIQUE,
    rol             TEXT    NOT NULL CHECK (rol IN ('profesional', 'coordinador', 'directivo')),
    creado_en       TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Tabla 2: Dimensiones de bienestar
CREATE TABLE IF NOT EXISTS dimensiones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL UNIQUE,
    descripcion     TEXT
);

-- Tabla 3: Coordinaciones organizacionales
CREATE TABLE IF NOT EXISTS coordinaciones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL UNIQUE,
    responsable     TEXT
);

-- Tabla 4: Programas / fichas de aprendices
CREATE TABLE IF NOT EXISTS programas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL,
    codigo_ficha    TEXT    NOT NULL UNIQUE
);

-- Tabla 5: Actividades de bienestar
CREATE TABLE IF NOT EXISTS actividades (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre               TEXT    NOT NULL,
    objetivo             TEXT    NOT NULL,
    id_dimension         INTEGER NOT NULL REFERENCES dimensiones(id) ON DELETE RESTRICT,
    fecha_ejecucion      TEXT    NOT NULL,   -- ISO 8601: YYYY-MM-DD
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

-- Tabla 6: Cobertura por actividad y ficha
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

-- Índices de optimización
CREATE INDEX IF NOT EXISTS idx_actividades_anio_trimestre
    ON actividades (anio_calculado, trimestre_calculado);

CREATE INDEX IF NOT EXISTS idx_actividades_dimension
    ON actividades (id_dimension);

CREATE INDEX IF NOT EXISTS idx_actividades_coordinacion
    ON actividades (id_coordinacion);

CREATE INDEX IF NOT EXISTS idx_cobertura_actividad
    ON cobertura_actividad (id_actividad);
```

**Nota:** La restricción `total_beneficiarios > 0` no se puede expresar con un `CHECK` sobre una columna `GENERATED` en SQLite 3.x; se valida en la capa de servicio (Python) antes de insertar.

---

## Components and Interfaces

### ActividadesService

Responsable del CRUD de actividades y de la gestión de cobertura. No realiza cálculos de trimestre (delegados al DDL) ni exportaciones.

**Métodos:**

| Método | Firma | Descripción |
|---|---|---|
| `create_actividad` | `(db, payload: ActividadCreate) → ActividadResponse` | Valida FK, inserta, retorna con campos GENERATED |
| `list_actividades` | `(db, skip, limit) → list[ActividadResponse]` | Paginación por offset |
| `get_actividad` | `(db, id) → ActividadResponse` | Lanza 404 si no existe |
| `create_cobertura` | `(db, id_actividad, payload: CoberturaCreate) → CoberturaResponse` | Valida total > 0 antes de insertar |
| `list_cobertura` | `(db, id_actividad) → list[CoberturaResponse]` | Lanza 404 si actividad no existe |

### AnalyticsService

Responsable de todas las consultas de agregación. No modifica datos.

**Métodos:**

| Método | Firma | Descripción |
|---|---|---|
| `get_dashboard` | `(db, anio?) → DashboardResponse` | KPIs, datos Chart.js, ranking top 5 |
| `get_indicadores` | `(db, filtros: IndicadoresFiltros) → IndicadoresResponse` | Desglose con filtros dinámicos |

### ReportGeneratorService

Responsable de generar PDF y Excel. Consulta datos vía SQL directo (sin pasar por AnalyticsService).

**Métodos:**

| Método | Firma | Descripción |
|---|---|---|
| `export_pdf` | `(db, anio, trimestre) → bytes` | Renderiza HTML → PDF con WeasyPrint |
| `export_excel` | `(db, anio, trimestre) → bytes` | Genera `.xlsx` con OpenPyXL |

---

## API Contracts

### Base URL: `/api/v1`

---

#### `GET /api/v1/catalogos/dimensiones`

**Response 200:**
```json
[
  { "id": 1, "nombre": "Salud" },
  { "id": 2, "nombre": "Cultura" }
]
```

---

#### `GET /api/v1/catalogos/coordinaciones`

**Response 200:**
```json
[
  { "id": 1, "nombre": "Coordinación Académica", "responsable": "Juan Pérez" }
]
```

---

#### `GET /api/v1/catalogos/programas`

**Response 200:**
```json
[
  { "id": 1, "nombre": "Tecnología en Desarrollo de Software", "codigo_ficha": "2978631" }
]
```

---

#### `POST /api/v1/actividades`

**Request body:**
```json
{
  "nombre": "Jornada de Salud Mental",
  "objetivo": "Promover el autocuidado emocional",
  "id_dimension": 1,
  "fecha_ejecucion": "2026-05-15",
  "lugar": "Aula Magna",
  "presupuesto": 350000.00,
  "id_coordinacion": 1,
  "tipo": "Taller",
  "descripcion": "Actividad de sensibilización"
}
```

**Response 201:**
```json
{
  "id": 42,
  "nombre": "Jornada de Salud Mental",
  "objetivo": "Promover el autocuidado emocional",
  "id_dimension": 1,
  "fecha_ejecucion": "2026-05-15",
  "lugar": "Aula Magna",
  "presupuesto": 350000.00,
  "id_coordinacion": 1,
  "tipo": "Taller",
  "descripcion": "Actividad de sensibilización",
  "anio_calculado": 2026,
  "trimestre_calculado": "T2",
  "creado_en": "2026-12-11T10:00:00"
}
```

**Response 422:** `{ "detail": [{ "loc": ["body", "campo"], "msg": "...", "type": "..." }] }`  
**Response 404:** `{ "detail": "Dimensión con id=99 no encontrada" }`

---

#### `GET /api/v1/actividades`

**Query params:** `skip=0`, `limit=20`

**Response 200:** Array de `ActividadResponse` (mismo schema que POST 201).

---

#### `GET /api/v1/actividades/{id}`

**Response 200:** `ActividadResponse` con campo adicional `cobertura: list[CoberturaResponse]`.  
**Response 404:** `{ "detail": "Actividad no encontrada" }`

---

#### `POST /api/v1/actividades/{id_actividad}/cobertura`

**Request body:**
```json
{
  "id_programa": 3,
  "aprendices_masculinos": 10,
  "aprendices_femeninos": 15,
  "aprendices_no_binarios": 2
}
```

**Response 201:**
```json
{
  "id": 7,
  "id_actividad": 42,
  "id_programa": 3,
  "aprendices_masculinos": 10,
  "aprendices_femeninos": 15,
  "aprendices_no_binarios": 2,
  "total_beneficiarios": 27,
  "creado_en": "2026-12-11T10:05:00"
}
```

**Response 422:** `{ "detail": "El total de beneficiarios debe ser mayor que cero" }`  
**Response 404:** `{ "detail": "Actividad no encontrada" }` o `{ "detail": "Programa no encontrado" }`

---

#### `GET /api/v1/actividades/{id_actividad}/cobertura`

**Response 200:** Array de `CoberturaResponse`.

---

#### `GET /api/v1/analytics/dashboard`

**Query params:** `anio=2026` (opcional)

**Response 200:**
```json
{
  "kpis": {
    "total_actividades": 24,
    "total_beneficiarios": 1850,
    "dimensiones_activas": 5,
    "coordinaciones_activas": 3
  },
  "por_dimension": [
    { "dimension": "Salud", "total_beneficiarios": 620 },
    { "dimension": "Cultura", "total_beneficiarios": 430 }
  ],
  "por_trimestre": [
    { "trimestre": "T1", "actividades": 6, "beneficiarios": 410 },
    { "trimestre": "T2", "actividades": 8, "beneficiarios": 650 },
    { "trimestre": "T3", "actividades": 5, "beneficiarios": 390 },
    { "trimestre": "T4", "actividades": 5, "beneficiarios": 400 }
  ],
  "ranking_actividades": [
    { "id": 42, "nombre": "Jornada de Salud Mental", "total_beneficiarios": 180 }
  ]
}
```

---

#### `GET /api/v1/analytics/indicadores`

**Query params:** `anio` (int, opcional), `trimestre` (T1–T4, opcional), `dimension` (int, opcional), `coordinacion` (int, opcional)

**Response 200:**
```json
{
  "filtros_aplicados": { "anio": 2026, "trimestre": "T2", "dimension": null, "coordinacion": null },
  "total_actividades": 8,
  "total_beneficiarios": 650,
  "por_dimension": [
    { "id": 1, "nombre": "Salud", "actividades": 3, "beneficiarios": 240 }
  ],
  "por_coordinacion": [
    { "id": 1, "nombre": "Coordinación Académica", "actividades": 5, "beneficiarios": 410 }
  ]
}
```

---

#### `POST /api/v1/reportes/exportar`

**Request body:**
```json
{
  "anio": 2026,
  "trimestre": "T2",
  "formato": "pdf"
}
```

**Response 200:** Stream binario con headers:
- PDF: `Content-Type: application/pdf`, `Content-Disposition: attachment; filename="informe_T2_2026.pdf"`
- Excel: `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, `Content-Disposition: attachment; filename="informe_T2_2026.xlsx"`

**Response 404:** `{ "detail": "No hay datos para el período solicitado" }`  
**Response 422:** `{ "detail": "Formato debe ser 'pdf' o 'excel'" }`

---

## Data Models

```python
# ActividadCreate — campos obligatorios del request
class ActividadCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=200)
    objetivo: str = Field(..., min_length=1)
    id_dimension: int = Field(..., gt=0)
    fecha_ejecucion: date              # valida formato YYYY-MM-DD automáticamente
    lugar: str = Field(..., min_length=1)
    presupuesto: float = Field(default=0.0, ge=0)
    id_coordinacion: int = Field(..., gt=0)
    tipo: str = Field(..., min_length=1)
    descripcion: Optional[str] = None

# ActividadResponse — incluye campos GENERATED
class ActividadResponse(ActividadCreate):
    id: int
    anio_calculado: int
    trimestre_calculado: str
    creado_en: datetime
    cobertura: Optional[list[CoberturaResponse]] = None

# CoberturaCreate
class CoberturaCreate(BaseModel):
    id_programa: int = Field(..., gt=0)
    aprendices_masculinos: int = Field(..., ge=0)
    aprendices_femeninos: int = Field(..., ge=0)
    aprendices_no_binarios: int = Field(..., ge=0)

# CoberturaResponse
class CoberturaResponse(CoberturaCreate):
    id: int
    id_actividad: int
    total_beneficiarios: int
    creado_en: datetime

# ExportRequest
class ExportRequest(BaseModel):
    anio: int = Field(..., ge=2000, le=2099)
    trimestre: Literal["T1", "T2", "T3", "T4"]
    formato: Literal["pdf", "excel"]
```

---

## Error Handling

| Escenario | HTTP | Cuerpo |
|---|---|---|
| Validación Pydantic falla | 422 | `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` |
| FK no encontrada | 404 | `{"detail": "<Entidad> con id=N no encontrada"}` |
| Recurso solicitado no existe | 404 | `{"detail": "<Entidad> no encontrada"}` |
| Sin datos para exportar | 404 | `{"detail": "No hay datos para el período solicitado"}` |
| `total_beneficiarios == 0` | 422 | `{"detail": "El total de beneficiarios debe ser mayor que cero"}` |
| Error interno no controlado | 500 | `{"detail": "Error interno del servidor"}` |

Todos los errores se manejan vía `HTTPException` de FastAPI. El middleware global de FastAPI captura excepciones no controladas y retorna 500 sin exponer stack traces al cliente.

---

## Testing Strategy

| Tipo | Herramienta | Cobertura objetivo |
|---|---|---|
| Unit tests servicios | pytest + pytest-mock | Lógica de negocio aislada de DB |
| Integration tests API | pytest + httpx + TestClient | Endpoints con SQLite in-memory |
| Validación DDL | pytest + sqlite3 | Columnas GENERATED y CHECK constraints |
| Pruebas de aceptación (PA-01 a PA-06) | pytest con fixtures de datos semilla | Flujos end-to-end de backend |
| Pruebas de exportación | pytest + comparación de bytes/celdas | Integridad PDF y Excel vs DB |
| Pruebas de frontend | Manual + DevTools console | Sin errores JS, estados vacíos |

Los tests de integración utilizan una base de datos SQLite en memoria inicializada con el mismo DDL de producción. Los tests de las pruebas de aceptación usan fixtures de datos semilla que reproducen exactamente los escenarios PA-01 a PA-06.

---

## Frontend Architecture

El frontend sigue el patrón **"thin client"**: toda la lógica reside en el backend. Cada vista HTML importa únicamente:

1. Bootstrap 5 (CDN)
2. Chart.js v4 (CDN, solo en `index.html`)
3. `js/api.js` — wrapper `fetch` que centraliza base URL, headers y manejo de errores HTTP
4. El script específico de la vista

### `api.js` — Contrato de módulo

```javascript
const API_BASE = 'http://localhost:8000/api/v1';

async function apiFetch(path, options = {}) {
    // Agrega headers JSON, maneja errores HTTP lanzando Error con mensaje del body
}

export { apiFetch, API_BASE };
```

### Estados de carga y vacío (Requirement 5)

- **Carga:** cada contenedor (tarjeta KPI, canvas de gráfico) muestra un spinner Bootstrap antes del fetch.
- **Vacío:** si `kpis.total_actividades === 0`, se ocultan los canvas y se muestra `<div class="alert alert-info">Sin datos disponibles</div>`.
- **Error:** si `apiFetch` lanza una excepción, se muestra `<div class="alert alert-danger">Error al cargar datos</div>` sin propagar el error a la consola.

---

## Correctness Properties

> Los siguientes comportamientos son deterministas y de alto valor para verificación formal.

### Property 1: Derivación de trimestre es total y correcta

**Universal statement:** Para toda fecha `d` en formato YYYY-MM-DD con mes `m ∈ [1..12]`, la función de derivación de trimestre produce exactamente uno de {T1, T2, T3, T4} y nunca NULL.

- Si `m ∈ {1,2,3}` → `trimestre = 'T1'`
- Si `m ∈ {4,5,6}` → `trimestre = 'T2'`
- Si `m ∈ {7,8,9}` → `trimestre = 'T3'`
- Si `m ∈ {10,11,12}` → `trimestre = 'T4'`

**Validates: Requirements 1.2, 1.3, 1.4, 1.5**

---

### Property 2: Total de beneficiarios es suma exacta sin overflow

**Universal statement:** Para todo registro de cobertura con `m ≥ 0`, `f ≥ 0`, `nb ≥ 0`, se cumple `total_beneficiarios = m + f + nb` exactamente, y la capa de servicio rechaza el registro cuando `m + f + nb = 0`.

**Validates: Requirements 2.2, 2.3**

---

### Property 3: Idempotencia de exportación

**Universal statement:** Para un mismo par `(anio, trimestre)` con datos estables en DB, dos llamadas sucesivas a `export_pdf` y `export_excel` producen archivos cuyos valores numéricos son idénticos entre sí y coinciden exactamente con los datos en la base de datos.

**Validates: Requirements 3.3, 3.7**
