"""Pruebas sin red. Los identificadores de autenticación se generan en memoria."""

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
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

import sandbox
from cmf import CmfBest, CmfError
from cmf.request_handler_class import request_handler as http


def serie(fecha="20220901", valor=1.17, codigo=sandbox.VIVIENDA):
    return {"serieInfo": {"cod_serie": codigo}, "valores": [{"fecha": fecha, "valor": valor}]}


def cuadro():
    return {"cuadroInfo": {"tag": sandbox.CUADRO},
            "series": [serie(codigo="OTRA"), serie(20261001, 2.571)]}


def respuesta(body, status=200):
    r = MagicMock()
    r.__enter__.return_value = r
    r.status = status
    r.read.return_value = body if isinstance(body, bytes) else json.dumps(body).encode()
    return r


class TestBest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.env_file = Path(tmp.name) / ".env"
        self.best, self.bancos = secrets.token_urlsafe(), secrets.token_urlsafe()
        for p in (patch.object(http, "_ENV", self.env_file),
                  patch.dict(os.environ, {"API_CMF_BEST": self.best, "API_CMF": self.bancos}),
                  patch.object(sys, "platform", "linux")):
            p.start()
            self.addCleanup(p.stop)
        opener = patch.object(http, "build_opener")
        self.open = opener.start().return_value.open
        self.addCleanup(opener.stop)

    def ejecutar(self, *args):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = sandbox.main(["--periodo", "2026-10", *args])
        text = output.getvalue()
        self.assertFalse(any(value in text for value in (self.best, self.bancos, "https://", "apikey=")))
        return code, text

    def test_ambas_claves_aisladas_por_host(self):
        self.open.side_effect = [
            respuesta(serie()),
            respuesta({"DescripcionesCodigosDeInstituciones": [{"CodigoInstitucion": "001"}]}),
        ]
        code, text = self.ejecutar("--solo-clave")
        self.assertEqual(code, 0)
        self.assertIn("API_CMF_BEST | ACEPTADA", text)
        self.assertIn("API_CMF | ACEPTADA", text)
        a, b = [call.args[0] for call in self.open.call_args_list]
        self.assertTrue(a.full_url == "https://apibest.cmfchile.cl/api/v1/series/data/"
                        + sandbox.VIVIENDA + "/range/20220901/20220930")
        self.assertTrue(a.get_header("X-api-key") == self.best)
        self.assertFalse(self.bancos in repr(a.header_items()))
        url = urlsplit(b.full_url)
        self.assertEqual(url.hostname, "api.cmfchile.cl")
        self.assertTrue(parse_qs(url.query)["apikey"] == [self.bancos])
        self.assertFalse(b.has_header("X-api-key") or self.best in b.full_url)

    def test_comparacion_serie_y_cuadro(self):
        self.open.side_effect = [respuesta(serie()), respuesta(cuadro())]
        code, text = self.ejecutar("--api", "best")
        self.assertEqual(code, 0)
        self.assertIn("1,17 %", text)
        self.assertIn("2,57 %", text)
        self.assertEqual(text.count("coincide"), 2)
        req = self.open.call_args.args[0]
        self.assertTrue(req.full_url == "https://apibest.cmfchile.cl/api/v1/cuadros/data/"
                        + sandbox.CUADRO + "/range/20261001/20261031")
        self.assertTrue(req.get_header("X-api-key") == self.best)

    def test_revisiones_no_rechazan_la_clave(self):
        self.open.side_effect = [respuesta(serie(valor=0)), respuesta(cuadro())]
        code, text = self.ejecutar("--api", "best")
        self.assertEqual(code, 5)
        self.assertIn("0,00 %", text)
        self.assertIn("difiere", text)
        self.assertIn("API_CMF_BEST | ACEPTADA", text)

    def test_no_confiar_solo_en_http_200(self):
        for data in (serie(fecha=20220801), serie(codigo="OTRA"), serie(valor=None),
                     serie(valor="NaN"), serie(valor=self.best), {}, [], b"<html/>",
                     {"error": self.best}, {"serieInfo": {}, "valores": []}):
            self.open.return_value = respuesta(data)
            code, text = self.ejecutar("--api", "best")
            self.assertEqual(code, 4)
            self.assertNotIn("ACEPTADA", text)

    def test_error_en_un_recurso_con_datos_en_otro(self):
        for responses in ([respuesta({}, 503), respuesta(cuadro())],
                          [respuesta(serie()), respuesta({"cuadroInfo": {}, "series": []})]):
            self.open.side_effect = responses
            code, text = self.ejecutar("--api", "best")
            self.assertEqual(code, 5)
            self.assertIn("API_CMF_BEST | ACEPTADA", text)

    def test_credencial_ausente_invalida_permisos_y_cuota(self):
        for status, error, expected in [(401, "missing_api_key", 4), (401, "invalid_api_key", 3),
                                        (401, self.best, 4), (403, "", 4), (429, "limit", 4)]:
            self.open.reset_mock()
            self.open.return_value = respuesta({"error": error, "message": self.best}, status)
            self.assertEqual(self.ejecutar("--api", "best")[0], expected)
            self.assertEqual(self.open.call_count, 1)

    def test_no_reenviar_ni_exponer_la_clave(self):
        client = CmfBest()
        for codigo in ("../ruta", "https://example.org", "otra?consulta", "otra#fragmento"):
            with self.assertRaises(ValueError):
                client.serie(codigo, date.today(), date.today())
        with self.assertRaises(ValueError):
            client.cuadro(sandbox.CUADRO, date(2026, 10, 1), date(2022, 9, 1))
        self.open.assert_not_called()
        self.open.return_value = respuesta({"message": self.best}, 302)
        with self.assertRaises(CmfError):
            client.serie(sandbox.VIVIENDA, date.today(), date.today())
        self.assertEqual(self.open.call_count, 1)
        self.open.side_effect = TimeoutError(self.best)
        try:
            client.serie(sandbox.VIVIENDA, date.today(), date.today())
        except CmfError as e:
            self.assertIsNone(e.__context__)
            self.assertFalse(self.best in traceback.format_exc())
        else:
            self.fail("El error de transporte no se detectó")
        self.assertEqual(self.ejecutar("--api", "best")[0], 4)

    def test_si_falta_best_se_prueba_bancos(self):
        del os.environ["API_CMF_BEST"]
        self.open.return_value = respuesta({"CodigoError": 91}, 421)
        code, text = self.ejecutar()
        self.assertEqual(code, 3)
        self.assertIn("API_CMF_BEST | SIN CONFIGURAR", text)
        self.assertIn("API_CMF | RECHAZADA", text)
        self.assertEqual(self.open.call_count, 1)

    def test_si_falta_bancos_se_prueba_best(self):
        del os.environ["API_CMF"]
        self.open.return_value = respuesta(serie())
        code, text = self.ejecutar("--solo-clave")
        self.assertEqual(code, 2)
        self.assertIn("API_CMF_BEST | ACEPTADA", text)
        self.assertIn("API_CMF | SIN CONFIGURAR", text)
        self.assertEqual(self.open.call_count, 1)

    def test_rechazo_best_no_interrumpe_bancos(self):
        self.open.side_effect = [respuesta({"error": "invalid_api_key"}, 401),
                                 respuesta({"DescripcionesCodigosDeInstituciones": [{"CodigoInstitucion": 1}]})]
        code, text = self.ejecutar("--solo-clave")
        self.assertEqual(code, 3)
        self.assertIn("API_CMF_BEST | RECHAZADA", text)
        self.assertIn("API_CMF | ACEPTADA", text)

    def test_windows_variable_de_equipo(self):
        del os.environ["API_CMF_BEST"]
        registry = MagicMock()
        registry.QueryValueEx.side_effect = [FileNotFoundError(), (self.best, registry.REG_SZ)]
        with patch.object(sys, "platform", "win32"), patch.dict(sys.modules, winreg=registry):
            sandbox._entorno_windows("API_CMF_BEST")
        self.assertTrue(os.environ.get("API_CMF_BEST") == self.best)
        self.assertTrue(all(c.args[1] == "API_CMF_BEST" for c in registry.QueryValueEx.call_args_list))

    def test_dotenv_aislado_prioridad_del_proceso(self):
        local = secrets.token_urlsafe()
        self.env_file.write_text("API_CMF=" + self.bancos + "\nAPI_CMF_BEST=" + local + "\n",
                                 encoding="utf-8-sig")
        self.open.return_value = respuesta(serie())
        for expected in (self.best, local):
            client = CmfBest()
            client.serie(sandbox.VIVIENDA, date(2022, 9, 1), date(2022, 9, 30))
            self.assertTrue(self.open.call_args.args[0].get_header("X-api-key") == expected)
            os.environ.pop("API_CMF_BEST", None)
        self.assertNotIn("API_CMF_BEST", os.environ)
