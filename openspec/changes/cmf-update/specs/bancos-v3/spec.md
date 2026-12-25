# Spec Delta

## Purpose

El cliente cubre los reportes bancarios e indicadores públicos de v3 mediante filtros explícitos. La [matriz de rutas](../../routes.md) identifica las 111 combinaciones de Bancos y separa la evidencia documental del contraste experimental.

## ADDED Requirements

### Requirement: BAN-01 Estados financieros

`balance` e `income_statement` SHALL admitir los seis conjuntos de filtros de año y las dos variantes de periodo histórico de la matriz por cada estado. Los códigos de institución y cuenta son cadenas que conservan los ceros iniciales. Un mes válido se representa con dos dígitos. Cada combinación válida selecciona una sola ruta.

#### Scenario: Seis variantes para un mismo recurso

- **WHEN** se consultan por separado las filas BAL-01 a BAL-06 y ER-01 a ER-06 de la matriz
- **THEN** cada método envía exactamente la ruta de su fila, sin replicar año, mes, banco o cuenta en la consulta HTTP
- **AND** si se especifica solo una cuenta para el año, la operación cubre las instituciones que devuelva la CMF sin iterar por banco

#### Scenario: Fecha individual y ceros iniciales

- **WHEN** se invoca `balance(year=2025, month=9, bank="001", account="1000000")`
- **THEN** el sufijo es `balances/2025/09/cuentas/1000000/instituciones/001`
- **AND** omitir `month` selecciona la ruta anual, sin doce consultas mensuales

#### Scenario: Periodo histórico predefinido

- **WHEN** se usa `period="periodo3"` junto con `month` y `bank`, con o sin cuenta
- **THEN** la selección sigue BAL-07, BAL-08, ER-07 o ER-08 según el estado y la cuenta
- **AND** combinar `year` con `period`, omitir el banco del periodo o pedir un año sin banco ni cuenta produce `CmfValidationError` antes de la red

### Requirement: BAN-02 Catálogos y fichas

`institutions` y `accounts` SHALL distinguir balance y resultados por `statement` y exigir año y mes explícitos. `profile`, `shareholders` y `officers` SHALL conservar las diferencias entre los tres recursos de fichas. Las variantes de omisión sin una plantilla inequívoca requieren resolución documental antes de su uso.

#### Scenario: Dos catálogos diferentes

- **WHEN** se solicitan las cuentas y las instituciones de octubre de 2026 para cada estado
- **THEN** las cuatro peticiones corresponden a BAL-09, BAL-10, ER-09 y ER-10 y nunca al mes calculado desde el reloj del equipo

#### Scenario: Fichas por institución

- **WHEN** se consultan perfil, accionistas e integrantes de la institución `001` para el mismo mes
- **THEN** se respetan FIC-01 a FIC-03 y solo la ruta de accionistas incluye el sufijo `ficha`
- **AND** `officers(bank="001", year=2025, month=9)` usa `integrantes/instituciones/001/anhos/2025/meses/09` sin barra final y sin un segundo envío para probar la forma equivalente
- **AND** un código de dos dígitos o el entero `1` no se convierte silenciosamente en `"001"`

### Requirement: BAN-03 Adecuación de capital

`capital` SHALL distinguir consulta mensual y últimos periodos. `capital_components` SHALL permitir el conjunto completo, tres grupos y sus diez detalles enumerados en CAP-07 a CAP-20. `"999"` representa el sistema cuando lo admite la CMF. La falta de cobertura reciente jamás habilita el reemplazo automático por indicadores de BEST.

#### Scenario: Indicador mensual y regresión

- **WHEN** se pide `capital(indicator="irs", bank="001", last=12)`
- **THEN** se usa la ruta de regresión de IRS
- **AND** solicitar simultáneamente `last` y una fecha, o pedir `capbas` como indicador mensual sin una ruta documentada, falla localmente

#### Scenario: Detalle asociado a su grupo

- **WHEN** se pide `group="activos"` y `detail="apc"` para un banco y mes
- **THEN** el sufijo termina en `componentes/activos/apc`
- **AND** el detalle `pv` para ese mismo grupo falla localmente sin probar rutas alternativas

#### Scenario: Historia limitada o fallo del servicio

- **WHEN** la respuesta exitosa termina en noviembre de 2020 o contiene una fecha en una estructura anidada
- **THEN** se conserva íntegra, sin completar meses ni actualizar el periodo
- **AND** un HTTP 500 de componentes se clasifica como error del servicio, sin inferir que la clave expiró ni que el dato es cero

### Requirement: BAN-04 Indicadores financieros

`indicator` SHALL aceptar los códigos `dolar`, `euro`, `ipc`, `tip`, `tmc`, `uf` y `utm` con exactamente un modo temporal admitido por la matriz. Respetará fechas individuales, anteriores, posteriores y rangos según cada recurso. Solo las rutas con consulta vigente explícita permiten omitir el filtro temporal.

#### Scenario: Granularidad del rango

- **WHEN** se pide `indicator("dolar", start="2025-01-01", end="2025-01-31")`
- **THEN** se genera la ruta diaria de DOL-11 con `dias_i` y `dias_f`
- **AND** dos extremos mensuales seleccionan DOL-12, sin convertirlos a días

#### Scenario: Combinaciones inadmisibles

- **WHEN** se mezclan `before` y `after`, se usa solo un extremo, se invierte el rango o se ingresa un día para IPC
- **THEN** la validación falla antes de consumir cuota
- **AND** la solicitud de TAB UF 360 se identifica como recurso suspendido y no produce tráfico ni llamadas a terceros

#### Scenario: Rango diario del euro

- **WHEN** se invoca `indicator("euro", start="2025-09-02", end="2025-10-08")`
- **THEN** EUR-11 usa `euro/periodo/2025/09/dias_i/02/2025/10/dias_f/08` una sola vez
- **AND** los formatos sin marcadores nunca se prueban y las granularidades mensual y anual conservan sus rutas propias

#### Scenario: IPC y UTM posteriores a un mes

- **WHEN** se pide `indicator(code, after="2025-09")` con `code` igual a `"ipc"` o `"utm"`
- **THEN** IPC-05 y UTM-05 separan año y mes en `posteriores/2025/09`
- **AND** el cliente conserva todas las observaciones recibidas, incluso las que se extienden más allá del último periodo contrastado o del reloj local

#### Scenario: Intervalos de IPC y UTM

- **WHEN** se consultan por separado los intervalos de septiembre a octubre de 2025 y de 2024 a 2025 con ambos indicadores
- **THEN** las filas IPC-08, UTM-08, IPC-09 y UTM-09 usan respectivamente el sufijo de rango mensual `periodo/2025/09/2025/10` o anual `periodo/2024/2025`
- **AND** `anteriores` se reserva para `before` y no se usa como alternativa tras un error

#### Scenario: Distinción entre año y mes en TIP

- **WHEN** se solicitan `indicator("tip", after="2025")` e `indicator("tip", after="2025-09")`
- **THEN** TIP-06 selecciona `tip/posteriores/2025` y TIP-04 selecciona `tip/posteriores/2025/09`, con un GET por operación
- **AND** la primera forma pide lo posterior al cierre de 2025 y la segunda lo posterior a septiembre, sin recortar ni deduplicar las distintas tasas por fecha

#### Scenario: TMC posterior al cierre de un año

- **WHEN** se solicita `indicator("tmc", after="2025")`
- **THEN** TMC-06 envía un único GET con el sufijo `tmc/posteriores/2025`
- **AND** no se agrega un mes implícito ni se limita el resultado a un número predefinido de tasas

#### Scenario: TMC posterior a dos cortes mensuales

- **WHEN** se invoca por separado `indicator("tmc", after="2025-09")` e `indicator("tmc", after="2025-10")`
- **THEN** TMC-04 envía respectivamente `tmc/posteriores/2025/09` y `tmc/posteriores/2025/10`, con un GET por llamada y sin recurrir a TMC-06
- **AND** se entrega cada respuesta íntegra, sin filtrar localmente, agrupar por mes ni eliminar tasas con la misma fecha

#### Scenario: Comprobación del filtro mensual sin depender de cantidades históricas

- **GIVEN** datos de prueba con varias tasas por fecha y observaciones en octubre de 2025, noviembre de 2025 y enero de 2026
- **WHEN** la prueba compara cada resultado de TMC-04 con el control del periodo posterior al corte solicitado
- **THEN** la diferencia entre los resultados de septiembre y octubre coincide exactamente con las tasas de octubre, preservando la multiplicidad por fecha, tipo y valor
- **AND** la prueba detecta un mes ignorado aunque el servidor responda 200. El control es externo al SDK y los conteos históricos de la [matriz](../../routes.md) no se codifican como límites
