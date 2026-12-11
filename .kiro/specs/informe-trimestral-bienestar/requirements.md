# Requirements Document

## Introduction

El Sistema Automatizado de Consolidación e Informes Trimestrales de Bienestar al Aprendiz (Reto D) elimina la consolidación manual de informes trimestrales dentro del área de Bienestar al Aprendiz del SENA. El sistema provee un monolito modular en tres capas: frontend HTML5/Bootstrap 5/Vanilla JS, backend FastAPI/Python y persistencia SQLite. Los profesionales de Bienestar registran actividades y población impactada; los coordinadores generan y exportan informes trimestrales consolidados en PDF y Excel; los directivos consultan indicadores y visualizan dashboards con gráficas Chart.js.

## Glossary

| Término | Definición |
|---|---|
| **Sistema** | El Sistema Automatizado de Consolidación e Informes Trimestrales de Bienestar al Aprendiz |
| **Profesional de Bienestar** | Funcionario SENA responsable de registrar actividades y población impactada |
| **Coordinador** | Funcionario SENA con rol de coordinación que genera y exporta informes trimestrales |
| **Directivo** | Funcionario SENA con acceso de lectura a indicadores de gestión |
| **Actividad** | Evento de bienestar con nombre, objetivo, dimensión, fecha, lugar, presupuesto, coordinación y tipo |
| **Trimestre** | Período de tres meses del año académico: T1 (enero–marzo), T2 (abril–junio), T3 (julio–septiembre), T4 (octubre–diciembre) |
| **Dimensión** | Categoría temática de la actividad de bienestar (p. ej., Salud, Cultura, Deporte) |
| **Coordinación** | Área organizacional responsable de ejecutar la actividad |
| **Ficha** | Grupo de aprendices identificado por un código y programa de formación |
| **Cobertura** | Registro de aprendices masculinos, femeninos y no binarios impactados por una actividad en una ficha |
| **Total Beneficiarios** | Suma de aprendices masculinos + femeninos + no binarios de una cobertura; debe ser > 0 |
| **Informe Trimestral** | Documento consolidado de actividades y cobertura de un año y trimestre, exportable en PDF y Excel |
| **KPI** | Indicador Clave de Desempeño calculado por el backend y renderizado en el dashboard |
| **API REST** | Interfaz de programación bajo arquitectura REST expuesta por el backend en `/api/v1/` |
| **DDL** | Data Definition Language; sentencias SQL de creación de esquema en SQLite |

## Requirements

### Requirement 1: Registrar Actividad

**User Story:** Como Profesional de Bienestar, quiero registrar actividades con nombre, objetivo, dimensión, fecha de ejecución (YYYY-MM-DD), lugar, presupuesto, coordinación y tipo/descripción, derivando automáticamente el año y el trimestre (T1 a T4), para mantener un historial preciso sin cálculos manuales.

#### Acceptance Criteria

1.1 WHEN el Profesional de Bienestar envía una solicitud `POST /api/v1/actividades` con todos los campos obligatorios válidos (nombre, objetivo, id_dimension, fecha_ejecucion en formato YYYY-MM-DD, lugar, id_coordinacion, tipo), THEN THE Sistema SHALL persistir la actividad y retornar HTTP 201 con el recurso creado incluyendo los campos calculados `anio_calculado` y `trimestre_calculado`.

1.2 WHEN la fecha_ejecucion enviada corresponde a enero, febrero o marzo, THEN THE Sistema SHALL asignar `trimestre_calculado = 'T1'` a la actividad persistida.

1.3 WHEN la fecha_ejecucion enviada corresponde a abril, mayo o junio, THEN THE Sistema SHALL asignar `trimestre_calculado = 'T2'` a la actividad persistida.

1.4 WHEN la fecha_ejecucion enviada corresponde a julio, agosto o septiembre, THEN THE Sistema SHALL asignar `trimestre_calculado = 'T3'` a la actividad persistida.

1.5 WHEN la fecha_ejecucion enviada corresponde a octubre, noviembre o diciembre, THEN THE Sistema SHALL asignar `trimestre_calculado = 'T4'` a la actividad persistida.

1.6 IF alguno de los campos obligatorios está ausente o tiene formato inválido, THEN THE Sistema SHALL retornar HTTP 422 con un cuerpo JSON detallando cada campo que falló validación.

1.7 IF el id_dimension o el id_coordinacion referenciado no existe en la base de datos, THEN THE Sistema SHALL retornar HTTP 404 con un mensaje indicando el recurso no encontrado.

1.8 WHEN el Profesional de Bienestar envía `GET /api/v1/actividades`, THEN THE Sistema SHALL retornar HTTP 200 con la lista paginada de actividades ordenadas por fecha_ejecucion descendente.

1.9 WHEN el Profesional de Bienestar envía `GET /api/v1/actividades/{id}`, THEN THE Sistema SHALL retornar HTTP 200 con el detalle completo de la actividad incluyendo su cobertura asociada.

1.10 IF el id solicitado en `GET /api/v1/actividades/{id}` no existe, THEN THE Sistema SHALL retornar HTTP 404.

---

### Requirement 2: Registrar Población Impactada

**User Story:** Como Profesional de Bienestar, quiero asociar a cada actividad una o varias fichas/programas indicando aprendices masculinos, femeninos y no binarios, calculando automáticamente el total de beneficiarios (validando que sea > 0), para registrar el impacto real de cada actividad.

#### Acceptance Criteria

2.1 WHEN el Profesional de Bienestar envía `POST /api/v1/actividades/{id_actividad}/cobertura` con id_programa, aprendices_masculinos, aprendices_femeninos y aprendices_no_binarios (todos ≥ 0), THEN THE Sistema SHALL persistir el registro de cobertura y retornar HTTP 201 con `total_beneficiarios` calculado.

2.2 WHEN el backend calcula `total_beneficiarios`, THEN THE Sistema SHALL computarlo como la suma exacta de aprendices_masculinos + aprendices_femeninos + aprendices_no_binarios usando una columna `GENERATED ALWAYS AS (...) STORED` en SQLite.

2.3 IF el valor calculado de `total_beneficiarios` resulta igual a 0, THEN THE Sistema SHALL retornar HTTP 422 con el mensaje "El total de beneficiarios debe ser mayor que cero".

2.4 IF alguno de los campos aprendices_masculinos, aprendices_femeninos o aprendices_no_binarios contiene un valor negativo, THEN THE Sistema SHALL retornar HTTP 422 indicando que los valores de aprendices deben ser no negativos.

2.5 IF el id_actividad referenciado no existe, THEN THE Sistema SHALL retornar HTTP 404.

2.6 IF el id_programa referenciado no existe, THEN THE Sistema SHALL retornar HTTP 404.

2.7 WHEN el Profesional de Bienestar envía `GET /api/v1/actividades/{id_actividad}/cobertura`, THEN THE Sistema SHALL retornar HTTP 200 con la lista de registros de cobertura incluyendo `total_beneficiarios` por registro.

---

### Requirement 3: Generar Informe Trimestral

**User Story:** Como Coordinador, quiero consolidar automáticamente las actividades y cobertura de un año y trimestre seleccionados y exportar el informe en PDF y Excel (.xlsx) con exactamente los mismos datos del sistema, para entregar reportes oficiales sin intervención manual.

#### Acceptance Criteria

3.1 WHEN el Coordinador envía `POST /api/v1/reportes/exportar` con `anio` y `trimestre` válidos y `formato = "pdf"`, THEN THE Sistema SHALL generar y retornar un archivo PDF descargable con Content-Type `application/pdf` y HTTP 200.

3.2 WHEN el Coordinador envía `POST /api/v1/reportes/exportar` con `anio` y `trimestre` válidos y `formato = "excel"`, THEN THE Sistema SHALL generar y retornar un archivo `.xlsx` descargable con Content-Type `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` y HTTP 200.

3.3 THE Sistema SHALL incluir en ambos formatos de exportación el listado de actividades, la cobertura por ficha/programa, el total de beneficiarios por actividad y el consolidado general del trimestre.

3.4 IF no existen actividades registradas para el año y trimestre especificados, THEN THE Sistema SHALL retornar HTTP 404 con el mensaje "No hay datos para el período solicitado".

3.5 IF el campo `formato` recibido no es "pdf" ni "excel", THEN THE Sistema SHALL retornar HTTP 422 indicando los valores aceptados.

3.6 IF el campo `anio` está fuera del rango 2000–2099 o `trimestre` no es uno de T1, T2, T3, T4, THEN THE Sistema SHALL retornar HTTP 422 con detalle de los campos inválidos.

3.7 THE Sistema SHALL garantizar que los valores numéricos exportados al PDF y al Excel sean idénticos a los almacenados en la base de datos, sin redondeos ni transformaciones adicionales.

---

### Requirement 4: Consultar Indicadores de Gestión

**User Story:** Como Directivo, quiero consultar indicadores de gestión desglosados por trimestre, dimensión y coordinación con filtros históricos dinámicos, para hacer seguimiento al desempeño del área de Bienestar.

#### Acceptance Criteria

4.1 WHEN el Directivo envía `GET /api/v1/analytics/indicadores` sin filtros, THEN THE Sistema SHALL retornar HTTP 200 con el consolidado general de todos los períodos: total de actividades, total de beneficiarios, desglose por dimensión y desglose por coordinación.

4.2 WHEN el Directivo envía `GET /api/v1/analytics/indicadores?anio={anio}&trimestre={trimestre}`, THEN THE Sistema SHALL retornar HTTP 200 filtrando los indicadores únicamente al año y trimestre especificados.

4.3 WHEN el Directivo envía `GET /api/v1/analytics/indicadores?dimension={id_dimension}`, THEN THE Sistema SHALL retornar HTTP 200 con los indicadores filtrados a esa dimensión en todos los períodos disponibles.

4.4 WHEN el Directivo envía `GET /api/v1/analytics/indicadores?coordinacion={id_coordinacion}`, THEN THE Sistema SHALL retornar HTTP 200 con los indicadores filtrados a esa coordinación en todos los períodos disponibles.

4.5 IF se combinan múltiples filtros (anio, trimestre, dimension, coordinacion), THEN THE Sistema SHALL aplicar todos los filtros simultáneamente retornando solo los datos que satisfagan todas las condiciones.

4.6 IF algún parámetro de filtro tiene un valor que no existe en la base de datos, THEN THE Sistema SHALL retornar HTTP 200 con una estructura de respuesta válida y conjuntos de datos vacíos (listas vacías, totales en cero).

---

### Requirement 5: Visualizar Dashboard

**User Story:** Como Coordinador de Bienestar, quiero visualizar un dashboard con tarjetas KPI, gráficos por dimensión, comparativo por trimestre y ranking de actividades usando Chart.js, manejando estados vacíos sin errores, para tener visibilidad operativa en tiempo real.

#### Acceptance Criteria

5.1 WHEN el Coordinador de Bienestar accede a la vista de dashboard, THEN THE Sistema SHALL realizar una petición `GET /api/v1/analytics/dashboard` y renderizar las tarjetas KPI con: total de actividades, total de beneficiarios, número de dimensiones activas y número de coordinaciones activas.

5.2 WHEN los datos del dashboard se reciben correctamente, THEN THE Sistema SHALL renderizar un gráfico de barras Chart.js mostrando el total de beneficiarios agrupado por dimensión.

5.3 WHEN los datos del dashboard se reciben correctamente, THEN THE Sistema SHALL renderizar un gráfico de líneas Chart.js mostrando la evolución de actividades y beneficiarios comparando T1, T2, T3 y T4 del año en curso.

5.4 WHEN los datos del dashboard se reciben correctamente, THEN THE Sistema SHALL renderizar una tabla de ranking con las 5 actividades con mayor número de beneficiarios.

5.5 IF el endpoint `GET /api/v1/analytics/dashboard` retorna datos vacíos (sin actividades registradas), THEN THE Sistema SHALL mostrar un mensaje informativo "Sin datos disponibles" en lugar de gráficos vacíos, sin lanzar errores de JavaScript en consola.

5.6 IF la petición al endpoint `GET /api/v1/analytics/dashboard` falla con un error HTTP, THEN THE Sistema SHALL mostrar un mensaje de error amigable al usuario sin exponer detalles técnicos del error.

5.7 THE Sistema SHALL actualizar el dashboard sin recarga de página completa al cambiar el filtro de año desde la interfaz.

5.8 WHILE el dashboard carga los datos del backend, THE Sistema SHALL mostrar un indicador visual de carga (spinner) en cada tarjeta KPI y en cada contenedor de gráfico.

---

### Requirement 6: Exponer Catálogos de Referencia

**User Story:** Como equipo de desarrollo, queremos que el sistema exponga catálogos de referencia (dimensiones, coordinaciones, programas) mediante la API, para que el frontend pueda poblar selectores dinámicos sin valores hardcodeados.

#### Acceptance Criteria

6.1 WHEN cualquier cliente envía `GET /api/v1/catalogos/dimensiones`, THEN THE Sistema SHALL retornar HTTP 200 con la lista completa de dimensiones (id, nombre).

6.2 WHEN cualquier cliente envía `GET /api/v1/catalogos/coordinaciones`, THEN THE Sistema SHALL retornar HTTP 200 con la lista completa de coordinaciones (id, nombre).

6.3 WHEN cualquier cliente envía `GET /api/v1/catalogos/programas`, THEN THE Sistema SHALL retornar HTTP 200 con la lista completa de programas/fichas (id, nombre, codigo_ficha).

6.4 THE Sistema SHALL responder a todos los endpoints de catálogos en menos de 500 ms bajo carga normal (< 100 registros por tabla).

6.5 IF una tabla de catálogo está vacía, THEN THE Sistema SHALL retornar HTTP 200 con una lista vacía `[]` en lugar de HTTP 404.

---

### Acceptance Tests

#### PA-01 — Registro completo de actividad con derivación de trimestre
Dado que la base de datos contiene al menos una dimensión y una coordinación válidas, cuando el Profesional de Bienestar registra una actividad con fecha_ejecucion = "2026-05-15", el sistema debe persistir la actividad con `trimestre_calculado = 'T2'` y `anio_calculado = 2026` y retornar HTTP 201.

#### PA-02 — Registro de cobertura con validación de beneficiarios
Dado que existe una actividad válida y un programa válido, cuando el Profesional registra cobertura con masculinos=5, femeninos=3, no_binarios=0, el sistema debe retornar HTTP 201 con `total_beneficiarios = 8`. Si se intenta registrar masculinos=0, femeninos=0, no_binarios=0, el sistema debe retornar HTTP 422.

#### PA-03 — Exportación PDF con datos correctos
Dado que existen actividades con cobertura en T2-2026, cuando el Coordinador solicita `POST /api/v1/reportes/exportar` con anio=2026, trimestre="T2", formato="pdf", el sistema debe retornar un archivo PDF con Content-Type `application/pdf` que contenga los mismos totales de beneficiarios que la base de datos.

#### PA-04 — Exportación Excel con datos correctos
Dado las mismas condiciones de PA-03, cuando el Coordinador solicita formato="excel", el sistema debe retornar un archivo `.xlsx` con Content-Type `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` cuyos valores numéricos coincidan exactamente con los almacenados en la base de datos.

#### PA-05 — Dashboard con datos y sin datos
Dado que existen actividades registradas, cuando el Coordinador accede al dashboard, el frontend debe mostrar KPIs, gráficos y ranking correctamente sin errores de consola. Dado que no existen actividades, el frontend debe mostrar "Sin datos disponibles" sin errores de consola.

#### PA-06 — Filtros de indicadores combinados
Dado que existen actividades en múltiples trimestres y dimensiones, cuando el Directivo consulta `GET /api/v1/analytics/indicadores?anio=2026&trimestre=T2&dimension=1`, el sistema debe retornar únicamente los indicadores del T2-2026 de la dimensión 1, sin mezclar datos de otros períodos o dimensiones.
