'''
    guardias_app_2_01.py — Convertidor de guardias a iCal (Flask), versión 2.01 - Noviembre 2026.
    Basado en guardias_app.py v2.0 (subido desde PythonAnywhere, se conserva como base funcional).

    Cambios 2.01 respecto de la 2.0:
      * Turnos nocturnos que cruzan la medianoche (ej. 22:00-08:00): DTEND pasa al día
        siguiente (en la 2.0 quedaba DTEND < DTSTART, evento corrupto o negativo).
      * UID deterministas por fecha/hora: al re-importar el mismo ICS, los clientes
        de calendario detectan duplicados en vez de multiplicar eventos.
      * Escapado de caracteres especiales en SUMMARY (coma, punto y coma, barra invertida,
        saltos de línea) conforme a RFC 5545.
      * Componente VTIMEZONE para America/Montevideo: algunos clientes (Outlook, GTK Evolution)
        ignoran TZID desconocidos sin definición explícita.
      * Horario de fallback configurable por constantes y advertencia en el log cuando una
        línea de guardia no trae horario (antes caía silenciosamente a 07:00-13:00).
      * Cálculo robusto del resumen: ignora también fragmentos horarios sueltos y "Libre".
      * app.run(debug=False): en producción (PythonAnywhere) el servidor WSGI manda;
        debug=True además expondría el debugger interactivo si se corriera local expuesto.

    Uso: mismo contrato que la 2.0 — pegar el texto del mail de guardias y descargar guardias.ics.
    Autor original: George Aghazarian - aghazarian@pm.me
'''

from flask import Flask, request, send_file, render_template_string, abort
from datetime import datetime, time, timedelta
import io
import re

app = Flask(__name__)

# Fallback si una guardia no trae horario explícito (igual criterio que la 2.0)
FALLBACK_HORA_INICIO = time(7, 0)
FALLBACK_HORA_FIN = time(13, 0)

TZID = "America/Montevideo"

VTIMEZONE = "\n".join([
    "BEGIN:VTIMEZONE",
    f"TZID:{TZID}",
    "BEGIN:STANDARD",
    "DTSTART:19700101T000000",
    "TZOFFSETFROM:-0300",
    "TZOFFSETTO:-0300",
    "TZNAME:UYT",
    "END:STANDARD",
    "END:VTIMEZONE",
])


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
        dtstart_str = dtstart.strftime("%Y%m%dT%H%M%S")
        dtend_str = dtend.strftime("%Y%m%dT%H%M%S") if dtend else ""
        lines.append(f"DTSTART;TZID={TZID}:{dtstart_str}")
        if dtend_str:
            lines.append(f"DTEND;TZID={TZID}:{dtend_str}")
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
        app.logger.warning("Guardias: %s", adv)

    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Guardias Calendar//2.01//",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH", VTIMEZONE]
    ics.extend(eventos)
    ics.append("END:VCALENDAR")
    return "\n".join(ics)


HTML_FORM = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Convertidor de Guardias a iCal</title>
  <style>
    :root { --primary: #6366f1; --primary-hover: #4f46e5; --bg-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%); --card-bg: #ffffff; --text-main: #1f2937; --text-muted: #6b7280; --border-color: #e5e7eb; }
    body { font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: var(--bg-gradient); min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; margin: 0; padding: 20px; color: var(--text-main); }
    .container { background: var(--card-bg); padding: 40px; border-radius: 16px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15); width: 100%; max-width: 600px; }
    h2 { margin-top: 0; color: var(--primary); text-align: center; font-size: 1.8rem; margin-bottom: 10px; }
    p.subtitle { text-align: center; color: var(--text-muted); margin-bottom: 30px; font-size: 0.95rem; }
    label { display: block; margin-bottom: 8px; font-weight: 600; color: var(--text-main); }
    textarea { width: 100%; padding: 12px; border: 1px solid var(--border-color); border-radius: 8px; resize: vertical; font-family: inherit; font-size: 0.95rem; box-sizing: border-box; }
    button { width: 100%; background-color: var(--primary); color: white; padding: 14px; border: none; border-radius: 8px; cursor: pointer; font-size: 1.1rem; font-weight: 600; margin-top: 20px; transition: background-color 0.2s; }
    button:hover { background-color: var(--primary-hover); }
    .helper-text { color: var(--text-muted); font-size: 0.9rem; margin-bottom: 10px; line-height: 1.5; }
    .footer { text-align: center; margin-top: 20px; color: rgba(255, 255, 255, 0.7); font-size: 0.75rem; width: 100%; }
  </style>
</head>
<body>
  <div class="container">
    <h2>📅 Convertir Guardias a iCal</h2>
    <p class="subtitle">Copiá y pegá acá las guardias recibidas por mail.</p>
    <form method="post" enctype="multipart/form-data">
      <div style="margin-bottom: 20px;">
        <label for="texto">Pegar contenido del correo:</label>
        <p class="helper-text">Pegá el mensaje con las guardias y generaremos el archivo ICS.</p>
        <textarea name="texto" id="texto" rows="10"></textarea>
      </div>
      <button type="submit">✨ Generar guardias.ics</button>
    </form>
  </div>
  <div class="footer">
    Versión 2.01 • Noviembre 2026
  </div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        contenido = request.form.get("texto", "")
        if not contenido.strip():
            abort(400, "No se recibió ningún texto.")

        ics_str = procesar_texto_guardias(contenido)
        return send_file(
            io.BytesIO(ics_str.encode("utf-8")),
            mimetype="text/calendar",
            as_attachment=True,
            download_name="guardias.ics",
        )
    return render_template_string(HTML_FORM)


if __name__ == "__main__":
    # Solo para pruebas locales; en PythonAnywhere sirve el WSGI, no esto.
    app.run(debug=False)
