# Proposal

## Why

En Bancos v3, pequeños cambios de filtros exigen rutas distintas. Un paquete público de Python puede cubrir esas combinaciones y las operaciones de APIBEST sin que cada desarrollador programe URLs ni dependa del entorno de un proyecto financiero.

## What Changes

- Publicar una interfaz tipada con dos clientes independientes, `CmfBancos` y `CmfBest`, agrupables mediante `CMF().bancos` y `CMF().best`. Cada uno exige solo su credencial al usarlo.
- Cubrir todas las operaciones públicas documentadas de Bancos v3 y APIBEST v1. Una tabla enlaza operación, filtros, plantilla, fuente y prueba. Un método resuelve varias rutas sin seleccionar otra API.
- Devolver el JSON completo por defecto y permitir el cuerpo en bytes. Conservar metadatos, nulos, duplicados, orden de registros y tipos de origen. Mantener XML y JSONP de v3 como bytes, sin ejecutar contenido.
- Establecer límites de tiempo, errores seguros, reintentos optativos y una instalación reproducible en entornos limpios.
- **BREAKING** Se acordaron cuatro decisiones para la versión mayor. Adoptar Python 3.11 como mínimo, migrar los nombres públicos al inglés retirando los anteriores, entregar el JSON completo y usar 20 segundos por defecto por intento. Se conserva el import de `CmfBancos`. Se requiere una guía de migración para los 23 métodos previos.
- Incorporar las conclusiones del [diagnóstico de Bancos](routes.md) en una interfaz de 13 métodos. Se proponen 116 combinaciones de consulta de las 117 registradas. Solo `TMC-04`, posteriores a un mes, queda en espera de evidencia. La consulta anual de TMC es independiente.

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

**Estado** — Segunda revisión para aprobación del contrato completo. El diagnóstico local de 34 solicitudes resolvió nueve de las diez discrepancias iniciales y parte de la décima. Los recuentos describen el alcance del diseño. La implementación, la fusión y la publicación siguen pendientes. La protección de archivos privados en `.gitignore` se conserva.
