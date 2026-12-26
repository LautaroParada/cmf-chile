# Migración de la interfaz de 2022

Se conserva `from cmf import CmfBancos` y el orden de los dos primeros argumentos del constructor. La versión mayor exige Python 3.11 o posterior, utiliza 20 segundos por intento en lugar de 1000 y retira las llamadas antiguas. La clave puede resolverse desde el entorno. Las excepciones se importan desde `cmf.errors`. El mecanismo interno `handle_request` ya no existe.

Antes, para cada fila se obtenía únicamente la sección indicada en la tercera columna. Ahora la llamada devuelve la raíz. Si necesitas esa sección y está presente, selecciónala en tu aplicación. Así puedes revisar también los metadatos y campos nuevos.

```python
from cmf import CmfBancos
with CmfBancos() as cliente:
    respuesta = cliente.balance(year=2025, bank="001")
    balances = respuesta["CodigosBalances"]
```

| Llamada anterior sobre el cliente | Llamada nueva | Clave de la sección anterior |
|---|---|---|
| `get_dolares(from_="2025/09/02", to_="2025/10/08")` | `indicator("dolar", start="2025-09-02", end="2025-10-08")` | `Dolares` |
| `get_euros(from_="2025/09/02", to_="2025/10/08")` | `indicator("euro", start="2025-09-02", end="2025-10-08")` | `Euros` |
| `get_ipc(from_="2025/09", to_="2025/10")` | `indicator("ipc", start="2025-09", end="2025-10")` | `IPCs` |
| `get_tip(from_="2025/09", to_="2025/10")` | `indicator("tip", start="2025-09", end="2025-10")` | `TIPs` |
| `get_tmc(from_="2025/09", to_="2025/10")` | `indicator("tmc", start="2025-09", end="2025-10")` | `TMCs` |
| `get_uf(from_="2025/09", to_="2025/10")` | `indicator("uf", start="2025-09", end="2025-10")` | `UFs` |
| `get_utm(from_="2025/09", to_="2025/10")` | `indicator("utm", start="2025-09", end="2025-10")` | `UTMs` |
| `instituciones_bancarias()` | `institutions(statement="balance", year=2025, month=9)` | `DescripcionesCodigosDeInstituciones` |
| `ac_capital_basico(cantidad="12", instituciones="001")` | `capital(indicator="capbas", last=12, bank="001")` | `AdecuacionDeCapital` |
| `ac_patrimonio_efectivo(cantidad="12", instituciones="001")` | `capital(indicator="patefe", last=12, bank="001")` | `AdecuacionDeCapital` |
| `ac_riesgo_credito(cantidad="12", instituciones="001")` | `capital(indicator="irs", last=12, bank="001")` | `AdecuacionDeCapital` |
| `ac_capital_activos(cantidad="12", instituciones="001")` | `capital(indicator="ire", last=12, bank="001")` | `AdecuacionDeCapital` |
| `ac_componentes_todos(year="2020", month="11", instituciones="001")` | `capital_components(year=2020, month=11, bank="001")` | `AdecuacionDeCapital` |
| `bs_institucion(year="2025", instituciones="001")` | `balance(year=2025, bank="001")` | `CodigosBalances` |
| `bs_lista_cuentas(year="2025", month="09")` | `accounts(statement="balance", year=2025, month=9)` | `DescripcionesCodigosContables` |
| `bs_cuentas_instituciones(year="2025", codigo_cuenta="1000000")` | `balance(year=2025, account="1000000")` | `CodigosBalances` |
| `er_institucion(year="2025", instituciones="001")` | `income_statement(year=2025, bank="001")` | `CodigosEstadosDeResultado` |
| `er_lista_cuentas(year="2025", month="09")` | `accounts(statement="income", year=2025, month=9)` | `DescripcionesCodigosContables` |
| `er_cuenta_instituciones(year="2025", codigo_cuenta="4100000")` | `income_statement(year=2025, account="4100000")` | `CodigosEstadosDeResultado` |
| `bs_historico_cuenta_institucion(periodo="periodo3", month="09", instituciones="001", codigo_cuenta="1000000")` | `balance(period="periodo3", month=9, bank="001", account="1000000")` | `CodigosBalances` |
| `fb_perfil_institucion(year="2025", month="09", instituciones="001")` | `profile(year=2025, month=9, bank="001")` | `Perfiles` |
| `fb_accionistas_institucion(year="2025", month="09", instituciones="001")` | `shareholders(year=2025, month=9, bank="001")` | `Accionistas` |
| `fb_ejecutivos_institucion(year="2025", month="09", instituciones="001")` | `officers(year=2025, month=9, bank="001")` | `Integrantes` |

## Equivalencias parciales

- Las fechas se expresan con guiones. Antes se inferían extremos con el reloj o restando un año. Para reproducir esa intención, decide ambos límites en tu aplicación. `after` y `before` son cortes del proveedor y no sustituyen automáticamente un rango inclusivo. TIP y TMC necesitan selector. UF no ofrece el rango diario del dólar.
- La fecha automática de instituciones se reemplaza por año y mes explícitos. Elige el estado financiero que te interesa. Los tres selectores históricos son etiquetas de la CMF y no años calculados.
- Año, mes y cantidad pasan a enteros. Banco y cuenta siguen como cadenas. El SDK no reenvía estos filtros en la consulta HTTP. La correspondencia de secciones depende de lo que publique la CMF. Para conservar la representación exacta usa `raw=True`.
- Una aplicación que capturaba excepciones de requests debe pasar a `CmfError` y sus subclases. No hay una equivalencia de acceso a la petición autenticada.

Desde el clon, `python -m pytest tests/test_migration.py` ejecuta los 23 ejemplos con respuestas simuladas.
