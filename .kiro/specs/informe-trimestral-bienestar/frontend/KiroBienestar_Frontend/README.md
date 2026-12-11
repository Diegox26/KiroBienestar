# KiroBienestar — Frontend de simulación

Frontend estático basado en los 15 mockups entregados. Tecnologías: HTML5, CSS3, JavaScript y Bootstrap 5.

## Ejecutar
1. Descomprimir el proyecto.
2. Abrir `index.html` en un navegador moderno. Para evitar restricciones del navegador, se recomienda usar Live Server en VS Code.
3. Ingresar con cualquiera de los roles de demostración. No se requiere contraseña real.

## Usuarios de demostración
- Profesional: `profesional@kirobienestar.local`
- Coordinador: `coordinador@kirobienestar.local`
- Directivo: `directivo@kirobienestar.local`

La contraseña de demostración puede ser cualquier texto.

## Funcionalidades simuladas
- Inicio de sesión por rol.
- Registro, edición, consulta y eliminación de actividades con los campos del mockup.
- Registro y consulta de cobertura por actividad, coordinación, programa, aprendices y códigos de ficha.
- Dashboard con indicadores y gráficos.
- Consulta de indicadores con filtros.
- Consolidado trimestral.
- Exportación CSV compatible con Excel y vista de impresión para guardar como PDF.
- Persistencia de datos de prueba mediante `localStorage`.

## Importante
Este frontend NO está conectado a FastAPI ni a SQLite. Los datos se guardan únicamente en el navegador. Los archivos `js/api.js` y `js/store.js` aíslan la simulación para facilitar su reemplazo por llamadas reales a `/api/v1/` cuando se integre el backend.

Los catálogos iniciales (dimensiones, coordinaciones, programas y tipos) son ficticios y deben reemplazarse por los catálogos oficiales.
