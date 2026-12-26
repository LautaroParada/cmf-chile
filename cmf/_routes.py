"""Gramática cerrada de rutas. No consulta el reloj, el entorno ni la red."""

import re
from datetime import date
from typing import Literal, TypeAlias
from unicodedata import category
from urllib.parse import quote

from .errors import CmfUnsupportedError, CmfValidationError

Statement: TypeAlias = Literal["balance", "income"]
History: TypeAlias = Literal["periodo1", "periodo2", "periodo3"]
Indicator: TypeAlias = Literal["dolar", "euro", "tip", "tmc", "ipc", "uf", "utm"]
Capital: TypeAlias = Literal["irs", "ire", "capbas", "patefe"]
Group: TypeAlias = Literal["activos", "patrimonioefectivo", "limites"]
Detail: TypeAlias = Literal["apc", "atc", "cb", "pv", "bs", "im", "ad", "bs_cb", "im_cb", "pv_ap"]

_DETAILS = {
    "activos": ("apc", "atc"),
    "patrimonioefectivo": ("cb", "pv", "bs", "im", "ad"),
    "limites": ("bs_cb", "im_cb", "pv_ap"),
}


def _check(op: str, ok: bool, field: str) -> None:
    if not ok:
        provider = "best" if op in ("series", "tables") else "bancos"
        raise CmfValidationError(provider, op, field)


def _year(op: str, value: int | None) -> str:
    _check(op, type(value) is int and 1000 <= value <= 9999, "year")
    return str(value)


def _month(op: str, value: int | None) -> str:
    _check(op, type(value) is int and 1 <= value <= 12, "month")
    return f"{value:02}"


def _bank(op: str, bank: str) -> str:
    _check(op, type(bank) is str and bool(re.fullmatch("[0-9]{3}", bank)), "bank")
    return bank


def statement(
    op: str,
    year: int | None,
    month: int | None,
    bank: str | None,
    account: str | None,
    period: str | None,
) -> str:
    prefix = "balances" if op == "balance" else "resultados"
    if period is not None:
        _check(
            op,
            period in ("periodo1", "periodo2", "periodo3")
            and year is None
            and bank is not None
            and month is not None,
            "period/month/bank",
        )
        path = f"{prefix}/{period}"
    else:
        _check(op, bank is not None or account is not None, "bank/account")
        path = f"{prefix}/{_year(op, year)}"
    if month is not None:
        path += "/" + _month(op, month)
    if account is not None:
        _check(op, type(account) is str and bool(re.fullmatch("[0-9]+", account)), "account")
        path += "/cuentas/" + account
    if bank is not None:
        path += "/instituciones/" + _bank(op, bank)
    return path


def catalog(op: str, statement: str, year: int, month: int) -> str:
    _check(op, statement in ("balance", "income"), "statement")
    prefix = "balances" if statement == "balance" else "resultados"
    table = "instituciones" if op == "institutions" else "cuentas"
    return f"{prefix}/{_year(op, year)}/{_month(op, month)}/{table}"


def profile(op: str, bank: str, year: int, month: int) -> str:
    bank, y, m = _bank(op, bank), _year(op, year), _month(op, month)
    if op == "profile":
        return f"perfil/instituciones/{bank}/{y}/{m}"
    suffix = f"instituciones/{bank}/anhos/{y}/meses/{m}"
    return f"accionistas/{suffix}/ficha" if op == "shareholders" else f"integrantes/{suffix}"


def _capital_month(op: str, year: int | None, month: int | None) -> str:
    return f"adecuacion/anhos/{_year(op, year)}/meses/{_month(op, month)}"


def capital(indicator: str, bank: str, year: int | None, month: int | None, last: int | None) -> str:
    op = "capital"
    if last is None:
        _check(op, indicator in ("irs", "ire"), "indicator")
        head = _capital_month(op, year, month)
    else:
        _check(op, type(last) is int and last > 0 and year is None and month is None, "last")
        _check(op, indicator in ("irs", "ire", "capbas", "patefe"), "indicator")
        head = f"adecuacion/regresionmensual/{last}"
    return f"{head}/instituciones/{_bank(op, bank)}/indicadores/{indicator}"


def components(bank: str, year: int, month: int, group: str | None, detail: str | None) -> str:
    op = "capital_components"
    path = f"{_capital_month(op, year, month)}/instituciones/{_bank(op, bank)}/componentes"
    if group is None:
        _check(op, detail is None, "group")
        return path
    _check(op, type(group) is str and group in _DETAILS, "group")
    _check(op, detail is None or detail in _DETAILS[group], "detail")
    return f"{path}/{group}" + (f"/{detail}" if detail else "")


def _date(op: str, text: str, lengths: tuple[int, ...]) -> date:
    _check(
        op,
        type(text) is str
        and len(text) in lengths
        and bool(re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", text)),
        "precision",
    )
    try:
        return date.fromisoformat(text + {4: "-01-01", 7: "-01", 10: ""}[len(text)])
    except ValueError:
        pass
    raise CmfValidationError("bancos" if op == "indicator" else "best", op, "date")


def _stamp(text: str, days: str = "dias") -> str:
    prefix = text[:7].replace("-", "/")
    return prefix if len(text) < 10 else f"{prefix}/{days}/{text[8:]}"


def indicator(
    code: str,
    period: str | None,
    before: str | None,
    after: str | None,
    start: str | None,
    end: str | None,
) -> str:
    op = "indicator"
    if type(code) is str and re.fullmatch(r"tab[ _-]?uf[ _-]?360", code, re.I | re.ASCII):
        raise CmfUnsupportedError("bancos", op, "tab_uf_360")
    _check(
        op, type(code) is str and code in ("dolar", "euro", "ipc", "utm", "uf", "tip", "tmc"), "code"
    )
    rates = code in ("tip", "tmc")
    if start is not None or end is not None:
        if start is None or end is None or any(x is not None for x in (period, before, after)):
            raise CmfValidationError("bancos", op, "start/end")
        lengths = (7,) if rates else (4, 7, 10) if code in ("dolar", "euro") else (4, 7)
        _check(op, _date(op, start, lengths) <= _date(op, end, (len(start),)), "order")
        return f"{code}/periodo/{_stamp(start, 'dias_i')}/{_stamp(end, 'dias_f')}"
    modes = [
        (p, v)
        for p, v in (("", period), ("anteriores/", before), ("posteriores/", after))
        if v is not None
    ]
    if not modes and not rates:
        return code
    _check(op, len(modes) == 1, "selector")
    mode, value = modes[0]
    lengths = (4, 7, 10) if code in ("dolar", "euro", "uf") else (4, 7)
    _date(op, value, (7,) if rates and before is not None else lengths)
    return f"{code}/{mode}{_stamp(value)}"


def best(op: str, identifier: str, last: int | None, start: str | None, end: str | None) -> str:
    _check(
        op,
        type(identifier) is str
        and identifier.strip() == identifier
        and identifier not in ("", ".", "..")
        and not re.search(r"[/\\?#%]", identifier)
        and all(category(c) not in ("Cc", "Cs") for c in identifier),
        "identifier",
    )
    series = op == "series"
    prefix = "series" if series else "cuadros"
    path = f"{prefix}/data/{quote(identifier, safe='')}"
    if last is not None:
        _check(
            op,
            type(last) is int
            and 1 <= last <= (100 if series else 12)
            and start is None
            and end is None,
            "last",
        )
        return f"{path}/top/{last}"
    if series and start is None and end is None:
        return path
    if start is None or end is None:
        raise CmfValidationError("best", op, "start/end")
    first, final = _date(op, start, (10,)), _date(op, end, (10,))
    _check(op, first <= final, "order")
    target = first.year + (10 if series else 1)
    if target <= date.max.year:
        try:
            limit = first.replace(year=target)
        except ValueError:
            limit = first.replace(year=target, day=28)
        _check(op, final <= limit, "range_10_years" if series else "range_12_months")
    return f"{path}/range/{start.replace('-', '')}/{end.replace('-', '')}"
