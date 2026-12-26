# Trazabilidad de los escenarios R3

Cada fila indica dónde comprobar el escenario en la suite instalada o en los controles de distribución. Los enlaces remiten a los requisitos completos. Las selecciones positivas se identifican por el ID de la matriz en `test_route[ID]`. Los resultados de campañas externas se contabilizan por separado.

| Requisito | Escenario | Evidencia ejecutable |
|---|---|---|
| [BAN-01](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Seis variantes para un mismo recurso | `test_routes.py::test_route`, `test_filters.py::test_statements` |
| [BAN-01](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Fecha individual y ceros iniciales | `test_routes.py::test_route`, `test_filters.py::test_history` |
| [BAN-01](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Periodo histórico predefinido | `test_filters.py::test_history`, `test_filters.py::test_statements` |
| [BAN-02](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Dos catálogos diferentes | `test_filters.py::test_catalogs_and_profiles` |
| [BAN-02](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Fichas por institución | `test_routes.py::test_route`, `test_filters.py::test_catalogs_and_profiles`, `test_filters.py::test_mandatory` |
| [BAN-03](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Indicador mensual y regresión | `test_routes.py::test_route`, `test_filters.py::test_capital_rejection` |
| [BAN-03](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Detalle asociado a su grupo | `test_routes.py::test_route`, `test_filters.py::test_components` |
| [BAN-03](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Historia limitada o fallo del servicio | `test_filters.py::test_components` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Granularidad del rango | `test_filters.py::test_suspended_and_dates`, `test_routes.py::test_route` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Combinaciones inadmisibles | `test_filters.py::test_indicators`, `test_filters.py::test_suspended_and_dates` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Rango diario del euro | `test_routes.py::test_route` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | IPC y UTM posteriores a un mes | `test_routes.py::test_route`, `test_filters.py::test_suspended_and_dates` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Intervalos de IPC y UTM | `test_routes.py::test_route` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Distinción entre año y mes en TIP | `test_filters.py::test_rate_cutoffs` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | TMC posterior al cierre de un año | `test_filters.py::test_rate_cutoffs` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | TMC posterior a dos cortes mensuales | `test_filters.py::test_rate_cutoffs` |
| [BAN-04](../openspec/changes/cmf-update/specs/bancos-v3/spec.md) | Comprobación del filtro mensual sin depender de cantidades históricas | `test_live.py::test_controls`, `test_filters.py::test_rate_cutoffs` |
| [BES-01](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Código nuevo | `test_filters.py::test_opaque` |
| [BES-01](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Límites de últimos periodos | `test_filters.py::test_limits` |
| [BES-01](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Serie histórica | `test_routes.py::test_route`, `test_filters.py::test_best_data` |
| [BES-02](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Cuadros por cantidad | `test_filters.py::test_limits`, `test_filters.py::test_best_data` |
| [BES-02](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Rango y duplicados | `test_filters.py::test_best_data` |
| [BES-02](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Intervalo fuera de contrato | `test_filters.py::test_limits` |
| [BES-03](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Consulta aislada de cuota | `test_filters.py::test_best_data`, `test_routes.py::test_route` |
| [BES-04](../openspec/changes/cmf-update/specs/best-v1/spec.md) | Conservación del identificador | `test_filters.py::test_opaque`, `test_filters.py::test_segments` |
| [AUT-01](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Construcción sin configuración | `test_clients.py::test_lazy_parity_and_close` |
| [AUT-01](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Paridad de los dos modos | `test_clients.py::test_lazy_parity_and_close` |
| [AUT-02](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Solo Bancos | `test_clients.py::test_independent` |
| [AUT-02](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Solo BEST | `test_clients.py::test_independent` |
| [AUT-02](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Ambas o ninguna | `test_clients.py::test_independent` |
| [AUT-02](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Precedencia por instancia | `test_clients.py::test_blank`, `test_clients.py::test_precedence_and_rotation` |
| [AUT-03](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Destino incorrecto o redirección | `test_filters.py::test_segments`, `test_clients.py::test_redirect` |
| [AUT-03](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Redirección con destino sensible | `test_clients.py::test_redirect` |
| [AUT-03](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Rechazo de un proveedor | `test_clients.py::test_isolation` |
| [AUT-04](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Error con eco del secreto | `test_clients.py::test_echo`, `test_clients.py::test_real_http_stack_no_network`, `test_clients.py::test_debug_guard` |
| [AUT-04](../openspec/changes/cmf-update/specs/client-auth/spec.md) | Proyecto con archivo privado | `test_clients.py::test_precedence_and_rotation` |
| [DIST-01](../openspec/changes/cmf-update/specs/distribution/spec.md) | Instalación independiente del clon | CI · install (wheel y sdist) |
| [DIST-01](../openspec/changes/cmf-update/specs/distribution/spec.md) | Mínimo de distribución independiente de la máquina de desarrollo | CI · reject, CI · install (wheel y sdist) |
| [DIST-01](../openspec/changes/cmf-update/specs/distribution/spec.md) | Aplicación sin entorno de desarrollo | CI · install (wheel y sdist), `test_clients.py::test_lazy_parity_and_close` |
| [DIST-02](../openspec/changes/cmf-update/specs/distribution/spec.md) | Control de cobertura | `test_live.py::test_manifests`, `test_routes.py::test_route`, tools/contract.py |
| [DIST-02](../openspec/changes/cmf-update/specs/distribution/spec.md) | Alcance y evidencia de la revisión para aprobación | `test_routes.py::test_contract`, `test_live.py::test_manifests`, tools/contract.py |
| [DIST-02](../openspec/changes/cmf-update/specs/distribution/spec.md) | Consumo de API durante las pruebas | `test_routes.py::test_network_disabled`, `test_live.py::test_ci`, `test_live.py::test_interrupted`, `test_live.py::test_best_window` |
| [DIST-03](../openspec/changes/cmf-update/specs/distribution/spec.md) | Usuario del cliente anterior | `test_migration.py::test_migration` |
| [DIST-03](../openspec/changes/cmf-update/specs/distribution/spec.md) | Separación de la investigación | `test_routes.py::test_contract`, CI · build y tools/distribution.py |
| [DIST-04](../openspec/changes/cmf-update/specs/distribution/spec.md) | Preparación de una versión | CI · build y tools/distribution.py, git check-ignore y git ls-files |
| [HTTP-01](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Regresión del cliente antiguo | `test_routes.py::test_route` |
| [HTTP-01](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Tipos y precisión | `test_http.py::test_root`, `test_filters.py::test_best_data` |
| [HTTP-02](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Respuesta original | `test_http.py::test_bytes` |
| [HTTP-02](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Representaciones incompatibles | `test_http.py::test_formats`, `test_http.py::test_format_rejection` |
| [HTTP-03](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Códigos diferentes en Bancos | `test_http.py::test_provider`, `test_http.py::test_status_code` |
| [HTTP-03](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Credencial de BEST y permisos | `test_http.py::test_missing`, `test_http.py::test_status` |
| [HTTP-03](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Respuesta inesperada o fallo de red | `test_http.py::test_decode`, `test_http.py::test_status`, `test_http.py::test_faults`, `test_http.py::test_timeout` |
| [HTTP-03](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Error de fecha y redirección | `test_http.py::test_status_code`, `test_clients.py::test_redirect` |
| [HTTP-03](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Protocolo sin estado HTTP interpretable | `test_http.py::test_faults`, `test_clients.py::test_echo` |
| [HTTP-03](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Interrupción durante la lectura del cuerpo | `test_http.py::test_faults`, `test_http.py::test_timeout` |
| [HTTP-03](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Fallo de decodificación con cuerpo completo | `test_http.py::test_decode` |
| [HTTP-04](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Intentos contados | `test_http.py::test_retry`, `test_http.py::test_timeout` |
| [HTTP-04](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Aislamiento de estado entre intentos | `test_http.py::test_reset_status` |
| [HTTP-04](../openspec/changes/cmf-update/specs/http-contract/spec.md) | Cuota y errores permanentes | `test_http.py::test_delay`, `test_http.py::test_status`, `test_http.py::test_faults`, `test_http.py::test_provider` |
