"""Comprobación estática del contrato instalado. No se invoca durante la importación."""

from cmf import CMF, CmfBancos, CmfBest
from cmf.errors import CmfError


def example(sdk: CMF, banks: CmfBancos, best: CmfBest) -> None:
    try:
        with sdk:
            sdk.bancos.balance(year=2025, bank="001")
            banks.income_statement(month=9, bank="001", period="periodo3")
            banks.accounts(statement="income", year=2025, month=9)
            banks.institutions(statement="balance", year=2025, month=9)
            banks.profile(bank="001", year=2025, month=9)
            banks.shareholders(bank="001", year=2025, month=9)
            banks.officers(bank="001", year=2025, month=9)
            banks.capital(indicator="ire", bank="001", last=1)
            banks.capital_components(bank="001", year=2020, month=11, group="activos", detail="apc")
            banks.indicator("ipc", period="2025-09", raw=True, format="xml")
            sdk.best.series("CODIGO", last=1)
            best.tables("CUADRO", last=12)
            best.usage()
    except CmfError as error:
        status: int | None = error.status_code
        if status == 429:
            raise
