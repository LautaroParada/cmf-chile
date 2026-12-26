import inspect
import socket
from urllib.parse import parse_qsl, urlsplit

import pytest

from cmf import CMF, CmfBancos, CmfBest
from tools.contract import manifest

ROWS = manifest()


@pytest.mark.parametrize("case", ROWS, ids=[r["id"] for r in ROWS])
def test_route(case, keys, wire):
    data = {
        "future": [None, False, {}, [], 2.571113, 0, "001", 20250930, "1.000,00"],
        "CodigosBalances": [{"Fecha": {"Mes": "09"}}, {"Fecha": {"Mes": "09"}}],
        "DescripcionesCodigosContables": [],
        "CodigosEstadosDeResultado": [{}],
        "serieInfo": {},
        "valores": [None, 1, 1],
    }
    wire.replies.append(wire.reply(data=data))
    best = case["id"].startswith("BEST-")
    with CMF(bancos_api_key=keys[0], best_api_key=keys[1]) as sdk:
        client = sdk.best if best else sdk.bancos
        assert getattr(client, case["method"])(**case["params"]) == data
    assert len(wire.sent) == 1
    verb, host, target, headers = wire.sent[0]
    url = urlsplit(target)
    assert verb == "GET" and not (url.netloc or url.fragment or url.scheme)
    assert host == ("apibest.cmfchile.cl" if best else "api.cmfchile.cl")
    assert url.path == ("/api/v1/" if best else "/api-sbifv3/recursos_api/") + case["path"]
    assert parse_qsl(url.query, keep_blank_values=True) == (
        [] if best else [("apikey", keys[0]), ("formato", "json")]
    )
    expected = {"Accept-Encoding": "gzip, deflate", "User-Agent": "cmf-chile/2"}
    if best:
        expected["x-api-key"] = keys[1]
    assert headers == expected
    assert wire.connections[0].timeout == 20 and wire.connections[0].closed


def test_network_disabled():
    with pytest.raises(AssertionError, match="red prohibido"):
        socket.create_connection(("never.invalid", 443))


def test_contract():
    for cls in (CmfBest, CmfBancos):
        names = {k for k in dir(cls) if not k.startswith("_") and k != "close"}
        assert names == {r["method"] for r in ROWS if r["id"].startswith("BEST") == (cls is CmfBest)}
        for name in names:
            method = getattr(cls, name)
            signature = inspect.signature(method)
            assert signature.return_annotation is not inspect.Parameter.empty
            for p in list(signature.parameters.values())[1:]:
                assert p.annotation is not p.empty and p.name in method.__doc__
                if p.name not in ("code", "tag"):
                    assert p.kind == p.KEYWORD_ONLY
    assert not hasattr(CMF, "indicator")
