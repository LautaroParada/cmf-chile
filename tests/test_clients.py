import http.client
import logging
import os
import secrets
import traceback
from urllib.parse import parse_qs, quote, urlsplit

import pytest

from cmf import CMF, CmfBancos, CmfBest
from cmf.errors import (
    CmfAuthenticationError,
    CmfConfigurationError,
    CmfHTTPError,
    CmfServiceError,
    CmfTransportError,
    CmfValidationError,
)

NAMES = ("API_CMF", "API_CMF_BEST")


def auth(item):
    _, _, target, headers = item
    return (
        headers["x-api-key"]
        if "x-api-key" in headers
        else parse_qs(urlsplit(target).query)["apikey"][0]
    )


def test_lazy_parity_and_close(wire, keys):
    a, b = CmfBancos(keys[0], 4), CmfBest(keys[1], 4)
    with CMF(bancos_api_key=keys[0], best_api_key=keys[1], timeout=4) as sdk:
        assert sdk.bancos is sdk.bancos and sdk.best is sdk.best
        assert not wire.connections
        assert a.indicator("uf") == sdk.bancos.indicator("uf")
        assert b.series("X") == sdk.best.series("X")
        assert wire.sent[0] == wire.sent[1] and wire.sent[2] == wire.sent[3]
        sdk.best.tables("Y", last=1)
        assert len(wire.connections) == 4 and all(c.timeout == 4 for c in wire.connections)
        assert not any("stats" in x[2] for x in wire.sent)
        a.close()
        assert wire.connections[0].closed and not wire.connections[2].closed
    assert wire.connections[1].closed and wire.connections[3].closed
    b.close()
    with CmfBancos(keys[0]) as client:
        client.indicator("uf")
    assert all(c.closed for c in wire.connections)


@pytest.mark.parametrize("mask", [0, 1, 2, 3])
@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_independent(monkeypatch, wire, keys, mask, order):
    sdk = CMF()
    calls = [lambda: sdk.bancos.indicator("uf"), sdk.best.usage]
    for i in range(2):
        if mask & (1 << i):
            monkeypatch.setenv(NAMES[i], keys[i])
    for i in order:
        if mask & (1 << i):
            calls[i]()
            assert auth(wire.sent[-1]) == keys[i]
        else:
            with pytest.raises(CmfConfigurationError) as err:
                calls[i]()
            assert err.value.reason == NAMES[i]
    assert len(wire.sent) == mask.bit_count()


def test_precedence_and_rotation(monkeypatch, wire, keys, tmp_path):
    private = tmp_path / "application.conf"
    private.write_text("\n".join(f"{name}={key}" for name, key in zip(NAMES, keys)))
    old = private.stat().st_mtime_ns
    sdk = CMF()
    with pytest.raises(CmfConfigurationError):
        sdk.best.usage()
    for line in private.read_text().splitlines():
        name, value = line.split("=", 1)
        if name not in os.environ:
            monkeypatch.setenv(name, value)
    other = secrets.token_hex(17)
    explicit = CMF(best_api_key=other)
    explicit.best.usage()
    sdk.best.usage()
    explicit.bancos.indicator("uf")
    CmfBancos(other).indicator("uf")
    assert tuple(os.getenv(n) for n in NAMES) == keys
    monkeypatch.setenv(NAMES[1], other)
    sdk.best.usage()
    CmfBest().usage()
    assert list(map(auth, wire.sent)) == [other, keys[1], keys[0], other, keys[1], other]
    assert private.stat().st_mtime_ns == old


@pytest.mark.parametrize("bad", ["", " ", "\x7f", "\t", "a\nb", "x\r", "\x00", "\x85", 42])
def test_blank(monkeypatch, keys, wire, bad):
    for name, key in zip(NAMES, keys):
        monkeypatch.setenv(name, key)
    with pytest.raises(CmfConfigurationError):
        CmfBest(bad).usage()
    with pytest.raises(CmfConfigurationError):
        CmfBancos(bad).indicator("ipc")
    with pytest.raises(CmfValidationError):
        CmfBancos(bad).balance(bank=123)
    assert not wire.sent


def test_isolation(keys, wire):
    sdk = CMF(bancos_api_key=keys[0], best_api_key=keys[1])
    wire.replies.append(wire.reply(421, {"Error": {"Codigo": 91}}))
    with pytest.raises(CmfAuthenticationError):
        sdk.bancos.indicator("uf")
    assert len(wire.sent) == 1
    sdk.best.usage()
    assert list(map(auth, wire.sent)) == list(keys)


def confidential(keys, caplog, capsys, err, *objects):
    exc = err.value
    assert set(vars(exc)) == {
        "operation",
        "provider",
        "reason",
        "status_code",
        "provider_code",
        "retry_after",
    }
    assert exc.__cause__ is exc.__context__ is None
    stream = capsys.readouterr()
    output = repr(
        (
            caplog.text,
            stream.out,
            stream.err,
            objects,
            vars(exc),
            exc,
            exc.args,
            traceback.format_exception(exc),
        )
    )
    assert all(
        x not in output for k in keys for x in (k, quote(k, safe=""), quote(k), "echo-marker.invalid")
    )


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
@pytest.mark.parametrize("external", [False, True])
@pytest.mark.parametrize("best", [False, True])
def test_redirect(status, external, best, wire, keys, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    sdk = CMF(bancos_api_key=keys[0], best_api_key=keys[1], retries=2)
    host = "echo-marker.invalid" if external else "apibest.cmfchile.cl" if best else "api.cmfchile.cl"
    location = f"https://{host}/echo/{quote(keys[best], safe='')}"
    wire.replies.append(wire.reply(status, body=keys[best].encode(), headers={"Location": location}))
    with pytest.raises(CmfHTTPError) as err:
        sdk.best.usage() if best else sdk.bancos.indicator("uf")
    assert err.value.status_code == status and len(wire.sent) == 1
    confidential(keys, caplog, capsys, err, sdk, sdk.best, sdk.bancos)


@pytest.mark.parametrize("best", [True, False])
@pytest.mark.parametrize("protocol", [True, False])
def test_echo(best, protocol, wire, keys, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    sdk = CMF(bancos_api_key=keys[0], best_api_key=keys[1], retries=2)
    payload = "echo-marker.invalid/" + keys[best] + quote(keys[best], safe="")
    wire.replies.extend(
        [
            wire.reply(502, body=payload.encode()),
            http.client.BadStatusLine(payload) if protocol else wire.reply(500, body=payload.encode()),
        ]
    )
    with pytest.raises(CmfTransportError if protocol else CmfServiceError) as err:
        sdk.best.usage() if best else sdk.bancos.indicator("uf")
    assert len(wire.sent) == 2
    confidential(keys, caplog, capsys, err, sdk, sdk.best, sdk.bancos)


def test_debug_guard(monkeypatch, keys, wire):
    monkeypatch.setattr(http.client.HTTPConnection, "debuglevel", 1)
    with pytest.raises(CmfConfigurationError, match="unsafe_trace"):
        CmfBancos(keys[0]).indicator("uf")
    assert not wire.sent


@pytest.mark.parametrize("best", [False, True])
def test_real_http_stack_no_network(monkeypatch, keys, caplog, capsys, best):
    # http.client auténtico con socket en memoria, incluidos sus registros de depuración.
    from io import BytesIO

    caplog.set_level(logging.DEBUG)
    key = keys[best]
    payload = key.encode() + quote(key, safe="").encode()
    sent = []

    class Socket:
        def sendall(self, data):
            sent.append(data)

        def makefile(self, *args, **kwargs):
            return BytesIO(b"HTTP/1.1 500 Server Error\r\nConnection: close\r\n\r\n" + payload)

        def close(self):
            pass

    monkeypatch.setattr(http.client.HTTPSConnection, "connect", lambda c: setattr(c, "sock", Socket()))
    sdk = CMF(bancos_api_key=keys[0], best_api_key=keys[1])
    with pytest.raises(CmfServiceError) as err:
        sdk.best.usage() if best else sdk.bancos.indicator("uf")
    assert len(sent) == 1 and (key if best else quote(key, safe="")).encode() in sent[0]
    confidential(keys, caplog, capsys, err, sdk)
