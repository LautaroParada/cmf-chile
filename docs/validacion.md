# Ensayos de distribución y verificación del servicio

Las pruebas normales bloquean el acceso de red antes de importar los casos. Los identificadores de `tests/routes.json` provienen de la matriz y no del constructor de rutas. `python -m tools.contract` comprueba su igualdad. Ejecuta `python -m pytest` para los contratos, regresiones de seguridad, simulación de la campaña y migración. La comprobación del checkout con `python -m pytest tools/test_inventory.py` se mantiene separada.

El workflow de la rama cmf-update crea una pareja de artefactos, comprueba el contenido y publica para sus jobs únicamente esos archivos y su manifiesto SHA-256 durante un día. Cada celda verifica la identidad del commit y los archivos. Instala cada formato desde su ruta en un entorno temporal exterior diferente, sin caché. Comprueba imports, dependencias y procedencia antes de añadir herramientas. Ejecuta las pruebas contra la instalación en Windows, Ubuntu y macOS con Python 3.11 a 3.15. Linux con Python 3.10 debe rechazar ambos formatos expresamente por el mínimo declarado. La definición de la matriz por sí sola no acredita compatibilidad.

## Campaña opcional para el responsable de pruebas

El ejecutor de desarrollo solo se habilita fuera de CI en Windows. Requiere autorización del titular, cuota y una compilación comprobada. No forma parte del paquete. Usa un entorno nuevo fuera del clon, instala el wheel auditado y copia solo `tools` y `tests/routes.json` a un directorio temporal de ensayo. Verifica la procedencia del import, la firma del inventario con el contrato y las pruebas sin red antes de iniciar. El lanzador requiere Python aislado (`-I`), una carpeta nueva bajo el directorio local de aplicaciones de Windows en `CMF/validaciones/AAAAMMDD-HHmmss-r3` y el SHA de 40 caracteres del código. El punto de entrada es `tools.live.main`. Los argumentos obligatorios son `--live --directory RUTA --sha SHA --purpose initial --ids all`. Se pueden indicar IDs separados por espacios para un lote menor.

Presupuesto inicial de la revisión, sin contar repeticiones ni verificaciones posteriores de saldo.

| Servicio | IDs | Controles | GET |
|---|---:|---:|---:|
| Bancos | 111 | TMC de 2026 y corte posterior a octubre de 2025 | 113 |
| BEST | 6 | Rango de serie hasta el décimo aniversario | 7 |

El primer GET de BEST es consumo. Se leen en memoria los saldos y el límite por minuto. Una reanudación con BEST vuelve a comprobar el saldo. El saldo de Bancos es desconocido. El presupuesto prudente separa las 41 solicitudes históricas de las nuevas y contabiliza también envíos inciertos. Se trabaja en serie, con esperas mínimas de 1 y 7 segundos y control de ventana de BEST. Las pruebas reales usan timeout 20 y cero reintentos del SDK.

El registro atómico privado incluye el plan de cada lote y los intentos antes de transmitir. Los fallos locales no cuentan como tráfico. Con `initial` se omiten resultados vigentes aprobados. Solo se repite un ID por una hipótesis identificada. Los controles independientes usan el adaptador de requests con redirecciones y reintentos deshabilitados. Los errores ambiguos se dejan pendientes. Un rechazo de acceso, fallo TLS o agotamiento de cuota requiere detener el servicio afectado e investigar antes de reanudar. Ninguna incidencia se atribuye automáticamente a la CMF.

### Cotizaciones del día

La CMF actualiza el [dólar](https://api.cmfchile.cl/documentacion/Dolar.html) y el [euro](https://api.cmfchile.cl/documentacion/Euro.html) de lunes a viernes, salvo feriados, según sus [preguntas frecuentes](https://api.cmfchile.cl/preguntas-frecuentes.html). Un [código 81](https://api.cmfchile.cl/api-codigos-de-error.html) deja pendiente la comprobación positiva. Una cotización histórica permite comprobar el acceso, pero corresponde a otra ruta.

Para reanudar ambos casos una vez publicados los datos, utiliza `--purpose recovery --ids DOL-01 EUR-01` con el directorio existente y el SHA del wheel auditado. Si solo queda una moneda pendiente, indica solo su ID. En Windows instala `tzdata` en el entorno de ensayo antes de ejecutar el lanzador. Es una herramienta de validación ajena a las dependencias del SDK.

El ensayo exige una única observación con valor numérico positivo y fecha del día en `America/Santiago`. Registra la fecha comprobada y conserva el importe solo en memoria. Si durante la consulta cambia el día en Santiago, el resultado queda pendiente. Esta comprobación se limita a DOL-01 y EUR-01. El SDK devuelve la respuesta íntegra sin aplicar filtros de calendario.

### Controles por familia

Se empieza por los catálogos de cuentas e instituciones. Para CAP-07 a CAP-20 se usa noviembre de 2020. BEST-05 comprueba el aniversario de febrero de 2024 y el control adicional de BEST-03 el de 2016. La validación compara datos en memoria y conserva únicamente resultados agregados. No se guardan respuestas ni valores de consumo. Los controles se ejecutan en el mismo proceso que las consultas que necesitan comparar.

En las pruebas reales se sustituyen las cuentas de ejemplo de BAL y ER por `100000000` y `411000000`, presentes en los catálogos del periodo. Las filas de contrato simuladas mantienen los valores originales. El control `history` permite contrastar el año 2008 y `periodo2`. El propósito `paired` compara las regresiones de capital con una segunda solicitud independiente y `short` contrasta un mes. `official` selecciona el ejemplo publicado de ER y `otherbank` cambia solo la institución. Los propósitos `availability`, `calendar`, `leap` y `leap_control` aíslan los bordes de calendario. Ninguna de estas decisiones del ensayo altera los filtros de los clientes.

Para reproducir la ejecución local, prepara el directorio temporal con un subdirectorio `tools` que contenga `__init__.py`, `live.py`, `contract.py` y `semantic.py`, y otro `tests` que contenga `routes.json`. Compara los archivos con los del commit validado. En ese directorio de confianza, crea un lanzador `ensayo.py` con este contenido.

```python
from pathlib import Path
import runpy
import sys

sys.path.append(str(Path(__file__).resolve().parent))
runpy.run_module("tools.live", run_name="__main__")
```

Ejecuta ese archivo con el Python del entorno instalado y las opciones `-I -B`, seguidas de la ruta del lanzador y los argumentos obligatorios indicados antes. Mantén el registro en el mismo directorio privado para reanudar la campaña. La lectura opcional de las dos variables de usuario o sistema pertenece exclusivamente al lanzador de Windows.
