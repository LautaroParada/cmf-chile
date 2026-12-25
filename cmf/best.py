"""Lectura de series y cuadros por rango de fechas de APIBEST v1."""

import json
import re
from datetime import date

from .request_handler_class.request_handler import CmfError, _resolve_key, _send

_BASE = "https://apibest.cmfchile.cl/api/v1"


def _decode(status, body):
    try:
        data = json.loads(body)
    except (ValueError, RecursionError):
        data = None
    if status == 401:
        error = data.get("error") if isinstance(data, dict) else None
        if error == "missing_api_key":
            raise CmfError("BEST no recibió la clave.", status, "missing_api_key")
        if error == "invalid_api_key":
            raise CmfError("BEST rechazó la clave.", status, "invalid_api_key")
        raise CmfError("BEST denegó el acceso. Revisa autenticación y permisos.", status)
    if status == 429:
        raise CmfError("Límite de consultas de BEST alcanzado.", status)
    if status != 200:
        raise CmfError("BEST no completó la consulta.", status)
    if not isinstance(data, dict) or "error" in data:
        raise CmfError("Respuesta BEST sin datos reconocibles.", status)
    return data


class CmfBest:
    """Usa exclusivamente API_CMF_BEST. Las fechas se indican con datetime.date."""

    def __init__(self, api_key=None, timeout=20):
        self._api_key = _resolve_key(api_key, "API_CMF_BEST")
        self.timeout = timeout

    def _rango(self, recurso, codigo, desde, hasta):
        if recurso not in ("series", "cuadros") or not isinstance(codigo, str) or not re.fullmatch(
                r"[A-Za-z0-9_$]+", codigo):
            raise ValueError("Identificador BEST no válido.")
        if not isinstance(desde, date) or not isinstance(hasta, date) or desde > hasta:
            raise ValueError("Se requieren fechas de inicio y término en orden.")
        url = f"{_BASE}/{recurso}/data/{codigo}/range/{desde:%Y%m%d}/{hasta:%Y%m%d}"
        status, body = _send(url, self.timeout, {"x-api-key": self._api_key})
        return _decode(status, body)

    def serie(self, codigo, desde, hasta):
        """Devuelve la serie solicitada, con sus metadatos y valores."""
        data = self._rango("series", codigo, desde, hasta)
        info = data.get("serieInfo")
        if not (isinstance(info, dict) and info.get("cod_serie") == codigo
                and isinstance(data.get("valores"), list)):
            raise CmfError("BEST no devolvió la serie solicitada.", 200)
        return data

    def cuadro(self, tag, desde, hasta):
        """Devuelve el cuadro solicitado y las series que lo integran."""
        data = self._rango("cuadros", tag, desde, hasta)
        info = data.get("cuadroInfo")
        if not (isinstance(info, dict) and info.get("tag") == tag
                and isinstance(data.get("series"), list)):
            raise CmfError("BEST no devolvió el cuadro solicitado.", 200)
        return data
