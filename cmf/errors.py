"""Excepciones públicas con campos de diagnóstico acotados."""


class CmfError(Exception):
    """Error del SDK. El motivo es una categoría local y el código externo está validado."""

    def __init__(
        self,
        provider: str,
        operation: str,
        reason: str,
        status_code: int | None = None,
        provider_code: int | str | None = None,
        retry_after: int | None = None,
    ) -> None:
        self.provider = provider
        self.operation = operation
        self.reason = reason
        self.status_code = status_code
        self.provider_code = provider_code
        self.retry_after = retry_after
        status = f" (HTTP {status_code})" if status_code is not None else ""
        super().__init__(f"{provider}.{operation} — {reason}{status}")


class CmfConfigurationError(CmfError):
    """Configuración o credencial local inválida."""


class CmfValidationError(CmfError):
    """Parámetros incompatibles."""


class CmfUnsupportedError(CmfError):
    """Recurso suspendido."""


class CmfRequestError(CmfError):
    """Solicitud rechazada por el servicio."""


class CmfDataError(CmfError):
    """Datos ausentes o pendientes de publicación."""


class CmfRateLimitError(CmfError):
    """Cuota o límite de solicitudes."""


class CmfAuthenticationError(CmfError):
    """Fallo de autenticación."""


class CmfPermissionError(CmfError):
    """Acceso denegado."""


class CmfServiceError(CmfError):
    """Fallo del servicio."""


class CmfHTTPError(CmfError):
    """Redirección u otro estado HTTP."""


class CmfTimeoutError(CmfError):
    """Tiempo de conexión o lectura agotado."""


class CmfTransportError(CmfError):
    """Fallo de conexión, protocolo o lectura."""


class CmfDecodeError(CmfError):
    """Cuerpo íntegro con JSON ilegible."""
