''' 
    guardias_app_2_1.py — Convertidor de guardias a iCal (Flask), versión 2.1 - Diciembre 2026.
    Basado en guardias_app.py v2.0 (subido desde PythonAnywhere, se conserva como base funcional).

    Cambios 2.01 respecto de la 2.0:
      * Turnos nocturnos que cruzan la medianoche (ej. 22:00-08:00): DTEND pasa al día
        siguiente (en la 2.0 quedaba DTEND < DTSTART, evento corrupto o negativo).
      * UID deterministas por fecha/hora: al re-importar el mismo ICS, los clientes
        de calendario detectan duplicados en vez de multiplicar eventos.
      * Escapado de caracteres especiales en SUMMARY (coma, punto y coma, barra invertida,
        saltos de línea) conforme a RFC 5545.
      * Horario de fallback configurable por constantes y advertencia en el log cuando una
        línea de guardia no trae horario (antes caía silenciosamente a 07:00-13:00).
      * Cálculo robusto del resumen: ignora también fragmentos horarios sueltos y "Libre".
      * app.run(debug=False): en producción (PythonAnywhere) el servidor WSGI manda;
        debug=True además expondría el debugger interactivo si se corriera local expuesto.

    Cambios 2.02 respecto de la 2.01 (correcciones cosméticas y de salida):
      * Interfaz: se reduce la caja de texto, se agregan enlaces de contacto
        (mail y WhatsApp con texto pre-cargado) y se adopta la paleta naranja de SEMM.
      * El archivo descargado se nombra según el mes de las guardias procesadas
        (guardias_YYYY_MM.ics), tomado de la fecha del primer evento generado, no del
        mes en curso. Si no se genera ningún evento, cae a "guardias.ics".

    Cambios 2.03 respecto de la 2.02 (corrección de zona horaria):
      * Se eliminan TZID y VTIMEZONE: los eventos ahora usan tiempo flotante
        (hora local sin declaración de zona). Algunos clientes aplicaban el offset
        UTC-3 de America/Montevideo dos veces y mostraban las guardias 3 horas
        desplazadas (ej. 07:00-13:00 se veía 10:00-16:00). Con tiempo flotante cada
        cliente muestra la hora exactamente como figura en el mail.

    Cambios 2.04 respecto de la 2.03 (modo descarga efímera):
      * El ICS ya no se descarga directo: se guarda temporalmente en el servidor con
        un nombre aleatorio y se muestra una página de éxito con el enlace de descarga
        y las instrucciones de importación (importar, NO suscribir).
      * Retención corta (10 minutos) con limpieza "perezosa" al generar cada nuevo ICS
        y al intentar servir un archivo vencido.
      * IMPORTANTE en PythonAnywhere: ajustar USUARIO_PA con el usuario real de la
        cuenta; la carpeta se crea sola al primer uso.

    Cambios 2.05 respecto de la 2.04 (modo B: suscripción webcal con retención extendida):
      * Retención extendida a RETENCION_DIAS días (45 por defecto): el archivo sobrevive
        lo suficiente para que una suscripción webcal funcione y se actualice.
      * La página de éxito ofrece DOS vías: botón de descarga directa del ICS (para
        importar una vez) y botón "Suscribirse (webcal)" que abre el cliente de
        calendario y crea la suscripción.
      * Se muestra la FECHA EXACTA de eliminación del archivo. Tras esa fecha la
        suscripción deja de actualizarse (los eventos ya importados quedan en el
        calendario).
      * Eliminación anticipada a pedido: mail a MAIL_ELIMINACION con el asunto
        ASUNTO_ELIMINACION.
      * La URL del webcal se construye con request.host, así funciona sin cambios en
        cualquier dominio donde se publique la app.

    Cambios 2.1 respecto de la 2.05 (ajustes estéticos y avisos):
      * Se alinea justificado en los mensajes de avisos.
      * Se aclara el tratamiento y persistencia de datos

    Ajuste dic 2026: enlaces a la política de privacidad (ruta /privacidad que sirve
    privacidad.html ubicado junto a este módulo) en el formulario, la página de éxito y el pie.

    Uso: pegar el texto del mail de guardias, descargar el ICS o suscribirse vía webcal.
    Autor original: George Aghazarian - aghazarian@pm.me
'''

from flask import Flask, request, send_file, render_template_string, abort
from datetime import datetime, time, timedelta
import io
import os
import re
import secrets
import time as time_mod

DIRECTORIO_APP = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_PRIVACIDAD = os.path.join(DIRECTORIO_APP, "privacidad.html")

app = Flask(__name__)

# ===================== CONFIGURACIÓN =====================
# AJUSTAR: usuario de PythonAnywhere (la carpeta se crea sola al primer uso)
USUARIO_PA = "aghazarian"
CARPETA_ICS = f"/home/{USUARIO_PA}/guardias_ics"
RETENCION_DIAS = 45         # días que sobrevive un archivo en el servidor
MAIL_ELIMINACION = "aghazarian@pm.me"
ASUNTO_ELIMINACION = "convertidor de guardias a calendario"
# =========================================================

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

def limpiar_efimeros():
    """Borra los .ics de la carpeta con más de RETENCION_DIAS días de antigüedad."""
    os.makedirs(CARPETA_ICS, exist_ok=True)
    limite = time_mod.time() - RETENCION_DIAS * 86400
    for nombre in os.listdir(CARPETA_ICS):
        if not nombre.endswith(".ics"):
            continue
        ruta = os.path.join(CARPETA_ICS, nombre)
        try:
            if os.path.getmtime(ruta) < limite:
                os.remove(ruta)
        except OSError:
            pass  # si el archivo acaba de ser borrado por otro proceso, no importa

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
        app.logger.warning("Guardias: %s", adv)

    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Guardias Calendar//2.1//",
           "CALSCALE:GREGORIAN", "X-WR-CALNAME:Guardias"]
    ics.extend(eventos)
    ics.append("END:VCALENDAR")
    return "\n".join(ics), mes_referencia

ESTILO_COMUN = """
    :root { --primary: #f08a00; --primary-hover: #d67a00; --bg-gradient: linear-gradient(135deg, #ffa726 0%, #f08a00 50%, #e07c00 100%); --card-bg: #ffffff; --text-main: #1f2937; --text-muted: #6b7280; --border-color: #e5e7eb; }
    body { font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: var(--bg-gradient); min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; margin: 0; padding: 20px; color: var(--text-main); }
    .container { background: var(--card-bg); padding: 40px; border-radius: 16px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15); width: 100%; max-width: 600px; box-sizing: border-box; }
    h2 { margin-top: 0; color: var(--primary); text-align: center; font-size: 1.8rem; margin-bottom: 10px; }
    p.subtitle { text-align: center; color: var(--text-muted); margin-bottom: 30px; font-size: 0.95rem; }
    p.subtitle a { color: var(--primary); text-decoration: none; font-weight: 600; }
    p.subtitle a:hover { text-decoration: underline; }
    .helper-text { color: var(--text-muted); font-size: 0.9rem; margin-bottom: 10px; line-height: 1.5; }
    .aviso { background: #fff7ed; border: 1px solid #fdba74; border-radius: 8px; padding: 14px; font-size: 0.9rem; line-height: 1.5; color: #7c2d12; margin-top: 25px; text-align: justify; }
    .btn { display:inline-block; color:white; padding:14px 28px; border-radius:8px; cursor:pointer; font-size:1.05rem; font-weight:600; margin:10px 6px 0 6px; text-decoration:none; }
    .footer { text-align: center; margin-top: 20px; color: rgba(255, 255, 255, 0.7); font-size: 0.75rem; width: 100%; }
"""
FORM_BODY = """
  <div class="container">
    <h2>Convertir Guardias a iCal</h2>
    <p class="subtitle">George Aghazarian - <a href="mailto:aghazarian@pm.me">aghazarian@pm.me</a> - <a href="https://wa.me/59899304140?text=Convertir%20guardias%20a%20calendario%0A" target="_blank" rel="noopener">099304140</a></p>
    <form method="post" enctype="multipart/form-data">
      <div style="margin-bottom: 20px;">
        <label for="texto" style="display:block;margin-bottom:8px;font-weight:600;">Pegar contenido del correo:</label>
        <p class="helper-text">Pegá el mensaje con las guardias y generaremos el archivo ICS.</p>
        <textarea name="texto" id="texto" rows="5" style="width:100%;padding:12px;border:1px solid var(--border-color);border-radius:8px;resize:vertical;font-family:inherit;font-size:0.95rem;box-sizing:border-box;"></textarea>
      </div>
      <button type="submit" style="width:100%;background-color:var(--primary);color:white;padding:14px;border:none;border-radius:8px;cursor:pointer;font-size:1.1rem;font-weight:600;margin-top:20px;">Generar calendario ICS  ➡️📅</button>
    </form>
    <div class="aviso">
      🔒 <strong>Privacidad y retención:</strong> el archivo generado es anonimizado 
      (solo se registran bases y horarios sin datos personales), se guarda en el
      servidor durante {{ retencion }} y luego se elimina automáticamente. No se retiene
      información más allá de ese plazo. Si querés que se elimine antes, escribí a
      <a href="mailto:{{ mail_del }}?subject={{ asunto_del_encoded }}">{{ mail_del }}</a>
      con el asunto «{{ asunto_del }}». Este servicio NO USA cookies de ningún tipo.
      Tampoco existe telemetría ni estadística de ninguna clase aquí. El texto que se pega
      en la caja de texto arriba se procesa y se descarta inmediatamente. Los detalles
      completos están en la <a href="/privacidad">política de privacidad</a>.<br><br>
      😄 <strong>Aviso:</strong> Si pegás algo diferente al contenido del mail de guardias no tengo ni
      idea qué puede salir.
    </div>
  </div>
"""

EXITO_BODY = """
  <div class="container">
    <h2>✅ Calendario generado</h2>
    <p class="subtitle">Guardias correspondientes a {{ nombre }}</p>
    <p style="text-align:center;line-height:1.6;">
      Elegí cómo agregarlo a tu calendario:
    </p>
    <p style="text-align:center;">
      <a class="btn" style="background-color:var(--primary);" href="/d/{{ token }}/{{ filename }}">⬇️ Descargar archivo ICS (importar)</a>
      <a class="btn" style="background-color:var(--primary-hover);" href="{{ webcal_url }}">📅 Suscribirse (webcal)</a>
    </p>
    <div class="aviso">
      ⬇️ <strong>Opción 1 — Descargar e importar (una sola vez):</strong> descargá el
      archivo y abrilo: en iPhone/Samsung tocá el archivo descargado y elegí
      «Agregar todo» / «Importar al calendario»; en Proton Calendar web usá
      «Ajustes → Importar». Los eventos quedan copiados y no dependen del servidor.<br><br>
      📅 <strong>Opción 2 — Suscribirse (webcal):</strong> tu calendario se sincroniza
      con este archivo y se actualiza solo. El archivo vive en el servidor hasta el
      <strong>{{ expira_el }}</strong>; después de esa fecha la suscripción deja de
      actualizarse (los eventos ya importados <em>quedan</em> en tu calendario).<br><br>
      🗑️ <strong>Eliminación:</strong> el archivo se elimina del servidor el día 
      <strong>{{ expira_el }}</strong>. Si querés que se elimine antes, enviá un mail a
      <a href="mailto:{{ mail_del }}?subject={{ asunto_del_encoded }}">{{ mail_del }}</a>
      con el asunto «{{ asunto_del }}». Ningún archivo generado contiene más información que
      bases y horarios. Si querés ver el código que procesa estos datos me
      lo podés solicitar al mismo mail.<br><br>
      🔒 Los detalles completos están en la <a href="/privacidad">política de privacidad</a>.
    </div>
    <p style="text-align:center;margin-top:25px;"><a href="/">↩️ Convertir otro correo</a></p>
  </div>
"""

CADUCADO_BODY = """
  <div class="container">
    <h2>⌛ Enlace caducado</h2>
    <p style="text-align:center;line-height:1.6;">
      Este archivo ya fue eliminado del servidor (se conservan {{ retencion }}
      por privacidad).<br><br>
      Volvé a generar tu calendario desde el correo mensual de guardias.
    </p>
    <p style="text-align:center;"><a href="/">↩️ Volver al convertidor</a></p>
  </div>
"""

def render_pagina(body_dict):
    cuerpo = body_dict.pop("body")
    html = """<!doctype html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Convertidor de Guardias a iCal</title>
  <style>""" + ESTILO_COMUN + """</style>
</head>
<body>
""" + cuerpo + """
  <div class="footer">
    Versión 2.1 • Diciembre 2026 • <a href="/privacidad" style="color:inherit;">Política de privacidad</a>
  </div>
</body>
</html>"""
    return render_template_string(html, **body_dict)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        contenido = request.form.get("texto", "")
        if not contenido.strip():
            abort(400, "No se recibió ningún texto.")

        limpiar_efimeros()

        ics_str, mes_referencia = procesar_texto_guardias(contenido)

        if mes_referencia:
            nombre_mes = mes_referencia.strftime("%Y_%m")
        else:
            nombre_mes = "guardias"

        token = secrets.token_urlsafe(8)
        filename = f"guardias_{nombre_mes}.ics"
        ruta = os.path.join(CARPETA_ICS, f"{token}.ics")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(ics_str)

        expira_el = (datetime.now() + timedelta(days=RETENCION_DIAS)).strftime("%d/%m/%Y")
        webcal_url = f"webcal://{request.host}/d/{token}/{filename}"

        return render_pagina({
            "body": EXITO_BODY,
            "token": token,
            "filename": filename,
            "nombre": nombre_mes.replace("_", " / "),
            "expira_el": expira_el,
            "webcal_url": webcal_url,
            "mail_del": MAIL_ELIMINACION,
            "asunto_del": ASUNTO_ELIMINACION,
            "asunto_del_encoded": request.args.get("x", ASUNTO_ELIMINACION.replace(" ", "%20")),
        })
    return render_pagina({
        "body": FORM_BODY,
        "retencion": f"{RETENCION_DIAS} días",
        "mail_del": MAIL_ELIMINACION,
        "asunto_del": ASUNTO_ELIMINACION,
        "asunto_del_encoded": ASUNTO_ELIMINACION.replace(" ", "%20"),
    })

@app.route("/d/<token>/<path:filename>")
def descargar(token, filename):
    # Solo aceptamos tokens alfanuméricos con guiones (formato token_urlsafe)
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,32}", token):
        abort(400, "Enlace inválido.")
    ruta = os.path.join(CARPETA_ICS, f"{token}.ics")
    if not os.path.isfile(ruta):
        return render_pagina({"body": CADUCADO_BODY, "retencion": f"{RETENCION_DIAS} días"}), 410
    # Expiración también al momento de servir (por si no hubo generaciones nuevas)
    if os.path.getmtime(ruta) < time_mod.time() - RETENCION_DIAS * 86400:
        try:
            os.remove(ruta)
        except OSError:
            pass
        return render_pagina({"body": CADUCADO_BODY, "retencion": f"{RETENCION_DIAS} días"}), 410
    return send_file(
        io.BytesIO(open(ruta, "rb").read()),
        mimetype="text/calendar",
        as_attachment=True,
        download_name=filename,
    )

@app.route("/privacidad")
def privacidad():
    # Sirve privacidad.html ubicado junto a este módulo (mismo directorio)
    if not os.path.isfile(ARCHIVO_PRIVACIDAD):
        abort(404, "No se encontró el archivo de política de privacidad.")
    return send_file(ARCHIVO_PRIVACIDAD, mimetype="text/html")

if __name__ == "__main__":
    # Solo para pruebas locales; en PythonAnywhere sirve el WSGI, no esto.
    app.run(debug=False)
