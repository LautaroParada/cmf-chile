"""Controles en memoria para el ensayo real. No forman parte del SDK."""

import re
from collections import Counter
from datetime import date, datetime
from zoneinfo import ZoneInfo


def require(condition, code):
    if not condition:
        raise Mismatch(code)


class Mismatch(Exception):
    """Solo admite etiquetas de control locales."""


def find(obj, *names):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in names:
                yield v
            else:
                yield from find(v, *names)
    elif isinstance(obj, list):
        for v in obj:
            yield from find(v, *names)


def first(obj, *names):
    return next(find(obj, *names), None)


def obsdate(value):
    s = str(value).strip()
    if re.fullmatch(r"\d{8}", s):
        s = f"{s[:4]}-{s[4:6]}-{s[6:]}"
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", s):
        s = "-".join(reversed(s.split("/")))
    if re.fullmatch(r"\d{4}-\d{2}", s):
        s += "-01"
    try:
        return date.fromisoformat(s[:10]).isoformat()
    except ValueError:
        raise Mismatch("fecha_observacion") from None


def compare(left, right):
    a, b = Counter(left), Counter(right)
    ka, kb = Counter(t[:-1] for t in left), Counter(t[:-1] for t in right)
    return dict(
        faltan=sum((ka - kb).values()),
        sobran=sum((kb - ka).values()),
        dif_valor=sum((a - b).values()) - sum((ka - kb).values()),
        orden=a == b and left != right,
    )


def match(stats):
    return not any(stats[k] for k in ("faltan", "sobran", "dif_valor"))


def rate_controls(cache):
    annual = cache["TMC-01"] + cache["TMC-Y"]
    report = {}
    for test, cut in [("TMC-04", "2025-09"), ("TMC-M", "2025-10"), ("TMC-06", "2025")]:
        sample = [x for x in cache[test] if x[0][:4] <= "2026"]
        expected = [x for x in annual if x[0][: len(cut)] > cut]
        report[test] = {**compare(sample, expected), "fuera": len(cache[test]) - len(sample)}
    a, b = ([x for x in cache[k] if x[0][:4] <= "2026"] for k in ("TMC-04", "TMC-M"))
    october = [x for x in annual if x[0][:7] == "2025-10"]
    report["octubre"] = {**compare(a, b + october), "intermedias": len(october)}
    return report


SECTIONS = {
    "DOL": "Dolares",
    "EUR": "Euros",
    "TIP": "TIPs",
    "TMC": "TMCs",
    "IPC": "IPCs",
    "UF": "UFs",
    "UTM": "UTMs",
    "profile": "Perfiles",
    "officers": "Integrantes",
    "shareholders": "Accionistas",
    "accounts": "DescripcionesCodigosContables",
    "institutions": "DescripcionesCodigosDeInstituciones",
    "balance": "CodigosBalances",
    "income_statement": "CodigosEstadosDeResultado",
    "CAP": "AdecuacionDeCapital",
}
DETAILS = {
    "apc": "ponderadosporriesgo",
    "atc": "totales",
    "cb": "capitalbasico",
    "pv": "provisionesvoluntarias",
    "bs": "bonossubordinados",
    "im": "interesminoritario",
    "ad": "activosdeducen",
    "bs_cb": "bsubordinados_cbasico",
    "im_cb": "iminoritario_cbasico",
    "pv_ap": "pvoluntarias_aponderadosriesgo",
}


def check_dates(values, p):
    for k in ("period", "after", "before"):
        if k not in p:
            continue
        cut = p[k]
        require(
            all(
                {
                    "after": d[: len(cut)] > cut,
                    "before": d[: len(cut)] < cut,
                    "period": d[: len(cut)] == cut,
                }[k]
                for d in values
            ),
            "filtro_" + k,
        )
    if "start" in p:
        require(all(p["start"] <= d[: len(p["start"])] <= p["end"] for d in values), "intervalo")


def indicators(rows, p):
    values = []
    for row in rows:
        when = obsdate(row.get("Fecha"))
        value = row.get("Valor")
        require(value is not None and str(value).strip(), "valor")
        if p["code"] in ("tip", "tmc"):
            require(row.get("Tipo") is not None, "tipo")
        values.append((when, str(row.get("Tipo", "")), str(value)))
    check_dates([x[0] for x in values], p)
    return values


def current_exchange_rate(rows, started, received):
    """Contrasta el día chileno del GET sin alterar la respuesta ni guardar el importe."""
    santiago = ZoneInfo("America/Santiago")
    day = datetime.fromisoformat(started).astimezone(santiago).date()
    require(day == datetime.fromisoformat(received).astimezone(santiago).date(), "cambio_dia")
    require(len(rows) == 1, "cantidad_cotizacion")
    row = rows[0]
    when = str(row["Fecha"]).strip()
    require(
        re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{8}|[0-9]{2}/[0-9]{2}/[0-9]{4}", when)
        and obsdate(when) == day.isoformat(),
        "fecha_cotizacion",
    )
    value = str(row["Valor"]).strip()
    require(
        re.fullmatch(r"(?:[0-9]+(?:[.,][0-9]+)?|[0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]+)?)", value)
        and re.search("[1-9]", value),
        "valor_cotizacion",
    )
    return day.isoformat()


def period(row):
    year, month = first(row, "anho", "ano", "año", "year"), first(row, "mes", "month")
    if year is not None and month is not None:
        return int(year), int(month)
    return None


def statements(rows, p, family, method, cache):
    if method in ("institutions", "accounts"):
        bank = method == "institutions"
        values = {str(first(r, "codigoinstitucion" if bank else "codigocuenta")) for r in rows}
        require("None" not in values, "catalogo")
        cache[family + ("-banks" if bank else "-accounts")] = values
        return
    for field, ref in (("bank", "-banks"), ("account", "-accounts")):
        if field in p and family + ref in cache:
            require(p[field] in cache[family + ref], "ausente_catalogo")
    periods = set()
    for row in rows:
        bank = str(first(row, "codigoinstitucion"))
        account = str(first(row, "codigocuenta"))
        require(bank.isdigit() and account.isdigit(), "codigos")
        require(
            bank == p.get("bank", bank) and account == p.get("account", account), "filtro_cuenta_banco"
        )
        yearmonth = period(row)
        require(yearmonth is not None, "periodo")
        year, month = yearmonth
        periods.add(yearmonth)
        require(year == p.get("year", year) and month == p.get("month", month), "fecha_estado")
        require(
            any(
                v not in (None, "")
                for k, v in row.items()
                if k.lower().startswith(("moneda", "monto", "valor"))
            ),
            "monto",
        )
    if "period" in p:
        years = {y for y, _ in periods}
        if p["period"] == "periodo2":
            require(years == {2008}, "historico")
        else:
            historical = p["period"] == "periodo1"
            require(
                len(years) > 1 and all((1995 <= y <= 2007) if historical else y >= 2009 for y in years),
                "historico",
            )


def reports(rows, p, family, method):
    periods = set()
    for row in rows:
        require(str(first(row, "codigoinstitucion")) == p["bank"], "institucion")
        when = period(row)
        if when is not None:
            periods.add(when)
        if "year" in p and (method != "profile" or when is not None):
            require(when == (p["year"], p["month"]), "periodo_institucion")
        if family == "FIC":
            require(len(row) > 1, "ficha")
            continue
        require(when is not None, "fecha_anidada")
        if "indicator" in p:
            field = {"capbas": "capitalbasico", "patefe": "total"}.get(p["indicator"], p["indicator"])
            if p["indicator"] in ("capbas", "patefe"):
                row = first(row, "patrimonioefectivo") or {}
        elif "detail" in p:
            field = DETAILS[p["detail"]]
        else:
            field = {"limites": "limitesdecomponentes"}.get(
                p.get("group"), p.get("group", "componentes")
            )
        require(any(x not in (None, "", {}, []) for x in find(row, field)), "componente_" + field)
    if "last" in p:
        require(len(periods) == len(rows) == p["last"], "regresion")


def months_summary(rows):
    months = [period(row) for row in rows]
    ticks = sorted(y * 12 + m for y, m in months)
    return {
        "registros": len(rows),
        "meses": len(set(ticks)),
        "intervalos": max(ticks) - min(ticks),
        "consecutivos": ticks == list(range(min(ticks), max(ticks) + 1)),
    }


def budget(data):
    values = (
        data["usage"]["daily"]["remaining"],
        data["usage"]["monthly"]["remaining"],
        data["limits"]["requests_per_minute"],
    )
    require(all(type(x) is int and x >= 0 for x in values) and values[2] > 0, "cuota")
    return min(values[0], values[1], 100), min(values[2], 10)


def series_entries(value):
    if isinstance(value, dict):
        if isinstance(value.get("valores"), list):
            yield value
        else:
            for sub in value.values():
                yield from series_entries(sub)
    if isinstance(value, list):
        for sub in value:
            yield from series_entries(sub)


def best(data, p, series_code):
    if "tag" in p:
        require(data.get("cuadroInfo", {}).get("tag") == p["tag"], "cuadro")
    entries = list(series_entries(data))
    require(entries, "estructura_best")
    matches = []
    sizes = []
    n = 0
    for entry in entries:
        info = entry.get("serieInfo", entry)
        code = first(info, "cod_serie", "codigo", "codigoserie", "codigo_serie", "serie")
        require(isinstance(code, str), "codigo_serie")
        values = entry["valores"]
        if code == series_code:
            sizes.append(len(values))
        n += len(values)
        dates = []
        for obs in values:
            d = obsdate(first(obs, "fecha", "periodo"))
            dates.append(d)
            require(any(k.lower() == "valor" for k in obs), "valor_best")
            if code == series_code:
                matches.append((d, code, str(first(obs, "valor"))))
        check_dates(dates, p)
        if "last" in p:
            require(len(set(dates)) <= p["last"], "top")
    require(matches, "serie_objetivo")
    if "code" in p:
        require(len(entries) == 1, "serie_unica")
    if "last" in p:
        require(len(set(x[0] for x in matches)) == p["last"], "ultimos")
    return matches, dict(
        longitudes_objetivo=sizes,
        series=len(entries),
        observaciones=n,
        repetidas=len(entries) - len({str(e.get("serieInfo")) for e in entries}),
    )


def validate(case, data, cache, series_code):
    ident, method, p = case["id"], case["method"], case["params"]
    family = ident.split("-")[0]
    if method == "usage":
        budget(data)
        return {"estructura": True}
    if family == "BEST":
        cache[ident], stats = best(data, p, series_code)
        cache[ident + "-sizes"] = stats["longitudes_objetivo"]
        return stats
    rows = data.get(SECTIONS.get(family, SECTIONS.get(method)))
    require(isinstance(rows, list) and rows, "seccion")
    if method == "indicator":
        cache[ident] = indicators(rows, p)
    elif family in ("BAL", "ER"):
        statements(rows, p, family, method, cache)
    else:
        reports(rows, p, family, method)
    return {"registros": len(rows)}
