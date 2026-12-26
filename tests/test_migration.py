"""Ejemplos ejecutables de las llamadas nuevas con respuestas sintéticas."""

import pytest

from cmf import CmfBancos

CASES = [
    ("get_dolares", "Dolares", lambda c: c.indicator("dolar", start="2025-09-02", end="2025-10-08")),
    ("get_euros", "Euros", lambda c: c.indicator("euro", start="2025-09-02", end="2025-10-08")),
    ("get_ipc", "IPCs", lambda c: c.indicator("ipc", start="2025-09", end="2025-10")),
    ("get_tip", "TIPs", lambda c: c.indicator("tip", start="2025-09", end="2025-10")),
    ("get_tmc", "TMCs", lambda c: c.indicator("tmc", start="2025-09", end="2025-10")),
    ("get_uf", "UFs", lambda c: c.indicator("uf", start="2025-09", end="2025-10")),
    ("get_utm", "UTMs", lambda c: c.indicator("utm", start="2025-09", end="2025-10")),
    (
        "instituciones_bancarias",
        "DescripcionesCodigosDeInstituciones",
        lambda c: c.institutions(statement="balance", year=2025, month=9),
    ),
    (
        "ac_capital_basico",
        "AdecuacionDeCapital",
        lambda c: c.capital(indicator="capbas", last=12, bank="001"),
    ),
    (
        "ac_patrimonio_efectivo",
        "AdecuacionDeCapital",
        lambda c: c.capital(indicator="patefe", last=12, bank="001"),
    ),
    (
        "ac_riesgo_credito",
        "AdecuacionDeCapital",
        lambda c: c.capital(indicator="irs", last=12, bank="001"),
    ),
    (
        "ac_capital_activos",
        "AdecuacionDeCapital",
        lambda c: c.capital(indicator="ire", last=12, bank="001"),
    ),
    (
        "ac_componentes_todos",
        "AdecuacionDeCapital",
        lambda c: c.capital_components(year=2020, month=11, bank="001"),
    ),
    ("bs_institucion", "CodigosBalances", lambda c: c.balance(year=2025, bank="001")),
    (
        "bs_lista_cuentas",
        "DescripcionesCodigosContables",
        lambda c: c.accounts(statement="balance", year=2025, month=9),
    ),
    ("bs_cuentas_instituciones", "CodigosBalances", lambda c: c.balance(year=2025, account="1000000")),
    (
        "er_institucion",
        "CodigosEstadosDeResultado",
        lambda c: c.income_statement(year=2025, bank="001"),
    ),
    (
        "er_lista_cuentas",
        "DescripcionesCodigosContables",
        lambda c: c.accounts(statement="income", year=2025, month=9),
    ),
    (
        "er_cuenta_instituciones",
        "CodigosEstadosDeResultado",
        lambda c: c.income_statement(year=2025, account="4100000"),
    ),
    (
        "bs_historico_cuenta_institucion",
        "CodigosBalances",
        lambda c: c.balance(period="periodo3", month=9, bank="001", account="1000000"),
    ),
    ("fb_perfil_institucion", "Perfiles", lambda c: c.profile(year=2025, month=9, bank="001")),
    (
        "fb_accionistas_institucion",
        "Accionistas",
        lambda c: c.shareholders(year=2025, month=9, bank="001"),
    ),
    ("fb_ejecutivos_institucion", "Integrantes", lambda c: c.officers(year=2025, month=9, bank="001")),
]


@pytest.mark.parametrize("legacy,section,run", CASES, ids=[x[0] for x in CASES])
def test_migration(legacy, section, run, keys, wire):
    assert len(CASES) == len({row[0] for row in CASES}) == 23
    data = {section: [{"codigo": "001"}], "metadata": {"future": True}}
    wire.replies.append(wire.reply(data=data))
    with CmfBancos(keys[0]) as client:
        assert not hasattr(client, legacy) and not hasattr(client, "handle_request")
        response = run(client)
        assert response == data and response[section] == data[section]
    assert len(wire.sent) == 1
