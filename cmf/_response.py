"""Reconoce envoltorios sin trasladar mensajes del proveedor al consumidor."""

import json
import re
from typing import Any, TypeAlias, cast
from xml.etree import ElementTree

from . import errors as e

JSON: TypeAlias = None | bool | int | float | str | list["JSON"] | dict[str, "JSON"]
Result: TypeAlias = JSON | bytes
_CODES: dict[int, tuple[type[e.CmfError], str]] = {
    60: (e.CmfServiceError, "service"),
    **{i: (e.CmfRequestError, "request") for i in range(70, 76)},
    71: (e.CmfRequestError, "date"),
    80: (e.CmfDataError, "no_data"),
    81: (e.CmfDataError, "unpublished"),
    90: (e.CmfRateLimitError, "quota"),
    91: (e.CmfAuthenticationError, "rejected"),
    92: (e.CmfAuthenticationError, "missing_api_key"),
}
_INVALID = object()


def _object(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {k.lower(): v for k, v in value.items()}
    return {}


def _bancos(value: Any) -> int | None:
    obj = _object(value)
    wrapped = False
    for name in ("errores", "errors", "error"):
        if name in obj:
            child = obj[name]
            if isinstance(child, list) and child:
                child = child[0]
            if isinstance(child, dict):
                obj = _object(child)
                wrapped = True
    if not wrapped and not {"mensaje", "message", "descripcion", "codigodescripcion"}.intersection(obj):
        return None
    code = obj.get("codigo", obj.get("code", obj.get("codigoerror")))
    if isinstance(code, str) and re.fullmatch("[0-9]{2}", code):
        code = int(code)
    return code if type(code) is int and code in _CODES else None


def _xml(body: bytes) -> int | None:
    # Solo interesa la envoltura de error. No interpretar DTD ni entidades.
    if b"<!DOCTYPE" in body.upper() or b"\x00" in body:
        return None
    try:
        root = ElementTree.fromstring(body)
    except (ElementTree.ParseError, LookupError, ValueError):
        return None
    if root.tag.split("}")[-1].lower() not in ("error", "errores", "errors", "respuesta"):
        return None
    for node in root.iter():
        if node.tag.split("}")[-1].lower() == "error":
            return _bancos({"error": {x.tag.split("}")[-1]: (x.text or "").strip() for x in node}})
    return _bancos({x.tag.split("}")[-1]: (x.text or "").strip() for x in root})


def _invalid_number(_: str) -> None:
    raise ValueError


def _parse(body: bytes, callback: str | None) -> Any:
    if callback:
        text = body.strip().removesuffix(b";").rstrip()
        prefix = callback.encode("ascii") + b"("
        if text.startswith(prefix) and text.endswith(b")"):
            body = text[len(prefix) : -1]
    try:
        return json.loads(body, parse_constant=_invalid_number)
    except (ValueError, UnicodeError, RecursionError):
        return _INVALID


def _http(provider: str, status: int) -> tuple[type[e.CmfError], str]:
    if provider == "bancos":
        if status == 420:
            return e.CmfRateLimitError, "quota"
        if status == 421:
            return e.CmfAuthenticationError, "rejected"
    if status in (400, 422):
        return e.CmfRequestError, "request"
    if status == 401:
        return e.CmfAuthenticationError, "authentication"
    if status == 403:
        return e.CmfPermissionError, "permission"
    if status == 429:
        return e.CmfRateLimitError, "rate_limit"
    if status >= 500:
        return e.CmfServiceError, "service"
    return e.CmfHTTPError, "redirect" if 300 <= status < 400 else "http"


def decode(
    provider: str, op: str, status: int, body: bytes, raw: bool, callback: str | None, delay: int | None
) -> Result | e.CmfError:
    if 300 <= status < 400:
        return e.CmfHTTPError(provider, op, "redirect", status, retry_after=delay)
    value = _parse(body, callback)
    if provider == "bancos":
        code = _xml(body) if body.lstrip().startswith(b"<") else _bancos(value)
        if code is not None:
            cls, reason = _CODES[code]
            return cls(provider, op, reason, status, code, delay)
    else:
        obj = _object(value)
        error = obj.get("error")
        if "missing_api_key" in (error, obj.get("code"), _object(error).get("code")):
            return e.CmfAuthenticationError(
                provider, op, "missing_api_key", status, "missing_api_key", delay
            )
        if error and ("message" in obj or "code" in _object(error) or obj.get("success") is False):
            cls, reason = _http(provider, status) if status >= 400 else (e.CmfRequestError, "provider")
            return cls(provider, op, "provider" if status >= 500 else reason, status, retry_after=delay)
    if not 200 <= status < 300:
        cls, reason = _http(provider, status)
        return cls(provider, op, reason, status, retry_after=delay)
    if raw:
        return body
    if value is _INVALID:
        return e.CmfDecodeError(provider, op, "json", status)
    return cast(JSON, value)
