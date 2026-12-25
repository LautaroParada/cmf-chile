"""Prueba local de solo lectura para CMF Bancos v3. Nunca imprime solicitudes."""

import argparse
import os
import sys
from datetime import date, datetime

from cmf import CmfBancos, CmfError


def _entorno_windows():
    # Las consolas abiertas antes de guardar la variable pueden no heredarla.
    if sys.platform != "win32" or "API_CMF" in os.environ:
        return
    import winreg

    for hive, path in (
        (winreg.HKEY_CURRENT_USER, "Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(hive, path) as registry:
                value, kind = winreg.QueryValueEx(registry, "API_CMF")
            if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) and value.strip():
                os.environ["API_CMF"] = value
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
        codigos = {str(r["CodigoInstitucion"]) for r in rows if r.get("CodigoInstitucion") is not None}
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
            if error.code in (90, 91, 92) or error.status == 429:
                if exitos:
                    print("API_CMF aceptada antes de la interrupción. Cobertura parcial.")
                    return 5
                if error.code == 91:
                    print("API_CMF rechazada por la CMF.")
                    return 3
                print("Estado de API_CMF sin confirmar.")
                return 4
        else:
            exitos += 1
            print(f"{etiqueta} | HTTP 200 | {detalle}", flush=True)
            if solo_clave:
                break
    if not exitos:
        print("Estado de API_CMF sin confirmar. No hubo datos verificables.")
        return 4
    print("API_CMF aceptada por la CMF.")
    if not solo_clave and exitos < len(consultas):
        print("Cobertura parcial. Revisa las consultas sin datos verificables.")
        return 5
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--periodo", metavar="AAAA-MM",
                        help="Mes bancario de prueba. Por defecto, hace dos meses.")
    parser.add_argument("--solo-clave", action="store_true",
                        help="Terminar al recibir el primer resultado verificable.")
    args = parser.parse_args(argv)
    try:
        periodo = datetime.strptime(args.periodo, "%Y-%m").date() if args.periodo else _periodo_reciente()
    except ValueError:
        parser.error("Usa un periodo válido en formato AAAA-MM.")
    _entorno_windows()
    try:
        cliente = CmfBancos(timeout=12)
    except CmfError as error:
        print(error)
        return 2
    return diagnostico(cliente, periodo, args.solo_clave)


if __name__ == "__main__":
    sys.exit(main())
