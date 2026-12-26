import gzip
import http.client
import ssl
import zlib
from urllib.parse import parse_qsl, urlsplit

import pytest

from cmf import CMF, CmfBancos, CmfBest
from cmf import errors as e


@pytest.mark.parametrize(
    "value", [None, 42, False, True, "0001", [], [1, 1, None], {"codigo": 90, "Fecha": {"Mes": 11}}]
)
def test_root(keys, wire, value):
    wire.replies.extend([wire.reply(data=value), wire.reply(data=value)])
    assert CmfBest(keys[1]).usage() == value
    assert CmfBancos(keys[0]).indicator("uf") == value
    assert len(wire.sent) == 2


@pytest.mark.parametrize("coding", ["gzip", "deflate", "identity"])
@pytest.mark.parametrize("best", [True, False])
def test_bytes(keys, wire, coding, best):
    body = ' { "a": 3.10000,"nombre": "á" }\r\n'.encode()
    compressed = {"identity": body, "deflate": zlib.compress(body), "gzip": gzip.compress(body)}[coding]
    wire.replies.append(
        wire.reply(
            body=compressed,
            headers={"Content-Encoding": coding, "Content-Length": str(len(compressed))},
        )
    )
    got = CmfBest(keys[1]).usage(raw=True) if best else CmfBancos(keys[0]).indicator("uf", raw=True)
    assert got == body


def test_formats(keys, wire):
    client = CmfBancos(keys[0])
    for fmt, callback, body in [
        ("xml", None, b"<datos/>"),
        ("json", "_$x1", b"_$x1({});throw Error()"),
    ]:
        wire.replies.append(wire.reply(body=body))
        assert client.indicator("uf", format=fmt, callback=callback, raw=True) == body
        query = [("apikey", keys[0]), ("formato", fmt)]
        if callback:
            query.append(("callback", callback))
        assert parse_qsl(urlsplit(wire.sent[-1][2]).query) == query


@pytest.mark.parametrize(
    "params",
    [
        dict(raw=1),
        dict(format="xml"),
        dict(format="jsonp", raw=True),
        dict(callback="test"),
        dict(raw=True, format="xml", callback="test"),
        *(dict(raw=True, callback=v) for v in ("", "0a", "x()", "obj.x", "x\n", "é", 1)),
    ],
)
def test_format_rejection(wire, params):
    with pytest.raises(e.CmfValidationError):
        CmfBancos().indicator("uf", **params)
    with pytest.raises(TypeError):
        CmfBest().usage(format="xml")
    assert not wire.sent


@pytest.mark.parametrize(
    "code,kind",
    [
        (60, e.CmfServiceError),
        *((c, e.CmfRequestError) for c in range(70, 76)),
        (80, e.CmfDataError),
        (81, e.CmfDataError),
        (90, e.CmfRateLimitError),
        (91, e.CmfAuthenticationError),
        (92, e.CmfAuthenticationError),
    ],
)
@pytest.mark.parametrize("fmt", ["xml", "json", "jsonp"])
@pytest.mark.parametrize("raw", [True, False])
def test_provider(code, kind, fmt, raw, keys, wire):
    body = f'{{"Error":{{"Codigo":"{code}","Mensaje":"remoto"}}}}'
    if fmt == "xml":
        body = f"<Errores><Error><Codigo>{code}</Codigo><Mensaje>remoto</Mensaje></Error></Errores>"
    if fmt == "jsonp" and raw:
        body = "func(" + body + ");"
    wire.replies.append(wire.reply(body=body.encode()))
    with pytest.raises(kind) as err:
        CmfBancos(keys[0], retries=3).indicator(
            "ipc", raw=raw, callback="func" if raw and fmt == "jsonp" else None
        )
    assert (err.value.status_code, err.value.provider_code) == (200, code)
    assert "remoto" not in str(err.value) and len(wire.sent) == 1


@pytest.mark.parametrize(
    "status,code,kind",
    [
        (404, 71, e.CmfRequestError),
        (503, 60, e.CmfServiceError),
        (421, 91, e.CmfAuthenticationError),
        (422, 92, e.CmfAuthenticationError),
        (420, 90, e.CmfRateLimitError),
    ],
)
def test_status_code(keys, wire, status, code, kind):
    wire.replies.append(wire.reply(status, {"Codigo": code, "Mensaje": "echo"}))
    with pytest.raises(kind) as err:
        CmfBancos(keys[0], retries=2).indicator("euro")
    assert (err.value.status_code, err.value.provider_code) == (status, code) and len(wire.sent) == 1


@pytest.mark.parametrize(
    "status,kind",
    [
        (400, e.CmfRequestError),
        (401, e.CmfAuthenticationError),
        (403, e.CmfPermissionError),
        (404, e.CmfHTTPError),
        (422, e.CmfRequestError),
        (429, e.CmfRateLimitError),
        (500, e.CmfServiceError),
        (501, e.CmfServiceError),
        (505, e.CmfServiceError),
    ],
)
def test_status(keys, wire, status, kind):
    wire.replies.append(
        wire.reply(status, body=b"", headers={"Retry-After": "37"} if status == 429 else {})
    )
    with pytest.raises(kind) as err:
        CmfBest(keys[1], retries=4).usage()
    assert len(wire.sent) == 1 and err.value.status_code == status
    if status == 401:
        assert err.value.reason == "authentication"
    if status == 429:
        assert err.value.retry_after == 37


def test_missing(keys, wire):
    for status in (401, 200):
        wire.replies.append(wire.reply(status, {"error": "missing_api_key"}))
        with pytest.raises(e.CmfAuthenticationError) as err:
            CmfBest(keys[1]).usage(raw=True)
        assert err.value.provider_code == "missing_api_key"


@pytest.mark.parametrize("raw", [False, True])
def test_faults(keys, wire, raw):
    c = CmfBancos(keys[0], retries=2)
    for response, cls, reason, status in [
        (http.client.BadStatusLine("remote"), e.CmfTransportError, "protocol", None),
        (ssl.SSLCertVerificationError(), e.CmfTransportError, "tls", None),
        (wire.reply(body=http.client.IncompleteRead(b"{}")), e.CmfTransportError, "body", 200),
        (wire.reply(body=b"{}", headers={"Content-Length": "4"}), e.CmfTransportError, "body", 200),
        (
            wire.reply(body=gzip.compress(b"{}")[:-4], headers={"Content-Encoding": "gzip"}),
            e.CmfTransportError,
            "body",
            200,
        ),
        (wire.reply(503, body=OSError()), e.CmfTransportError, "body", 503),
    ]:
        wire.replies.append(response)
        before = len(wire.sent)
        with pytest.raises(cls) as err:
            c.indicator("uf", raw=raw)
        assert (err.value.status_code, err.value.reason, err.value.provider_code) == (
            status,
            reason,
            None,
        )
        assert len(wire.sent) == before + 1


@pytest.mark.parametrize(
    "body",
    [b"", b"NaN", b"<html/>", b"{", b"\xff", b'<!DOCTYPE error SYSTEM "file:///invalid"><error/>'],
)
def test_decode(keys, wire, body):
    wire.replies.extend([wire.reply(body=body), wire.reply(body=body)])
    client = CmfBancos(keys[0], retries=2)
    with pytest.raises(e.CmfDecodeError) as err:
        client.indicator("utm")
    assert err.value.status_code == 200 and client.indicator("utm", raw=True) == body


@pytest.mark.parametrize(
    "opts",
    [
        *(dict(timeout=t) for t in (0, -1, True, None, float("inf"), float("nan"), "1")),
        *(dict(retries=r) for r in (-1, 1.5, True, "2")),
    ],
)
def test_bad_options(opts, wire):
    for cls in (CmfBancos, CmfBest, CMF):
        with pytest.raises(e.CmfConfigurationError):
            cls(**opts)
    assert not wire.connections


@pytest.mark.parametrize("status", [502, 503, 504])
def test_retry(wire, keys, status):
    wire.replies.extend([wire.reply(status), wire.reply(status), wire.reply(data=[1])])
    with pytest.raises(e.CmfServiceError):
        CmfBest(keys[1]).usage()
    assert len(wire.sent) == 1
    assert CmfBest(keys[1], retries=1).usage() == [1]
    assert len(wire.sent) == 3 and wire.sent[0] == wire.sent[1] == wire.sent[2]


@pytest.mark.parametrize("delay", ["0", "34", "-1", "abc", "Wed, 21 Oct 2026 07:28:00 GMT"])
def test_delay(wire, keys, delay):
    wire.replies.append(wire.reply(503, headers={"Retry-After": delay}))
    with pytest.raises(e.CmfServiceError) as err:
        CmfBest(keys[1], retries=3).usage()
    assert len(wire.sent) == 1 and err.value.retry_after == (int(delay) if delay.isdecimal() else None)


@pytest.mark.parametrize("during_body", [True, False])
def test_timeout(wire, keys, during_body):
    def timed():
        return wire.reply(body=TimeoutError()) if during_body else TimeoutError()

    wire.replies.extend([timed(), timed(), wire.reply(data=5)])
    with pytest.raises(e.CmfTimeoutError) as err:
        CmfBest(keys[1]).usage()
    assert err.value.status_code == (200 if during_body else None)
    assert CmfBest(keys[1], retries=1).usage() == 5 and len(wire.sent) == 3


def test_reset_status(wire, keys):
    wire.replies.extend([wire.reply(503), http.client.BadStatusLine("remote")])
    with pytest.raises(e.CmfTransportError) as err:
        CmfBest(keys[1], retries=1).usage()
    assert err.value.status_code is None and err.value.reason == "protocol"
    assert len(wire.sent) == 2 and wire.sent[0] == wire.sent[1]
