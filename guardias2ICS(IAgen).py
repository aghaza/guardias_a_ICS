'''
Recibe <guardias.txt> cuyo contenido es el cuerpo del mail recibido desde guardias
y devuelve <guardias.ics> calendario iCal con todos los eventos: guardias, libres y adicionales.

Generado 100% con IA Aria de Navegador Opera para Android el día 22 de diciembre de 2025.
Instrucciones dadas por George Aghazarian - aghazarian@pm.me

Última revisión: 22/12/2025 - 14:30
'''

from datetime import datetime, time, timedelta
from os import system, path

if system('clear') != 0: system('cls')
if not path.exists('guardias.txt'):
	print('''
Este programa requiere del archivo <guardias.txt> cuyo contenido debe ser
el cuerpo del correo recibido con las guardias del mes.

Puede generar <guardias.txt> creando un archivo de texto plano y pegando
en su contenido el cuerpo del mensaje de correo.

Saliendo...

''')
	exit()
	
def crear_evento_ics(uid, summary, dtstart, dtend=None, all_day=False):
    """
    Crea un string con un evento iCal.
    - uid: identificador único del evento
    - summary: título del evento
    - dtstart: datetime o date de inicio
    - dtend: datetime o date de fin (exclusivo)
    - all_day: si es evento de día completo (date sin hora)
    """
    lines = []
    lines.append("BEGIN:VEVENT")
    lines.append(f"UID:{uid}")
    lines.append(f"SUMMARY:{summary}")

    if all_day:
        # Evento de día completo: formato YYYYMMDD sin hora
        dtstart_str = dtstart.strftime("%Y%m%d")
        # dtend para evento all-day es el día siguiente (exclusivo)
        dtend_str = dtend.strftime("%Y%m%d") if dtend else (dtstart + timedelta(days=1)).strftime("%Y%m%d")
        lines.append(f"DTSTART;VALUE=DATE:{dtstart_str}")
        lines.append(f"DTEND;VALUE=DATE:{dtend_str}")
    else:
        # Evento con hora: formato UTC en YYYYMMDDTHHMMSSZ
        # Asumimos horario local sin zona, se puede ajustar si se quiere UTC
        dtstart_str = dtstart.strftime("%Y%m%dT%H%M%S")
        dtend_str = dtend.strftime("%Y%m%dT%H%M%S") if dtend else ""
        lines.append(f"DTSTART;TZID=America/Montevideo:{dtstart_str}")
        if dtend_str:
            lines.append(f"DTEND;TZID=America/Montevideo:{dtend_str}")

    lines.append("END:VEVENT")
    return "\n".join(lines)

def procesar_guardias_txt_sin_libreria(ruta_txt, ruta_ics):
    with open(ruta_txt, 'r', encoding='utf-8') as f:
        lineas = f.readlines()

    eventos = []
    uid_contador = 1

    for linea in lineas:
        linea = linea.strip()
        if not linea:
            continue

        # Intentar extraer fecha y base o Libre
        # Formatos posibles:
        # "Lunes,01/12/2025 - Libre"
        # "Martes\t02/12/2025 - 07:00-13:00 - Prado           - Pr2 [60]"
        # Separar por " - "
        partes = linea.split(" - ")
        if len(partes) < 2:
            continue  # línea no válida para evento

        # Extraer fecha del primer campo (que puede tener día y fecha)
        dia_fecha = partes[0].replace("\t", " ").replace(",", " ").strip()
        # Buscar fecha dd/mm/yyyy en dia_fecha
        fecha_str = None
        for token in dia_fecha.split():
            if len(token) == 10 and token[2] == '/' and token[5] == '/':
                fecha_str = token
                break
        if not fecha_str:
            continue  # no hay fecha válida

        try:
            fecha = datetime.strptime(fecha_str, "%d/%m/%Y").date()
        except:
            continue

        # Ahora determinar tipo de evento
        # Si la línea contiene "Libre" o "Libre Adicional" en la parte después de la fecha
        texto_restante = " - ".join(partes[1:]).lower()

        if "libre adicional" in texto_restante:
            # Evento día completo Libre Adicional
            summary = "Libre Adicional"
            dtstart = fecha
            dtend = fecha + timedelta(days=1)
            evento = crear_evento_ics(uid=f"guardia-{uid_contador}", summary=summary, dtstart=dtstart, dtend=dtend, all_day=True)
            eventos.append(evento)
            uid_contador += 1
            continue
        elif "libre" in texto_restante:
            # Evento día completo Libre
            summary = "Libre"
            dtstart = fecha
            dtend = fecha + timedelta(days=1)
            evento = crear_evento_ics(uid=f"guardia-{uid_contador}", summary=summary, dtstart=dtstart, dtend=dtend, all_day=True)
            eventos.append(evento)
            uid_contador += 1
            continue

        # Si no es Libre, buscar base (ejemplo Prado, Libertad, Carrasco)
        # La base está en la segunda o tercera parte, según el formato
        # En el ejemplo está en partes[2], pero puede variar, buscaremos la primera palabra que no sea horario ni vacía
        base = None
        # Buscar en partes desde la segunda posición
        for p in partes[1:]:
            p_clean = p.strip()
            # Ignorar si es horario (contiene ":")
            if ":" in p_clean and "-" in p_clean:
                continue
            # Si es palabra simple, tomarla como base
            if p_clean and " " not in p_clean:
                base = p_clean
                break

        if not base:
            continue

        # Crear evento con horario fijo 07:00-13:00
        summary = base
        dtstart = datetime.combine(fecha, time(7, 0))
        dtend = datetime.combine(fecha, time(13, 0))
        evento = crear_evento_ics(uid=f"guardia-{uid_contador}", summary=summary, dtstart=dtstart, dtend=dtend, all_day=False)
        eventos.append(evento)
        uid_contador += 1

    # Crear contenido completo del calendario
    ics_content = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Guardias Calendar//mxm.dk//",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH"
    ]
    ics_content.extend(eventos)
    ics_content.append("END:VCALENDAR")

    with open(ruta_ics, 'w', encoding='utf-8') as f:
        f.write("\n".join(ics_content))

if __name__ == "__main__":
    procesar_guardias_txt_sin_libreria("guardias.txt", "guardias.ics")
