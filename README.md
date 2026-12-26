# cmf-chile

SDK de Python 3.11 o superior para consultar [Bancos v3](https://api.cmfchile.cl/documentacion/index.html) y [BEST+](https://best.cmfchile.cl/api/guia-documentacion) (APIBEST v1) de la CMF de Chile. La versión 2.0.0rc1 es una candidata local. Esta versión no se ha publicado en PyPI.

## Instalación

Desde el directorio de artefactos elige un formato. Se admite Windows, macOS y Linux. La única dependencia directa es requests.

```sh
python -m pip install ./cmf_chile-2.0.0rc1-py3-none-any.whl
# O desde las fuentes
python -m pip install ./cmf_chile-2.0.0rc1.tar.gz
```

## Autenticación y uso

Configura `API_CMF` para Bancos y `API_CMF_BEST` para BEST en el entorno de tu aplicación. Solo hace falta la clave del proveedor elegido. Para desarrollo puedes copiar la plantilla vacía `.env.example` a un archivo privado. Si instalas python-dotenv en la aplicación, carga allí el archivo con `load_dotenv(".env", override=False)` desde un directorio de confianza. El SDK no busca archivos, no escribe credenciales y no accede al registro.

```python
from cmf import CMF, CmfBancos, CmfBest

with CmfBancos() as bancos:
    balance = bancos.balance(year=2025, month=9, bank="001")
    registros = balance["CodigosBalances"]  # selección explícita de la aplicación
    estado = bancos.income_statement(year=2025, account="4100000")

serie = "CMF_CONT_MOR_90DMAS_CONSOL_CHV_STO_RAZ_PORC_MONT"
cuadro = "CMF_CONT_MOR_90DMAS_CONSOL_STO_RAZ_PORC_MONT"
with CmfBest() as best:
    completa = best.series(serie)
    reciente = best.series(serie, last=12)
    intervalo = best.series(serie, start="2022-09-01", end="2026-10-31")
    tabla = best.tables(cuadro, last=12)
    rango = best.tables(cuadro, start="2024-02-29", end="2025-02-28")

with CMF(timeout=20, retries=0) as cmf:
    uf = cmf.bancos.indicator("uf", period="2025-09")
    tasas = cmf.bancos.indicator("tmc", after="2025-09")
    consumo = cmf.best.usage()  # respuesta privada
```

Los dos clientes aceptan `(api_key=None, timeout=20, *, retries=0)`. El agrupador acepta `CMF(*, bancos_api_key=None, best_api_key=None, timeout=20, retries=0)`. Crea cada cliente al acceder a su propiedad. Una clave explícita de texto prevalece sobre la variable correspondiente. Solo `None` delega en el entorno. Claves vacías o con controles fallan antes del envío. Cada instancia fija su clave al resolverla por primera vez en una llamada válida. Si falta, configura el entorno y vuelve a llamar. Para rotarla, crea una instancia nueva. Usa `close()` o un contexto. Cada cliente reutiliza su propia conexión para consultas secuenciales. Usa instancias separadas si consultas en paralelo.

## Referencia

Los filtros se pasan por nombre, salvo `code` y `tag` que también pueden ocupar la primera posición. `None` omite filtros opcionales. La [matriz de 117 ejemplos](openspec/changes/cmf-update/routes.md) indica el sufijo exacto, la fuente y el ID de cada prueba. El [contraste documental](docs/contrato.md) distingue límites y discrepancias. La [guía de migración](docs/migracion.md) cubre los 23 métodos anteriores.

### Bancos

`year` es un entero de cuatro dígitos y `month` un entero de 1 a 12. `bank` es texto de tres dígitos ASCII y `account` texto de uno o más dígitos ASCII, con ceros iniciales. Los campos enteros rechazan booleanos. `999` se documenta como sistema en fichas y capital. No se presume que el agregado exista para cada consulta.

| Método | Argumentos y alcance |
|---|---|
| `balance` | `year`, con `bank`, `account` o ambos. `month` opcional. Para historia, sustituye `year` por `period` de texto (`periodo1`, `periodo2` o `periodo3`) con mes y banco obligatorios y cuenta opcional. |
| `income_statement` | Mismos filtros para resultados. Una consulta anual es un solo GET. |
| `institutions` | Bancos por `statement` de texto (`balance` o `income`), `year` y `month`. |
| `accounts` | Catálogo de cuentas por `statement`, `year` y `month`. |
| `profile` | Perfil por `bank`, `year` y `month`. |
| `shareholders` | Accionistas por `bank`, `year` y `month`. |
| `officers` | Integrantes por `bank`, `year` y `month`. |
| `capital` | `bank` e `indicator` con `year` y `month`, o con `last` (entero positivo). `irs` mide patrimonio efectivo sobre activos ponderados por riesgo de crédito e `ire` capital básico sobre activos totales. Solo con `last` se añaden `capbas` (capital básico) y `patefe` (patrimonio efectivo). |
| `capital_components` | `bank`, `year` y `month`. El total se pide sin `group` ni `detail`. Grupos y detalles de texto admitidos son `activos` (apc, atc), `patrimonioefectivo` (cb, pv, bs, im, ad) y `limites` (bs_cb, im_cb, pv_ap). El detalle exige su grupo. |
| `indicator` | `code` y un modo de la tabla siguiente. Fechas de calendario en texto, con precisión A = YYYY, M = YYYY-MM, D = YYYY-MM-DD. |

| Código | Sin filtro | `period` | `before` | `after` | `start` y `end` |
|---|---|---|---|---|---|
| dolar, euro | Sí | A M D | A M D | A M D | A M D |
| uf | Sí | A M D | A M D | A M D | A M |
| ipc, utm | Sí | A M | A M | A M | A M |
| tip, tmc | No | A M | M | A M | M |

No combines selectores. Ambos extremos deben tener la misma precisión y estar ordenados. `after="2025"` pide observaciones posteriores al cierre del año. `after="2025-09"` pide las posteriores a septiembre. TAB UF 360 está suspendida. La cobertura reciente de capital puede ser incompleta. No se rellenan meses.

### BEST

- `series(code)` pide la serie completa, que puede ser extensa. `last` admite enteros entre 1 y 100. Alternativamente, `start` y `end` admiten hasta diez años.
- `tables(tag)` exige `last` de 1 a 12 o ambas fechas con un máximo de doce meses.
- `usage()` consulta estadísticas de consumo únicamente al invocarla.

Usa el identificador de texto original sin codificar del [catálogo](https://best.cmfchile.cl/api/catalogo). Se conserva como un segmento. No se aceptan barras, signos de consulta, fragmentos, escapes previos, controles, espacios de borde ni segmentos de navegación. No se instala un catálogo local. Las fechas se expresan como YYYY-MM-DD. Se acepta el aniversario inclusivo, ajustando un 29 de febrero al 28 cuando corresponde. No se recortan ni dividen rangos.

## Resultado, errores y coste

Por defecto recibes la raíz JSON en tipos Python, incluidos metadatos, nulos, campos futuros, duplicados y listas vacías. No se transforman fechas, unidades ni tipos, ni se filtra por el reloj local. `raw=True` devuelve el cuerpo íntegro descomprimido como bytes, útil para conservar la representación decimal. Bancos ofrece `format="json"` por defecto o `format="xml", raw=True`. JSONP requiere `raw=True`, JSON y `callback` de texto con nombre simple ASCII (letras, dígitos, $ o _, sin dígito inicial). Nunca se evalúa contenido. BEST solo ofrece JSON. Los bytes conservan el control de errores del proveedor.

```python
from cmf import CmfBancos
from cmf.errors import CmfDataError, CmfError

try:
    with CmfBancos() as client:
        datos = client.capital_components(bank="001", year=2020, month=11)
except CmfDataError:
    datos = None
except CmfError as exc:
    raise RuntimeError(exc.provider, exc.operation, exc.reason, exc.status_code) from exc
```

Todas las excepciones de dominio heredan de `cmf.errors.CmfError`. Exponen `provider`, `operation`, `reason`, `status_code`, `provider_code` y `retry_after`. El estado pertenece al último intento y vale `None` si no se recibió uno. Los argumentos obligatorios ausentes o desconocidos generan `TypeError`.

| Excepción | Interpretación |
|---|---|
| CmfConfigurationError | Clave, opciones locales o traza insegura. |
| CmfValidationError, CmfUnsupportedError | Filtro inválido o recurso suspendido. Cero envíos. |
| CmfRequestError | Solicitud rechazada, Bancos 70–75 (404 con 71 es fecha inválida), HTTP 400 o 422 genérico. |
| CmfDataError | 80 sin datos, 81 pendiente de publicación. |
| CmfRateLimitError | 90, Bancos 420 o HTTP 429. |
| CmfAuthenticationError | 91 rechazo, 92 o `missing_api_key` ausencia, Bancos 421 o HTTP 401. Un 401 genérico no demuestra revocación. |
| CmfPermissionError | HTTP 403. |
| CmfServiceError | 60 o HTTP 5xx. |
| CmfHTTPError | Redirecciones bloqueadas u otros estados. |
| CmfTimeoutError | Tiempo de conexión o lectura agotado. |
| CmfTransportError | TLS, conexión, protocolo previo al estado o cuerpo interrumpido. Nunca se devuelven bytes parciales. |
| CmfDecodeError | JSON ilegible con cuerpo completo en modo decodificado. |

Los [códigos de Bancos](https://api.cmfchile.cl/api-codigos-de-error.html) reconocidos en errores prevalecen incluso con 200. El tiempo `timeout` es positivo y finito en segundos por conexión e inactividad de lectura, por intento. No acota la descarga total. Una llamada válida utiliza un GET por defecto. `retries` es un entero no negativo de intentos adicionales, solo por timeout o 502, 503 y 504 sin error identificado. Cada intento puede gastar cuota. `Retry-After` impide la repetición automática y se conservan segundos válidos sin dormir.

Las [limitaciones observadas](docs/contrato.md#límites-de-interoperabilidad-observados-el-25-de-diciembre-de-2026) incluyen una redirección de resultados, regresiones de capital con un mes adicional y un rechazo de cuadro con inicio bisiesto. La cobertura de rutas no garantiza que el proveedor devuelva datos para cada combinación.

[Bancos](https://api.cmfchile.cl/uso-de-api-key.html) publica 10.000 consultas mensuales y [BEST](https://best.cmfchile.cl/api/limites) 10 por minuto, 100 diarias y 3.000 mensuales. El saldo efectivo puede ser inferior. La aplicación decide el ritmo y el proveedor.

## Seguridad y desarrollo

requests prepara el GET y una conexión HTTPS por cliente lo envía con verificación de certificado. Bancos autentica por consulta y BEST por cabecera, sin redirecciones, proxies del entorno, cookies compartidas ni .netrc. El transporte evita los registros de URL de urllib3 y rechaza la depuración de http.client. No habilites interceptores, volcados de memoria, inspección de variables locales o trazas externas en procesos con claves. Protege también las respuestas de fichas y consumo.

Desde el clon, en un entorno virtual, instala las herramientas separadas y ejecuta las pruebas ordinarias sin credenciales.

```sh
python -m pip install -r requirements-dev.txt requests
python -m tools.contract
python -m pytest
python -m mypy --strict cmf
python -m build
```

Las pruebas bloquean la red y usan valores sintéticos. La [tabla de escenarios](docs/escenarios.md) relaciona cada requisito con sus pruebas. Los [ensayos en vivo](docs/validacion.md) requieren activación y presupuesto explícitos. No forman parte de la instalación ni de CI.
