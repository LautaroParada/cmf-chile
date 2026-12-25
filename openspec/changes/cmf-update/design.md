# Design

## Context

La [propuesta](proposal.md) parte de [CmfBancos en main](https://github.com/LautaroParada/cmf-chile/blob/c347efed9e8cda359e5ec13ecc6f8f859db539d9/cmf/cmf_bancos_v3.py). Ese cliente combina dos clases por herencia, requiere una clave en el constructor y declara un tiempo de espera de 1000 segundos. Varios métodos reciben argumentos mediante `**kwargs`, se infieren fechas y el transporte extrae una sección de la respuesta. El README anuncia Python 3.8+. El propietario confirmó Python 3.11 como mínimo, la migración a nombres en inglés, la devolución del JSON completo y los 20 segundos por intento. La aprobación integral de esta revisión sigue pendiente.

## Goals / Non-Goals

- La firma pública debe permitir descubrir cada filtro en el editor. Cada consulta válida corresponde a una forma de la [matriz](routes.md). El número de métodos depende de las operaciones distintas que reconoce el usuario.
- La elección de proveedor y modalidad debe ser local, explícita y reproducible. La validación precede a la autenticación y al envío.
- El SDK se limita al transporte, la validación del contrato y la entrega de datos. La selección de indicadores, los informes y cualquier transformación analítica pertenecen al consumidor. Se excluyen REDEC, descubrimiento por scraping, descargas implícitas, redirecciones y conmutación entre fuentes.

## Decisions

### 1. Dos clientes y un agrupador opcional

`CmfBancos(api_key=None, timeout=20, *, retries=0)` y `CmfBest(api_key=None, timeout=20, *, retries=0)` funcionan individualmente. `CMF(*, bancos_api_key=None, best_api_key=None, timeout=20, retries=0)` mantiene una instancia diferida por atributo. Las opciones comunes se copian y las credenciales quedan separadas. Solo los clientes poseen métodos de consulta. Duplicar esos métodos en el agrupador haría ambigua la fuente y exigiría mantener dos interfaces.

Ejemplos propuestos para evaluar el contrato. Estos métodos todavía no están implementados.

```python
from cmf import CMF, CmfBancos, CmfBest

bancos = CmfBancos()
balance = bancos.balance(year=2025, month=9, bank="001")

best = CmfBest()
consumo = best.usage()

cmf = CMF()
cuenta = cmf.bancos.balance(year=2025, account="1000000")
codigo = "CMF_CONT_MOR_90DMAS_CONSOL_CHV_STO_RAZ_PORC_MONT"
historia = cmf.best.series(codigo, start="2022-09-01", end="2026-10-31")
```

En cada instancia, el primer envío válido resuelve argumento explícito o variable propia según [AUT-01 a AUT-04](specs/client-auth/spec.md). Un fallo de configuración permite volver a intentar después de configurar el entorno. Tras una resolución exitosa, rotar la clave exige una instancia nueva. La sesión HTTPS se abre al usarla y se reutiliza solo para ese cliente. Un cierre explícito o la salida de un contexto libera sus conexiones. El agrupador cierra los clientes que haya creado. Este ciclo de vida se excluye del conteo de consultas.

### 2. Firmas públicas por recurso

Las firmas públicas de la versión mayor se expresan en inglés. Los argumentos después de `*` se pasan por nombre. `None` significa ausencia de filtro. Cada método recibe además las opciones de representación de su proveedor, solo por nombre. Las firmas definitivas llevarán tipos, nombres explícitos y documentación. La tabla omite las opciones repetidas para facilitar la revisión.

| Cliente | Método y filtros | Requisito |
| --- | --- | --- |
| Bancos | `balance(*, year=None, month=None, bank=None, account=None, period=None)` | BAN-01 |
| Bancos | `income_statement(*, year=None, month=None, bank=None, account=None, period=None)` | BAN-01 |
| Bancos | `institutions(*, statement, year, month)` | BAN-02 |
| Bancos | `accounts(*, statement, year, month)` | BAN-02 |
| Bancos | `profile(*, bank, year, month)` | BAN-02 |
| Bancos | `shareholders(*, bank, year, month)` | BAN-02 |
| Bancos | `officers(*, bank, year, month)` | BAN-02 |
| Bancos | `capital(*, indicator, bank, year=None, month=None, last=None)` | BAN-03 |
| Bancos | `capital_components(*, bank, year, month, group=None, detail=None)` | BAN-03 |
| Bancos | `indicator(code, *, period=None, before=None, after=None, start=None, end=None)` | BAN-04 |
| BEST | `series(code, *, last=None, start=None, end=None)` | BES-01, BES-04 |
| BEST | `tables(tag, *, last=None, start=None, end=None)` | BES-02, BES-04 |
| BEST | `usage()` | BES-03 |

Un método universal que acepte cualquier URL o un diccionario sin restricciones deja los errores para el servidor y dificulta la ayuda del editor. Una función por sufijo duplica validación y documentación. Las firmas anteriores preservan los filtros propios de cada familia.

### 3. Selección determinista y validación

1. Validar tipos, opciones de representación y calendario. Rechazar booleanos en campos enteros, meses fuera de 1 a 12, fechas inexistentes, rangos invertidos y selectores incompatibles. Los argumentos desconocidos o requeridos ausentes siguen las reglas de enlace de Python (`TypeError`). Los valores y combinaciones que llegan al método se validan con `CmfValidationError`.
2. Seleccionar por proveedor, recurso, conjunto de filtros presentes, código y precisión temporal. La selección produce exactamente una plantilla permitida o un error local. Las 117 filas D o V de esta revisión están en alcance. Los recursos suspendidos se rechazan localmente con `CmfUnsupportedError`, sin resolver la clave. El módulo de rutas se prueba sin red ni archivos externos. La matriz de pruebas debe ser independiente del código que arma la ruta.
3. Codificar los segmentos una vez. Separar siempre los parámetros de consulta y las cabeceras. Comprobar destino, resolver la credencial y emitir el GET. Se prohíben cambios silenciosos de fechas y peticiones de prueba, de catálogo o de uso previas.
4. Identificar errores antes de entregar el resultado. Aplicar el presupuesto de intentos únicamente cuando corresponda. Separar el ciclo de conexión de los datos, que nunca se almacenan entre consultas.

**Bancos** — Seguir [BAN-01 a BAN-04](specs/bancos-v3/spec.md). `year` es un entero de cuatro dígitos, `month` un entero, `bank` una cadena de tres dígitos ASCII y `account` una cadena no vacía de dígitos ASCII. No convertir códigos a enteros. `statement` admite `"balance"` o `"income"`. En estados se elige año y al menos uno de banco o cuenta, con mes opcional, o un periodo histórico predefinido con mes y banco, con cuenta opcional. La consulta anual jamás se expande a doce meses. En capital, `last` es un entero positivo y el detalle exige su grupo según CAP-07 a CAP-20.

En indicadores, `period` señala una única fecha o periodo. `before`, `after` y el par `start`, `end` son modos alternativos. Usar cadenas `YYYY`, `YYYY-MM` o `YYYY-MM-DD` según la fila, con igual precisión en ambos extremos. `period` en los dos estados, en cambio, solo admite `periodo1`, `periodo2` o `periodo3`. Mantener una lista de combinaciones por indicador evita atribuir a UF todas las formas del dólar.

**Decisiones derivadas de la ejecución local** — Se conserva la sintaxis del cliente anterior para el euro diario, los rangos de IPC y UTM y la ficha de integrantes. El diagnóstico corrige la matriz inicial en EUR-11 y confirma las demás formas elegidas. Los segmentos de `posteriores` mensual de IPC y UTM se separan con barra. El SDK conserva todas las observaciones, incluso las que ya estén disponibles para un mes posterior al reloj del equipo. La comparación temporal es trabajo de las pruebas.

| Llamada a `indicator` | ID | Selección |
| --- | --- | --- |
| `"tip", after="2025"` | TIP-06 | Año. Posterior al cierre de 2025. |
| `"tip", after="2025-09"` | TIP-04 | Mes. Posterior a septiembre de 2025. |
| `"tmc", after="2025"` | TMC-06 | Año. Posterior al cierre de 2025. |
| `"tmc", after="2025-09"` | TMC-04 | Mes. Posterior a septiembre de 2025. |

La interfaz incluye 111 combinaciones de Bancos y 6 de BEST. El selector anual y el mensual de TMC se resuelven con `indicator` y conservan la precisión temporal pedida. Los dos cortes mensuales de la [matriz](routes.md) difieren exactamente en las tasas del mes intermedio. Cada llamada va directamente a la ruta solicitada. El cliente no consulta controles, emula el corte con un filtro local ni usa otra ruta ante un fallo. HTTPX se utilizó solo para verificar el resultado del diagnóstico y no se incorpora al paquete.

Como regresión del cliente heredado, la prueba de cada forma debe comparar también el conjunto exacto de parámetros HTTP. En Bancos los filtros de la ruta no se reenvían en la consulta. Solo corresponden `apikey`, `formato` y, cuando proceda, `callback`. La prueba de resultado verifica todos los campos del valor raíz, incluidas las secciones que el cliente anterior descartaba.

**BEST** — Seguir [BES-01 a BES-04](specs/best-v1/spec.md). Las fechas de entrada son cadenas `YYYY-MM-DD` de calendario, transformadas a `YYYYMMDD` exclusivamente para la ruta. Los identificadores son texto y mantienen mayúsculas y símbolos permitidos. Rechazar caracteres de control, espacios de borde, separadores de URL, escapes preformados y segmentos de navegación. Sin catálogo cerrado de series. Los límites y el tratamiento provisional del aniversario se detallan en la matriz.

### 4. Separación de credenciales y protección del transporte

| Cliente | Variable de proceso | Destino permitido | Canal |
| --- | --- | --- | --- |
| Bancos | `API_CMF` | `api.cmfchile.cl` | Parámetro de consulta `apikey` |
| BEST | `API_CMF_BEST` | `apibest.cmfchile.cl` | Cabecera `x-api-key` |

Una sesión global con cabeceras compartidas dificulta demostrar aislamiento. Usar conexiones separadas, certificados verificados, host fijo, sin credenciales de `.netrc`, cookies reutilizadas entre proveedores ni redirecciones. No exponer URLs autenticadas, objetos de solicitud o respuesta HTTP, cuerpos de error, trazas sin sanear ni atributos sensibles en `repr`. No añadir telemetría. El SDK no configura los registros globales de la aplicación.

La ruta autenticada de v3 puede aparecer en la depuración de bibliotecas HTTP. El transporte debe evitar su emisión antes de que llegue a un registro, incluso en errores, reintentos y redirecciones. Probarlo con marcadores efímeros y captura de depuración. Si la configuración de trazas del transporte no permite garantizarlo, impedir el envío y explicar el motivo sin revelar la clave. Documentar que las herramientas externas de inspección de tráfico o memoria están bajo control de la aplicación. En desarrollo la aplicación puede cargar `.env` sin sobrescribir el entorno del proceso.

### 5. Respuesta y errores

Por [HTTP-01 y HTTP-02](specs/http-contract/spec.md), ambos clientes ofrecen `raw=False`. Bancos añade `format="json"` y `callback=None`. Usar `formato` en la consulta v3. Solo `format="xml", raw=True` permite XML. JSONP exige JSON, `raw=True` y un nombre simple de función JavaScript con letras ASCII, dígitos, `_` o `$`, sin dígito inicial. Nunca evaluar su contenido. BEST solo acepta JSON. Entregar el valor raíz decodificado con tipos Python estándar o los bytes descomprimidos. Los bytes son la opción para preservar espacios y representación exacta de números. Devolver solo un campo o convertir a un modelo rígido perdería metadatos o campos futuros.

Comprobar redirecciones, estado HTTP y envoltorios de error conocidos, incluso al solicitar bytes. Un campo de negocio llamado `codigo` por sí solo jamás activa un error. Examinar errores XML sin resolver entidades externas. No convertir en excepción una lista exitosa vacía. En 2xx con JSON inválido, el modo normal informa decodificación. El modo en bytes entrega el cuerpo exitoso salvo un error reconocido del proveedor. Los códigos documentados de [Bancos](https://api.cmfchile.cl/api-codigos-de-error.html) prevalecen sobre un estado genérico cuando se identifica su envoltorio de error.

Todas las clases de la tabla heredan de `CmfError` y se importan desde `cmf.errors`. Conservar solo `provider`, `operation`, `status_code`, `provider_code`, `reason` y `retry_after` cuando existan. Los motivos son categorías internas y los códigos externos se limitan a valores seguros reconocidos. No encadenar excepciones que contengan el intercambio HTTP.

| Condición | Clase | Distinción |
| --- | --- | --- |
| Falta la configuración local o se detecta una traza insegura | `CmfConfigurationError` | Variable esperada o causa local |
| Filtro inválido | `CmfValidationError` | Campo o combinación |
| Recurso suspendido | `CmfUnsupportedError` | Sin acceso a red |
| Bancos 70 a 75, HTTP 400 o 422 genérico | `CmfRequestError` | Solicitud rechazada por el proveedor |
| Bancos 80 u 81 | `CmfDataError` | Sin datos o publicación pendiente |
| Bancos 90 o HTTP 429 | `CmfRateLimitError` | Cuota, con espera numérica segura si existe |
| Bancos 91 o 92, BEST 401 | `CmfAuthenticationError` | Rechazo explícito, clave ausente o causa desconocida según evidencia |
| HTTP 403 | `CmfPermissionError` | Acceso denegado |
| Bancos 60 o HTTP 5xx | `CmfServiceError` | Fallo de servicio |
| HTTP 3xx u otro estado de error sin clasificar | `CmfHTTPError` | Estado, sin seguir el destino |
| Tiempo agotado o fallo restante de transporte | `CmfTimeoutError` o `CmfTransportError` | Tiempo agotado o transporte, incluido TLS |
| JSON ilegible en modo decodificado | `CmfDecodeError` | Representación inesperada |

En Bancos, HTTP 404 con el código reconocido 71 identifica un rechazo de fecha. Ante redirecciones 3xx, incluidas las del mismo host, informar el estado sin seguir ni exponer el destino. No conservar la petición autenticada en atributos de la excepción, su causa o su contexto. La prueba de regresión examina tanto la salida visible como la cadena de errores.

**Conservación del estado HTTP** — Capturar el estado válido de cada intento en cuanto esté disponible, antes de leer y decodificar el cuerpo. Al cambiar de intento limpiar el estado anterior. El estado final del error siempre corresponde al intento que falló. Un 200 describe la cabecera recibida y no garantiza que se haya leído el cuerpo completo.

| Etapa y condición | Error que corresponde | Estado y tratamiento |
| --- | --- | --- |
| Error de protocolo antes de obtener un estado interpretable | `CmfTransportError` con `reason="protocol"` | `status_code=None` y `provider_code=None`. Sin reintento. |
| Interrupción detectada durante la lectura que deja el cuerpo incompleto | `CmfTransportError` con `reason="body"` | Conservar el estado recibido. Ningún resultado parcial, tampoco en bytes. Sin reintento por esta causa. |
| Tiempo de espera en conexión o lectura | `CmfTimeoutError` | Conservar el estado del intento si existe. Aplicar solo los reintentos expresamente configurados. |
| Cuerpo íntegro con JSON ilegible en modo decodificado, sin error reconocido del proveedor | `CmfDecodeError` | Conservar el estado recibido. Sin reintento. |

Estas reglas previenen la pérdida de información detectada en el diagnóstico temporal. No se atribuye al fallo inicial de TMC una causa que no pudo reproducirse. No cambiar de proveedor, sufijo o precisión para compensar un error.

En BEST se usa `missing_api_key` como ausencia explícita. Un 401 genérico no demuestra revocación. Un fallo de servidor tampoco demuestra que una ruta haya desaparecido.

### 6. Coste predecible y distribución

`timeout` es un número positivo y finito, en segundos para conexión e inactividad de lectura por intento. No es un plazo total para toda la descarga. `retries` es un entero no negativo de intentos adicionales. Valor inicial cero. Reintentar solo GET tras tiempo agotado o HTTP 502, 503 y 504 sin error de proveedor identificado. Si se informa `Retry-After`, devolver el error y conservar segundos enteros no negativos válidos, sin espera automática. No acumular reintentos de varias capas. Un HTTP 500, una cuota agotada o un fallo de certificado terminan la llamada.

Usar Python puro, `pyproject.toml` y `requests` como única dependencia directa de ejecución. Las fechas se validan con la biblioteca estándar. Reservar `pytest` y las herramientas de construcción para desarrollo. El mínimo acordado es `requires-python = ">=3.11"`. La versión local de Python es independiente del mínimo soportado. Comprobar metadatos e instalación en 3.11 y probar las versiones estables posteriores compatibles, según el [ciclo de soporte](https://devguide.python.org/versions/). Verificar el nombre de distribución y la titularidad en el índice antes de publicar. Véanse [DIST-01 a DIST-04](specs/distribution/spec.md) y la [guía de empaquetado](https://packaging.python.org/en/latest/tutorials/packaging-projects/).

## Risks / Trade-offs

- **Interpretación de plantillas** → Las diez discrepancias iniciales se resolvieron. Exigir evidencia separada para posibles omisiones, recursos suspendidos y bordes temporales. No fijar recuentos históricos como comportamiento del servidor.
- **Cambios en la respuesta** → Comparar contra el JSON completo y bytes conocidos. Incluir fechas anidadas de capital y entradas idénticas de cuadros BEST sin modificar su contenido.
- **Exposición de una consulta autenticada** → Probar con marcadores, excepciones simuladas y trazas de transporte. Cualquier filtración impide publicar.
- **Series extensas y fallos parciales** → Documentar el coste de la serie completa. No consultar estadísticas ni trocear descargas automáticamente.
- **Cambios incompatibles** → Requerir aprobación de versión mayor y guía de transición. No mantener dos semánticas de retorno bajo el mismo nombre.

## Migration Plan

La propuesta mantiene `from cmf import CmfBancos` y la posición de `api_key` y `timeout`. Cambian el valor por defecto de 1000 a 20 segundos, la lectura del resultado, la versión de Python y las firmas. La versión mayor acordada retirará los nombres antiguos, sin alias implícitos. La siguiente tabla cubre los 23 métodos de negocio. `handle_request` es un mecanismo del transporte anterior que no se ofrece como acceso arbitrario a URLs.

| Métodos anteriores | Destino propuesto | Consideración |
| --- | --- | --- |
| `get_dolares`, `get_euros`, `get_ipc`, `get_tip`, `get_tmc`, `get_uf`, `get_utm` | `indicator` con código `dolar`, `euro`, `ipc`, `tip`, `tmc`, `uf` o `utm` | Sustituir `from_` y `to_` por un modo temporal explícito. Usar guiones ISO y revisar la precisión admitida. |
| `instituciones_bancarias` | `institutions` | Indicar el estado, el año y el mes. Se elimina la fecha relativa al equipo. |
| `ac_capital_basico`, `ac_patrimonio_efectivo`, `ac_riesgo_credito`, `ac_capital_activos` | `capital` | Usar `capbas`, `patefe`, `irs` o `ire` respectivamente y `last` para la regresión. |
| `ac_componentes_todos` | `capital_components` | Omitir grupo y detalle para el total. |
| `bs_institucion`, `bs_cuentas_instituciones`, `bs_historico_cuenta_institucion` | `balance` | Especificar banco, cuenta y año o periodo según la fila. |
| `bs_lista_cuentas`, `er_lista_cuentas` | `accounts` | Elegir `statement="balance"` o `statement="income"`. |
| `er_institucion`, `er_cuenta_instituciones` | `income_statement` | Indicar los filtros del estado de resultados. |
| `fb_perfil_institucion`, `fb_accionistas_institucion`, `fb_ejecutivos_institucion` | `profile`, `shareholders`, `officers` | FIC-03 usa la forma sin barra final, contrastada en dos muestras. |

El [cliente de reportes de referencia](https://github.com/LautaroParada/cmf-chile/blob/c347efed9e8cda359e5ec13ecc6f8f859db539d9/cmf/reportes_bancarios_api/reportes_bancarios.py) extraía secciones distintas para el balance y el catálogo de cuentas. Estos ejemplos muestran cómo recuperar cada sección desde la respuesta completa cuando la CMF mantiene ese campo.

| Llamada anterior | Llamada propuesta que devuelve la raíz | Acceso de la aplicación al dato anterior |
| --- | --- | --- |
| `bs_institucion(year=2025, instituciones="001")` | `balance(year=2025, bank="001")` | `respuesta["CodigosBalances"]` |
| `bs_lista_cuentas(year=2025, month="09")` | `accounts(statement="balance", year=2025, month=9)` | `respuesta["DescripcionesCodigosContables"]` |
| `er_institucion(year=2025, instituciones="001")` | `income_statement(year=2025, bank="001")` | `respuesta["CodigosEstadosDeResultado"]` |

La selección de esa sección corresponde al consumidor. Documentar casos sin equivalencia exacta, fechas antes inferidas, excepciones y ejemplos de transición para cada método. La equivalencia de intención no garantiza idéntico resultado.

1. Obtener aprobación expresa del contrato de 117 combinaciones, incluidas TMC-04 mensual y TMC-06 anual. Conservar el punto de partida. Hasta entonces solo se revisan documentos.
2. Implementar en la rama aislada y ejecutar pruebas de contrato, migración y distribución. Las comprobaciones en vivo requieren activación expresa.
3. Preparar una versión mayor candidata y la guía. Fusionar o publicar requieren autorización independiente.
4. Si la candidata falla, mantener el último artefacto compatible o fijar el commit de origen. Para revertir después de una publicación, ofrecer una versión correctiva y documentar cómo volver a la referencia compatible. No reescribir el historial.
