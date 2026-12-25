# Spec Delta

## Purpose

El SDK se distribuye como paquete de Python utilizable en distintos proyectos y sistemas operativos. La documentación de cobertura permite verificar lo que el paquete promete y lo que aún necesita evidencia.

## ADDED Requirements

### Requirement: DIST-01 Instalación de propósito general

La distribución SHALL ser instalable desde un wheel de Python puro o desde el archivo fuente, con nombre previsto `cmf-chile`, import `cmf` y mínimo Python 3.11 declarado mediante `requires-python = ">=3.11"`. Solo `requests` será una dependencia directa obligatoria de ejecución. Las herramientas de desarrollo, pruebas y compilación quedan separadas.

#### Scenario: Instalación independiente del clon

- **WHEN** se instala cada artefacto en un entorno limpio y se ejecuta fuera del repositorio en Windows, Linux y macOS
- **THEN** se pueden importar los tres clientes sin configurar credenciales, descargar catálogos ni disponer de archivos privados
- **AND** metadatos y contenido de ambos artefactos excluyen secretos, datos del usuario, herramientas de planificación y dependencias analíticas

#### Scenario: Mínimo de distribución independiente de la máquina de desarrollo

- **WHEN** se construyen los artefactos con una versión compatible como Python 3.13 y se comprueban sus metadatos
- **THEN** ambos declaran `Requires-Python: >=3.11`, sin fijar la versión local ni imponerle un techo al paquete
- **AND** la instalación se verifica en Python 3.11 y se comprueba que el instalador rechaza una versión inferior por el mínimo declarado

#### Scenario: Aplicación sin entorno de desarrollo

- **WHEN** el consumidor solo instala el paquete y sus dependencias de ejecución
- **THEN** puede consultar ambos proveedores por separado, sin instalar herramientas de pruebas, gestores de archivos locales ni bases de datos
- **AND** la biblioteca no crea archivos ni altera la configuración de registros de la aplicación

### Requirement: DIST-02 Documentación verificable

El SDK SHALL ofrecer firmas públicas tipadas, ayuda de cada parámetro, combinaciones válidas, ejemplos por proveedor y una matriz que asocie cada operación con un método, filtros, ruta sin credenciales, fuente y prueba identificable. Una variante sin respaldo no se anunciará como operativa.

#### Scenario: Control de cobertura

- **WHEN** se comprueba la versión candidata contra [la matriz](../../routes.md)
- **THEN** cada fila tiene un identificador único, una prueba de contrato con transporte simulado y un estado de verificación separado
- **AND** se informa cuántas rutas están documentadas, contrastadas, suspendidas o pendientes y se bloquea una afirmación de cobertura completa con casos sin resolver

#### Scenario: Alcance y evidencia de la revisión para aprobación

- **WHEN** se cotejan las combinaciones públicas con la [matriz](../../routes.md) de esta revisión
- **THEN** hay 117 IDs únicos con 117 selecciones positivas previstas, 111 de Bancos y 6 de BEST, distribuidas en 13 métodos
- **AND** las 105 filas documentadas y las 12 contrastadas suman 117 sin pendientes. Los rechazos por filtros inválidos y recursos suspendidos se prueban aparte
- **AND** el informe distingue el diagnóstico previo de la validación del SDK. Una incorporación posterior exige actualizar matriz y pruebas juntas

#### Scenario: Consumo de API durante las pruebas

- **WHEN** se ejecuta el conjunto predeterminado de pruebas
- **THEN** no se necesitan claves, no se consulta la CMF y no se consumen cuotas
- **AND** las pruebas reales requieren activación explícita, credencial del servicio seleccionado y un presupuesto de llamadas conocido

### Requirement: DIST-03 Migración y control de cambios

La nueva versión SHALL conservar `from cmf import CmfBancos` y documentar la migración de los 23 métodos de negocio de la base, los cambios de parámetros, los valores temporales implícitos y la forma de leer la respuesta completa. La versión mayor retira los nombres anteriores, adopta métodos en inglés y entrega la raíz JSON completa. Se mantiene la aprobación previa a su implementación.

#### Scenario: Usuario del cliente anterior

- **WHEN** un usuario busca `bs_institucion` o `get_dolares` en la guía
- **THEN** encuentra el método nuevo, los argumentos equivalentes, un ejemplo de transición y la diferencia de estructura que debe tener en cuenta
- **AND** cualquier caso sin equivalencia exacta se documenta como tal

#### Scenario: Separación de la investigación

- **WHEN** se revisan interfaz, dependencias y efectos observables de una llamada
- **THEN** no hay planificador, persistencia, elección automática entre proveedores, indicadores derivados ni conversiones a DataFrame en el núcleo

### Requirement: DIST-04 Exclusión de secretos

La distribución SHALL documentar `API_CMF` y `API_CMF_BEST` en una plantilla vacía, excluir archivos privados del control de versiones y evitar secretos reales en ejemplos, paquetes, pruebas e informes.

#### Scenario: Preparación de una versión

- **WHEN** se verifica el índice de Git y se inspeccionan el wheel y el paquete fuente
- **THEN** `.env`, sus variantes privadas, credenciales y registros quedan excluidos
- **AND** el único archivo de entorno versionable es `.env.example` con las dos entradas vacías y la publicación requiere autorización específica
