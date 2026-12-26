"""Campaña secuencial R3. El modo real requiere Windows y activación explícita."""

import argparse
import contextlib
import gzip
import http.client
import io
import json
import logging
import os
import re
import ssl
import sys
import time
import zlib
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import ZoneInfo

import requests

# El paquete se importa únicamente desde la instalación elegida.
from cmf import CMF, errors

from .contract import EXPECTED, manifest
from .semantic import (
    SECTIONS,
    Mismatch,
    budget,
    compare,
    current_exchange_rate,
    match,
    months_summary,
    rate_controls,
    require,
    validate,
)

HOSTS = {
    "best": ("apibest.cmfchile.cl", "/api/v1/"),
    "bancos": ("api.cmfchile.cl", "/api-sbifv3/recursos_api/"),
}
VARIABLES = {"best": "API_CMF_BEST", "bancos": "API_CMF"}
STOP_CODES = {90, 91, 92}
CURRENT_RATES = {"DOL-01", "EUR-01"}
PURPOSES = {
    "initial": "Contrato, integridad y filtros R3",
    "schema": "Contrastar estructura y fechas con regresión del validador",
    "availability": "Contrastar disponibilidad en otro periodo con el mismo selector",
    "calendar": "Aislar borde bisiesto con inicio 1 de marzo manteniendo fin en febrero",
    "leap": "Aislar el día bisiesto manteniendo el inicio y limitando el cuadro a doce meses calendario",
    "official": "Contrastar el ejemplo exacto publicado para resultados con sus consultas parciales",
    "previous": "Distinguir ausencia de cotización actual del acceso a la última fecha hábil",
    "leap_control": "Aislar el 29 de febrero con inicio el 28 y el mismo cierre de enero",
    "history": "Aislar tiempo de respuesta con año 2008 y periodo2 en la misma institución",
    "control": "Comprobar solapamiento y cortes temporales",
    "independent": "Aislar fallos del SDK con transporte independiente",
    "paired": "Comparar SDK y cliente independiente, filtros idénticos y multiplicidad",
    "short": "Verificar si una regresión de un mes incluye ambos extremos",
    "otherbank": "Aislar por institución conservando fecha y cuenta documentadas",
    "recovery": "Comprobar recuperación de servicio tras espera",
    "fix": "Revalidar la implementación corregida",
    "account": "Comprobar código publicado en el catálogo del periodo",
}


def cases(purpose="initial"):
    rows = {r["id"]: r for r in manifest()}
    if purpose == "short":
        for n in range(3, 7):
            c = rows[f"CAP-{n:02}"]
            c["params"]["last"] = 1
            c["path"] = c["path"].replace("/regresionmensual/12/", "/regresionmensual/1/")
    if purpose == "otherbank":
        for n in (1, 2, 6, 7):
            for family in ("ER", "BAL"):
                c = rows[f"{family}-{n:02}"]
                c["params"]["bank"] = "012"
                c["path"] = c["path"].replace("instituciones/001", "instituciones/012")
    if purpose == "history":
        for family in ("BAL", "ER"):
            for n, field, old, new in (
                (1, "year", "2025", 2008),
                (7, "period", "periodo3", "periodo2"),
            ):
                c = rows[f"{family}-{n:02}"]
                c["params"][field] = new
                c["path"] = c["path"].replace("/" + old + "/", "/" + str(new) + "/")
    # Catálogos de septiembre de 2025. Solo cambian valores, nunca selectores.
    for family, code in (("BAL", "100000000"), ("ER", "411000000")):
        for number in (3, 4, 5, 6, 8):
            c = rows[f"{family}-{number:02}"]
            c["path"] = c["path"].replace("/cuentas/" + c["params"]["account"], "/cuentas/" + code)
            c["params"]["account"] = code
    months = list(range(7, 21))
    if purpose == "availability":
        months.extend([1, 2])
    for i in months:
        c = rows[f"CAP-{i:02}"]
        c["params"].update(year=2020, month=11)
        c["path"] = c["path"].replace("/2025/meses/09/", "/2020/meses/11/")
    c = rows["BEST-05"]
    c["params"].update(start="2024-02-29", end="2025-02-28")
    c["path"] = c["path"].replace("20250101/20251231", "20240229/20250228")
    if purpose == "calendar":
        c["params"]["start"] = "2024-03-01"
        c["path"] = c["path"].replace("20240229", "20240301")
    if purpose == "leap_control":
        c["params"].update(start="2024-02-28", end="2025-01-31")
        c["path"] = c["path"].replace("20240229/20250228", "20240228/20250131")
    if purpose == "availability":
        c["params"]["end"] = "2025-02-27"
        c["path"] = c["path"].replace("20250228", "20250227")
    if purpose == "leap":
        c["params"]["end"] = "2025-01-31"
        c["path"] = c["path"].replace("20250228", "20250131")
    if purpose == "official":
        # Ejemplo y controles parciales de la ficha oficial, sin autenticación.
        for n in (2, 4, 6):
            c = rows[f"ER-{n:02}"]
            c["params"].update(year=2009, month=12)
            c["path"] = c["path"].replace("2025/09", "2009/12")
            if "bank" in c["params"]:
                c["params"]["bank"] = "012"
                c["path"] = c["path"].replace("/instituciones/001", "/instituciones/012")
            if "account" in c["params"]:
                c["params"]["account"] = "4100000"
                c["path"] = c["path"].replace("/cuentas/411000000", "/cuentas/4100000")
    if purpose == "previous":
        for k in ("DOL-04", "EUR-04"):
            c = rows[k]
            c["params"]["period"] = "2026-12-24"
            c["path"] = c["path"].replace("2025/09/dias/02", "2026/12/dias/24")
    assert set(rows) == EXPECTED
    order = [
        "BEST-06",
        "BEST-01",
        "BEST-02",
        "BEST-03",
        "BEST-04",
        "BEST-05",
        "BAL-09",
        "BAL-10",
        "ER-09",
        "ER-10",
    ]
    rows = {k: rows[k] for k in dict.fromkeys(order + list(rows))}
    for ident, ref, params, suffix in [
        ("BEST-Y", "BEST-03", dict(start="2016-02-29", end="2026-02-28"), "range/20160229/20260228"),
        ("TMC-Y", "TMC-01", dict(period="2026"), "tmc/2026"),
        ("TMC-M", "TMC-04", dict(after="2025-10"), "tmc/posteriores/2025/10"),
    ]:
        original = rows[ref]
        path = original["path"].split("range/")[0] + suffix if ref.startswith("BEST") else suffix
        rows[ident] = {
            **original,
            "id": ident,
            "params": {**original["params"], **params},
            "path": path,
        }
    return rows


def provider(k):
    return "best" if k.startswith("BEST") else "bancos"


def now():
    return datetime.now(timezone.utc).isoformat()


def guard():
    if any(
        os.getenv(k)
        for k in ("CI", "GITHUB_ACTIONS", "GITHUB_RUN_ID", "GITLAB_CI", "TF_BUILD", "JENKINS_URL")
    ):
        raise RuntimeError("CI")
    if sys.platform != "win32" or not sys.flags.isolated or not __debug__:
        raise RuntimeError("Windows aislado requerido")
    if http.client.HTTPConnection.debuglevel or os.getenv("SSLKEYLOGFILE"):
        raise RuntimeError("traza")
    import cmf

    if sys.prefix == sys.base_prefix or not Path(cmf.__file__).resolve().is_relative_to(
        Path(sys.prefix).resolve()
    ):
        raise RuntimeError("procedencia")


def load_key(name):
    # Únicamente el lanzador. Nunca lo ejecuta cmf.
    if name not in VARIABLES.values():
        raise RuntimeError("variable")
    value = os.getenv(name)
    if value is not None:
        return value
    import winreg

    for root, sub in [
        (winreg.HKEY_CURRENT_USER, "Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ]:
        try:
            with winreg.OpenKey(root, sub) as key:
                return winreg.QueryValueEx(key, name)[0]
        except FileNotFoundError:
            pass
    return None


def save(path, data):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=1, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


class Pacer:
    def __init__(self, history):
        self.starts = {"best": [], "bancos": []}
        self.remaining = 0
        self.limit = 10
        self.bank = 10000 - 41
        self.until = {"best": 0.0, "bancos": 0.0}
        for attempt in history:
            if attempt["status"] == "local":
                continue
            p = attempt["provider"]
            self.bank -= int(p == "bancos")
            age = max(
                0,
                (
                    datetime.now(timezone.utc)
                    - datetime.fromisoformat(attempt.get("ended", attempt["time"]))
                ).total_seconds(),
            )
            if age < 60:
                self.starts[p].append(time.monotonic() - age)
            if "wait" in attempt:
                self.until[p] = max(self.until[p], time.monotonic() + attempt["wait"] - age)

    def wait(self, ident):
        p = provider(ident)
        if (p == "best" and ident != "BEST-06" and self.remaining <= 0) or (
            p == "bancos" and self.bank <= 0
        ):
            raise Mismatch("saldo")
        starts = self.starts[p]
        target = self.until[p]
        if starts:
            target = max(target, starts[-1] + (7.1 if p == "best" else 1.1))
        if p == "best" and len(starts) >= self.limit:
            target = max(target, starts[-self.limit] + 60.1)
        if target > time.monotonic():
            time.sleep(max(0, target - time.monotonic()))

    def debit(self, p):
        self.starts[p].append(time.monotonic())
        if p == "best":
            self.remaining -= 1
        else:
            self.bank -= 1


def check_target(method, host, target, headers, case, key):
    p = provider(case["id"])
    expected, prefix = HOSTS[p]
    parsed = urlsplit(target)
    query = [] if p == "best" else [("apikey", key), ("formato", "json")]
    if (
        host != expected
        or method != "GET"
        or parsed.netloc
        or parsed.fragment
        or parsed.scheme
        or parsed.path != prefix + case["path"]
        or parse_qsl(parsed.query, keep_blank_values=True) != query
        or headers.get("x-api-key") != (key if p == "best" else None)
        or set(k.lower() for k in headers) - {"user-agent", "accept-encoding", "x-api-key"}
    ):
        raise Mismatch("destino")


def retry_delay(value):
    if value is None:
        return None
    if re.fullmatch("[0-9]{1,10}", value):
        return int(value)
    try:
        return max(0, int(parsedate_to_datetime(value).timestamp() - time.time()) + 1)
    except Exception:
        return 60


class Observer:
    """Observa el límite de transporte en este proceso secuencial, sin persistir cuerpos."""

    def __init__(self, case, key, begin):
        self.case = case
        self.key = key
        self.begin = begin
        self.sent = False
        self.http = self.delay = self.data = None
        self.unsafe = False
        self.integrity = False
        self.shape = None

    def before(self, method, host, target, headers):
        self.unsafe = True
        if self.sent:
            raise Mismatch("duplicado")
        check_target(method, host, target, headers, self.case, self.key)
        self.begin()
        self.sent = True
        self.unsafe = False

    @contextlib.contextmanager
    def observe(self):
        send = http.client.HTTPSConnection.request
        get = http.client.HTTPSConnection.getresponse

        def checked(conn, method, url, *args, **kwargs):
            self.before(method, conn.host, url, kwargs["headers"])
            return send(conn, method, url, *args, **kwargs)

        def receive(conn):
            response = get(conn)
            self.http = response.status
            self.delay = retry_delay(response.getheader("Retry-After"))
            read = response.read

            def capture(*args, **kwargs):
                data = read(*args, **kwargs)
                try:
                    coding = response.getheader("Content-Encoding", "identity").lower()
                    body = {
                        "identity": lambda d: d,
                        "gzip": gzip.decompress,
                        "deflate": zlib.decompress,
                    }[coding](data)
                    self.data = json.loads(body)
                    self.integrity = True
                except Exception:
                    pass
                return data

            response.read = capture
            return response

        with (
            patch.object(http.client.HTTPSConnection, "request", checked),
            patch.object(http.client.HTTPSConnection, "getresponse", receive),
        ):
            yield


def independent(obs):
    """Control con adaptador requests/urllib3 y su propio decodificador. Nunca usa Session.send."""
    if (
        http.client.HTTPConnection.debuglevel
        or os.getenv("SSLKEYLOGFILE")
        or logging.getLogger("urllib3.connectionpool").isEnabledFor(logging.DEBUG)
    ):
        raise Mismatch("traza")
    p = provider(obs.case["id"])
    host, prefix = HOSTS[p]
    params = None if p == "best" else {"apikey": obs.key, "formato": "json"}
    headers = {"Accept-Encoding": "gzip, deflate", "User-Agent": "cmf-chile/2"}
    if p == "best":
        headers["x-api-key"] = obs.key
    req = requests.Request(
        "GET", "https://" + host + prefix + obs.case["path"], params=params, headers=headers
    ).prepare()
    obs.before(req.method, urlsplit(req.url).hostname, req.path_url, req.headers)
    adapter = requests.adapters.HTTPAdapter(max_retries=0)
    try:
        with adapter.send(req, timeout=20, stream=True, verify=True, proxies={}) as r:
            obs.http = r.status_code
            obs.delay = retry_delay(r.headers.get("Retry-After"))
            if not 200 <= obs.http < 300:
                # Clasificar solo señales conocidas, sin copiar texto del servidor.
                if p == "best" and obs.http == 400:
                    text = r.content.decode("utf-8", "ignore").lower()
                    if re.search(r"12\s*(?:meses|months)|365\s*(?:d.as|days)|1\s*(?:a.o|year)", text):
                        raise Mismatch("limite_rango")
                    if "fecha" in text or "date" in text:
                        raise Mismatch("fecha_control")
                raise Mismatch("http_control")
            return r.json()
    finally:
        adapter.close()


class Campaign:
    def __init__(self, path, sha, source, send=None):
        self.path = path
        self.sha = sha
        self.state = (
            json.loads(path.read_text(encoding="utf8"))
            if path.exists()
            else dict(batches=[], attempts=[], controls=[])
        )
        self.pacer = Pacer(self.state["attempts"])
        self.keys = source
        self.send = send
        self.stopped = set()
        self.cache = {}
        self.cases = cases()
        self.current = {}
        self.secret = {}
        self.comparison = None

    def persist(self):
        save(self.path, self.state)

    def done(self, k):
        last = next(
            (a for a in reversed(self.state["attempts"]) if a["id"] == k and a["kind"] != "diagnostic"),
            None,
        )
        return last and last["status"] == "ok" and last["sha"] == self.sha

    def attempt(self, k, kind):
        case = self.cases[k]
        p = provider(k)
        if p not in self.secret:
            self.secret[p] = self.keys(VARIABLES[p])
        key = self.secret[p]
        a = dict(
            id=k,
            method=case["method"],
            params=case["params"],
            sha=self.sha,
            provider=p,
            status="local",
            kind=kind,
            time=now(),
            http=None,
            code=None,
        )
        self.current[k] = a

        def begin():
            a.update(time=now(), status="uncertain", route=True)
            self.persist()
            self.pacer.debit(p)

        obs = Observer(case, key, begin)
        try:
            if not key:
                raise Mismatch("credencial_ausente")
            self.pacer.wait(k)
            self.state["attempts"].append(a)
            if self.send:
                data = self.send(obs)
            elif kind == "diagnostic":
                data = independent(obs)
            else:
                with CMF(**{p + "_api_key": key}, timeout=20, retries=0) as sdk, obs.observe():
                    data = getattr(getattr(sdk, p), case["method"])(**case["params"])
                require(obs.sent and obs.integrity and obs.data == data, "integridad")
                a["integrity"] = True
            if k == "BEST-06":
                self.pacer.remaining, self.pacer.limit = budget(data)
            if k.startswith("CAP") and "last" in case["params"]:
                if kind == "diagnostic" and self.comparison is not None and self.comparison[0] == case:
                    a["coincidencia_sdk"] = self.comparison[1] == data
                else:
                    self.comparison = (case, data)
            a["checks"] = validate(case, data, self.cache, self.cases["BEST-01"]["params"]["code"])
            if k in CURRENT_RATES:
                rows = data[SECTIONS[k[:3]]]
                a["checks"]["vigencia"] = current_exchange_rate(rows, a["time"], now())
            a.update(status="ok", reason="compatible")
        except errors.CmfError as err:
            a.update(reason=err.reason, code=err.provider_code, error=type(err).__name__)
            obs.http = err.status_code
        except Mismatch as err:
            a.update(reason=err.args[0])
            if a["reason"] == "regresion":
                a["checks"] = months_summary(data["AdecuacionDeCapital"])
        except requests.exceptions.Timeout:
            a.update(reason="timeout_control")
        except (ssl.SSLError, requests.exceptions.SSLError):
            a.update(reason="tls")
        except Exception as err:
            a.update(
                reason="esquema"
                if isinstance(err, (KeyError, TypeError, AttributeError, ValueError))
                else "control"
            )
        if not obs.sent:
            if not self.state["attempts"] or self.state["attempts"][-1] is not a:
                self.state["attempts"].append(a)
            self.stopped.add(p)
        elif a["status"] != "ok":
            a["status"] = "pending"
        a.update(ended=now(), http=obs.http)
        if obs.unsafe or a["reason"] in ("traza", "destino", "duplicado", "integridad", "unsafe_trace"):
            self.stopped.update(HOSTS)
        if (
            a["code"] in STOP_CODES
            or obs.http in (401, 403, 420, 421)
            or (p == "bancos" and obs.http == 422)
            or a["reason"] in ("tls", "missing_api_key")
            or (k == "BEST-06" and a["status"] != "ok")
        ):
            self.stopped.add(p)
        if obs.delay is not None or obs.http == 429:
            a["wait"] = max(obs.delay or 0, 60 if obs.http == 429 else 0)
            self.pacer.until[p] = time.monotonic() + a["wait"]
        self.persist()
        return a

    def run(self, ids, purpose):
        require(
            purpose in PURPOSES and set(ids) <= set(self.cases) and len(set(ids)) == len(ids), "plan"
        )
        todo = [k for k in ids if purpose != "initial" or not self.done(k)]
        if CURRENT_RATES.intersection(todo):
            # Comprobar la base horaria antes de consumir cuota o resolver claves.
            ZoneInfo("America/Santiago")
        if purpose == "paired":
            require(all(provider(k) == "bancos" for k in todo), "plan")
        if any(provider(k) == "best" for k in todo):
            todo = ["BEST-06"] + [k for k in todo if k != "BEST-06"]
        for p in HOSTS:
            group = [k for k in todo if provider(k) == p]
            if group:
                self.state["batches"].append(
                    dict(
                        time=now(),
                        provider=p,
                        ids=group,
                        planned=len(group) * (2 if purpose == "paired" else 1),
                        sha=self.sha,
                        purpose=purpose,
                        hypothesis=PURPOSES[purpose],
                    )
                )
        self.persist()
        for k in todo:
            if provider(k) in self.stopped:
                continue
            kind = (
                ("control" if k not in EXPECTED else "initial")
                if purpose == "initial"
                else "revalidation"
            )
            if purpose == "independent" and k != "BEST-06":
                kind = "diagnostic"
            if k == "BEST-06" and any(a["id"] == k for a in self.state["attempts"]):
                kind = "control"
            a = self.attempt(k, kind)
            if purpose == "paired" and provider(k) not in self.stopped and a["http"] != 429:
                self.attempt(k, "diagnostic")
                self.comparison = None
            if a["http"] == 429 and provider(k) not in self.stopped and a["wait"] <= 300:
                self.state["batches"].append(
                    dict(
                        time=now(),
                        provider=provider(k),
                        ids=[k],
                        planned=1,
                        sha=self.sha,
                        purpose="recovery",
                        hypothesis=PURPOSES["recovery"],
                    )
                )
                self.persist()
                b = self.attempt(k, "revalidation" if kind != "diagnostic" else kind)
                if b["http"] == 429:
                    self.stopped.add(provider(k))
        self.compare()
        self.persist()

    def compare(self):
        cache = self.cache
        if {"TMC-01", "TMC-04", "TMC-06", "TMC-Y", "TMC-M"} <= cache.keys():
            stats = rate_controls(cache)
            ok = all(map(match, stats.values())) and stats["octubre"]["intermedias"] > 0
            self.state["controls"].append(dict(test="TMC", details=stats, passed=ok, sha=self.sha))
            if not ok:
                for k in ("TMC-04", "TMC-06"):
                    self.current[k].update(status="pending", reason="control_tmc")
        if "BEST-01" in cache:
            ref = cache["BEST-01"]
            for k in ("BEST-02", "BEST-03", "BEST-04", "BEST-05", "BEST-Y"):
                if k not in cache:
                    continue
                values = cache[k]
                p = self.cases[k]["params"]
                if "last" in p:
                    dates = sorted({r[0] for r in ref})[-p["last"] :]
                    expected = [x for x in ref if x[0] in dates]
                else:
                    expected = [x for x in ref if p["start"] <= x[0] <= p["end"]]
                # El cuadro puede repetir la serie. Cada copia completa debe
                # coincidir por separado, sin deduplicar ni compensar errores.
                copies = []
                pos = 0
                for size in cache[k + "-sizes"]:
                    copies.append(compare(values[pos : pos + size], expected))
                    pos += size
                counts = {"copias": copies, "intervalo": len(expected)}
                ok = bool(expected and copies and pos == len(values) and all(map(match, copies)))
                self.state["controls"].append(dict(test=k, details=counts, passed=ok, sha=self.sha))
                if not ok:
                    self.current[k].update(status="pending", reason="control_best")


def main():
    guard()
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True, action="store_true")
    parser.add_argument("--sha", required=True)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--purpose", choices=PURPOSES, required=True)
    parser.add_argument("--ids", nargs="+", required=True)
    opts = parser.parse_args()
    base = Path(os.environ["LOCALAPPDATA"]) / "CMF" / "validaciones"
    directory = opts.directory.resolve()
    if (
        not re.fullmatch("[a-f0-9]{40}", opts.sha)
        or directory.parent != base.resolve()
        or not re.fullmatch(r"\d{8}-\d{6}-r3", directory.name)
        or not directory.is_dir()
    ):
        raise RuntimeError("destino local")
    campaign = Campaign(directory / "progreso.json", opts.sha, load_key)
    campaign.cases = cases(opts.purpose)
    campaign.run(list(campaign.cases) if opts.ids == ["all"] else opts.ids, opts.purpose)


if __name__ == "__main__":
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            main()
    except BaseException:
        print("Ejecución interrumpida. Consulte el estado local saneado.")
        sys.exit(1)
    print("Lote procesado. Consulte el estado local saneado.")
