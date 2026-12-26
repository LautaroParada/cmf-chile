"""Ensayos sintéticos del ejecutor. Ninguna llamada real en pytest."""

import logging
from urllib.parse import quote, urlencode

import pytest
import requests

from tools import live
from tools.semantic import Mismatch, match, rate_controls


@pytest.fixture
def campaign(tmp_path, keys, monkeypatch):
    monkeypatch.setattr(live.time, "sleep", lambda _: None)

    def emit(obs):
        obs.before(
            "GET",
            "api.cmfchile.cl",
            "/api-sbifv3/recursos_api/"
            + obs.case["path"]
            + "?"
            + urlencode({"apikey": obs.key, "formato": "json"}),
            {},
        )
        obs.http = 200
        return {"UFs": [{"Fecha": "2025-09-02", "Valor": "100,00"}]}

    return live.Campaign(tmp_path / "state.json", "0" * 40, lambda n: keys[n == "API_CMF_BEST"], emit)


def test_manifests():
    rows = live.cases()
    live_ids = [k for k in rows if k not in ("TMC-Y", "TMC-M", "BEST-Y")]
    assert len(live_ids) == len(set(live_ids)) == 117 and set(live_ids) == live.EXPECTED
    assert live_ids[0] == "BEST-06" and rows["CAP-20"]["params"]["year"] == 2020
    assert rows["BEST-05"]["params"]["start"] == "2024-02-29"
    assert live.cases("calendar")["BEST-05"]["path"].endswith("20240301/20250228")
    assert live.cases("leap")["BEST-05"]["path"].endswith("20240229/20250131")
    assert (
        live.cases("official")["ER-06"]["path"]
        == "resultados/2009/12/cuentas/4100000/instituciones/012"
    )
    assert live.cases("previous")["EUR-04"]["path"] == "euro/2026/12/dias/24"
    assert live.cases("leap_control")["BEST-05"]["path"].endswith("20240228/20250131")


@pytest.mark.parametrize("ident,section", [("DOL-01", "Dolares"), ("EUR-01", "Euros")])
@pytest.mark.parametrize(
    "day,value,count,reason",
    [
        ("2026-12-24", "930,50", 1, "fecha_cotizacion"),
        ("2026-12-29", "930,50", 1, "fecha_cotizacion"),
        ("2026-12-28", "930,50", 2, "cantidad_cotizacion"),
        ("2026-12-28", "s/d", 1, "valor_cotizacion"),
        ("2026-12-28", "0,00", 1, "valor_cotizacion"),
        ("2026-12-28", "1.020,50", 1, "compatible"),
        ("2026-12-28", 930.50, 1, "compatible"),
    ],
)
def test_current_exchange_rate(campaign, wire, monkeypatch, ident, section, day, value, count, reason):
    # Todavía es 28 de diciembre en Santiago, aunque en UTC ya sea 29.
    monkeypatch.setattr(live, "now", lambda: "2026-12-29T01:00:00+00:00")
    campaign.send = None
    wire.replies.append(wire.reply(data={section: [{"Fecha": day, "Valor": value}] * count}))
    campaign.run([ident], "recovery")
    result = campaign.current[ident]
    assert len(wire.sent) == 1 and result["http"] == 200 and result["integrity"]
    assert result["reason"] == reason
    assert result["status"] == ("ok" if reason == "compatible" else "pending")
    assert len(campaign.cache[ident]) == count
    if reason == "compatible":
        assert result["checks"]["vigencia"] == "2026-12-28"
    assert str(value) not in campaign.path.read_text(encoding="utf8")


def test_current_exchange_rate_at_midnight():
    from tools.semantic import current_exchange_rate

    sample = [{"Fecha": "2026-12-28", "Valor": "910,40"}]
    with pytest.raises(Mismatch, match="cambio_dia"):
        current_exchange_rate(sample, "2026-12-29T02:59:59+00:00", "2026-12-29T03:00:01+00:00")


def test_current_exchange_rate_in_winter():
    from tools.semantic import current_exchange_rate

    sample = [{"Fecha": "2026-07-13", "Valor": "910,40"}]
    stamp = "2026-07-14T03:30:00+00:00"
    assert current_exchange_rate(sample, stamp, stamp) == "2026-07-13"


def test_current_exchange_rate_missing_timezone(campaign, monkeypatch):
    from zoneinfo import ZoneInfoNotFoundError

    def unavailable(name):
        raise ZoneInfoNotFoundError(name)

    monkeypatch.setattr(live, "ZoneInfo", unavailable)
    with pytest.raises(ZoneInfoNotFoundError):
        campaign.run(["EUR-01"], "recovery")
    assert not campaign.secret and not campaign.state["attempts"] and not campaign.state["batches"]


def test_five_failures(campaign):
    emit = campaign.send

    def fault(obs):
        data = emit(obs)
        return {"UFs": [{"Fecha": "2022-01-01", "Valor": "0"}]} if obs.case["id"] != "UF-01" else data

    campaign.send = fault
    batch = ["UF-02", "UF-03", "UF-04", "UF-06", "UF-07", "UF-01"]
    campaign.run(batch, "initial")
    assert [x["status"] for x in campaign.state["attempts"]] == ["pending"] * 5 + ["ok"]

    def fix(obs):
        emit(obs)
        return {
            "UFs": [
                {
                    "Fecha": "2025-10-02" if obs.case["id"] in ("UF-06", "UF-07") else "2025-09-02",
                    "Valor": "100,00",
                }
            ]
        }

    campaign.send = fix
    campaign.run(batch, "initial")
    assert len(campaign.state["attempts"]) == 11 and all(campaign.done(k) for k in batch)


def test_quota_recovery(campaign):
    emit = campaign.send

    def depleted(obs):
        data = emit(obs)
        if obs.case["id"] == "UF-02":
            raise live.errors.CmfRateLimitError("bancos", "indicator", "quota", 420, 90)
        return data

    campaign.send = depleted
    batch = ["UF-01", "UF-02", "UF-03"]
    campaign.run(batch, "initial")
    assert len(campaign.state["attempts"]) == 2 and campaign.stopped == {"bancos"}
    new = live.Campaign(campaign.path, campaign.sha, campaign.keys, emit)
    new.run(batch, "initial")
    assert [x["id"] for x in new.state["attempts"]] == ["UF-01", "UF-02", "UF-02", "UF-03"]


def test_interrupted(campaign):
    emit = campaign.send

    def stop(obs):
        result = emit(obs)
        if obs.case["id"] == "UF-03":
            raise KeyboardInterrupt
        return result

    campaign.send = stop
    with pytest.raises(KeyboardInterrupt):
        campaign.run(["UF-01", "UF-03"], "initial")
    new = live.Campaign(campaign.path, campaign.sha, campaign.keys, emit)
    assert new.state["attempts"][-1]["status"] == "uncertain" and new.pacer.bank == 10000 - 41 - 2
    new.run(["UF-01", "UF-03"], "initial")
    assert [a["id"] for a in new.state["attempts"]] == ["UF-01", "UF-03", "UF-03"]


def test_unconfigured(campaign):
    campaign.keys = lambda _: None
    campaign.run(["UF-01", "UF-02"], "initial")
    assert len(campaign.state["attempts"]) == 1 and campaign.state["attempts"][0]["status"] == "local"


def test_controls(campaign):
    a = ("2025-10-01", "a", "4")
    b = ("2025-11-01", "b", "5")
    c = ("2026-01-01", "a", "2")
    cache = {"TMC-01": [a, a, b], "TMC-Y": [c], "TMC-M": [b, c], "TMC-04": [a, a, b, c], "TMC-06": [c]}
    assert all(map(match, rate_controls(cache).values()))
    cache["TMC-M"] = cache["TMC-04"]
    assert not match(rate_controls(cache)["octubre"])


@pytest.mark.parametrize("status", [302, 500, 503])
def test_ambiguous_echo(campaign, wire, keys, status, capsys, caplog):
    caplog.set_level(logging.DEBUG)
    marker = quote(keys[0], safe="")
    wire.replies.append(
        wire.reply(
            status, body=keys[0].encode(), headers={"Location": "https://external.invalid/" + marker}
        )
    )
    campaign.send = None
    campaign.run(["UF-01"], "initial")
    assert len(wire.sent) == 1 and campaign.current["UF-01"]["status"] == "pending"
    out = capsys.readouterr()
    text = campaign.path.read_text() + out.out + out.err + caplog.text
    assert all(k not in text for k in (*keys, marker, "external.invalid"))


def test_best_window(campaign):
    def synthetic(obs):
        obs.before("GET", "apibest.cmfchile.cl", "/api/v1/" + obs.case["path"], {"x-api-key": obs.key})
        obs.http = 200
        return {
            "usage": {"daily": {"remaining": 0}, "monthly": {"remaining": 90}},
            "limits": {"requests_per_minute": 5},
        }

    campaign.send = synthetic
    campaign.run(["BEST-01", "BEST-03"], "initial")
    assert campaign.current["BEST-06"]["status"] == "ok" and campaign.pacer.limit == 5
    assert campaign.current["BEST-01"]["status"] == "local" and "BEST-03" not in campaign.current
    assert "remaining" not in campaign.path.read_text()


def test_ci(monkeypatch):
    monkeypatch.setenv("CI", "true")
    with pytest.raises(RuntimeError, match="CI"):
        live.guard()


def test_pair(campaign):
    def send(obs):
        obs.before(
            "GET",
            "api.cmfchile.cl",
            "/api-sbifv3/recursos_api/"
            + obs.case["path"]
            + "?"
            + urlencode({"apikey": obs.key, "formato": "json"}),
            {},
        )
        obs.http = 200
        return {
            "AdecuacionDeCapital": [
                {
                    "CodigoInstitucion": "001",
                    "Periodo": {"Anho": 2025, "Mes": i},
                    "Indicadores": {"IRS": "1"},
                }
                for i in (1, 2)
            ]
        }

    campaign.send = send
    campaign.run(["CAP-05"], "paired")
    assert campaign.state["batches"][0]["planned"] == len(campaign.state["attempts"]) == 2
    assert campaign.state["attempts"][-1]["coincidencia_sdk"]
    assert campaign.state["attempts"][-1]["checks"]["intervalos"] == 1
    assert campaign.comparison is None
    assert live.cases("short")["CAP-05"]["params"]["last"] == 1
    assert live.cases("otherbank")["ER-06"]["params"]["bank"] == "012"


def test_best_observed_structure():
    from tools.semantic import best

    entry = {"serieInfo": {"cod_serie": "S"}, "valores": [{"fecha": 20250228, "valor": 3.2}]}
    table = {"cuadroInfo": {"tag": "T"}, "series": [entry, entry]}
    sample, stats = best(table, {"tag": "T", "last": 1}, "S")
    assert len(sample) == 2 and stats["repetidas"] == 1
    with pytest.raises(Mismatch, match="cuadro"):
        best(table, {"tag": "OTRO", "last": 1}, "S")
    with pytest.raises(Mismatch, match="serie_objetivo"):
        best(entry, {"code": "OTRA"}, "OTRA")


def test_catalog_parameters():
    rows = live.cases()
    for prefix, code in (("BAL", "100000000"), ("ER", "411000000")):
        for n in (3, 4, 5, 6, 8):
            case = rows[f"{prefix}-{n:02}"]
            assert case["params"]["account"] == code and f"/cuentas/{code}" in case["path"]
    assert rows["CAP-01"]["params"]["year"] == 2025
    assert live.cases("availability")["CAP-01"]["params"]["year"] == 2020


def test_match_each_copy(campaign):
    import json

    from tools.semantic import validate

    for changed in (False, True):
        campaign.cache.clear()
        p = campaign.cases["BEST-04"]["params"]
        code = campaign.cases["BEST-01"]["params"]["code"]
        entry = {
            "serieInfo": {"cod_serie": code},
            "valores": [{"fecha": 20250001 + i * 100, "valor": i} for i in range(1, 13)],
        }
        duplicate = json.loads(json.dumps(entry))
        if changed:
            duplicate["valores"][0]["valor"] = 100
        table = {"cuadroInfo": {"tag": p["tag"]}, "series": [entry, duplicate]}
        validate(campaign.cases["BEST-01"], entry, campaign.cache, code)
        validate(campaign.cases["BEST-04"], table, campaign.cache, code)
        campaign.current["BEST-04"] = {"status": "ok"}
        campaign.compare()
        assert campaign.state["controls"][-1]["passed"] is not changed
        assert len(table["series"]) == 2


def test_historical_controls():
    from tools.semantic import statements

    row = {
        "CodigoInstitucion": "001",
        "CodigoCuenta": "100",
        "Anho": 2008,
        "Mes": 9,
        "MonedaTotal": "0",
    }
    for family in ("BAL", "ER"):
        p = {"period": "periodo2", "month": 9, "bank": "001"}
        statements([row], p, family, "balance", {})
        with pytest.raises(Mismatch, match="historico"):
            statements([{**row, "Anho": 2009}], p, family, "balance", {})
        case = live.cases("history")[family + "-07"]
        assert case["params"] == p and "/periodo2/09/instituciones/001" in case["path"]
        case = live.cases("history")[family + "-01"]
        assert (
            case["params"] == {"year": 2008, "bank": "001"}
            and "/2008/instituciones/001" in case["path"]
        )


def test_regression_does_not_truncate_or_ignore_extra_periods():
    from tools.semantic import reports

    p = {"bank": "001", "last": 12, "indicator": "patefe"}
    rows = [
        {
            "Periodo": {"anho": 2020, "mes": i},
            "CodigoInstitucion": "001",
            "PatrimonioEfectivo": {"Total": "4"},
        }
        for i in range(1, 13)
    ]
    reports(rows, p, "CAP", "capital")
    with pytest.raises(Mismatch, match="regresion"):
        reports(rows + [{**rows[-1], "Periodo": {"anho": 2021, "mes": 1}}], p, "CAP", "capital")
    with pytest.raises(Mismatch, match="componente"):
        reports([{**x, "PatrimonioEfectivo": {"Total": None}} for x in rows], p, "CAP", "capital")


@pytest.mark.parametrize("status", [302, 500])
@pytest.mark.parametrize("ident", ["UF-01", "BEST-01"])
def test_independent(ident, status, campaign, keys, monkeypatch, caplog, capsys):
    calls = []

    def fake(self, request, **kwargs):
        calls.append(1)
        assert kwargs["verify"] and kwargs["proxies"] == {}
        response = requests.Response()
        response.status_code = status
        response.headers["Location"] = "https://external.invalid/" + quote(keys[0], safe="")
        response._content = keys[1].encode()
        response._content_consumed = True
        return response

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", fake)
    obs = live.Observer(campaign.cases[ident], keys[ident.startswith("BEST")], lambda: None)
    caplog.set_level(logging.DEBUG, logger="urllib3.connectionpool")
    with pytest.raises(Mismatch, match="traza"):
        live.independent(obs)
    assert not calls
    caplog.set_level(logging.WARNING, logger="urllib3.connectionpool")
    with pytest.raises(Mismatch, match="http_control"):
        live.independent(obs)
    assert len(calls) == 1
    out = capsys.readouterr()
    assert all(k not in out.out + out.err + caplog.text for k in (*keys, quote(keys[0], safe="")))
