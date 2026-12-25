# Cliente de Python para CMF Bancos v3

Consulta [indicadores y reportes de la CMF](https://api.cmfchile.cl/documentacion/index.html). La credencial de este cliente corresponde a CMF Bancos v3. [APIBEST](https://best.cmfchile.cl/api) tiene su propio registro.

## Probar una clave existente

En Windows, si `API_CMF` ya está en las variables de entorno, abre **Probar_CMF.cmd**. Para esta prueba basta con Python 3.8 o superior. El diagnóstico busca la variable del proceso y, si falta en Windows, consulta las variables persistentes del usuario y del equipo. El valor queda en memoria y se envía por HTTPS a la CMF. El programa no lo copia a archivos.

Desde una terminal en este directorio también puedes ejecutar cualquiera de estas opciones.

```bash
python sandbox.py --solo-clave
python sandbox.py
python sandbox.py --periodo 2026-10
```

La primera opción se detiene al verificar datos en una respuesta. La prueba completa hace hasta seis consultas de lectura. Comprueba las instituciones del periodo, la UF del día, el balance y los resultados del banco 001, el periodo más reciente de capital básico y la lista de instituciones de septiembre de 2022. Por defecto se prueba el mes de hace dos meses para contemplar el rezago de publicación. La vigencia de la clave y la cobertura de cada recurso se evalúan por separado.

| Salida | Significado |
| --- | --- |
| 0 | Clave aceptada y comprobaciones solicitadas correctas. |
| 2 | Falta configuración o el periodo de entrada es incorrecto. |
| 3 | La CMF respondió con el código 91 de clave inválida. |
| 4 | Sin confirmar. Puede deberse a cuota agotada, falta de clave en la petición, problemas de conexión o ausencia de datos verificables. |
| 5 | La CMF entregó datos con la clave, pero alguna consulta no se pudo validar. |

La [tabla de errores de la CMF](https://api.cmfchile.cl/api-codigos-de-error.html) distingue la cuota agotada (90), la clave inválida (91) y la clave ausente (92). Una caída del servicio o un HTTP 200 sin datos reconocibles no demuestran que la clave esté activa o revocada.

## Desarrollo local

Desde la raíz del repositorio, instala las dependencias en un entorno virtual. En Windows puedes usar `py -3` en lugar de `python`.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

El SDK usa la variable de proceso `API_CMF`. Si no existe, lee únicamente esa entrada del archivo local `.env` en la raíz del repositorio con `python-dotenv`. Para ello, copia `.env.example` a `.env` y completa el valor en un editor privado. Conserva vacía la plantilla versionada. Si el directorio se sincroniza con la nube, es preferible usar la variable del sistema. Git ignora los archivos de configuración privada, pero esto no controla la sincronización externa.

La v3 requiere la clave como parámetro de consulta. Evita las trazas de red y los registros de URLs completas en intermediarios. El cliente limita el destino a la API de la CMF, desactiva las redirecciones y comunica errores mediante `CmfError`, con los campos `status` y `code`. Las pruebas automatizadas simulan el transporte y usan valores efímeros.

## Uso básico

```python
from cmf import CmfBancos

cmf_client = CmfBancos(timeout=20)
instituciones = cmf_client.instituciones_bancarias(year=2022, month=9)
balance = cmf_client.bs_institucion(year=2022, month=9, instituciones="001")
resultados = cmf_client.er_institucion(year=2022, month=9, instituciones="001")
uf = cmf_client.get_uf_actual()
```

El constructor conserva la opción de recibir la clave en memoria para programas que ya gestionan sus credenciales. Se mantienen los métodos de indicadores y reportes. La respuesta HTTP sin procesar ya no se almacena en el cliente.

## Documentación de los métodos

### Indicadores Financieros Chilenos

Por defecto, si no se proporciona una fecha de inicio (`from_`), se establecerá en un año antes de la fecha de fin (`to_`). Si no se proporciona una fecha de fin, se establecerá en la fecha actual. Si no se proporcionan ambas fechas, la fecha de inicio será un año antes de la fecha actual y la fecha de fin será la fecha actual. Todos los métodos aceptan el formato "YYYY/MM/DD" si se desean datos diarios. Si se desean datos mensuales se debe ingresar el formato "YYYY/MM".

Los siguientes son los métodos disponibles en la clase `IndicadoresFinancierosChilenos`:

- `get_dolares(from_:str = None, to_:str = None)`: 
  - **from_** (str, optional): La fecha de inicio en formato "YYYY/MM/DD" para obtener los datos de tipo de cambio de dólares. 
  - **to_** (str, optional): La fecha de fin en formato "YYYY/MM/DD" para obtener los datos de tipo de cambio de dólares.

  Obtiene los datos de tipo de cambio de dólares para el período especificado.
  
  Ejemplo de uso:
  
  ```python
  dolares = cmf_client.get_dolares(from_="2023/01/01", to_="2023/07/01")
  print(dolares)
  ```

- `get_euros(from_:str = None, to_:str = None)`: 
  - **from_** (str, optional): La fecha de inicio en formato "YYYY/MM/DD" para obtener los datos de tipo de cambio de euros. 
  - **to_** (str, optional): La fecha de fin en formato "YYYY/MM/DD" para obtener los datos de tipo de cambio de euros.
  
  Obtiene los datos de tipo de cambio de euros para el período especificado.
  
  Ejemplo de uso:
  
  ```python
  euros = cmf_client.get_euros(from_="2023/01/01", to_="2023/07/01")
  print(euros)
  ```

- `get_ipc(from_:str = None, to_:str = None)`: 
  - **from_** (str, optional): El mes de inicio en formato "YYYY/MM" para obtener los datos del Índice de Precios al Consumidor (IPC). 
  - **to_** (str, optional): El mes de fin en formato "YYYY/MM" para obtener los datos del IPC.
  
  Obtiene los datos del Índice de Precios al Consumidor (IPC) para el período especificado.
  
  Ejemplo de uso:
  
  ```python
  ipc = cmf_client.get_ipc(from_="2023/01", to_="2023/07")
  print(ipc)
  ```

- `get_tip(from_:str = None, to_:str = None)`: 
  - **from_** (str, optional): El mes de inicio en formato "YYYY/MM" para obtener los datos de la Tasa de Interés Promedio (TIP). 
  - **to_** (str, optional): El mes de fin en formato "YYYY/MM" para obtener los datos de la TIP.
  
  Obtiene los datos de la Tasa de Interés Promedio (TIP) para el período especificado.
  
  Ejemplo de uso:
  
  ```python
  tip = cmf_client.get_tip(from_="2023/01", to_="2023/07")
  print(tip)
  ```

- `get_tmc(from_:str = None, to_:str = None)`: 
  - **from_** (str, optional): El mes de inicio en formato "YYYY/MM" para obtener los datos de la Tasa Máxima Convencional (TMC). 
  - **to_** (str, optional): El mes de fin en formato "YYYY/MM" para obtener los datos de la TMC.


  
  Obtiene los datos de la Tasa Máxima Convencional (TMC) para el período especificado.
  
  Ejemplo de uso:
  
  ```python
  tmc = cmf_client.get_tmc(from_="2023/01", to_="2023/07")
  print(tmc)
  ```

- `get_uf(from_:str = None, to_:str = None)`: 
  - **from_** (str, optional): El mes de inicio en formato "YYYY/MM" para obtener los datos de la Unidad de Fomento (UF). 
  - **to_** (str, optional): El mes de fin en formato "YYYY/MM" para obtener los datos de la UF.
  
  Obtiene los datos de la Unidad de Fomento (UF) para el período especificado.
  
  Ejemplo de uso:
  
  ```python
  uf = cmf_client.get_uf(from_="2023/01", to_="2023/07")
  print(uf)
  ```

- `get_utm(from_:str = None, to_:str = None)`: 
  - **from_** (str, optional): El mes de inicio en formato "YYYY/MM" para obtener los datos de la Unidad Tributaria Mensual (UTM). 
  - **to_** (str, optional): El mes de fin en formato "YYYY/MM" para obtener los datos de la UTM.
  
  Obtiene los datos de la Unidad Tributaria Mensual (UTM) para el período especificado.
  
  Ejemplo de uso:
  
  ```python
  utm = cmf_client.get_utm(from_="2023/01", to_="2023/07")
  print(utm)
  ```

### Reportes Bancarios Chilenos

- `instituciones_bancarias(year=None, month=None)`

    Lista las instituciones de un mes específico. Sin argumentos consulta tres meses calendario atrás.

    ```python
    instituciones = cmf_client.instituciones_bancarias(year="2022", month="09")
    ```

- `ac_capital_basico(cantidad:str, instituciones:str)`: 

    Obtiene el capital básico para múltiples períodos de tiempo de las instituciones bancarias especificadas.

    Ejemplo de uso:

    ```python
    capital_basico = cmf_client.ac_capital_basico(cantidad="12", instituciones="001")
    print(capital_basico)
    ```

- `ac_patrimonio_efectivo(cantidad:str, instituciones:str)`: 

    Obtiene el patrimonio efectivo para múltiples períodos de tiempo de las instituciones bancarias especificadas.

    Ejemplo de uso:

    ```python
    patrimonio_efectivo = cmf_client.ac_patrimonio_efectivo(cantidad="12", instituciones="001")
    print(patrimonio_efectivo)
    ```

- `ac_riesgo_credito(cantidad:str, instituciones:str)`: 

    Obtiene la razón entre el patrimonio efectivo y los activos ponderados por riesgo de crédito (IRS).

    Ejemplo de uso:

    ```python
    riesgo_credito = cmf_client.ac_riesgo_credito(cantidad="12", instituciones="001")
    print(riesgo_credito)
    ```

- `ac_capital_activos(cantidad:str, instituciones:str)`: 

    Obtiene el cociente de capital básico / activos totales (IRE) para múltiples períodos de tiempo de las instituciones bancarias especificadas.

    Ejemplo de uso:

    ```python
    capital_activos = cmf_client.ac_capital_activos(cantidad="12", instituciones="001")
    print(capital_activos)
    ```

- `ac_componentes_todos(year:str, month:str, instituciones:str)`: 

    Obtiene todas las cifras de los componentes de la Adecuación de Capital para la institución y el período de tiempo especificados.

    Ejemplo de uso:

    ```python
    componentes_todos = cmf_client.ac_componentes_todos(year='2020', month='09', instituciones="001")
    print(componentes_todos)
    ```

- `bs_institucion(year, instituciones, month=None)`

    Obtiene el balance del año indicado. Al incluir `month`, solicita únicamente ese mes.

    Ejemplo de uso:

    ```python
    balance_institucion = cmf_client.bs_institucion(year="2022", instituciones="001")
    print(balance_institucion)
    ```

- `bs_lista_cuentas(year:str, month:str)`: 

    Obtiene la lista de cuentas existentes en el balance durante el mes y el año especificado.

    Ejemplo de uso:

    ```python
    lista_cuentas = cmf_client.bs_lista_cuentas(year="2022", month="09")
    print(lista_cuentas)
    ```

- `bs_cuentas_instituciones(year, codigo_cuenta, month=None, instituciones=None)`

    Obtiene una cuenta del balance de todas las instituciones. Admite filtrar por mes y por institución.

    Ejemplo de uso:

    ```python

    # Detalle de la cuenta de Cuentas por cobrar a filiales del banco por servicios prestados (aplica solo a nivel individual del banco).
    cuenta_instituciones = cmf_client.bs_cuentas_instituciones(year="2022", codigo_cuenta="190000600")
    print(cuenta_instituciones)
    ```

- `bs_historico_cuenta_institucion(periodo:str, month:str, codigo_cuenta:str, instituciones:str)`: 

    Obtiene el detalle de una cuenta del balance durante el mes especificado y un periodo predeterminado de años para las instituciones especificadas. El parametro ´´´periodo´´´ puede tener los siguientes valores: "periodo1" (Años 1995-2007), "periodo2" (2008) y "periodo3" (2009-hoy).

    Ejemplo de uso:

    ```python
    historico_cuenta = cmf_client.bs_historico_cuenta_institucion(
                                                                  periodo='periodo3', 
                                                                  month='06',
                                                                  codigo_cuenta='246000304',
                                                                  instituciones='001'
                                                                  )
    print(historico_cuenta)
    ```

- `er_institucion(year, instituciones, month=None)`

    Obtiene el estado de resultados del año indicado. Al incluir `month`, solicita únicamente ese mes.

    Ejemplo de uso:

    ```python
    estado_resultados = cmf_client.er_institucion(year="2022", instituciones="001")
    print(estado_resultados)
    ```

- `er_lista_cuentas(year:str, month:str)`: 

    Obtiene la lista de cuentas existentes en el estado de resultados durante el mes y el año especificado.

    Ejemplo de uso:

    ```python
    lista_cuentas_er = cmf_client.er_lista_cuentas(year="2023", month="01")
    print(lista_cuentas_er)
    ```

- `er_cuenta_instituciones(year:str, month:str, codigo_cuenta:str)`: 

    Obtiene el detalle de una cuenta del estado de resultados durante el mes y el año especificado para todas las instituciones.

    Ejemplo de uso:

    ```python
    # Solicitar los datos para las Comisiones por asesorías financieras durante Enero de 2023
    cuenta_instituciones_er = cmf_client.er_cuenta_instituciones(year="2022", month="09", codigo_cuenta="416280224")
    print(cuenta_instituciones_er)
    ```

- `fb_perfil_institucion(instituciones:str, year:str, month:str)`: 

    Obtiene el perfil de una institución financiera para el año y mes especificados.

    Ejemplo de uso:

    ```python
    perfil_institucion = cmf_client.fb_perfil_institucion(instituciones="001", year="2022", month="09")
    print(perfil_institucion)
    ```

- `fb_accionistas_institucion(instituciones:str, year:str, month:str)`: 

    Obtiene los accionistas de una institución financiera para el año y mes especificados.

    Ejemplo de uso:

    ```python
    accionistas_institucion = cmf_client.fb_accionistas_institucion(instituciones="001", year="2022", month="09")
    print(accionistas_institucion)
    ```

- `fb_ejecutivos_institucion(instituciones:str, year:str, month:str)`: 

    Obtiene los ejecutivos principales de una institución financiera para el año y mes especificados.

    Ejemplo de uso:

    ```python
    ejecutivos_institucion = cmf_client.fb_ejecutivos_institucion(instituciones="001", year="2022", month="09")
    print(ejecutivos_institucion)
    ```

## Disclaimer

La información contenida en este documento es solo para fines informativos y educativos. Nada de lo contenido en este documento se podrá interpretar como asesoramiento financiero, legal o impositivo. El contenido de este documento corresponde únicamente a la opinión del autor, el cual no es un asesor financiero autorizado ni un asesor de inversiones registrado. El autor no está afiliado como promotor de los servicios de la CMF.

Este documento no es una oferta para vender ni comprar instrumentos financieros. Nunca invierta más de lo que puede permitirse perder. Usted debe consultar a un asesor profesional registrado antes de realizar cualquier inversión.