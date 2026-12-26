"""Clientes públicos. Los filtros se resuelven antes de consultar la credencial."""

from types import TracebackType
from typing import Literal, Self, TypeAlias

from . import _routes as r
from ._response import Result
from ._transport import Client, options

Format: TypeAlias = Literal["json", "xml"]


class CmfBancos(Client):
    """Bancos v3. Usa api_key o API_CMF, timeout por intento y retries adicionales.

    Todas las consultas devuelven la raíz JSON o los bytes descomprimidos con raw=True.
    format admite json o xml. XML exige bytes. callback recibe el nombre simple de
    una función para JSONP y requiere JSON con bytes. Nunca se evalúa la respuesta.
    """

    _provider = "bancos"

    def balance(
        self,
        *,
        year: int | None = None,
        month: int | None = None,
        bank: str | None = None,
        account: str | None = None,
        period: r.History | None = None,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Balance por year y bank o account, con month opcional.

        bank son tres dígitos y account es texto numérico. Para historia, reemplaza
        year por period (periodo1, periodo2 o periodo3) e indica month y bank.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "balance", r.statement("balance", year, month, bank, account, period), raw, format, callback
        )

    def income_statement(
        self,
        *,
        year: int | None = None,
        month: int | None = None,
        bank: str | None = None,
        account: str | None = None,
        period: r.History | None = None,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Estado de resultados por year y bank o account, con month opcional.

        bank son tres dígitos y account es texto numérico. Para historia, reemplaza
        year por period (periodo1, periodo2 o periodo3) e indica month y bank.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "income_statement",
            r.statement("income_statement", year, month, bank, account, period),
            raw,
            format,
            callback,
        )

    def institutions(
        self,
        *,
        statement: r.Statement,
        year: int,
        month: int,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Bancos de statement (balance o income) para year y month explícitos.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "institutions", r.catalog("institutions", statement, year, month), raw, format, callback
        )

    def accounts(
        self,
        *,
        statement: r.Statement,
        year: int,
        month: int,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Cuentas de statement (balance o income) para year y month explícitos.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "accounts", r.catalog("accounts", statement, year, month), raw, format, callback
        )

    def profile(
        self,
        *,
        bank: str,
        year: int,
        month: int,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Perfil del banco bank (tres dígitos) para el año year y mes month.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get("profile", r.profile("profile", bank, year, month), raw, format, callback)

    def shareholders(
        self,
        *,
        bank: str,
        year: int,
        month: int,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Accionistas del banco bank (tres dígitos) para el año year y mes month.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "shareholders", r.profile("shareholders", bank, year, month), raw, format, callback
        )

    def officers(
        self,
        *,
        bank: str,
        year: int,
        month: int,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Integrantes del banco bank (tres dígitos) para el año year y mes month.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get("officers", r.profile("officers", bank, year, month), raw, format, callback)

    def capital(
        self,
        *,
        indicator: r.Capital,
        bank: str,
        year: int | None = None,
        month: int | None = None,
        last: int | None = None,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Indicador de capital para bank (tres dígitos).

        Con year y month, indicator admite irs o ire. Con last (cantidad de
        periodos) admite también capbas y patefe.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "capital", r.capital(indicator, bank, year, month, last), raw, format, callback
        )

    def capital_components(
        self,
        *,
        bank: str,
        year: int,
        month: int,
        group: r.Group | None = None,
        detail: r.Detail | None = None,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Componentes para bank (tres dígitos), year y month.

        group permite activos, patrimonioefectivo o limites. detail selecciona
        un componente de ese grupo. Sin ambos se pide el conjunto completo.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "capital_components", r.components(bank, year, month, group, detail), raw, format, callback
        )

    def indicator(
        self,
        code: r.Indicator,
        *,
        period: str | None = None,
        before: str | None = None,
        after: str | None = None,
        start: str | None = None,
        end: str | None = None,
        raw: bool = False,
        format: Format = "json",
        callback: str | None = None,
    ) -> Result:
        """Consulta code con un único modo temporal.

        Usa period para una fecha, before o after para cortes, start y end
        para un intervalo de igual precisión. Los formatos admitidos dependen
        del código y pueden ser YYYY, YYYY-MM o YYYY-MM-DD.

        raw devuelve bytes. format selecciona json o xml y callback permite JSONP.
        """
        return self._get(
            "indicator", r.indicator(code, period, before, after, start, end), raw, format, callback
        )


class CmfBest(Client):
    """BEST+. Usa api_key o API_CMF_BEST, timeout por intento y retries adicionales."""

    _provider = "best"

    def series(
        self,
        code: str,
        *,
        last: int | None = None,
        start: str | None = None,
        end: str | None = None,
        raw: bool = False,
    ) -> Result:
        """Serie identificada por code. Sin filtros devuelve la historia completa.

        last indica de 1 a 100 periodos. start y end son fechas YYYY-MM-DD
        inclusivas para un rango de hasta diez años.

        raw=True devuelve bytes. Por defecto se entrega la raíz JSON.
        """
        return self._get("series", r.best("series", code, last, start, end), raw)

    def tables(
        self,
        tag: str,
        *,
        last: int | None = None,
        start: str | None = None,
        end: str | None = None,
        raw: bool = False,
    ) -> Result:
        """Cuadro identificado por tag. Se exige cantidad o intervalo.

        last indica de 1 a 12 periodos. start y end son fechas YYYY-MM-DD
        inclusivas para un rango de hasta doce meses.

        raw=True devuelve bytes. Por defecto se entrega la raíz JSON.
        """
        return self._get("tables", r.best("tables", tag, last, start, end), raw)

    def usage(self, *, raw: bool = False) -> Result:
        """Consulta explícita del consumo de la credencial BEST.

        raw=True devuelve bytes. Por defecto se entrega la raíz JSON.
        """
        return self._get("usage", "user/stats", raw)


class CMF:
    """Agrupador opcional. Cada propiedad crea su cliente una sola vez."""

    def __init__(
        self,
        *,
        bancos_api_key: str | None = None,
        best_api_key: str | None = None,
        timeout: float = 20,
        retries: int = 0,
    ) -> None:
        """bancos_api_key y best_api_key son independientes. timeout y retries se comparten."""
        options("cmf", timeout, retries)
        self._bancos_key = bancos_api_key
        self._best_key = best_api_key
        self._timeout = timeout
        self._retries = retries
        self._bancos: CmfBancos | None = None
        self._best: CmfBest | None = None

    @property
    def bancos(self) -> CmfBancos:
        """Cliente v3 del grupo."""
        if self._bancos is None:
            self._bancos = CmfBancos(self._bancos_key, self._timeout, retries=self._retries)
        return self._bancos

    @property
    def best(self) -> CmfBest:
        """Cliente APIBEST del grupo."""
        if self._best is None:
            self._best = CmfBest(self._best_key, self._timeout, retries=self._retries)
        return self._best

    def close(self) -> None:
        """Cierra únicamente las conexiones creadas."""
        for client in (self._bancos, self._best):
            if client is not None:
                client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        self.close()
