"""Transporte HTTPS para CMF Bancos v3 y APIBEST."""

import json
import os
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPErrorProcessor, Request, build_opener
from xml.etree import ElementTree

BASE_URL = "https://api.cmfchile.cl/api-sbifv3/recursos_api"
_ENV = Path(__file__).resolve().parents[2] / ".env"


class CmfError(Exception):
    """Fallo de CMF sin la URL, el cuerpo de la respuesta ni la solicitud."""

    def __init__(self, message, status=None, code=None):
        self.status = status
        self.code = code
        super().__init__(message)


def _resolve_key(api_key, variable="API_CMF"):
    if api_key is None:
        api_key = os.getenv(variable)
        if api_key is None and _ENV.is_file():
            try:
                from dotenv import dotenv_values
            except ImportError:
                raise CmfError("Para leer .env instala python-dotenv.") from None
            try:
                api_key = dotenv_values(_ENV, encoding="utf-8-sig", interpolate=False).get(variable)
            except (OSError, UnicodeError):
                raise CmfError("No se pudo leer el archivo .env.") from None
    if not isinstance(api_key, str) or not api_key.strip():
        raise CmfError(f"Falta {variable} en el entorno o en el archivo .env.")
    if any(c in api_key.strip() for c in "\r\n\x00"):
        raise CmfError(f"Formato incorrecto en {variable}.")
    return api_key.strip()


class _DirectResponse(HTTPErrorProcessor):
    # Manejar también 3xx y errores en el cliente. No seguir redirecciones
    # ni generar HTTPError con la URL que incluye la credencial.
    def https_response(self, request, response):
        return response


def _send(url, timeout, headers=None):
    try:
        request = Request(url, headers={"Accept": "application/json", **(headers or {})})
        with build_opener(_DirectResponse()).open(request, timeout=timeout) as response:
            return response.status, response.read()
    except (OSError, HTTPException, ValueError):
        # Las excepciones de transporte pueden incluir la URL o los headers.
        pass
    raise CmfError("Error de conexión, TLS o tiempo de espera.")


def _get(url, key, timeout):
    query = urlencode({"apikey": key, "formato": "json"})
    return _send(f"{url}?{query}", timeout)


def _error_code(value):
    text = str(value).strip()
    return int(text) if text.isascii() and text.isdigit() and len(text) == 2 else None


def _decode(status, raw, field):
    # La v3 puede responder errores XML aun cuando se haya solicitado JSON.
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        data = {}
        if len(raw) < 65536 and raw.lstrip().startswith(b"<"):
            try:
                for node in ElementTree.fromstring(raw).iter():
                    if node.tag.split("}")[-1] == "CodigoError":
                        data["CodigoError"] = node.text
                        break
            except (ElementTree.ParseError, ValueError, LookupError):
                pass

    code = _error_code(data.get("CodigoError")) if isinstance(data, dict) else None
    if code is not None or status != 200:
        message = {
            60: "Servicio CMF temporalmente indisponible.",
            80: "Sin datos para el periodo solicitado.",
            81: "Dato del día aún sin publicar.",
            90: "Cuota de consultas agotada.",
            91: "La CMF rechazó la clave.",
            92: "La CMF no recibió una clave.",
        }.get(code, "La CMF no completó la consulta.")
        raise CmfError(message, status, code)
    if not isinstance(data, dict) or field not in data:
        raise CmfError("Respuesta sin la estructura esperada.", status)
    return data[field]


class RequestHandler:
    def __init__(self, api_key=None, timeout=20):
        self._api_key = _resolve_key(api_key)
        self.timeout = timeout

    def handle_request(self, endpoint_url, query_params, codigo):
        # Las fechas, instituciones y cuentas ya están en la ruta.
        # Nunca insertar parámetros libres ni reenviar la clave a otro host.
        parts = urlsplit(endpoint_url)
        if (not endpoint_url.startswith(BASE_URL + "/") or parts.query
                or parts.fragment or ".." in parts.path.split("/")):
            raise CmfError("Ruta CMF no permitida.")
        status, raw = _get(endpoint_url, self._api_key, self.timeout)
        return _decode(status, raw, codigo)
