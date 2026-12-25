# Spec Delta

## Purpose

Los consumidores reciben el contenido de la CMF con un contrato predecible de éxito y de error. Una misma solicitud no cambia de fuente, formato ni alcance por decisiones ocultas del SDK.

## ADDED Requirements

### Requirement: HTTP-01 Respuesta completa

En una respuesta JSON exitosa el cliente SHALL devolver el valor raíz decodificado con los tipos estándar de Python. Preservará nombres, campos desconocidos, anidación, nulos, duplicados de listas y orden de registros. Se prohíbe extraer una sola sección, completar periodos, convertir fechas, convertir unidades, redondear o filtrar.

#### Scenario: Regresión del cliente antiguo

- **WHEN** Bancos devuelve `CodigosBalances` junto con otro campo
- **THEN** el resultado contiene ambos campos y no se reduce al contenido de `CodigosBalances`
- **AND** el mismo principio conserva `DescripcionesCodigosContables` en el catálogo de cuentas y `CodigosEstadosDeResultado` en resultados, sin renombrar ni exigir esos campos en otras respuestas
- **AND** el código `"001"` y el monto textual `"1.000,00"` siguen siendo cadenas

#### Scenario: Tipos y precisión

- **WHEN** BEST devuelve el número `2.571113`, una fecha de texto, una fecha numérica, ceros, nulos y dos registros iguales
- **THEN** el resultado es igual al JSON original decodificado sin transformaciones de dominio
- **AND** una lista vacía válida sigue siendo una lista vacía y no desencadena otra consulta

### Requirement: HTTP-02 Representación y bytes

`raw=True` SHALL devolver los bytes del cuerpo HTTP exitoso después de la descompresión del transporte, sin reserializar ni exponer la solicitud. En Bancos, `format="xml"` y `callback` para JSONP requieren `raw=True`. Ningún contenido se ejecuta. BEST solo ofrece JSON. Solicitar bytes no desactiva el tratamiento de errores del proveedor.

#### Scenario: Respuesta original

- **WHEN** se solicita el cuerpo JSON en bytes con espacios, caracteres UTF-8 y números con ceros finales
- **THEN** se recupera la misma secuencia de bytes del cuerpo descomprimido
- **AND** no se expone un objeto HTTP que contenga la URL autenticada

#### Scenario: Representaciones incompatibles

- **WHEN** se solicita XML sin `raw=True` o se combina XML con `callback`
- **THEN** se rechaza la combinación sin red
- **AND** JSONP válido de Bancos solo se devuelve como bytes sin evaluar el nombre de función ni el contenido

### Requirement: HTTP-03 Errores del proveedor y de transporte

Los fallos SHALL usar la jerarquía pública `CmfError` y el mapa de [diseño](../../design.md). Tendrán proveedor, operación, estado HTTP y código externo cuando estén disponibles. Una validación local no consume cuota. El cliente no usará el cuerpo remoto, URL ni cabeceras como texto de la excepción.

#### Scenario: Códigos diferentes en Bancos

- **WHEN** llegan errores de Bancos 90, 91 o 92 en JSON o XML, incluso con HTTP 200
- **THEN** 90 indica cuota, 91 rechazo explícito y 92 ausencia en la solicitud
- **AND** 80 y 81 identifican falta de datos o publicación pendiente, sin convertir el resultado en una lista vacía

#### Scenario: Credencial de BEST y permisos

- **WHEN** BEST devuelve 401 con `missing_api_key`, 401 sin causa precisa, 403 o 429
- **THEN** se distingue clave ausente, autenticación de causa incierta, acceso denegado o límite de uso respectivamente
- **AND** ningún estado aislado se interpreta como revocación confirmada

#### Scenario: Respuesta inesperada o fallo de red

- **WHEN** se recibe HTML con 200 para una solicitud JSON normal, un 500, una caducidad del tiempo de espera o un error TLS
- **THEN** la clase distingue decodificación, servidor, tiempo de espera y transporte respectivamente
- **AND** no se diagnostica un fallo de autenticación por esas causas

#### Scenario: Error de fecha y redirección

- **WHEN** una respuesta 404 incluye un error reconocido de Bancos con código 71
- **THEN** se produce `CmfRequestError` con `status_code=404` y `provider_code=71`, sin inferir que falta la ruta ni que falló la autenticación
- **AND** ante un 302 se produce `CmfHTTPError` con el estado sin exponer el destino, seguir la redirección ni probar otra plantilla

#### Scenario: Protocolo sin estado HTTP interpretable

- **WHEN** una petición enviada a una ruta habilitada falla en el protocolo antes de recibir un estado HTTP válido
- **THEN** se produce `CmfTransportError` con `reason="protocol"` y sin inventar códigos HTTP ni del proveedor
- **AND** el fallo se informa sin el texto de la excepción original, la URL ni el cuerpo. No se reintenta automáticamente ni se cambia de ruta
- **AND** la prueba usa transporte simulado sobre una forma habilitada y no envía TMC-04 para provocar el fallo

### Requirement: HTTP-04 Presupuesto de solicitudes

El cliente SHALL efectuar un GET por operación válida por defecto. `timeout` es positivo y finito, con valor predeterminado de 20 segundos por intento para conexión y lectura. `retries` es un entero no negativo y vale cero por defecto. Solo los fallos transitorios enumerados en el diseño admiten reintento solicitado expresamente.

#### Scenario: Intentos contados

- **WHEN** una consulta recibe 503 con `retries=0`
- **THEN** se reporta el fallo tras una sola petición
- **AND** con `retries=1` y la secuencia 503, 200 se realizan dos intentos idénticos y se entrega la respuesta final

#### Scenario: Cuota y errores permanentes

- **WHEN** el proveedor señala cuota agotada, credencial incorrecta, ausencia de datos, redirección o certificado inválido
- **THEN** incluso con reintentos habilitados se evita toda petición adicional
- **AND** en 429 se conserva un `Retry-After` numérico válido como metadato seguro sin dormir ni consultar la cuota automáticamente
