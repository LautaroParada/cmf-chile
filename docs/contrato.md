# Contraste documental R3 · 25 de diciembre de 2026

La [matriz aprobada](../openspec/changes/cmf-update/routes.md) es el inventario de ejemplos exactos por ID. Cada fila corresponde a `tests/test_routes.py::test_route[ID]`. Los parámetros y el sufijo se verifican contra un manifiesto independiente del SDK. D significa respaldo documental, V identifica el contraste histórico de una discrepancia. Ninguna de esas categorías certifica una ejecución de esta candidata.

| [Bancos v3](https://api.cmfchile.cl/documentacion/index.html) | Formas | Alcance y diferencias con las fichas |
|---|---:|---|
| [BAL](https://api.cmfchile.cl/documentacion/Balance-Mensual-de-Bancos.html) | 10 D | Seis filtros por año, dos históricos y dos catálogos. |
| [ER](https://api.cmfchile.cl/documentacion/Estado-de-Resultados-de-Bancos.html) | 10 D | Mismas selecciones para resultados. No se infiere el mes. |
| [FIC](https://api.cmfchile.cl/documentacion/Fichas.html) | 2 D, 1 V | Perfil, accionistas e integrantes. FIC-03 sigue el input sin barra final aunque el ejemplo incluye una. |
| [CAP](https://api.cmfchile.cl/documentacion/Adecuacion-Capital.html) | 20 D | Dos razones mensuales, cuatro regresiones, total, tres grupos y diez modificadores de detalle. La mención a UTM en el encabezado de recursos no define otra operación. |
| [DOL](https://api.cmfchile.cl/documentacion/Dolar.html) | 13 D | Cotización vigente, fecha, antes, después y rango por día, mes o año. |
| [EUR](https://api.cmfchile.cl/documentacion/Euro.html) | 12 D, 1 V | EUR-11 usa los marcadores diarios `dias_i` y `dias_f` en lugar de la plantilla ambigua. |
| [IPC](https://api.cmfchile.cl/documentacion/IPC.html) | 6 D, 3 V | IPC-05 separa año y mes. IPC-08 y 09 usan `periodo` para el rango mensual y anual. |
| [UTM](https://api.cmfchile.cl/documentacion/UTM.html) | 6 D, 3 V | UTM-05, 08 y 09 aplican las mismas tres decisiones. Se preserva todo mes anticipado. |
| [TIP](https://api.cmfchile.cl/documentacion/TIP.html) | 4 D, 2 V | TIP-04 y 06 distinguen el mes del cierre del año, aunque el input de posteriores solo indica el año. |
| [TMC](https://api.cmfchile.cl/documentacion/TMC.html) | 4 D, 2 V | TMC-04 y 06 reciben pruebas separadas. Se compara además septiembre con octubre por fecha, tipo y valor, sin fijar recuentos históricos. |
| [UF](https://api.cmfchile.cl/documentacion/UF.html) | 12 D | Existe consulta diaria individual. Los rangos son mensuales o anuales. |
| [TAB UF 360](https://api.cmfchile.cl/documentacion/Tasa-TAB-UF-360.html) | Excluida | Suspendida. Su selección produce un error local. |

FIC y CAP califican año, mes e institución de opcionales en el texto general, pero describen plantillas con estos segmentos y no precisan cómo retirar cada modificador por operación. R3 exige las entradas explícitas, salvo las regresiones por cantidad. Ambas fichas mencionan `999` para el sistema. Se admite allí como código literal, sin garantizar disponibilidad en cada subrecurso ni extender esa interpretación a balances y resultados. El código de tres dígitos no acredita la existencia de la institución. No se hacen peticiones exploratorias. La historia limitada observada en capital hasta noviembre de 2020 no impone una fecha de término.

| [APIBEST v1](https://best.cmfchile.cl/api/guia-documentacion) | Modalidades D | Límites |
|---|---|---|
| Series | [Completa](https://best.cmfchile.cl/api/endpoints-series-all), [últimas](https://best.cmfchile.cl/api/endpoints-series-top), [rango](https://best.cmfchile.cl/api/endpoints-series-range) | 1–100 periodos o diez años en un rango. |
| Cuadros | [Últimos](https://best.cmfchile.cl/api/endpoints-cuadros-top), [rango](https://best.cmfchile.cl/api/endpoints-cuadros-range) | 1–12 periodos o doce meses. |
| Usuario | [Consumo](https://best.cmfchile.cl/api/endpoints-usuario) | Solo a petición explícita. |

Se contrastaron las seis plantillas, su [autenticación](https://best.cmfchile.cl/api/autentificacion) y los [límites](https://best.cmfchile.cl/api/limites). R3 concreta el borde de calendario mediante el aniversario inclusivo, ajustado al último día disponible. Se ensayan el 29-02-2016 al 28-02-2026 para series y el 29-02-2024 al 28-02-2025 para cuadros. El día adicional se rechaza localmente. La evidencia del servicio se registra por separado.

En total hay 111 formas de Bancos (99 D y 12 V) y 6 D de BEST. Las diez discrepancias históricas abarcan doce filas V, sin P. Las pruebas negativas de filtros, representaciones, transporte, autenticación y selección de recursos se cuentan aparte. Los resultados reales, excepciones de disponibilidad y controles privados se mantienen fuera de Git.

## Límites de interoperabilidad observados el 25 de diciembre de 2026

Estas observaciones acotadas no cambian la gramática ni el inventario aprobado. El SDK conserva los resultados del servicio y nunca ajusta una consulta por su cuenta.

- **ER-06**. El ejemplo de resultados por año, mes, cuenta e institución de la ficha oficial devolvió una redirección HTTP 302. Variantes con otros bancos y fechas también redirigieron. Se conserva el estado mediante `CmfHTTPError`. No se sigue el destino.
- **CAP-03 a CAP-06**. Las regresiones de los cuatro indicadores incluyeron ambos meses extremos. Con `last=12` la respuesta abarcó trece meses consecutivos y con `last=1` abarcó dos. La ficha describe doce meses para el primer ejemplo. El cliente conserva la multiplicidad completa.
- **BEST-05**. El cuadro de referencia rechazó el inicio 2024-02-29 con HTTP 400, incluso con término 2025-01-31. El inicio 2024-02-28 funcionó con ese mismo cierre. Esta diferencia no se generaliza a otros cuadros o años. El rango bisiesto de diez años en series sí devolvió datos. Los cuadros pueden incluir entradas idénticas, que se conservan en orden.
- **DOL-01 y EUR-01**. La consulta vigente depende de que exista cotización cargada ese día. Un error 81 se informa como `CmfDataError`. No se sustituye la cotización por una anterior.
- Los códigos contables de los ejemplos de la matriz no siempre existen en años recientes. Consulta el catálogo del mismo estado y periodo. Algunas consultas anuales e históricas completas agotaron el tiempo de espera de 20 segundos. La cobertura de meses recientes de capital puede ser inferior a la de estados financieros.
