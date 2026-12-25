# Spec Delta

## Purpose

El desarrollador puede usar cualquiera de los dos proveedores desde Python sin configurar el otro ni compartir credenciales entre servicios.

## ADDED Requirements

### Requirement: AUT-01 Elección explícita de cliente

El paquete SHALL exponer `CMF`, `CmfBancos` y `CmfBest` desde `cmf`. El acceso agrupado SHALL ser equivalente al cliente individual con los mismos argumentos. Importar, construir y acceder a un cliente no debe iniciar peticiones ni requerir ambas claves.

#### Scenario: Construcción sin configuración

- **GIVEN** un proceso sin claves
- **WHEN** importa y crea los tres objetos y accede a `cmf.bancos` y `cmf.best`
- **THEN** no hay llamadas de red, escrituras en disco ni errores por credenciales
- **AND** los accesos sucesivos al mismo atributo reutilizan su cliente

#### Scenario: Paridad de los dos modos

- **WHEN** se solicita el mismo recurso mediante el cliente individual y la propiedad equivalente de `CMF`
- **THEN** coinciden el destino, la ruta, las opciones efectivas, el valor devuelto o la clase de error

### Requirement: AUT-02 Resolución independiente

Cada cliente SHALL resolver su credencial al realizar su primera petición válida. Un argumento explícito prevalece sobre la variable de proceso correspondiente. `None` delega en el entorno. Un valor vacío, solo espacios o con caracteres de control SHALL fallar sin red y sin probar la clave del otro proveedor.

#### Scenario: Solo Bancos

- **GIVEN** únicamente `API_CMF` definida
- **WHEN** se llama a Bancos y se intenta llamar a BEST, en cualquier orden
- **THEN** solo Bancos hace su petición y BEST eleva `CmfConfigurationError` con el nombre `API_CMF_BEST`

#### Scenario: Solo BEST

- **GIVEN** únicamente `API_CMF_BEST` definida
- **WHEN** se llama a ambos clientes en cualquier orden
- **THEN** solo BEST hace su petición y Bancos eleva `CmfConfigurationError` con el nombre `API_CMF`

#### Scenario: Ambas o ninguna

- **WHEN** se solicita una operación válida de cada cliente con ambas variables disponibles
- **THEN** cada uno usa exclusivamente la suya
- **AND** al repetir en instancias nuevas sin variables ambos fallan de forma independiente antes de enviar tráfico

#### Scenario: Precedencia por instancia

- **GIVEN** un entorno con ambas variables y una instancia creada con `best_api_key` explícita
- **WHEN** se intercalan consultas de esa instancia y de otra construida sin argumentos
- **THEN** solo cambia la autenticación de BEST de la primera instancia y el proceso conserva su entorno
- **AND** una clave explícita en blanco nunca se sustituye silenciosamente por la del entorno

### Requirement: AUT-03 Destino y canal de autenticación

El SDK SHALL usar HTTPS con verificación TLS y destinos fijos. Bancos envía `apikey` en la consulta solo a `api.cmfchile.cl`. BEST envía `x-api-key` en la cabecera solo a `apibest.cmfchile.cl`. Ningún filtro puede reemplazar el host, inyectar parámetros o aceptar una URL absoluta. Toda redirección debe detenerse antes de un segundo envío.

#### Scenario: Destino incorrecto o redirección

- **WHEN** se ingresa un identificador con una URL, parámetros de consulta o segmentos de navegación
- **THEN** el cliente falla localmente sin emitir HTTP
- **AND** si una ruta válida recibe un 302, se informa el estado y no se sigue el destino

#### Scenario: Redirección con destino sensible

- **GIVEN** una respuesta 301, 302, 303, 307 o 308 con un destino del mismo host o de un tercero que refleja un marcador de autenticación
- **WHEN** se hace una consulta a cualquiera de los proveedores con reintentos configurados
- **THEN** se conserva el estado en `CmfHTTPError` y el número total de envíos es uno
- **AND** ninguna salida ni excepción reproduce la cabecera de destino o el marcador

#### Scenario: Rechazo de un proveedor

- **WHEN** Bancos rechaza su credencial
- **THEN** se informa el fallo de Bancos sin enviar una segunda petición a BEST ni probar otra clave
- **AND** las consultas independientes de BEST siguen disponibles

### Requirement: AUT-04 Confidencialidad y portabilidad

El SDK SHALL mantener los secretos fuera de salidas, excepciones y sus cadenas, representaciones, archivos, telemetría, registros de transporte y ejemplos. La biblioteca instalada consume argumentos o variables de proceso. En desarrollo el usuario puede cargar un `.env` privado desde la aplicación. El SDK no busca archivos en carpetas arbitrarias ni accede al registro de Windows.

#### Scenario: Error con eco del secreto

- **GIVEN** marcadores efímeros distintos en ambos clientes y un fallo que incluye URL, cabeceras o cuerpo con el marcador
- **WHEN** se capturan salidas, registros de depuración del transporte, representaciones y traza de la excepción pública
- **THEN** ninguna contiene marcadores, su forma codificada, URL autenticada ni texto remoto sin filtrar
- **AND** el usuario puede identificar el proveedor y la categoría del fallo sin que los atributos públicos ni las excepciones encadenadas conserven el intercambio autenticado

#### Scenario: Proyecto con archivo privado

- **WHEN** la aplicación de desarrollo carga `.env` sin sobrescribir el entorno y construye los clientes
- **THEN** ambas claves se resuelven como variables del proceso y el SDK no modifica el archivo ni escribe copias
