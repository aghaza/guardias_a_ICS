'''
    guardias_backend.py — Motor de conversión de guardias a iCal, extraído de
    guardias_app_2_05.py v2.05 sin Flask ni HTML, para mostrar el procesamiento.

    Pipeline: texto pegado del mail -> parseo línea a línea -> eventos VEVENT ->
    calendario VCALENDAR -> archivo .ics.

    Reglas de parseo:
      * Se ignoran líneas vacías, el encabezado (Nro.Func / "Dia - Fecha" /
        "Cantidad de ...") y el pie del mail (no tienen fecha dd/mm/YYYY válida).
      * Cada línea útil se parte por " - ": la primera parte debe contener una
        fecha dd/mm/YYYY (acepta comas o tabulaciones entre día y fecha).
      * Si dice "libre": evento de todo el día ("Libre Adicional" si dice
        "adicional", sino "Libre").
      * Si trae horario HH:MM-HH:MM: evento con esos horarios; si la hora de fin
        es menor o igual a la de inicio, el turno cruza la medianoche y termina
        al día siguiente.
      * Si no trae horario: fallback 07:00-13:00 y advertencia.
      * El SUMMARY es el primer fragmento que no parece horario ni "libre"
        (la base: Prado, Libertad, etc.).
      * UID deterministas por fecha/hora + contador.
      * Tiempo flotante: sin TZID ni sufijo Z.

    Uso:
        python guardias_backend.py guardias.txt   # lee el mail desde un archivo
        python guardias_backend.py                # o pegar el texto y Enter en
                                                  # una línea vacía para terminar
'''

from datetime import datetime, time, timedelta
import sys
import re

# Fallback si una guardia no trae horario explícito (igual criterio que la 2.0)
FALLBACK_HORA_INICIO = time(7, 0)
FALLBACK_HORA_FIN = time(13, 0)

def escapar_ics(texto):
    """Escapa caracteres especiales de TEXT según RFC 5545."""
    return (texto.replace("\\", "\\\\")
                 .replace(";", "\\;")
                 .replace(",", "\\,")
                 .replace("\n", "\\n"))

def crear_evento_ics(uid, summary, dtstart, dtend=None, all_day=False):
    lines = ["BEGIN:VEVENT", f"UID:{uid}", f"SUMMARY:{escapar_ics(summary)}"]
    if all_day:
        dtstart_str = dtstart.strftime("%Y%m%d")
        dtend_str = dtend.strftime("%Y%m%d") if dtend else (dtstart + timedelta(days=1)).strftime("%Y%m%d")
        lines.append(f"DTSTART;VALUE=DATE:{dtstart_str}")
        lines.append(f"DTEND;VALUE=DATE:{dtend_str}")
    else:
        # Tiempo flotante: sin TZID ni sufijo Z, cada cliente lo muestra en hora local
        dtstart_str = dtstart.strftime("%Y%m%dT%H%M%S")
        dtend_str = dtend.strftime("%Y%m%dT%H%M%S") if dtend else ""
        lines.append(f"DTSTART:{dtstart_str}")
        if dtend_str:
            lines.append(f"DTEND:{dtend_str}")
    lines.append("END:VEVENT")
    return "\n".join(lines)

def extraer_fecha(dia_fecha):
    """Devuelve la fecha (datetime.date) del token dd/mm/YYYY, o None."""
    for token in dia_fecha.replace(",", " ").split():
        if "/" in token:
            try:
                return datetime.strptime(token, "%d/%m/%Y").date()
            except ValueError:
                continue
    return None

def extraer_resumen(partes):
    """Toma el primer fragmento que parezca nombre de base (sin horarios ni 'libre')."""
    for p in partes[1:]:
        p_clean = p.strip()
        if not p_clean:
            continue
        if re.search(r"\d{2}:\d{2}", p_clean):
            continue  # fragmento de turno/horario
        if "libre" in p_clean.lower():
            continue
        return p_clean
    return "Guardia"

def procesar_texto_guardias(texto):
    lineas = texto.splitlines()
    eventos = []
    uid_contador = 1
    advertencias = []
    mes_referencia = None  # fecha del primer evento generado

    for nro_linea, linea in enumerate(lineas, start=1):
        linea = linea.strip()
        if not linea or "Nro.Func" in linea or "Dia - Fecha" in linea or "Cantidad de" in linea:
            continue

        partes = linea.split(" - ")
        if len(partes) < 2:
            continue

        fecha = extraer_fecha(partes[0])
        if not fecha:
            continue

        if mes_referencia is None:
            mes_referencia = fecha

        resto = " - ".join(partes[1:]).lower()

        # Casos de días Libres (Todo el día)
        if "libre" in resto:
            summary = "Libre Adicional" if "adicional" in resto else "Libre"
            dtstart = fecha
            dtend = fecha + timedelta(days=1)
            eventos.append(crear_evento_ics(f"guardia-libre-{fecha.isoformat()}", summary, dtstart, dtend, True))
            continue

        # Extraer horario dinámicamente (Busca patrón 00:00-00:00)
        horario_match = re.search(r"(\d{2}:\d{2})-(\d{2}:\d{2})", resto)
        if horario_match:
            h_start = datetime.strptime(horario_match.group(1), "%H:%M").time()
            h_end = datetime.strptime(horario_match.group(2), "%H:%M").time()
            dtstart = datetime.combine(fecha, h_start)
            dtend = datetime.combine(fecha, h_end)
            if h_end <= h_start:
                # Turno nocturno que cruza la medianoche: termina al día siguiente
                dtend += timedelta(days=1)
        else:
            dtstart = datetime.combine(fecha, FALLBACK_HORA_INICIO)
            dtend = datetime.combine(fecha, FALLBACK_HORA_FIN)
            advertencias.append(
                f"Línea {nro_linea} ({fecha.strftime('%d/%m/%Y')}): sin horario explícito, "
                f"se usó el fallback {FALLBACK_HORA_INICIO.strftime('%H:%M')}-{FALLBACK_HORA_FIN.strftime('%H:%M')}"
            )

        base = extraer_resumen(partes)
        uid = f"guardia-{dtstart.strftime('%Y%m%dT%H%M%S')}-{uid_contador}"
        eventos.append(crear_evento_ics(uid, base, dtstart, dtend, False))
        uid_contador += 1

    for adv in advertencias:
        print(f"ADVERTENCIA: {adv}", file=sys.stderr)

    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Guardias Calendar//2.05//",
           "CALSCALE:GREGORIAN", "X-WR-CALNAME:Guardias"]
    ics.extend(eventos)
    ics.append("END:VCALENDAR")
    return "\n".join(ics), mes_referencia

if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            texto = f.read()
    else:
        print("Pegá el texto del mail y terminá con una línea vacía:")
        texto = ""
        while True:
            try:
                linea = input()
            except EOFError:
                break
            if linea.strip() == "" and texto:
                break
            texto += linea + "\n"

    ics_str, mes_referencia = procesar_texto_guardias(texto)

    if mes_referencia:
        nombre_salida = f"guardias_{mes_referencia.strftime('%Y_%m')}.ics"
    else:
        nombre_salida = "guardias.ics"

    with open(nombre_salida, "w", encoding="utf-8") as f:
        f.write(ics_str)

    print(f"Generado {nombre_salida}: {ics_str.count('BEGIN:VEVENT')} eventos.")