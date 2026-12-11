# KiroBienestar — Sistema Automatizado de Consolidación e Informes Trimestrales de Bienestar al Aprendiz

> **Reto D · Hackathon SENA 2026**

---

## 1. Descripción del Problema (Reto D)

El área de **Bienestar al Aprendiz** del SENA acumula decenas de actividades por trimestre —jornadas de salud, torneos deportivos, muestras culturales, apoyos socioeconómicos— cuyo registro, consolidación y reporte se realizaban de forma **manual en hojas de cálculo compartidas**. Este proceso generaba:

- Reprocesos por errores de digitación y versiones desincronizadas.
- Cálculos incorrectos de trimestre y de población impactada.
- Tiempo excesivo en la elaboración de informes oficiales para coordinación y dirección.
- Ausencia de indicadores de gestión históricos y comparativos.

**KiroBienestar** elimina estos reprocesos mediante un sistema web de tres capas que automatiza el registro, la consolidación analítica y la exportación de informes trimestrales en PDF y Excel, garantizando que los datos del informe sean siempre idénticos a los almacenados en la base de datos.

---

## 2. Características Principales

| Historia de Usuario | Funcionalidad implementada |
|---|---|
| **HU-01** Registrar actividad | Formulario REST con validación Pydantic; derivación automática de `anio_calculado` y `trimestre_calculado` (T1–T4) mediante columna `GENERATED ALWAYS AS … STORED` en SQLite. |
| **HU-02** Registrar cobertura poblacional | Asociación de fichas/programas con conteo de aprendices por género (masculino · femenino · no binario); `total_beneficiarios` calculado por la DB; rechazo HTTP 422 si el total es 0. |
| **HU-03** Generar informe trimestral | Exportación a **PDF** (WeasyPrint + plantilla Jinja2) y **Excel `.xlsx`** (OpenPyXL, 3 hojas: Actividades · Cobertura · Consolidado) con los mismos valores numéricos de la base de datos. |
| **HU-04** Consultar indicadores | Endpoint `/api/v1/analytics/indicadores` con filtros dinámicos combinables por año, trimestre, dimensión y coordinación; retorna 200 con ceros cuando no hay datos (nunca 404). |
| **HU-05** Visualizar dashboard | Endpoint `/api/v1/analytics/dashboard` con KPIs, desglose por dimensión, evolución por trimestre y ranking de las 5 actividades con mayor cobertura; diseñado para Chart.js v4 en el frontend. |

---

## 3. Arquitectura del Software

El sistema sigue una **arquitectura en 3 capas (Monolito Modular)**. El frontend no realiza cálculos de consolidación ni accede directamente a la base de datos; toda la lógica de negocio reside en el backend.

```
┌─────────────────────────────────────────────────────────────────────┐
│  CAPA 1 · PRESENTACIÓN (frontend/)                                  │
│                                                                     │
│  HTML5 · Bootstrap 5 · CSS3 · Vanilla JS (fetch API) · Chart.js v4 │
│                                                                     │
│  index.html        → Dashboard KPI + gráficas Chart.js             │
│  actividades.html  → Formulario registro de actividades             │
│  cobertura.html    → Formulario registro de cobertura               │
│  indicadores.html  → Vista indicadores con filtros dinámicos        │
│  reportes.html     → Exportación PDF / Excel                        │
└──────────────────────────┬──────────────────────────────────────────┘
                           │  HTTP fetch  /api/v1/*
┌──────────────────────────▼──────────────────────────────────────────┐
│  CAPA 2 · LÓGICA DE NEGOCIO (backend/)                              │
│                                                                     │
│  FastAPI 0.111 · Python 3.11+ · Pydantic v2 · Uvicorn              │
│                                                                     │
│  ActividadesService   → CRUD actividades + cobertura                │
│  AnalyticsService     → Consultas SQL agregadas con filtros         │
│  ReportGeneratorService → Genera PDF (WeasyPrint) y Excel (OpenPyXL)│
└──────────────────────────┬──────────────────────────────────────────┘
                           │  sqlite3  (PRAGMA foreign_keys = ON)
┌──────────────────────────▼──────────────────────────────────────────┐
│  CAPA 3 · PERSISTENCIA (bienestar.db)                               │
│                                                                     │
│  SQLite embebido · WAL journal · 6 tablas · 4 índices               │
│  Columnas GENERATED ALWAYS AS … STORED para trimestre y totales     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 4. Enfoque Spec-Driven Development (SDD)

El proyecto se construyó siguiendo el flujo **Spec-Driven Development** de Kiro, donde ninguna línea de código de producción se escribió antes de que la especificación estuviera aprobada:

```
.kiro/
└── specs/
    └── informe-trimestral-bienestar/
        ├── requirements.md   ← 6 requisitos con criterios EARS (WHEN/IF/THEN SHALL)
        │                        y pruebas de aceptación PA-01 a PA-06
        ├── design.md         ← DDL completo, contratos API (request/response JSON),
        │                        modelos Pydantic, estrategia de testing y
        │                        3 propiedades de correctitud formal
        └── tasks.md          ← 37 subtareas atómicas en 6 fases con grafo
                                 de dependencias (13 olas de ejecución paralela)
```

El archivo `.kiro/steering/stack.md` define las restricciones tecnológicas del stack que se aplicaron en toda la especificación y la implementación.

---

## 5. Estructura del Proyecto

```
KiroBienestar/
│
├── bienestar.db                    ← Base de datos SQLite (generada en startup)
├── pytest.ini                      ← Configuración pytest (pythonpath = .)
│
├── backend/
│   ├── main.py                     ← App FastAPI: CORS, routers, lifespan (init+seed)
│   ├── database.py                 ← get_db(), init_db(), DB_PATH
│   ├── schema.sql                  ← DDL documentado (copia de referencia)
│   ├── seed.py                     ← Datos semilla idempotentes (INSERT OR IGNORE)
│   ├── requirements.txt            ← Dependencias Python
│   │
│   ├── models/
│   │   ├── actividad.py            ← ActividadCreate, ActividadResponse
│   │   ├── cobertura.py            ← CoberturaCreate, CoberturaResponse
│   │   ├── catalogo.py             ← DimensionResponse, CoordinacionResponse, ProgramaResponse
│   │   ├── analytics.py            ← DashboardResponse, IndicadoresResponse, IndicadoresFiltros
│   │   └── reporte.py              ← ExportRequest (Literal["pdf","excel"])
│   │
│   ├── routers/
│   │   ├── catalogos.py            ← GET /api/v1/catalogos/{dimensiones,coordinaciones,programas}
│   │   ├── actividades.py          ← POST/GET /api/v1/actividades
│   │   ├── cobertura.py            ← POST/GET /api/v1/actividades/{id}/cobertura
│   │   ├── analytics.py            ← GET /api/v1/analytics/{dashboard,indicadores}
│   │   └── reportes.py             ← POST /api/v1/reportes/exportar
│   │
│   ├── services/
│   │   ├── actividades.py          ← ActividadesService (5 métodos, FK validation)
│   │   ├── analytics.py            ← AnalyticsService (SQL agregado dinámico)
│   │   └── reports.py              ← ReportGeneratorService (PDF + Excel)
│   │
│   ├── templates/
│   │   └── reporte_trimestral.html ← Plantilla Jinja2 para WeasyPrint
│   │
│   └── tests/
│       ├── test_database.py        ← 10 tests DDL (tablas, GENERATED, FK, CHECK)
│       ├── test_actividades.py     ← 15 tests CRUD actividades + cobertura
│       ├── test_analytics.py       ← 10 tests dashboard + indicadores + filtros
│       └── test_reportes.py        ←  8 tests exportación PDF/Excel + validaciones
│
└── frontend/
    ├── index.html                  ← Dashboard (vista principal)
    ├── actividades.html            ← Formulario registro actividades
    ├── cobertura.html              ← Formulario registro cobertura
    ├── indicadores.html            ← Vista indicadores directivo
    ├── reportes.html               ← Vista exportación informes
    ├── css/
    │   └── styles.css              ← Overrides Bootstrap 5
    └── js/
        ├── api.js                  ← Wrapper fetch centralizado (base URL + errores)
        ├── dashboard.js            ← KPIs + Chart.js (barras y líneas)
        ├── actividades.js          ← Formulario + listado paginado
        ├── cobertura.js            ← Formulario cobertura
        ├── indicadores.js          ← Filtros dinámicos + tabla resultados
        └── reportes.js             ← Descarga PDF / Excel
```

---

## 6. Modelo de Base de Datos (SQLite)

La base de datos `bienestar.db` se crea automáticamente en la raíz del proyecto al iniciar el servidor. Todas las conexiones activan `PRAGMA foreign_keys = ON` y `PRAGMA journal_mode = WAL`.

### Tablas

| Tabla | Propósito | Columnas clave |
|---|---|---|
| `usuarios` | Cuentas del sistema | `id`, `nombre`, `email` (UNIQUE), `rol` CHECK('profesional','coordinador','directivo') |
| `dimensiones` | Catálogo de dimensiones de bienestar | `id`, `nombre` (UNIQUE), `descripcion` |
| `coordinaciones` | Áreas organizacionales | `id`, `nombre` (UNIQUE), `responsable` |
| `programas` | Fichas de aprendices | `id`, `nombre`, `codigo_ficha` (UNIQUE) |
| `actividades` | Eventos de bienestar registrados | `id`, `nombre`, `objetivo`, `fecha_ejecucion`, `lugar`, `presupuesto`, `tipo`, FK→`dimensiones`, FK→`coordinaciones`, + columnas generadas (↓) |
| `cobertura_actividad` | Población impactada por actividad y ficha | `id`, FK→`actividades` (CASCADE), FK→`programas`, conteos por género, + columna generada (↓), UNIQUE(`id_actividad`, `id_programa`) |

### Columnas calculadas persistentes (`GENERATED ALWAYS AS … STORED`)

| Columna | Tabla | Expresión SQLite | Ejemplo |
|---|---|---|---|
| `anio_calculado` | `actividades` | `CAST(substr(fecha_ejecucion,1,4) AS INTEGER)` | `2026-05-20` → `2026` |
| `trimestre_calculado` | `actividades` | `CASE WHEN mes BETWEEN 1 AND 3 THEN 'T1' … END` | `2026-05-20` → `'T2'` |
| `total_beneficiarios` | `cobertura_actividad` | `masculinos + femeninos + no_binarios` | `10+15+2` → `27` |

> La restricción `total_beneficiarios > 0` se valida en la capa de servicio (Python) antes de insertar, ya que SQLite no permite `CHECK` sobre columnas `GENERATED`.

### Índices de rendimiento

```sql
idx_actividades_anio_trimestre  ON actividades (anio_calculado, trimestre_calculado)
idx_actividades_dimension       ON actividades (id_dimension)
idx_actividades_coordinacion    ON actividades (id_coordinacion)
idx_cobertura_actividad         ON cobertura_actividad (id_actividad)
```

---

## 7. Instalación y Ejecución Local

### Requisitos previos

- Python 3.11 o superior
- pip

> **WeasyPrint** requiere bibliotecas del sistema (GTK3/Cairo/Pango) para generar PDF. En Windows se instalan con [GTK3 runtime for Windows](https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases). En la mayoría de distribuciones Linux: `sudo apt install python3-weasyprint`.

### Paso a paso

```bash
# 1. Clonar el repositorio
git clone <URL-del-repositorio>
cd KiroBienestar

# 2. Crear y activar entorno virtual
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Instalar dependencias del backend
pip install -r backend/requirements.txt

# 4. (Opcional) Poblar manualmente la base de datos con datos semilla
#    El servidor lo hace automáticamente en startup, pero puede ejecutarse
#    de forma independiente para verificar el esquema:
python -m backend.seed

# 5. Levantar el servidor FastAPI
uvicorn backend.main:app --reload --port 8000
```

Al arrancar, el servidor:
1. Ejecuta `init_db()` → crea las 6 tablas e índices si no existen.
2. Verifica si `dimensiones` está vacía → si es así, llama a `run_seed()` automáticamente.
3. `bienestar.db` queda listo con datos de demostración.

### Acceder al sistema

| Recurso | URL |
|---|---|
| API interactiva (Swagger UI) | http://localhost:8000/docs |
| API alternativa (ReDoc) | http://localhost:8000/redoc |
| Frontend (abrir directamente) | `frontend/index.html` en el navegador |

> El frontend usa rutas relativas a `http://localhost:8000`. Ábrelo desde el sistema de archivos o sírvelo con cualquier servidor estático (p. ej. `python -m http.server 5500 --directory frontend`).

### Ejecutar las pruebas

```bash
# Desde la raíz del proyecto (con el entorno virtual activo)
pytest backend/tests/ -v
```

**Resultado esperado:** 43 tests pasando, 0 fallando.

```
backend/tests/test_database.py    10 passed
backend/tests/test_actividades.py 15 passed
backend/tests/test_analytics.py   10 passed
backend/tests/test_reportes.py     8 passed
========== 43 passed in ~1.5s ==========
```

---

## 8. Endpoints de la API REST (`/api/v1`)

### Catálogos

| Método | Ruta | Descripción | Respuesta |
|---|---|---|---|
| `GET` | `/api/v1/catalogos/dimensiones` | Lista todas las dimensiones de bienestar | `200` array |
| `GET` | `/api/v1/catalogos/coordinaciones` | Lista todas las coordinaciones | `200` array |
| `GET` | `/api/v1/catalogos/programas` | Lista todos los programas / fichas | `200` array |

### Actividades

| Método | Ruta | Parámetros | Descripción | Respuesta |
|---|---|---|---|---|
| `POST` | `/api/v1/actividades` | Body JSON | Registra una nueva actividad; retorna `anio_calculado` y `trimestre_calculado` | `201` ActividadResponse |
| `GET` | `/api/v1/actividades` | `skip`, `limit` | Lista paginada ordenada por fecha descendente | `200` array |
| `GET` | `/api/v1/actividades/{id}` | — | Detalle de actividad con su cobertura | `200` / `404` |

### Cobertura

| Método | Ruta | Parámetros | Descripción | Respuesta |
|---|---|---|---|---|
| `POST` | `/api/v1/actividades/{id}/cobertura` | Body JSON | Registra cobertura poblacional; valida `total > 0` | `201` / `404` / `422` |
| `GET` | `/api/v1/actividades/{id}/cobertura` | — | Lista registros de cobertura de una actividad | `200` array / `404` |

### Analytics

| Método | Ruta | Query params | Descripción | Respuesta |
|---|---|---|---|---|
| `GET` | `/api/v1/analytics/dashboard` | `anio` (opcional) | KPIs, beneficiarios por dimensión, evolución por trimestre, ranking top 5 | `200` DashboardResponse |
| `GET` | `/api/v1/analytics/indicadores` | `anio`, `trimestre`, `dimension`, `coordinacion` (todos opcionales, combinables) | Indicadores de gestión con desglose dinámico | `200` IndicadoresResponse |

### Reportes

| Método | Ruta | Body JSON | Descripción | Respuesta |
|---|---|---|---|---|
| `POST` | `/api/v1/reportes/exportar` | `{"anio": 2026, "trimestre": "T2", "formato": "pdf"}` | Genera y descarga informe trimestral | `200` stream / `404` sin datos / `422` validación |

**Valores aceptados:**
- `trimestre`: `"T1"` · `"T2"` · `"T3"` · `"T4"`
- `formato`: `"pdf"` · `"excel"`
- `anio`: entero en rango `[2000, 2099]`

### Códigos de error estándar

| Código | Causa |
|---|---|
| `422` | Validación Pydantic fallida (campo ausente, tipo incorrecto, rango inválido) |
| `404` | FK referenciada no existe · recurso no encontrado · sin datos para el período |
| `409` | Duplicado: ya existe cobertura para ese programa en esa actividad |
| `500` | Error interno no controlado (nunca expone stack trace al cliente) |

---

## 9. Pruebas de Aceptación (PA-01 a PA-06)

Estas pruebas validan los flujos de negocio críticos antes de cualquier entrega. Pueden ejecutarse manualmente con la API (Swagger UI en `/docs`) o están cubiertas automáticamente por el test suite.

| ID | Escenario | Precondición | Acción | Resultado esperado |
|---|---|---|---|---|
| **PA-01** | Derivación automática de trimestre | DB con ≥1 dimensión y coordinación | `POST /api/v1/actividades` con `fecha_ejecucion = "2026-05-15"` | HTTP 201 · `trimestre_calculado = "T2"` · `anio_calculado = 2026` |
| **PA-02** | Validación de beneficiarios | Actividad y programa existentes | (a) cobertura con m=5, f=3, nb=0 → HTTP 201, `total_beneficiarios = 8`; (b) cobertura con m=0, f=0, nb=0 → HTTP 422 | Ambos comportamientos correctos |
| **PA-03** | Exportación PDF | Actividades con cobertura en T2-2026 | `POST /api/v1/reportes/exportar` con `formato = "pdf"` | HTTP 200 · `Content-Type: application/pdf` · archivo no vacío |
| **PA-04** | Exportación Excel | Mismas condiciones que PA-03 | `POST /api/v1/reportes/exportar` con `formato = "excel"` | HTTP 200 · Content-Type `.xlsx` · hoja "Actividades" con totales idénticos a la DB |
| **PA-05** | Dashboard vacío y con datos | (a) DB sin actividades; (b) DB con actividades | `GET /api/v1/analytics/dashboard` en ambos casos | (a) KPIs en 0, listas vacías; (b) KPIs, `por_dimension`, `por_trimestre` y `ranking` poblados |
| **PA-06** | Filtros combinados de indicadores | Actividades en múltiples trimestres y dimensiones | `GET /api/v1/analytics/indicadores?anio=2026&trimestre=T2&dimension=1` | Solo datos T2-2026-dimensión 1; ningún dato de otros períodos o dimensiones |

---

## Datos semilla incluidos (`seed.py`)

El servidor siembra automáticamente estos datos en el primer arranque:

| Tabla | Registros |
|---|---|
| `dimensiones` | 5 (Salud · Cultura · Deporte · Socioeconómica · Medio Ambiente) |
| `coordinaciones` | 3 (Académica · Bienestar · Administrativa) |
| `programas` | 5 fichas reales del SENA |
| `usuarios` | 3 (uno por rol: profesional · coordinador · directivo) |
| `actividades` | 6 distribuidas en T1 · T2 · T3 · T4 de 2026 |
| `cobertura_actividad` | 8 registros con distintas combinaciones de género |

---

## Stack tecnológico

| Capa | Tecnología | Versión mínima |
|---|---|---|
| Lenguaje backend | Python | 3.11 |
| Framework API | FastAPI | 0.111.0 |
| Servidor ASGI | Uvicorn | 0.29.0 |
| Validación | Pydantic | 2.7.0 |
| Exportación Excel | OpenPyXL | 3.1.2 |
| Exportación PDF | WeasyPrint | 62.3 |
| Plantillas HTML | Jinja2 | 3.1.4 |
| Persistencia | SQLite | (stdlib Python) |
| Testing | pytest + httpx | 8.2.0 / 0.27.0 |
| Frontend | HTML5 + Bootstrap 5 + Chart.js v4 | CDN |

---

*KiroBienestar fue desarrollado siguiendo Spec-Driven Development (SDD) con Kiro para el Hackathon SENA 2026 — Reto D.*
