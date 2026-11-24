from flask import Flask, request, send_file, render_template_string, abort
from datetime import datetime, time, timedelta
import io
import re

app = Flask(__name__)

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

def procesar_texto_guardias(texto):
    lineas = texto.splitlines()
    eventos = []
    uid_contador = 1

    for linea in lineas:
        linea = linea.strip()
        if not linea or "Nro.Func" in linea or "Dia - Fecha" in linea or "Cantidad de" in linea:
            continue

        partes = linea.split(" - ")
        if len(partes) < 2:
            continue

        # Extraer fecha (maneja "Martes 3/11/2026" o "Viernes,2/10/2026")
        dia_fecha = partes[0].replace(",", " ").strip()
        fecha = None
        for token in dia_fecha.split():
            if "/" in token:
                try:
                    fecha = datetime.strptime(token, "%d/%m/%Y").date()
                    break
                except ValueError:
                    continue

        if not fecha:
            continue

        resto = " - ".join(partes[1:]).lower()

        # Casos de días Libres (Todo el día)
        if "libre" in resto:
            summary = "Libre Adicional" if "adicional" in resto else "Libre"
            dtstart = fecha
            dtend = fecha + timedelta(days=1)
            eventos.append(crear_evento_ics(f"guardia-{uid_contador}", summary, dtstart, dtend, True))
            uid_contador += 1
            continue

        # Extraer horario dinámicamente (Busca patrón 00:00-00:00)
        horario_match = re.search(r"(\d{2}:\d{2})-(\d{2}:\d{2})", resto)
        if horario_match:
            hora_inicio_str = horario_match.group(1)
            hora_fin_str = horario_match.group(2)

            h_start = datetime.strptime(hora_inicio_str, "%H:%M").time()
            h_end = datetime.strptime(hora_fin_str, "%H:%M").time()

            dtstart = datetime.combine(fecha, h_start)
            dtend = datetime.combine(fecha, h_end)
        else:
            # Fallback si no encuentra horario pero es guardia
            dtstart = datetime.combine(fecha, time(7, 0))
            dtend = datetime.combine(fecha, time(13, 0))

        # Extraer Base (Resumen)
        base = "Guardia"
        for p in partes[1:]:
            p_clean = p.strip()
            if ":" in p_clean and "-" in p_clean: continue # saltar turno
            if p_clean and "libre" not in p_clean.lower():
                base = p_clean
                break

        eventos.append(crear_evento_ics(f"guardia-{uid_contador}", base, dtstart, dtend, False))
        uid_contador += 1

    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Guardias Calendar//mxm.dk//", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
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
    Versión 2.0 • Noviembre 2026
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
    app.run(debug=True)
