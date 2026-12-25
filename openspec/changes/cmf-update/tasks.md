# Tasks

Plan para una futura implementación. Todas las tareas quedan pendientes. La validación de OpenSpec solo comprueba los documentos. Las cuatro decisiones de compatibilidad están confirmadas. Antes de iniciar el desarrollo, el propietario debe aprobar la versión consolidada de la [propuesta](proposal.md), el [diseño](design.md) y la [matriz](routes.md). Las verificaciones de diagnóstico no completan tareas de implementación.

## 1. Cerrar el contrato aprobado

- [ ] 1.1 Identificar la revisión que recibió aprobación integral y comprobar que coincide con el mínimo Python 3.11, nombres en inglés, JSON completo y tiempo de espera de 20 segundos por intento. Verificar la correspondencia con DIST-01 y DIST-03.
- [ ] 1.2 Revisar la [matriz](routes.md) contra los índices oficiales de ambas versiones y registrar fecha, fuente, modalidad, exclusión o discrepancia por recurso. Comprobar que cada fila tiene un ID único y que ninguna variante pendiente se contabiliza como operativa (DIST-02).
- [ ] 1.3 Comprobar las decisiones de los diez casos originales contra la matriz antes de codificar. Verificar que los IDs mensuales se conservan, que se añadieron TIP-06 y TMC-06 anuales y que TMC-04 es el único selector en P. Si llega nueva evidencia, someter la diferencia a revisión antes de habilitarla.
- [ ] 1.4 Contrastar las omisiones de fecha e institución en fichas y capital, el alcance del código de sistema y los aniversarios de BEST. Revisar cualquier ampliación de filtros en la matriz, requisitos y escenarios antes de programarla.

## 2. Preparar distribución y entorno de pruebas

- [ ] 2.1 Configurar el paquete en `pyproject.toml` con el mínimo aprobado, import `cmf` y dependencias separadas. Construir wheel y distribución fuente preliminares y verificar sus metadatos según DIST-01.
- [ ] 2.2 Verificar las exclusiones de Git, incorporar `.env.example` solo con `API_CMF=` y `API_CMF_BEST=`, y documentar la carga local desde la aplicación. Comprobar el índice, `git check-ignore` y el contenido de la plantilla sin imprimir valores privados (AUT-04, DIST-04).
- [ ] 2.3 Configurar pruebas sin red por defecto, transporte simulado, marcadores efímeros y activación explícita de pruebas reales. Demostrar que el conjunto ordinario corre sin claves y falla ante un intento de red (DIST-02).
- [ ] 2.4 Crear casos independientes del constructor de rutas. Reconciliar 117 IDs, 116 pruebas de selección positiva y una negativa para TMC-04, sin llamadas reales. Documentar las tres categorías de evidencia y la incorporación de una fila (DIST-02).

## 3. Implementar clientes y autenticación

- [ ] 3.1 Exponer las tres clases, reutilizar cada propiedad y permitir el cierre individual y agrupado. Probar imports sin variables, ausencia de efectos al construir y equivalencia entre las dos formas de acceso (AUT-01).
- [ ] 3.2 Resolver por instancia la clave propia y verificar ambas, una sola en cada sentido, ninguna, valores explícitos vacíos y precedencia intercalada, con conteo de envíos y entorno intacto (AUT-02).
- [ ] 3.3 Aplicar destinos fijos y autenticación aislada. Verificar host, TLS, consulta o cabecera según proveedor, bloqueo de redirecciones y ausencia de cambio de servicio ante rechazos (AUT-03).
- [ ] 3.4 Probar la confidencialidad en representaciones, registros de transporte, redirecciones, cuerpos con eco, excepciones, reintentos y trazas. Comprobar ausencia de marcadores originales y codificados. Documentar los dos clientes, el agrupador y la rotación de claves (AUT-04).

## 4. Implementar el contrato HTTP

- [ ] 4.1 Devolver el valor JSON completo y comprobar igualdad estructural con respuestas de prueba que incluyan campos futuros, ceros iniciales, nulos, listas vacías, duplicados y fechas anidadas. Documentar la selección manual de una sección (HTTP-01).
- [ ] 4.2 Implementar bytes, XML y JSONP según proveedor. Verificar identidad de bytes descomprimidos, formato, función de retorno segura, ausencia de ejecución y rechazo de opciones incompatibles sin red (HTTP-02).
- [ ] 4.3 Implementar y documentar el mapa de errores con respuestas simuladas JSON y XML, también con HTTP 200 y en modo de bytes. Probar códigos de cuota, clave, permisos, datos, servidor, respuesta ilegible y fallos TLS sin falsos positivos sobre campos de negocio. Verificar por separado 302, 404 con código 71 y fallo de protocolo sin estado, sin fuga de datos ni reintentos (HTTP-03).
- [ ] 4.4 Aplicar tiempo de espera e intentos adicionales. Probar valores inválidos, 503 seguido de 200, tiempo agotado, 500, 429 y `Retry-After`. Verificar conteos exactos sin reintentos implícitos y documentar el coste de cada opción (HTTP-04).

## 5. Cubrir Bancos v3

- [ ] 5.1 Implementar `balance` e `income_statement` con tipos y ejemplos. Contrastar BAL-01 a BAL-08 y ER-01 a ER-08, los tres periodos históricos, los ceros iniciales y las combinaciones imposibles. Verificar un GET por consulta válida y cero en errores locales (BAN-01).
- [ ] 5.2 Incorporar `institutions`, `accounts` y las tres fichas. Probar BAL-09, BAL-10, ER-09, ER-10 y FIC-01 a FIC-03 incluida la forma sin barra final de integrantes en los dos casos del diagnóstico. Documentar fechas explícitas y contrastar que el reloj local no altera la ruta (BAN-02).
- [ ] 5.3 Incorporar `capital` y `capital_components`. Validar CAP-01 a CAP-20, detalles incompatibles, historia limitada y errores 500 sin reemplazo. Explicar el alcance de cada indicador y las limitaciones observadas (BAN-03).
- [ ] 5.4 Implementar `indicator` y documentar sus filtros. Verificar las 68 variantes inventariadas con 67 selecciones y un rechazo local. Probar EUR-11 con marcadores diarios, IPC y UTM por mes y año, ambos modos de TIP, TMC anual y el rechazo de TMC-04 sin tráfico. Comprobar UTM fuera del periodo de control, días imposibles, precisiones distintas y TAB UF 360 suspendida fuera del inventario (BAN-04, HTTP-01).

## 6. Cubrir APIBEST v1

- [ ] 6.1 Implementar identificadores opacos y protección de segmentos. Probar códigos nuevos con signos permitidos, intentos de modificar la ruta y escapes previos. Documentar cómo proporcionar un código sin catálogo instalado (BES-04).
- [ ] 6.2 Implementar `series` y verificar BEST-01 a BEST-03, extremos 1 y 100, fechas válidas e inválidas, aniversario del límite y un día adicional. Incluir un ejemplo por modalidad con la respuesta completa (BES-01, BES-02).
- [ ] 6.3 Implementar `tables` y verificar BEST-04 y BEST-05, extremos 1 y 12, fechas bisiestas, falta de selector y registros repetidos. Documentar el rango máximo sin recortes ni llamadas adicionales (BES-02).
- [ ] 6.4 Incorporar `usage` y documentar cuándo se consulta la cuota. Probar BEST-06 y comprobar que importar, construir, pedir series o pedir cuadros jamás consulta estadísticas por iniciativa del cliente (BES-03).

## 7. Verificar la entrega completa

- [ ] 7.1 Ejecutar ejemplos de migración de los 23 métodos de la referencia con respuestas simuladas. Comprobar import conservado, cambios de parámetros, fechas, estructura del resultado y casos sin equivalencia en la guía (DIST-03).
- [ ] 7.2 Instalar el wheel y el archivo fuente fuera del clon en entornos limpios de Windows, macOS y Linux. Verificar `Requires-Python: >=3.11`, rechazo de una versión inferior, pruebas en 3.11 y versiones estables posteriores compatibles, tipos, ejemplos sin red y ausencia de dependencias analíticas, archivos privados y herramientas de planificación (DIST-01, DIST-04).
- [ ] 7.3 Ejecutar la batería completa sin credenciales y reconciliar la matriz con pruebas, documentación y resultados. Verificar que toda fila habilitada tiene una prueba positiva y toda pendiente una negativa. Informar por separado las suspendidas y las omisiones aún sin resolver (DIST-02).
- [ ] 7.4 Solo con autorización de pruebas reales, documentar antes el presupuesto por proveedor y verificar una muestra por familia con la clave correspondiente. Registrar ID, fecha, resultado y límites sin secretos ni respuestas privadas. Si no se ejecutan, declarar la verificación en vivo pendiente (DIST-02, AUT-04).
- [ ] 7.5 Comparar la candidata con las decisiones aprobadas, comprobar el contenido de ambos artefactos y ejecutar `openspec validate cmf-update --strict`. Entregar el informe de cobertura y compatibilidad sin declarar cobertura total mientras queden casos abiertos.

## Workflow follow-up

- El archivo del cambio se evaluará tras la aceptación de la implementación. Este borrador no se archiva.
- La fusión y la publicación del paquete se gestionan por separado y requieren autorización.
