from cmf.indicadores_financieros_api import IndicadoresFinancierosChilenos
from cmf.reportes_bancarios_api import ReportesBancariosChilenos


class CmfBancos(IndicadoresFinancierosChilenos, ReportesBancariosChilenos):
    """Cliente v3. Sin argumento explícito usa API_CMF del entorno o de .env."""

    def __init__(self, api_key=None, timeout=20):
        super().__init__(api_key, timeout)
