"""Pruebas sin red, sin leer la clave del usuario y sin credenciales estáticas."""

import io
import json
import os
import secrets
import sys
import tempfile
import traceback
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from cmf import CmfBancos, CmfError
from cmf.request_handler_class import request_handler as http
import sandbox


class TestV3(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.env_file = Path(directory.name) / ".env"
        self.key = secrets.token_urlsafe()
        for ctx in (patch.object(http, "_ENV", self.env_file),
                    patch.dict(os.environ, {"API_CMF": self.key})):
            ctx.start()
            self.addCleanup(ctx.stop)
        ctx = patch.object(http, "build_opener")
        self.open = ctx.start().return_value.open
        self.addCleanup(ctx.stop)
        self.client = CmfBancos()

    @staticmethod
    def response(payload, status=200):
        response = MagicMock()
        response.__enter__.return_value = response
        response.status = status
        response.read.return_value = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return response

    def last_url(self):
        return urlsplit(self.open.call_args.args[0].full_url)

    def test_missing_or_blank_never_sends(self):
        del os.environ["API_CMF"]
        with self.assertRaises(CmfError):
            CmfBancos()
        os.environ["API_CMF"] = "  "
        with self.assertRaises(CmfError):
            CmfBancos()
        self.open.assert_not_called()

    def test_dotenv_and_precedence(self):
        local = secrets.token_urlsafe()
        self.env_file.write_text("API_CMF=" + local + "\n", encoding="utf-8")
        self.open.return_value = self.response({"UFs": []})
        CmfBancos().get_uf_actual()
        self.assertTrue(parse_qs(self.last_url().query)["apikey"] == [self.key])
        del os.environ["API_CMF"]
        CmfBancos().get_uf_actual()
        self.assertTrue(parse_qs(self.last_url().query)["apikey"] == [local])
        self.assertNotIn("API_CMF", os.environ)

    def test_windows_saved_user_variable(self):
        del os.environ["API_CMF"]
        registry = MagicMock()
        registry.QueryValueEx.return_value = (self.key, registry.REG_SZ)
        with patch.object(sys, "platform", "win32"), patch.dict(sys.modules, winreg=registry):
            sandbox._entorno_windows()
        self.assertTrue(os.getenv("API_CMF") == self.key)

    def test_legacy_constructor_and_dates(self):
        other = secrets.token_urlsafe()
        self.open.return_value = self.response({"Dolares": [1]})
        client = CmfBancos(other, timeout=8)
        self.assertEqual(client.get_dolares(from_="2022/09/01", to_="2022/09/30"), [1])
        url = self.last_url()
        self.assertTrue(url.path.endswith("/dolar/periodo/2022/09/dias_i/01/2022/09/dias_f/30"))
        self.assertTrue(parse_qs(url.query) == {"formato": ["json"], "apikey": [other]})
        self.assertEqual(self.open.call_args.kwargs["timeout"], 8)

    def test_reports_month_and_year(self):
        for method, subpath, field in (
            (self.client.bs_institucion, "balances", "CodigosBalances"),
            (self.client.er_institucion, "resultados", "CodigosEstadosDeResultado"),
        ):
            self.open.return_value = self.response({field: []})
            for args, expected in (({}, "2022"), ({"month": 9}, "2022/09")):
                method(year=2022, instituciones="001", **args)
                url = self.last_url()
                self.assertEqual(url.scheme, "https")
                self.assertEqual(url.netloc, "api.cmfchile.cl")
                self.assertEqual(url.path, f"/api-sbifv3/recursos_api/{subpath}/{expected}/instituciones/001")
                self.assertEqual(set(parse_qs(url.query)), {"formato", "apikey"})
                self.assertFalse(self.key in self.client.URL_CALL)

    def test_institutions_are_historical(self):
        self.open.return_value = self.response({"DescripcionesCodigosDeInstituciones": []})
        self.client.instituciones_bancarias(year=2022, month=9)
        self.assertTrue(self.last_url().path.endswith("/balances/2022/09/instituciones"))
        with self.assertRaises(ValueError):
            self.client.instituciones_bancarias(month=9)

    def test_never_forward_credentials(self):
        for endpoint in ("https://example.org/uf", http.BASE_URL + "/uf?x=1", http.BASE_URL + "/../uf"):
            with self.assertRaises(CmfError):
                self.client.handle_request(endpoint, {}, "UFs")
        self.open.assert_not_called()
        response = SimpleNamespace(status=302)
        self.assertIs(http._DirectResponse().https_response(None, response), response)

    def test_xml_json_and_opaque_failures_are_separate(self):
        for status, payload, expected in [
            (421, {"CodigoError": 91, "Mensaje": self.key}, 91),
            (422, b"<Error><CodigoError>92</CodigoError></Error>", 92),
            (200, {"CodigoError": "80"}, 80),
            (503, b"<html>Servicio no disponible</html>", None),
            (200, b"not-json", None),
            (200, {}, None),
        ]:
            self.open.return_value = self.response(payload, status)
            with self.assertRaises(CmfError) as error:
                self.client.get_uf_actual()
            self.assertEqual((error.exception.status, error.exception.code), (status, expected))
            self.assertFalse(self.key in str(error.exception))

    def test_transport_error_redacted(self):
        self.open.side_effect = OSError(self.key)
        try:
            self.client.get_uf_actual()
        except CmfError:
            self.assertFalse(self.key in traceback.format_exc())
            self.assertIsNone(sys.exc_info()[1].__context__)
        else:
            self.fail("Falta el error de transporte")

    def run_check(self, *args):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            exit_code = sandbox.main(["--api", "bancos", "--periodo", "2026-10", *args])
        text = output.getvalue()
        self.assertFalse(self.key in text or "apikey=" in text or "https://" in text)
        return exit_code, text

    def test_invalid_quota_and_missing_stop_early(self):
        for status, code, expected in [(420, 90, 4), (421, 91, 3), (422, 92, 4)]:
            self.open.reset_mock()
            self.open.return_value = self.response({"CodigoError": code, "Mensaje": self.key}, status)
            self.assertEqual(self.run_check()[0], expected)
            self.assertEqual(self.open.call_count, 1)

    def test_server_failure_cannot_prove_rejection(self):
        self.open.return_value = self.response(b"unavailable", 503)
        self.assertEqual(self.run_check()[0], 4)
        self.open.side_effect = [self.response({}, 503), self.response({"UFs": [
            {"Fecha": "2026-12-25", "Valor": "1,00"}]})]
        self.assertEqual(self.run_check("--solo-clave")[0], 0)

    def test_full_diagnostic_and_capital_date(self):
        institutions = self.response({"DescripcionesCodigosDeInstituciones": [{"CodigoInstitucion": "001"}]})
        row = dict(CodigoInstitucion="001", CodigoCuenta="1000000", Anho=2026, Mes=10, MonedaTotal=0)
        self.open.side_effect = [
            institutions, self.response({"UFs": [{"Fecha": "2026-12-25", "Valor": "1,00"}]}),
            self.response({"CodigosBalances": [row]}), self.response({"CodigosEstadosDeResultado": [row]}),
            self.response({"AdecuacionDeCapital": [{"Periodo": {"Anho": 2020, "Mes": 11}}]}),
            institutions,
        ]
        code, text = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("2020-11", text)
        self.assertEqual(self.open.call_count, 6)

    def test_wrong_month_empty_and_partial(self):
        wrong = dict(CodigoInstitucion="001", Anho=2022, Mes=8, MonedaTotal=0, CodigoCuenta="100")
        for rows in ([], [wrong]):
            with self.assertRaises(CmfError):
                sandbox._revisar("Balance", rows, date(2022, 9, 1))
        self.open.return_value = self.response({"DescripcionesCodigosDeInstituciones": [{"CodigoInstitucion": "001"}]})
        self.assertEqual(self.run_check()[0], 5)

    def test_month_and_bank_on_account_detail(self):
        self.open.return_value = self.response({"CodigosBalances": []})
        self.client.bs_cuentas_instituciones(
            year=2022, month=9, codigo_cuenta="1000000", instituciones="001")
        self.assertTrue(self.last_url().path.endswith(
            "/balances/2022/09/cuentas/1000000/instituciones/001"))

    def test_windows_existing_process_takes_priority(self):
        registry = MagicMock()
        with patch.object(sys, "platform", "win32"), patch.dict(sys.modules, winreg=registry):
            sandbox._entorno_windows()
        registry.OpenKey.assert_not_called()
        self.assertTrue(os.getenv("API_CMF") == self.key)

    def test_missing_configuration_exit(self):
        os.environ["API_CMF"] = " "
        self.assertEqual(self.run_check()[0], 2)
        self.open.assert_not_called()
