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
