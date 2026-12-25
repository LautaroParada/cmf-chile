# Proposal

## Why

En Bancos v3, pequeños cambios de filtros exigen rutas distintas. Un paquete público de Python puede cubrir esas combinaciones y las operaciones de APIBEST sin que cada desarrollador programe URLs ni dependa del entorno de un proyecto financiero.

## What Changes

- Publicar una interfaz tipada con dos clientes independientes, `CmfBancos` y `CmfBest`, agrupables mediante `CMF().bancos` y `CMF().best`. Cada uno exige solo su credencial al usarlo.
- Cubrir todas las operaciones públicas documentadas de Bancos v3 y APIBEST v1. Una tabla enlaza operación, filtros, plantilla, fuente y prueba. Un método resuelve varias rutas sin seleccionar otra API.
- Devolver el JSON completo por defecto y permitir el cuerpo en bytes. Conservar metadatos, nulos, duplicados, orden de registros y tipos de origen. Mantener XML y JSONP de v3 como bytes, sin ejecutar contenido.
- Establecer límites de tiempo, errores seguros, reintentos optativos y una instalación reproducible en entornos limpios.
- **BREAKING** Se acordaron cuatro decisiones para la versión mayor. Adoptar Python 3.11 como mínimo, migrar los nombres públicos al inglés retirando los anteriores, entregar el JSON completo y usar 20 segundos por defecto por intento. Se conserva el import de `CmfBancos`. Se requiere una guía de migración para los 23 métodos previos.
- Cubrir las 117 combinaciones de la [matriz](routes.md) mediante 13 métodos. Las modalidades anual y mensual de TMC se seleccionan mediante la precisión de `after`. Las diez discrepancias originales de Bancos quedan resueltas.
- Exigir pruebas de regresión de los filtros, la integridad de las respuestas, la protección de credenciales y el bloqueo de redirecciones. Conservar un estado HTTP válido ya recibido si ocurre un fallo posterior.

## Capabilities

### New Capabilities

- `client-auth` — selección del proveedor, construcción diferida y aislamiento de credenciales.
- `bancos-v3` — reportes, fichas, capital e indicadores con rutas deterministas.
- `best-v1` — series, cuadros y consumo del usuario.
- `http-contract` — transporte, respuesta fiel y tratamiento seguro de fallos.
- `distribution` — empaquetado, compatibilidad, documentación y cobertura trazable.

### Modified Capabilities

Ninguna. Esta es la primera propuesta OpenSpec del repositorio.

## Impact

Base de revisión [main en c347efe](https://github.com/LautaroParada/cmf-chile/tree/c347efed9e8cda359e5ec13ecc6f8f859db539d9). El cliente actual usa `requests`, `dateutil` y extrae una sección del JSON. Se propone que `requests` sea la única dependencia directa de ejecución. El prototipo de diagnóstico es evidencia separada, sin integrarlo a esta rama.

Quedan fuera REDEC, selección automática de fuentes, consultas masivas implícitas, IA, búsqueda semántica, almacenamiento, caché de datos, conversiones a DataFrame, deduplicación y análisis financiero. La aplicación consumidora decide qué hacer con los datos.

**Estado** — Tercera revisión lista para aprobación. La matriz incluye 105 formas documentadas y 12 contrastadas en el diagnóstico de discrepancias, sin filas pendientes. Los resultados de las dos ejecuciones locales respaldan las decisiones de diseño. Falta implementar el SDK y comprobar su contrato. La aprobación del propietario precede al desarrollo. La fusión y la publicación son decisiones posteriores.
