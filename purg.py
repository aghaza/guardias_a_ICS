#!/usr/bin/env python3
'''
    purg.py — Mantenimiento del servidor de guardias.
    Purga los .ics de CARPETA_ICS con más de RETENCION_DIAS (45) días de antigüedad,
    para cumplir con la política de privacidad cuando el servicio no se usa.

    Ubicación: misma carpeta que guardias_app_2_1.py (no depende de él).
    Uso:  python3 purg.py            (borra de verdad)
          python3 purg.py --dry-run  (muestra qué borraría, sin tocar nada)

    Cada pasada agrega una línea al final de LOG_PATH con fecha, modo, cantidad
    de archivos afectados y errores. Si el log no crece, la tarea no está corriendo.

    Mantener USUARIO_PA, CARPETA_ICS y RETENCION_DIAS alineados con guardias_app_2_1.py.
'''

import os
import re
import sys
import time as time_mod

USUARIO_PA = "aghazarian"
CARPETA_ICS = f"/home/{USUARIO_PA}/guardias_ics"
RETENCION_DIAS = 45

# Log fuera de CARPETA_ICS (esa carpeta debe contener solo los .ics generados)
LOG_PATH = f"/home/{USUARIO_PA}/guardias_purg.log"
LOG_MAX_BYTES = 1_000_000  # al superarlo se rota a LOG_PATH.1

# Nombres que genera la app: token_urlsafe(8) + ".ics"
PATRON_ICS = re.compile(r"^[A-Za-z0-9_-]{8,32}\.ics$")

def _rotar_log():
    """Si el log superó el tamaño máximo, lo pasa a .1 (pisando el anterior)."""
    try:
        if os.path.getsize(LOG_PATH) > LOG_MAX_BYTES:
            os.replace(LOG_PATH, LOG_PATH + ".1")
    except OSError:
        pass  # log inexistente o sin permisos: se resuelve al intentar escribir

def _log(mensaje, error=False):
    """Imprime y agrega la línea con timestamp al log."""
    linea = f"{time_mod.strftime('%Y-%m-%d %H:%M:%S')} {mensaje}"
    print(linea, file=sys.stderr if error else sys.stdout)
    _rotar_log()
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except OSError as e:
        print(f"[purg] no se pudo escribir el log {LOG_PATH}: {e}", file=sys.stderr)

def purgar(dry_run=False):
    """Borra los .ics con más de RETENCION_DIAS días. Devuelve (afectados, errores)."""
    afectados = 0
    errores = 0

    if not os.path.isdir(CARPETA_ICS):
        _log(f"[purg] la carpeta no existe: {CARPETA_ICS} — nada que purgar", error=True)
        return 0, 0

    limite = time_mod.time() - RETENCION_DIAS * 86400

    try:
        nombres = os.listdir(CARPETA_ICS)
    except OSError as e:
        _log(f"[purg] no se pudo listar {CARPETA_ICS}: {e}", error=True)
        return 0, 1

    for nombre in nombres:
        if not PATRON_ICS.match(nombre):
            continue
        ruta = os.path.join(CARPETA_ICS, nombre)
        try:
            if not os.path.isfile(ruta) or os.path.islink(ruta):
                continue
            mtime = os.path.getmtime(ruta)
            if mtime >= limite:
                continue
            if dry_run:
                _log(f"[purg] (dry-run) se borraría: {nombre}")
            else:
                os.remove(ruta)
                _log(f"[purg] borrado: {nombre}")
            afectados += 1
        except FileNotFoundError:
            # La webapp ya lo eliminó (p. ej. acceso a un enlace vencido): no es error
            continue
        except OSError as e:
            _log(f"[purg] no se pudo procesar {nombre}: {e}", error=True)
            errores += 1

    return afectados, errores

def main():
    dry_run = "--dry-run" in sys.argv[1:]
    afectados, errores = purgar(dry_run=dry_run)
    modo = "DRY-RUN" if dry_run else "REAL"
    etiqueta = "candidatos" if dry_run else "borrados"
    _log(
        f"[purg] fin modo={modo} retencion={RETENCION_DIAS}d "
        f"{etiqueta}={afectados} errores={errores}",
        error=errores > 0,
    )
    return 1 if errores else 0

if __name__ == "__main__":
    sys.exit(main())