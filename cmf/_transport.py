"""Transporte de un intento, sin redirecciones, proxies ni reintentos internos."""

import gzip
import http.client
import math
import os
import re
import ssl
import zlib
from contextlib import suppress
from types import TracebackType
from typing import Self
from unicodedata import category
from urllib.parse import urlsplit

import requests

from . import errors as e
from ._response import Result, decode

_TARGETS = {
    "bancos": ("api.cmfchile.cl", "/api-sbifv3/recursos_api/", "API_CMF"),
    "best": ("apibest.cmfchile.cl", "/api/v1/", "API_CMF_BEST"),
}


def options(provider: str, timeout: float, retries: int) -> None:
    if (
        type(timeout) not in (float, int)
        or timeout <= 0
        or timeout > 1.7976931348623157e308
        or not math.isfinite(timeout)
    ):
        raise e.CmfConfigurationError(provider, "__init__", "timeout")
    if type(retries) is not int or retries < 0:
        raise e.CmfConfigurationError(provider, "__init__", "retries")


def _context() -> ssl.SSLContext:
    # La configuración TLS del cliente no activa SSLKEYLOGFILE.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_default_certs()
    ctx.set_alpn_protocols(["http/1.1"])
    return ctx


def _body(response: http.client.HTTPResponse) -> bytes:
    length = response.getheader("Content-Length")
    transfer = response.getheader("Transfer-Encoding", "").lower()
    if transfer and (transfer != "chunked" or length is not None):
        raise ValueError
    data = response.read()
    if length is not None and (not length.isdecimal() or int(length) != len(data)):
        raise ValueError
    coding = response.getheader("Content-Encoding", "identity").lower()
    if coding == "gzip" and data:
        return gzip.decompress(data)
    if coding == "deflate":
        decoder = zlib.decompressobj()
        result = decoder.decompress(data) + decoder.flush()
        if decoder.eof and not decoder.unused_data:
            return result
    if coding != "identity":
        raise ValueError
    return data


class Client:
    _provider: str

    def __init__(self, api_key: str | None = None, timeout: float = 20, *, retries: int = 0) -> None:
        """api_key explícita o entorno propio, timeout en segundos y retries adicionales."""
        options(self._provider, timeout, retries)
        self._key = api_key
        self._timeout = timeout
        self._retries = retries
        self._connection: http.client.HTTPSConnection | None = None

    def close(self) -> None:
        """Libera la conexión actual. Una nueva consulta puede abrir otra."""
        connection, self._connection = self._connection, None
        if connection is not None:
            with suppress(OSError):
                connection.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        self.close()

    def _resolve(self, op: str) -> e.CmfConfigurationError | None:
        variable = _TARGETS[self._provider][2]
        key = os.getenv(variable) if self._key is None else self._key
        if (
            type(key) is not str
            or not key.strip()
            or any(category(c) in ("Cc", "Cs") for c in key)
            or (self._provider == "best" and (key[0].isspace() or any(ord(c) > 255 for c in key)))
        ):
            return e.CmfConfigurationError(self._provider, op, variable)
        self._key = key
        return None

    def _get(
        self, op: str, path: str, raw: bool, fmt: str = "json", callback: str | None = None
    ) -> Result:
        if type(raw) is not bool or fmt not in ("xml", "json") or (fmt == "xml" and not raw):
            raise e.CmfValidationError(self._provider, op, "format/raw")
        if callback is not None and (
            not raw
            or fmt != "json"
            or type(callback) is not str
            or not re.fullmatch(r"[a-zA-Z_$][a-zA-Z0-9_$]*", callback)
        ):
            raise e.CmfValidationError(self._provider, op, "callback")
        problem = self._resolve(op)
        if problem:
            raise problem
        for attempt in range(self._retries + 1):
            result, retry = self._attempt(op, path, raw, fmt, callback)
            if not isinstance(result, e.CmfError):
                return result
            if not retry or attempt == self._retries:
                # El marco que creó la petición y capturó el error ya salió de la pila.
                raise result
        raise AssertionError

    def _attempt(
        self, op: str, path: str, raw: bool, fmt: str, callback: str | None
    ) -> tuple[Result | e.CmfError, bool]:
        provider = self._provider
        host, prefix, _ = _TARGETS[provider]
        status = delay = None
        wait = None
        try:
            assert self._key is not None
            headers = {"Accept-Encoding": "gzip, deflate", "User-Agent": "cmf-chile/2"}
            params = {}
            if provider == "best":
                headers["x-api-key"] = self._key
            else:
                params = {"apikey": self._key, "formato": fmt}
                if callback is not None:
                    params["callback"] = callback
            # Request.prepare no lee .netrc. Enviar directamente por HTTPSConnection
            # evita que urllib3 registre la URL de Bancos incluso a nivel DEBUG.
            req = requests.Request(
                "GET", f"https://{host}{prefix}{path}", params=params, headers=headers
            ).prepare()
            destination = urlsplit(req.url)
            if (
                destination.scheme != "https"
                or destination.netloc != host
                or destination.path != prefix + path
            ):
                return e.CmfConfigurationError(provider, op, "destination"), False
            if self._connection is None:
                self._connection = http.client.HTTPSConnection(
                    host, timeout=self._timeout, context=_context()
                )
            conn = self._connection
            if conn.debuglevel or http.client.HTTPConnection.debuglevel:
                return e.CmfConfigurationError(provider, op, "unsafe_trace"), False
            conn.request("GET", req.path_url, headers=dict(req.headers))
            with conn.getresponse() as response:
                if not 100 <= response.status <= 599:
                    raise ValueError
                status = response.status
                wait = response.getheader("Retry-After")
                if wait is not None and re.fullmatch("[0-9]{1,18}", wait):
                    delay = int(wait)
                if 300 <= status < 400:
                    self.close()
                    return e.CmfHTTPError(provider, op, "redirect", status, retry_after=delay), False
                body = _body(response)
            result = decode(provider, op, status, body, raw, callback, delay)
            retry = (
                wait is None
                and status in (502, 503, 504)
                and isinstance(result, e.CmfServiceError)
                and result.provider_code is None
                and result.reason == "service"
            )
            return result, retry
        except ssl.SSLError:
            failure: e.CmfError = e.CmfTransportError(provider, op, "tls", status, retry_after=delay)
        except TimeoutError:
            failure = e.CmfTimeoutError(
                provider, op, "read" if status else "timeout", status, retry_after=delay
            )
        except Exception as error:
            # Nunca propagar excepciones de bibliotecas con URL, cabeceras o contenido.
            reason = (
                "body"
                if status
                else "connection"
                if isinstance(error, OSError) and not isinstance(error, http.client.HTTPException)
                else "protocol"
            )
            failure = e.CmfTransportError(provider, op, reason, status, retry_after=delay)
        self.close()
        return failure, isinstance(failure, e.CmfTimeoutError) and wait is None
