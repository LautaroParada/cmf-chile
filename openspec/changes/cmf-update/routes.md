# Matriz de rutas y pruebas de contrato

Corte documental del 25 de diciembre de 2026. El objetivo es cubrir todas las operaciones públicas documentadas de ambas versiones. Esta matriz es la base de diseño y revisión. No se han ejecutado pruebas de red para esta propuesta.

| Proveedor | Métodos de consulta | Variantes candidatas | D | C |
| --- | ---: | ---: | ---: | ---: |
| Bancos v3 | 10 | 109 | 99 | 10 |
| APIBEST v1 | 3 | 6 | 6 | 0 |
| Total | 13 | 115 | 105 | 10 |

## Cómo se lee

Cada fila representa una combinación distinta de recurso y filtros, con un ejemplo concreto. El identificador se conserva en la prueba futura `test_route[ID]` y en el registro de comprobaciones reales. Se compara el método GET, el host, la ruta exacta, los filtros de formato y el canal de autenticación. El valor de una clave nunca forma parte del registro. Las muestras ilustran el armado de la URL y no garantizan datos para un periodo o código concreto.

- **D** significa que la fuente enlazada permite definir la forma de la consulta. Falta probar el contrato y separar esa evidencia de la disponibilidad real de datos.
- **C** identifica una contradicción entre la plantilla, el ejemplo o la base actual. El sufijo es una hipótesis. Hasta resolverla, la prueba debe comprobar el rechazo local sin tráfico. Para habilitarla se exige fuente corregida o evidencia autorizada, revisión del cambio y prueba del sufijo definitivo.
- Los prefijos son `https://api.cmfchile.cl/api-sbifv3/recursos_api/` y `https://apibest.cmfchile.cl/api/v1/`. Las rutas se muestran sin la consulta de autenticación ni las cabeceras. Véanse [diseño](design.md) y [credenciales](specs/client-auth/spec.md).
- Se cuenta una forma por recurso y selector. Variar banco, código, fecha, cantidad, formato o valor de `periodo1` a `periodo3` dentro de una misma forma no añade una fila. Una misma plantilla repetida en la guía cuenta una vez. Los nombres de series y cuadros son datos.
- La fecha explícita se envía con la precisión pedida. En estados, `periodo1`, `periodo2` y `periodo3` son selectores históricos del proveedor. El SDK no calcula sus años ni emula una consulta histórica con llamadas individuales.

## Discrepancias que requieren resolución

| ID | Contraste requerido |
| --- | --- |
| FIC-03 | Confirmar la barra final de integrantes. La plantilla y el ejemplo de la ficha difieren. |
| EUR-11 | La plantilla de rango diario presenta campos contiguos, el ejemplo usa segmentos numéricos y el cliente anterior utiliza `dias_i` y `dias_f`. Confirmar separadores y marcadores. |
| IPC-05, UTM-05 | Verificar la separación de `posteriores` y el año en la variante mensual. |
| IPC-08, IPC-09, UTM-08, UTM-09 | La plantilla muestra `anteriores` y el ejemplo de intervalo usa `periodo`. Verificar por indicador y granularidad. |
| TIP-04, TMC-04 | Contrastar la forma anual de la plantilla con el ejemplo mensual de `posteriores`. Si ambas son válidas, registrar filas separadas. |

## Límites del inventario

- En [capital](https://api.cmfchile.cl/documentacion/Adecuacion-Capital.html) y [fichas](https://api.cmfchile.cl/documentacion/Fichas.html) se mencionan omisiones de parámetros. Antes de completar el inventario hay que aclarar qué segmentos se eliminan al omitir institución o periodo y en qué operaciones. Registrar cada forma respaldada y sus pruebas. No extrapolar `999` fuera de los recursos que admiten el agregado del sistema.
- [TAB UF 360](https://api.cmfchile.cl/documentacion/Tasa-TAB-UF-360.html) se registra como suspendida fuera del denominador. Su selección debe generar un error local identificable. Una fecha diaria de UF no implica que exista un rango diario con la gramática del dólar.
- El diagnóstico previo del propietario observó capital básico hasta noviembre de 2020 y HTTP 500 en componentes para dos periodos posteriores. Es una observación acotada. No fija el último mes válido, ni justifica cambiar de fuente. Registrar por separado fecha consultada, respuesta y alcance temporal.
- Antes de afirmar cobertura completa, contrastar el índice vigente con estas filas, resolver las omisiones y discrepancias y publicar por separado evidencia documental, prueba simulada y verificación real. La ausencia de datos, una cuota agotada o un error de servidor no confirman una ruta por sí solos.

## BAL · [Balances](https://api.cmfchile.cl/documentacion/Balance-Mensual-de-Bancos.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| BAL-01 | `balance(year=2025, bank="001")` | `balances/2025/instituciones/001` | D |
| BAL-02 | `balance(year=2025, month=9, bank="001")` | `balances/2025/09/instituciones/001` | D |
| BAL-03 | `balance(year=2025, account="1000000")` | `balances/2025/cuentas/1000000` | D |
| BAL-04 | `balance(year=2025, month=9, account="1000000")` | `balances/2025/09/cuentas/1000000` | D |
| BAL-05 | `balance(year=2025, bank="001", account="1000000")` | `balances/2025/cuentas/1000000/instituciones/001` | D |
| BAL-06 | `balance(year=2025, month=9, bank="001", account="1000000")` | `balances/2025/09/cuentas/1000000/instituciones/001` | D |
| BAL-07 | `balance(period="periodo3", month=9, bank="001")` | `balances/periodo3/09/instituciones/001` | D |
| BAL-08 | `balance(period="periodo3", month=9, bank="001", account="1000000")` | `balances/periodo3/09/cuentas/1000000/instituciones/001` | D |
| BAL-09 | `institutions(statement="balance", year=2025, month=9)` | `balances/2025/09/instituciones` | D |
| BAL-10 | `accounts(statement="balance", year=2025, month=9)` | `balances/2025/09/cuentas` | D |

## ER · [Estados de resultados](https://api.cmfchile.cl/documentacion/Estado-de-Resultados-de-Bancos.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| ER-01 | `income_statement(year=2025, bank="001")` | `resultados/2025/instituciones/001` | D |
| ER-02 | `income_statement(year=2025, month=9, bank="001")` | `resultados/2025/09/instituciones/001` | D |
| ER-03 | `income_statement(year=2025, account="4100000")` | `resultados/2025/cuentas/4100000` | D |
| ER-04 | `income_statement(year=2025, month=9, account="4100000")` | `resultados/2025/09/cuentas/4100000` | D |
| ER-05 | `income_statement(year=2025, bank="001", account="4100000")` | `resultados/2025/cuentas/4100000/instituciones/001` | D |
| ER-06 | `income_statement(year=2025, month=9, bank="001", account="4100000")` | `resultados/2025/09/cuentas/4100000/instituciones/001` | D |
| ER-07 | `income_statement(period="periodo3", month=9, bank="001")` | `resultados/periodo3/09/instituciones/001` | D |
| ER-08 | `income_statement(period="periodo3", month=9, bank="001", account="4100000")` | `resultados/periodo3/09/cuentas/4100000/instituciones/001` | D |
| ER-09 | `institutions(statement="income", year=2025, month=9)` | `resultados/2025/09/instituciones` | D |
| ER-10 | `accounts(statement="income", year=2025, month=9)` | `resultados/2025/09/cuentas` | D |

## FIC · [Fichas](https://api.cmfchile.cl/documentacion/Fichas.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| FIC-01 | `profile(bank="001", year=2025, month=9)` | `perfil/instituciones/001/2025/09` | D |
| FIC-02 | `shareholders(bank="001", year=2025, month=9)` | `accionistas/instituciones/001/anhos/2025/meses/09/ficha` | D |
| FIC-03 | `officers(bank="001", year=2025, month=9)` | `integrantes/instituciones/001/anhos/2025/meses/09` | C |

## CAP · [Adecuación de capital](https://api.cmfchile.cl/documentacion/Adecuacion-Capital.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| CAP-01 | `capital(indicator="irs", bank="001", year=2025, month=9)` | `adecuacion/anhos/2025/meses/09/instituciones/001/indicadores/irs` | D |
| CAP-02 | `capital(indicator="ire", bank="001", year=2025, month=9)` | `adecuacion/anhos/2025/meses/09/instituciones/001/indicadores/ire` | D |
| CAP-03 | `capital(indicator="capbas", bank="001", last=12)` | `adecuacion/regresionmensual/12/instituciones/001/indicadores/capbas` | D |
| CAP-04 | `capital(indicator="patefe", bank="001", last=12)` | `adecuacion/regresionmensual/12/instituciones/001/indicadores/patefe` | D |
| CAP-05 | `capital(indicator="irs", bank="001", last=12)` | `adecuacion/regresionmensual/12/instituciones/001/indicadores/irs` | D |
| CAP-06 | `capital(indicator="ire", bank="001", last=12)` | `adecuacion/regresionmensual/12/instituciones/001/indicadores/ire` | D |
| CAP-07 | `capital_components(bank="001", year=2025, month=9)` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes` | D |
| CAP-08 | `capital_components(bank="001", year=2025, month=9, group="activos")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/activos` | D |
| CAP-09 | `capital_components(bank="001", year=2025, month=9, group="patrimonioefectivo")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/patrimonioefectivo` | D |
| CAP-10 | `capital_components(bank="001", year=2025, month=9, group="limites")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/limites` | D |
| CAP-11 | `capital_components(bank="001", year=2025, month=9, group="activos", detail="apc")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/activos/apc` | D |
| CAP-12 | `capital_components(bank="001", year=2025, month=9, group="activos", detail="atc")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/activos/atc` | D |
| CAP-13 | `capital_components(bank="001", year=2025, month=9, group="patrimonioefectivo", detail="cb")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/patrimonioefectivo/cb` | D |
| CAP-14 | `capital_components(bank="001", year=2025, month=9, group="patrimonioefectivo", detail="pv")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/patrimonioefectivo/pv` | D |
| CAP-15 | `capital_components(bank="001", year=2025, month=9, group="patrimonioefectivo", detail="bs")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/patrimonioefectivo/bs` | D |
| CAP-16 | `capital_components(bank="001", year=2025, month=9, group="patrimonioefectivo", detail="im")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/patrimonioefectivo/im` | D |
| CAP-17 | `capital_components(bank="001", year=2025, month=9, group="patrimonioefectivo", detail="ad")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/patrimonioefectivo/ad` | D |
| CAP-18 | `capital_components(bank="001", year=2025, month=9, group="limites", detail="bs_cb")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/limites/bs_cb` | D |
| CAP-19 | `capital_components(bank="001", year=2025, month=9, group="limites", detail="im_cb")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/limites/im_cb` | D |
| CAP-20 | `capital_components(bank="001", year=2025, month=9, group="limites", detail="pv_ap")` | `adecuacion/anhos/2025/meses/09/instituciones/001/componentes/limites/pv_ap` | D |

## DOL · [Dólar](https://api.cmfchile.cl/documentacion/Dolar.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| DOL-01 | `indicator("dolar")` | `dolar` | D |
| DOL-02 | `indicator("dolar", period="2025")` | `dolar/2025` | D |
| DOL-03 | `indicator("dolar", period="2025-09")` | `dolar/2025/09` | D |
| DOL-04 | `indicator("dolar", period="2025-09-02")` | `dolar/2025/09/dias/02` | D |
| DOL-05 | `indicator("dolar", after="2025")` | `dolar/posteriores/2025` | D |
| DOL-06 | `indicator("dolar", after="2025-09")` | `dolar/posteriores/2025/09` | D |
| DOL-07 | `indicator("dolar", after="2025-09-02")` | `dolar/posteriores/2025/09/dias/02` | D |
| DOL-08 | `indicator("dolar", before="2025")` | `dolar/anteriores/2025` | D |
| DOL-09 | `indicator("dolar", before="2025-09")` | `dolar/anteriores/2025/09` | D |
| DOL-10 | `indicator("dolar", before="2025-09-02")` | `dolar/anteriores/2025/09/dias/02` | D |
| DOL-11 | `indicator("dolar", start="2025-09-02", end="2025-10-08")` | `dolar/periodo/2025/09/dias_i/02/2025/10/dias_f/08` | D |
| DOL-12 | `indicator("dolar", start="2025-09", end="2025-10")` | `dolar/periodo/2025/09/2025/10` | D |
| DOL-13 | `indicator("dolar", start="2024", end="2025")` | `dolar/periodo/2024/2025` | D |

## EUR · [Euro](https://api.cmfchile.cl/documentacion/Euro.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| EUR-01 | `indicator("euro")` | `euro` | D |
| EUR-02 | `indicator("euro", period="2025")` | `euro/2025` | D |
| EUR-03 | `indicator("euro", period="2025-09")` | `euro/2025/09` | D |
| EUR-04 | `indicator("euro", period="2025-09-02")` | `euro/2025/09/dias/02` | D |
| EUR-05 | `indicator("euro", after="2025")` | `euro/posteriores/2025` | D |
| EUR-06 | `indicator("euro", after="2025-09")` | `euro/posteriores/2025/09` | D |
| EUR-07 | `indicator("euro", after="2025-09-02")` | `euro/posteriores/2025/09/dias/02` | D |
| EUR-08 | `indicator("euro", before="2025")` | `euro/anteriores/2025` | D |
| EUR-09 | `indicator("euro", before="2025-09")` | `euro/anteriores/2025/09` | D |
| EUR-10 | `indicator("euro", before="2025-09-02")` | `euro/anteriores/2025/09/dias/02` | D |
| EUR-11 | `indicator("euro", start="2025-09-02", end="2025-10-08")` | `euro/periodo/2025/09/02/2025/10/08` | C |
| EUR-12 | `indicator("euro", start="2025-09", end="2025-10")` | `euro/periodo/2025/09/2025/10` | D |
| EUR-13 | `indicator("euro", start="2024", end="2025")` | `euro/periodo/2024/2025` | D |

## IPC · [Índice de precios al consumidor](https://api.cmfchile.cl/documentacion/IPC.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| IPC-01 | `indicator("ipc")` | `ipc` | D |
| IPC-02 | `indicator("ipc", period="2025")` | `ipc/2025` | D |
| IPC-03 | `indicator("ipc", period="2025-09")` | `ipc/2025/09` | D |
| IPC-04 | `indicator("ipc", after="2025")` | `ipc/posteriores/2025` | D |
| IPC-05 | `indicator("ipc", after="2025-09")` | `ipc/posteriores/2025/09` | C |
| IPC-06 | `indicator("ipc", before="2025")` | `ipc/anteriores/2025` | D |
| IPC-07 | `indicator("ipc", before="2025-09")` | `ipc/anteriores/2025/09` | D |
| IPC-08 | `indicator("ipc", start="2025-09", end="2025-10")` | `ipc/periodo/2025/09/2025/10` | C |
| IPC-09 | `indicator("ipc", start="2024", end="2025")` | `ipc/periodo/2024/2025` | C |

## TIP · [Tasa de interés promedio](https://api.cmfchile.cl/documentacion/TIP.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| TIP-01 | `indicator("tip", period="2025")` | `tip/2025` | D |
| TIP-02 | `indicator("tip", period="2025-09")` | `tip/2025/09` | D |
| TIP-03 | `indicator("tip", before="2025-09")` | `tip/anteriores/2025/09` | D |
| TIP-04 | `indicator("tip", after="2025-09")` | `tip/posteriores/2025/09` | C |
| TIP-05 | `indicator("tip", start="2025-09", end="2025-10")` | `tip/periodo/2025/09/2025/10` | D |

## TMC · [Tasa de interés máxima convencional](https://api.cmfchile.cl/documentacion/TMC.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| TMC-01 | `indicator("tmc", period="2025")` | `tmc/2025` | D |
| TMC-02 | `indicator("tmc", period="2025-09")` | `tmc/2025/09` | D |
| TMC-03 | `indicator("tmc", before="2025-09")` | `tmc/anteriores/2025/09` | D |
| TMC-04 | `indicator("tmc", after="2025-09")` | `tmc/posteriores/2025/09` | C |
| TMC-05 | `indicator("tmc", start="2025-09", end="2025-10")` | `tmc/periodo/2025/09/2025/10` | D |

## UF · [Unidad de fomento](https://api.cmfchile.cl/documentacion/UF.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| UF-01 | `indicator("uf")` | `uf` | D |
| UF-02 | `indicator("uf", period="2025")` | `uf/2025` | D |
| UF-03 | `indicator("uf", period="2025-09")` | `uf/2025/09` | D |
| UF-04 | `indicator("uf", period="2025-09-02")` | `uf/2025/09/dias/02` | D |
| UF-05 | `indicator("uf", after="2025")` | `uf/posteriores/2025` | D |
| UF-06 | `indicator("uf", after="2025-09")` | `uf/posteriores/2025/09` | D |
| UF-07 | `indicator("uf", after="2025-09-02")` | `uf/posteriores/2025/09/dias/02` | D |
| UF-08 | `indicator("uf", before="2025")` | `uf/anteriores/2025` | D |
| UF-09 | `indicator("uf", before="2025-09")` | `uf/anteriores/2025/09` | D |
| UF-10 | `indicator("uf", before="2025-09-02")` | `uf/anteriores/2025/09/dias/02` | D |
| UF-11 | `indicator("uf", start="2025-09", end="2025-10")` | `uf/periodo/2025/09/2025/10` | D |
| UF-12 | `indicator("uf", start="2024", end="2025")` | `uf/periodo/2024/2025` | D |

## UTM · [Unidad tributaria mensual](https://api.cmfchile.cl/documentacion/UTM.html)

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| UTM-01 | `indicator("utm")` | `utm` | D |
| UTM-02 | `indicator("utm", period="2025")` | `utm/2025` | D |
| UTM-03 | `indicator("utm", period="2025-09")` | `utm/2025/09` | D |
| UTM-04 | `indicator("utm", after="2025")` | `utm/posteriores/2025` | D |
| UTM-05 | `indicator("utm", after="2025-09")` | `utm/posteriores/2025/09` | C |
| UTM-06 | `indicator("utm", before="2025")` | `utm/anteriores/2025` | D |
| UTM-07 | `indicator("utm", before="2025-09")` | `utm/anteriores/2025/09` | D |
| UTM-08 | `indicator("utm", start="2025-09", end="2025-10")` | `utm/periodo/2025/09/2025/10` | C |
| UTM-09 | `indicator("utm", start="2024", end="2025")` | `utm/periodo/2024/2025` | C |

## BEST · APIBEST v1

Cada identificador enlaza su ficha de APIBEST. Se sustituyen `{S}` y `{T}` por los códigos públicos completos codificados como un segmento. Se preserva la identidad de cada código.

- `S = "CMF_CONT_MOR_90DMAS_CONSOL_CHV_STO_RAZ_PORC_MONT"` identifica una serie.
- `T = "CMF_CONT_MOR_90DMAS_CONSOL_STO_RAZ_PORC_MONT"` identifica un cuadro.
- [Límites](https://best.cmfchile.cl/api/limites) · [Códigos](https://best.cmfchile.cl/api/codigos) · [Autenticación](https://best.cmfchile.cl/api/autentificacion).

`last` permite de 1 a 100 periodos en series y de 1 a 12 en cuadros. Los rangos de series admiten hasta diez años y los de cuadros hasta doce meses. Se propone aceptar `start <= end <= aniversario`. El aniversario se obtiene sumando diez años o un año a la fecha inicial y, si ese día no existe, se usa el último día del mes de destino. Para cuadros, el 29 de febrero de 2024 daría como límite el 28 de febrero de 2025. Esta regla de borde es una decisión del SDK pendiente de comprobación. Verificar el aniversario y un día adicional antes de cerrar el contrato. La consulta de serie completa es independiente de un rango explícito.

| ID | Llamada al cliente | Sufijo GET | Estado |
| --- | --- | --- | --- |
| [BEST-01](https://best.cmfchile.cl/api/endpoints-series-all) | `series(code=S)` | `series/data/{S}` | D |
| [BEST-02](https://best.cmfchile.cl/api/endpoints-series-top) | `series(code=S, last=12)` | `series/data/{S}/top/12` | D |
| [BEST-03](https://best.cmfchile.cl/api/endpoints-series-range) | `series(code=S, start="2022-09-01", end="2026-10-31")` | `series/data/{S}/range/20220901/20261031` | D |
| [BEST-04](https://best.cmfchile.cl/api/endpoints-cuadros-top) | `tables(tag=T, last=12)` | `cuadros/data/{T}/top/12` | D |
| [BEST-05](https://best.cmfchile.cl/api/endpoints-cuadros-range) | `tables(tag=T, start="2025-01-01", end="2025-12-31")` | `cuadros/data/{T}/range/20250101/20251231` | D |
| [BEST-06](https://best.cmfchile.cl/api/endpoints-usuario) | `usage()` | `user/stats` | D |
