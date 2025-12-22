'''
Solicita al usuario que pegue el cuerpo del mail recibido desde guardias
y devuelve <guardias.ics> calendario iCal con todos los eventos: guardias, libres y adicionales.

Este código es la adaptación para que el usuario pegue el texto con las guardias en lugar
de requerir de el archivo fuente <guardias.txt>.

Optimizado para ejecutarse desde la web.
'''

import sys
from datetime import datetime, time, timedelta
from os import system, path

# ----------------------------------------------------------------------
# 1️⃣  Limpieza de pantalla (mantener comportamiento original)
# ----------------------------------------------------------------------
if system('clear') != 0:
    system('cls')

# ----------------------------------------------------------------------
# 2️⃣  Función para crear un evento iCal (sin cambios)
# ----------------------------------------------------------------------
def crear_evento_ics(uid, summary, dtstart, dtend=None, all_day=False):
    lines = ["BEGIN:VEVENT", f"UID:{uid}", f"SUMMARY:{summary}"]
    if all_day:
        dtstart_str = dtstart.strftime("%Y%m%d")
        dtend_str = dtend.strftime("%Y%m%d") if dtend else (dtstart + timedelta(days=1)).strftime("%Y%m%d")
        lines.append(f"DTSTART;VALUE=DATE:{dtstart_str}")
        lines.append(f"DTEND;VALUE=DATE:{dtend_str}")
    else:
        dtstart_str = dtstart.strftime("%Y%m%dT%H%M%S")
        dtend_str = dtend.strftime("%Y%m%dT%H%M%S") if dtend else ""
        lines.append(f"DTSTART;TZID=America/Montevideo:{dtstart_str}")
        if dtend_str:
            lines.append(f"DTEND;TZID=America/Montevideo:{dtend_str}")
    lines.append("END:VEVENT")
    return "\n".join(lines)

# ----------------------------------------------------------------------
# 3️⃣  Procesar el texto recibido del usuario
# ----------------------------------------------------------------------
def procesar_texto_guardias(texto, ruta_ics):
    lineas = texto.splitlines()
    eventos = []
    uid_contador = 1

    for linea in lineas:
        linea = linea.strip()
        if not linea:
            continue

        partes = linea.split(" - ")
        if len(partes) < 2:
            continue

        # ---- extraer fecha ------------------------------------------------
        dia_fecha = partes[0].replace("\t", " ").replace(",", " ").strip()
        fecha_str = None
        for token in dia_fecha.split():
            if len(token) == 10 and token[2] == '/' and token[5] == '/':
                fecha_str = token
                break
        if not fecha_str:
            continue
        try:
            fecha = datetime.strptime(fecha_str, "%d/%m/%Y").date()
        except ValueError:
            continue

        # ---- tipo de evento -----------------------------------------------
        resto = " - ".join(partes[1:]).lower()

        if "libre adicional" in resto:
            summary = "Libre Adicional"
            dtstart = fecha
            dtend = fecha + timedelta(days=1)
            eventos.append(crear_evento_ics(f"guardia-{uid_contador}", summary, dtstart, dtend, True))
            uid_contador += 1
            continue

        if "libre" in resto:
            summary = "Libre"
            dtstart = fecha
            dtend = fecha + timedelta(days=1)
            eventos.append(crear_evento_ics(f"guardia-{uid_contador}", summary, dtstart, dtend, True))
            uid_contador += 1
            continue

        # ---- guardia (buscar base) -----------------------------------------
        base = None
        for p in partes[1:]:
            p_clean = p.strip()
            if ":" in p_clean and "-" in p_clean:
                continue
            if p_clean and " " not in p_clean:
                base = p_clean
                break
        if not base:
            continue

        summary = base
        dtstart = datetime.combine(fecha, time(7, 0))
        dtend = datetime.combine(fecha, time(13, 0))
        eventos.append(crear_evento_ics(f"guardia-{uid_contador}", summary, dtstart, dtend, False))
        uid_contador += 1

    # ---- construir .ics --------------------------------------------------
    ics_content = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Guardias Calendar//mxm.dk//",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    ics_content.extend(eventos)
    ics_content.append("END:VCALENDAR")

    with open(ruta_ics, "w", encoding="utf-8") as f:
        f.write("\n".join(ics_content))

# ----------------------------------------------------------------------
# 4️⃣  Programa principal
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print(
        "Pegá a continuación el cuerpo del correo con las guardias del mes.\n"
        "Cuando termines, pulsa Ctrl+D (Linux/macOS) o Ctrl+Z + Enter (Windows).\n"
    )
    # Lectura completa de stdin
    texto_guardias = sys.stdin.read()

    if not texto_guardias.strip():
        print("No se recibió ningún texto. Abortando.")
        sys.exit(1)

    procesar_texto_guardias(texto_guardias, "guardias.ics")
    print("Archivo 'guardias.ics' creado correctamente.")
