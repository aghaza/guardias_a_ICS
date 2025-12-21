'''
Genera un ICS a partir de GUARDIAS.TXT con los libres adicionales
GUARDIAS.TXT es el cuerpo del mensaje de mail que envían cada mes con las guardias.
Realizado parcialmente con ayuda de IA (duck.ai)

Creado por George Aghazarian - aghazarian@pm.me
Últiva revisión: domingo 21/12/2025 - 11:45
'''

from datetime import datetime, timedelta 
from os import path, system
if system("clear") != 0: 
    system("cls")

# Recuperando GUARDIAS.TXT y guardando su contenido en la variable "guardias" de tipo lista.
# Si no se encuentra GUARDIAS.TXT muestra error y sale.

if path.exists('guardias.txt'):
    with open('guardias.txt', 'r') as origen:
        guardias = list(origen)
else:
    print('\nNo se encuentra GUARDIAS.TXT.\nSaliendo...\n')
    exit()

libres_adicionales = []

'''
El bloque comentado a continuación formaba parte de una idea original para generar un calendario
completo que tuviera las guardias y los libres. 
Ese desarrollo se hizo separadamente, en este código únicamente para LIBRES ADICIONALES
y en TXTaICS.py para las guardias asignadas.
No existe ninguno que genere eventos de calendario para los libres reglamentarios.
'''

# jornadas = []

# for i in guardias:
#     if 'Prado' in i:
#         jornadas.append(i)

for i in guardias:
    if 'Libre Adicional' in i:
        libres_adicionales.append(i.strip())

''' El código a continuación fue desarrollado con asistencia de IA. '''

def crear_archivo_ics(libres, nombre_calendario="Libres Adicionales"):
    contenido = f"""BEGIN:VCALENDAR
VERSION:2.0
CALSCALE:GREGORIAN
X-WR-CALNAME:{nombre_calendario}
"""
    
    for i, evento in enumerate(libres):
        # Extrae la fecha del evento
        parte_fecha = evento.split(' - ')[0]  # Obtiene la parte antes de ' - '
        fecha_str = parte_fecha.split(',')[1].strip()  # Elimina el día
        
        # Convierte la fecha a objeto datetime
        fecha_evento = datetime.strptime(fecha_str, "%d/%m/%Y")  
        dtstart = fecha_evento.strftime("%Y%m%d")  # Solo la fecha para un evento de todo el día
        dtend = (fecha_evento + timedelta(days=1)).strftime("%Y%m%d")  # Fecha de finalización (al día siguiente)

        contenido += f"""BEGIN:VEVENT
UID:{i}@example.com
DTSTAMP:{datetime.now().strftime("%Y%m%dT%H%M00Z")}
DTSTART;VALUE=DATE:{dtstart}
DTEND;VALUE=DATE:{dtend}
SUMMARY:LIBRE ADICIONAL
END:VEVENT
"""
    
    contenido += "END:VCALENDAR"

    with open('libres_adicionales.ics', 'w') as archivo:
        archivo.write(contenido)

crear_archivo_ics(libres_adicionales, "Libres Adicionales")
