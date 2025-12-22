'''
Implementación con FLASK para correr online.
Probado en https://www.pythonanywhere.com/ satisfactoriamente.
En el formulario web se puede pegar el contenido del mensaje de correo
o bien subir un archivo llamado <guardias.txt> y se devuelve <guardias.ics>
'''



# guardias_app.py
from flask import Flask, request, send_file, render_template_string, abort
from datetime import datetime, time, timedelta
import io

app = Flask(__name__)

# ----------------------------------------------------------------------
# 1️⃣  Función que genera los eventos (copia del código original)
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
# 2️⃣  Procesar el texto y devolver el contenido .ics como string
# ----------------------------------------------------------------------
def procesar_texto_guardias(texto):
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

    # ---- armar calendario completo -----------------------------------------
    ics = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Guardias Calendar//mxm.dk//",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    ics.extend(eventos)
    ics.append("END:VCALENDAR")
    return "\n".join(ics)


# ----------------------------------------------------------------------
# 3️⃣  Ruta principal: muestra el formulario y procesa la petición
# ----------------------------------------------------------------------
HTML_FORM = """
<!doctype html>
<title>Convertir guardias → iCal</title>
<h2>Convertir guardias a archivo .ics</h2>
<form method="post" enctype="multipart/form-data">
  <p>
    <label>Subir archivo <code>guardias.txt</code>:</label><br>
    <input type="file" name="archivo">
  </p>
  <p>— o —</p>
  <p>
    <label>Pegar el contenido del correo:</label><br>
    <textarea name="texto" rows="12" cols="80"
              placeholder="Pega aquí el cuerpo del mensaje"></textarea>
  </p>
  <p><button type="submit">Generar guardias.ics</button></p>
</form>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # 1️⃣  Prioridad al archivo subido
        archivo = request.files.get("archivo")
        if archivo and archivo.filename:
            contenido = archivo.read().decode("utf-8")
        else:
            # 2️⃣  Si no hay archivo, usar el textarea
            contenido = request.form.get("texto", "")
        if not contenido.strip():
            abort(400, "No se recibió ningún texto ni archivo.")

        ics_str = procesar_texto_guardias(contenido)

        # Enviar como descarga
        return send_file(
            io.BytesIO(ics_str.encode("utf-8")),
            mimetype="text/calendar",
            as_attachment=True,
            download_name="guardias.ics",
        )
    # GET → mostrar formulario
    return render_template_string(HTML_FORM)


# ----------------------------------------------------------------------
# 4️⃣  Ejecutar (en PythonAnywhere usar `gunicorn guardias_app:app`)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
