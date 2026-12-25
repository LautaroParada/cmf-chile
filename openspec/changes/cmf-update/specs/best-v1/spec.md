# Spec Delta

## Purpose

APIBEST v1 ofrece series, cuadros y estadísticas de consumo. El desarrollador elige la operación y el identificador, sin búsquedas ni transformaciones implícitas.

## ADDED Requirements

### Requirement: BES-01 Serie completa, reciente o por intervalo

`series(code, ...)` SHALL seleccionar una de tres modalidades. Sin filtros de tiempo se consulta la serie completa. `last` acepta enteros de 1 a 100. El par `start` y `end` delimita un rango ordenado de hasta diez años con fechas de calendario válidas. Ambas fechas se codifican como `YYYYMMDD`. La variante completa se envía tal cual, sin truncarla localmente.

#### Scenario: Código nuevo

- **GIVEN** un código de serie válido ausente de cualquier catálogo local
- **WHEN** se invoca `series(code)`
- **THEN** se realiza la petición BEST-01 con el código original en un segmento de ruta y se devuelve la respuesta del proveedor
- **AND** no se requiere una nueva versión del paquete por la aparición de una serie

#### Scenario: Límites de últimos periodos

- **WHEN** se usa `last=1` o `last=100`
- **THEN** se envía BEST-02 con la cantidad solicitada
- **AND** 0, 101, valores booleanos, decimales o su combinación con fechas se rechazan antes de enviar la solicitud

#### Scenario: Serie histórica

- **WHEN** se consulta una serie entre `2022-09-01` y `2026-10-31`
- **THEN** BEST-03 recibe `range/20220901/20261031` en una sola llamada
- **AND** se conservan los campos `serieInfo`, `valores` y cualquier campo que agregue la CMF

### Requirement: BES-02 Cuadros y límites temporales

`tables(tag, ...)` SHALL exigir `last` entre 1 y 12 o un rango de hasta doce meses. El SDK rechaza filtros incompatibles y nunca divide, recorta o cambia automáticamente un cuadro por consultas a series.

#### Scenario: Cuadros por cantidad

- **WHEN** se invoca `tables(tag, last=12)`
- **THEN** se usa BEST-04 con `top/12`
- **AND** una llamada sin selector, con `last=13` o con cantidad y rango falla con `CmfValidationError`

#### Scenario: Rango y duplicados

- **WHEN** se pide un cuadro desde `2025-01-01` hasta `2025-12-31`
- **THEN** BEST-05 envía ambos extremos a la CMF una sola vez
- **AND** la salida conserva el orden de las series, los valores nulos y cada elemento repetido, aunque parezcan duplicados

#### Scenario: Intervalo fuera de contrato

- **WHEN** se pide un cuadro desde `2025-01-01` hasta `2026-02-01` o un rango de serie superior a diez años
- **THEN** se informa qué límite se excedió sin tráfico ni fraccionamiento automático
- **AND** la regla de aniversario y el borde de fin de mes se aplican como se indica en [la matriz](../../routes.md)

### Requirement: BES-03 Estadísticas de uso

`usage()` SHALL permitir consultar únicamente a petición del usuario las estadísticas de la credencial BEST por BEST-06, sin exigir parámetros de series o cuadros.

#### Scenario: Consulta aislada de cuota

- **WHEN** se llama a `usage()`
- **THEN** se hace un GET a `/api/v1/user/stats` y se entrega su respuesta íntegra
- **AND** no se consulta ese recurso al iniciar el cliente ni como comprobación previa a otras operaciones

### Requirement: BES-04 Identificadores seguros y opacos

El SDK SHALL conservar identificadores válidos sin traducirlos, inferirlos ni concatenar nombres de instituciones. Los códigos se codifican como un único segmento. Debe rechazar cadenas vacías, caracteres de control, separadores URI y segmentos de navegación antes del transporte.

#### Scenario: Conservación del identificador

- **WHEN** un código contiene letras, números, guiones bajos o un signo de dólar
- **THEN** el valor de ese segmento decodificado una vez coincide exactamente con el código recibido
- **AND** entradas con barras, doble punto como segmento, signos de consulta o barras codificadas no pueden alterar el destino ni los filtros
