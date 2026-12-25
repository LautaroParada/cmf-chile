"""Pruebas locales de lectura para APIBEST y CMF Bancos v3."""

import argparse
import os
import sys
from calendar import monthrange
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from cmf import CmfBancos, CmfBest, CmfError


CUADRO = "CMF_CONT_MOR_90DMAS_CONSOL_STO_RAZ_PORC_MONT"
VIVIENDA = "CMF_CONT_MOR_90DMAS_CONSOL_CHV_STO_RAZ_PORC_MONT"
# Morosidad de 90 días o más, cartera de vivienda. Exportación del 25-12-2026.
REFERENCIAS = {date(2022, 9, 1): Decimal("1.17"), date(2026, 10, 1): Decimal("2.57")}


def _entorno_windows(variable="API_CMF"):
    # Las consolas abiertas antes de guardar la variable pueden no heredarla.
    if sys.platform != "win32" or variable in os.environ:
        return
    import winreg

    for hive, path in (
        (winreg.HKEY_CURRENT_USER, "Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(hive, path) as registry:
                value, kind = winreg.QueryValueEx(registry, variable)
            if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) and value.strip():
                os.environ[variable] = value
                return
        except OSError:
            continue


def _periodo_reciente():
    today = date.today()
    year, offset = divmod(today.year * 12 + today.month - 3, 12)
    return date(year, offset + 1, 1)


def _mes(row):
    try:
        period = row.get("Periodo") or row
        return date(int(period["Anho"]), int(period["Mes"]), 1)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return None


def _revisar(tipo, datos, periodo):
    if isinstance(datos, dict):
        datos = [datos]
    if not isinstance(datos, list) or not datos:
        raise CmfError("Sin registros verificables.", 200)
    rows = [r for r in datos if isinstance(r, dict)]
    if tipo == "UF":
        for r in rows:
            try:
                fecha = date.fromisoformat(r["Fecha"])
                if r.get("Valor") not in (None, ""):
                    return f"UF del {fecha.isoformat()}"
            except (KeyError, ValueError, TypeError):
                continue
    elif tipo == "Instituciones":
        codigos = {str(r["CodigoInstitucion"]).zfill(3) for r in rows
                   if str(r.get("CodigoInstitucion", "")).isdigit()
                   and len(str(r["CodigoInstitucion"])) <= 3}
        if codigos:
            return f"Códigos de institución recibidos: {len(codigos)}"
    elif tipo == "Capital básico":
        periodos = [m for m in map(_mes, rows) if m]
        if periodos:
            return f"último periodo devuelto {max(periodos):%Y-%m}"
    else:
        cuentas = {r["CodigoCuenta"] for r in rows if r.get("CodigoCuenta")
                   and str(r.get("CodigoInstitucion")).zfill(3) == "001"
                   and _mes(r) == periodo and r.get("MonedaTotal") not in (None, "")}
        if cuentas:
            return f"Banco 001, cuentas con saldo informado: {len(cuentas)}"
    raise CmfError("No se pudo verificar el contenido o el periodo.", 200)


def diagnostico(cliente, periodo, solo_clave=False):
    filtros = dict(year=periodo.year, month=f"{periodo.month:02d}")
    consultas = [
        ("Instituciones", periodo, lambda: cliente.instituciones_bancarias(**filtros)),
        ("UF", None, cliente.get_uf_actual),
        ("Balance", periodo, lambda: cliente.bs_institucion(instituciones="001", **filtros)),
        ("Resultados", periodo, lambda: cliente.er_institucion(instituciones="001", **filtros)),
        ("Capital básico", None, lambda: cliente.ac_capital_basico(cantidad="1", instituciones="001")),
    ]
    referencia = date(2022, 9, 1)
    if periodo != referencia:
        consultas.append(("Instituciones", referencia,
                          lambda: cliente.instituciones_bancarias(year=2022, month="09")))

    exitos = 0
    for tipo, mes, consulta in consultas:
        etiqueta = f"{tipo} {mes:%Y-%m}" if mes else tipo
        try:
            detalle = _revisar(tipo, consulta(), mes)
        except CmfError as error:
            estado = f"HTTP {error.status}" if error.status else "sin respuesta HTTP"
            if error.code is not None:
                estado += f", CMF {error.code}"
            print(f"{etiqueta} | {estado} | {error}", flush=True)
            if error.code in (90, 91, 92) or error.status in (401, 403, 429, None):
                if exitos:
                    return 5
                return 3 if error.code == 91 else 4
        else:
            exitos += 1
            print(f"{etiqueta} | HTTP 200 | {detalle}", flush=True)
            if solo_clave:
                break
    if not exitos:
        return 4
    if not solo_clave and exitos < len(consultas):
        return 5
    return 0


def _morosidad(series, mes):
    for serie in series:
        info = serie.get("serieInfo") if isinstance(serie, dict) else None
        if not isinstance(info, dict) or info.get("cod_serie") != VIVIENDA:
            continue
        if not isinstance(serie.get("valores"), list):
            continue
        for row in serie["valores"]:
            if not isinstance(row, dict) or str(row.get("fecha")) != mes.strftime("%Y%m%d"):
                continue
            try:
                valor = Decimal(str(row.get("valor")))
                if valor.is_finite() and 0 <= valor <= 100:
                    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            except InvalidOperation:
                continue
    raise CmfError("Falta un dato de vivienda verificable para el mes solicitado.", 200)


def diagnostico_best(cliente, periodo, solo_clave=False):
    historico = date(2022, 9, 1)
    fin = periodo.replace(day=monthrange(periodo.year, periodo.month)[1])
    consultas = [
        ("Serie", historico, lambda: [cliente.serie(VIVIENDA, historico, date(2022, 9, 30))]),
        ("Cuadro", periodo, lambda: cliente.cuadro(CUADRO, periodo, fin)["series"]),
    ]
    exitos = 0
    diferencias = False
    for tipo, mes, consulta in consultas:
        etiqueta = f"{tipo} de morosidad de vivienda {mes:%Y-%m}"
        try:
            valor = _morosidad(consulta(), mes)
        except CmfError as error:
            estado = f"HTTP {error.status}" if error.status else "sin respuesta HTTP"
            print(f"{etiqueta} | {estado} | {error}", flush=True)
            if error.status in (401, 403, 429) or not error.status:
                if not exitos and error.code == "invalid_api_key":
                    return 3
                break
        else:
            exitos += 1
            detalle = f"{valor:.2f} %".replace(".", ",")
            if mes in REFERENCIAS:
                if valor == REFERENCIAS[mes]:
                    detalle += " (coincide con la publicación)"
                else:
                    diferencias = True
                    detalle += " (difiere de la referencia, revisar posibles revisiones)"
            print(f"{etiqueta} | HTTP 200 | {detalle}", flush=True)
            if solo_clave:
                break
    if not exitos:
        return 4
    return 5 if diferencias or (not solo_clave and exitos < len(consultas)) else 0


ESTADOS = {
    0: "ACEPTADA, datos verificados",
    2: "SIN CONFIGURAR",
    3: "RECHAZADA por la CMF",
    4: "SIN CONFIRMAR",
    5: "ACEPTADA, verificación de datos parcial",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", choices=("ambas", "best", "bancos"), default="ambas",
                        help="Servicios a probar. Por defecto se verifican ambas claves.")
    parser.add_argument("--periodo", metavar="AAAA-MM",
                        help="Mes del cuadro BEST y los reportes bancarios. Por defecto, hace dos meses.")
    parser.add_argument("--solo-clave", action="store_true",
                        help="Detener cada prueba al recibir el primer resultado verificable.")
    args = parser.parse_args(argv)
    try:
        periodo = datetime.strptime(args.periodo, "%Y-%m").date() if args.periodo else _periodo_reciente()
    except ValueError:
        parser.error("Usa un periodo válido en formato AAAA-MM.")
    servicios = [
        ("best", "API_CMF_BEST", CmfBest, diagnostico_best),
        ("bancos", "API_CMF", CmfBancos, diagnostico),
    ]
    resultados = {}
    for nombre, variable, cliente, prueba in servicios:
        if args.api not in ("ambas", nombre):
            continue
        print(f"\nProbando {variable}", flush=True)
        _entorno_windows(variable)
        try:
            instancia = cliente(timeout=12)
        except CmfError as error:
            print(error)
            resultados[variable] = 2
        else:
            resultados[variable] = prueba(instancia, periodo, args.solo_clave)
    print("\nResumen")
    for variable, codigo in resultados.items():
        print(f"{variable} | {ESTADOS[codigo]}")
    return next((c for c in (3, 2, 4, 5) if c in resultados.values()), 0)


if __name__ == "__main__":
    sys.exit(main())
