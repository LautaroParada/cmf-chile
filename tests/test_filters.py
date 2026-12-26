from collections import Counter
from urllib.parse import unquote

import pytest

from cmf import CmfBancos, CmfBest
from cmf.errors import CmfServiceError, CmfUnsupportedError, CmfValidationError


@pytest.mark.parametrize(
    "values",
    [
        {},
        dict(year=2025),
        dict(year=2025, bank=""),
        dict(year=2025, month=9, period="periodo1", bank="001"),
        dict(period="periodo3", month=9),
        dict(period="periodo4", bank="001", month=9),
        dict(period="periodo2", bank="001"),
        *(dict(year=x, bank="001") for x in (0, 999, 10000, "2025", True, 2025.0)),
        *(dict(year=2025, month=x, bank="001") for x in (0, 13, "09", True, 1.0)),
        *(dict(year=2025, bank=x) for x in (1, "01", "0001", " 01", "٠٠١", "001/", "001?", "001\n")),
        *(dict(year=2025, account=x) for x in (0, False, "", "٢", "-1", "/1", "1#")),
    ],
)
def test_statements(wire, values):
    for method in (CmfBancos().balance, CmfBancos().income_statement):
        with pytest.raises(CmfValidationError):
            method(**values)
    assert not wire.sent


@pytest.mark.parametrize("period", ["periodo1", "periodo2", "periodo3"])
def test_history(wire, keys, period):
    c = CmfBancos(keys[0])
    for op, resource in [(c.balance, "balances"), (c.income_statement, "resultados")]:
        op(period=period, month=3, bank="001", account="000012")
        assert wire.sent[-1][2].count("?") == 1 and wire.sent[-1][2].count("&") == 1
        assert f"/{resource}/{period}/03/cuentas/000012/instituciones/001?" in wire.sent[-1][2]
    assert len(wire.sent) == 2


def test_catalogs_and_profiles(wire, keys):
    c = CmfBancos(keys[0])
    for state, name in [("balance", "balances"), ("income", "resultados")]:
        for op, resource in [(c.accounts, "cuentas"), (c.institutions, "instituciones")]:
            op(statement=state, year=2026, month=10)
            assert f"/{name}/2026/10/{resource}?" in wire.sent[-1][2]
    for bank, y, m in [("001", 2025, 9), ("012", 2013, 5)]:
        c.officers(bank=bank, year=y, month=m)
        assert f"/integrantes/instituciones/{bank}/anhos/{y}/meses/{m:02}?" in wire.sent[-1][2]
    assert len(wire.sent) == 6


def test_mandatory(wire):
    c = CmfBancos()
    for call in (
        lambda: c.accounts(statement="balance", year=2025),
        lambda: c.balance(extra=1),
        lambda: c.profile(bank="001"),
        lambda: c.indicator(),
        lambda: CmfBest().tables(),
    ):
        with pytest.raises(TypeError):
            call()
    for call in (
        lambda: c.institutions(statement="er", year=2025, month=1),
        lambda: c.profile(bank=1, year=2025, month=1),
        lambda: c.shareholders(bank="00", year=2025, month=1),
    ):
        with pytest.raises(CmfValidationError):
            call()
    assert not wire.sent


@pytest.mark.parametrize(
    "args",
    [dict(indicator=i, year=2025, month=10) for i in ("capbas", "patefe", "foo")]
    + [
        dict(indicator="irs", year=2025),
        dict(indicator="ire", last=1, month=9),
        dict(indicator="irs", last=2, year=2025),
        *(dict(indicator="capbas", last=x) for x in (0, -1, False, "3", 3.0)),
        dict(indicator="x", last=1),
    ],
)
def test_capital_rejection(wire, args):
    with pytest.raises(CmfValidationError):
        CmfBancos().capital(bank="001", **args)
    assert not wire.sent


def test_components(wire, keys):
    c = CmfBancos(keys[0], retries=2)
    for group, detail in [(None, "apc"), ("activos", "pv"), ("not", None), ("limites", "cb")]:
        with pytest.raises(CmfValidationError):
            c.capital_components(bank="001", year=2025, month=9, group=group, detail=detail)
    assert not wire.sent
    data = {"AdecuacionDeCapital": [{"Periodo": {"Anho": "2020", "Mes": "11"}, "Valor": 0}]}
    wire.replies.extend([wire.reply(data=data), wire.reply(500)])
    assert c.capital(bank="999", indicator="capbas", last=12) == data
    assert "/instituciones/999/" in wire.sent[0][2]
    with pytest.raises(CmfServiceError):
        c.capital_components(bank="001", year=2025, month=9)
    assert len(wire.sent) == 2


@pytest.mark.parametrize(
    "code,filters",
    [
        ("tmc", {}),
        ("tip", dict(before="2025")),
        ("tmc", dict(start="2024", end="2025")),
        ("uf", dict(start="2025-01-01", end="2025-01-31")),
        ("ipc", dict(period="2025-09-01")),
        ("utm", dict(after="2025", before="2026")),
        ("uf", dict(period="2025", after="2025")),
        ("euro", dict(start="2025", end="2025-12")),
        ("dolar", dict(end="2026")),
        ("uf", dict(start="2025")),
        ("dolar", dict(start="2025-02", end="2025-01")),
        ("bogus", {}),
        ("https://test", {}),
        *(
            ("dolar", dict(period=p))
            for p in (
                "",
                True,
                2024,
                "0000",
                "2025-02-29",
                "2024-13",
                "2025-1",
                "2025-01-00",
                "2025/01/01",
                "２０２４",
            )
        ),
    ],
)
def test_indicators(wire, code, filters):
    with pytest.raises(CmfValidationError):
        CmfBancos().indicator(code, **filters)
    assert not wire.sent


def test_suspended_and_dates(keys, wire):
    for tab in ("tab_uf_360", "TAB UF 360", "tabuf360"):
        with pytest.raises(CmfUnsupportedError):
            CmfBancos().indicator(tab)
    assert not wire.sent
    c = CmfBancos(keys[0])
    c.indicator("dolar", start="2025-01-01", end="2025-01-31")
    assert "/periodo/2025/01/dias_i/01/2025/01/dias_f/31?" in wire.sent[-1][2]
    extra = {"UTMs": [{"Fecha": "2099-01-01", "Valor": "1.000"}]}
    wire.replies.append(wire.reply(data=extra))
    assert c.indicator("utm", after="2025-09") == extra


@pytest.mark.parametrize("code", ["tip", "tmc"])
def test_rate_cutoffs(code, wire, keys):
    c = CmfBancos(keys[0])
    oct_rate = ("2025-10-13", "01", "3.10")
    nov = ("2025-11-11", "01", "2.3")
    jan = ("2026-01-12", "02", "2.4")
    october = [oct_rate, oct_rate, ("2025-10-13", "02", "4.5")]
    control = [*october, nov, jan]
    results = []
    for cut in ("2025-09", "2025-10", "2025"):
        expected = [list(t) for t in control if t[0][: len(cut)] > cut]
        wire.replies.append(wire.reply(data=expected))
        got = c.indicator(code, after=cut)
        assert got == expected and f"/{code}/posteriores/{cut.replace('-', '/')}?" in wire.sent[-1][2]
        results.append(Counter(map(tuple, got)))
    assert results[0] - results[1] == Counter(october) and results[2] == Counter([jan])
    assert results[0] - results[0] != Counter(october)
    assert len(wire.sent) == 3


@pytest.mark.parametrize("identifier", ["A_$B-1", "na ñ+ß", "sector.X", "Ñ:estadística", "nueva_2027"])
def test_opaque(keys, wire, identifier):
    b = CmfBest(keys[1])
    b.series(identifier)
    b.tables(identifier, last=1)
    for _, _, target, _ in wire.sent:
        assert unquote(target.split("/")[5]) == identifier


@pytest.mark.parametrize(
    "bad",
    [
        "",
        " ",
        "/",
        "\\",
        "?a=b",
        "..",
        ".",
        "A%2Fb",
        "%25",
        "https://host",
        "A#b",
        " x",
        "x ",
        "a\nb",
        "a\x7f",
        "a\x80",
        1,
        False,
    ],
)
def test_segments(wire, bad):
    for call in (CmfBest().series, CmfBest().tables):
        with pytest.raises(CmfValidationError):
            call(bad, last=1)
    assert not wire.sent


@pytest.mark.parametrize(
    "method,limit,start,end,next_day",
    [
        ("series", 100, "2016-02-29", "2026-02-28", "2026-03-01"),
        ("tables", 12, "2024-02-29", "2025-02-28", "2025-03-01"),
    ],
)
def test_limits(method, limit, start, end, next_day, keys, wire):
    call = getattr(CmfBest(keys[1]), method)
    for args in [
        dict(start=start, end=next_day),
        dict(start=end, end=start),
        dict(start=start),
        dict(end=end),
        dict(start=start, end=end, last=1),
        dict(start="2025-02-29", end=end),
        dict(start="2025-02", end=end),
        *(dict(last=x) for x in (0, limit + 1, -1, True, 2.0, "1")),
    ]:
        with pytest.raises(CmfValidationError):
            call("A", **args)
    assert not wire.sent
    for n in (1, limit):
        call("A", last=n)
        assert wire.sent[-1][2].endswith(f"/top/{n}")
    call("A", start=start, end=end)
    assert wire.sent[-1][2].endswith("/range/" + start.replace("-", "") + "/" + end.replace("-", ""))
    assert len(wire.sent) == 3


def test_best_data(wire, keys):
    b = CmfBest(keys[1])
    with pytest.raises(CmfValidationError):
        b.tables("a")
    data = {
        "serieInfo": {"X": True},
        "valores": [{"fecha": 20250131, "valor": None}] * 2,
        "nuevo": False,
    }
    wire.replies.extend([wire.reply(data=data), wire.reply(data=[data, data])])
    assert b.series("X", start="2022-09-01", end="2026-10-31") == data
    assert b.tables("Y", start="2025-01-01", end="2025-12-31") == [data, data]
    assert len(wire.sent) == 2 and all("user/stats" not in item[2] for item in wire.sent)
    b.usage()
    assert wire.sent[-1][2] == "/api/v1/user/stats" and len(wire.sent) == 3
