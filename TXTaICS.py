'''
Genera un archivo llamado GUARDIAS.ICS a partir de GUARDIAS.TXT
De manera auxiliar genera GUARDIAS_LIMPIO.TXT
Este código NO GENERA eventos de calendario para los días LIBRES ni LIBRES ADICIONALES
A tales efectos existe otro código específicamente para los LIBRES ADICIONALES solamente.
Realizado parcialmente con ayuda de IA (duck.ai)

Creado por George Aghazarian - aghazarian@pm.me
Últiva revisión: domingo 21/12/2025 - 11:45
'''

from datetime import datetime
from os import system, path
if system('clear') != 0: system('cls')

# Recuperación de GUARDIAS.TXT necesario. Si no se encuentra en el directorio, termina el programa.
if path.exists('guardias.txt'):
    with open('guardias.txt', 'r') as origen:
        guardias = list(origen)
else:
    print('\nNo se encuentra GUARDIAS.TXT.\nSaliendo...\n')
    exit()

# Proceso para reformatear el contenido de GUARDIAS.TXT se guarda en GUARDIAS_LIMPIO.TXT
# y luego se vuelve a recuperar

#for _ in guardias: print(_) # para depuración
quitar = ('Nro.', 'Dia', 'e-mail', 'Cantidad')
jornadas = [e for e in guardias if not any(str(k) in e for k in quitar)]
# for _ in jornadas: print(_) # para depuración
jornadas.remove(jornadas[0])
jornadas = [dia.replace('Lunes', 'Lun') for dia in jornadas]
jornadas = [dia.replace('Martes', 'Mar') for dia in jornadas]
jornadas = [dia.replace('Miercoles', 'Mie') for dia in jornadas]
jornadas = [dia.replace('Jueves', 'Jue') for dia in jornadas]
jornadas = [dia.replace('Viernes', 'Vie') for dia in jornadas]
jornadas = [dia.replace('Sabado', 'Sab') for dia in jornadas]
jornadas = [dia.replace('Domingo', 'Dom') for dia in jornadas]
jornadas = [dia.replace('Prado          ', 'Prado') for dia in jornadas]
jornadas = [dia.replace(',', ' ') for dia in jornadas]
jornadas = [dia.replace('-', '') for dia in jornadas]
jornadas = [dia.replace('  ', ' ') for dia in jornadas]


# for _ in jornadas: print('>> ',_) # para depuración
# print(jornadas)

# Salvando GUARDIAS_LIMPIO.TXT
with open('guardias_limpio.txt', 'w') as archivo:
    for line in jornadas:
        archivo.write(str(line))

# Recuperando GUARDIAS_LIMPIO.TXT en la valiable "lines"
with open('guardias_limpio.txt', 'r') as file:
    lines = file.readlines()

# Generando variable para guardar en archivo GUARDIAS.ICS
ical_content = "BEGIN:VCALENDAR\nVERSION:2.0\n"

# Parte del código generado con asistencia de IA a continuación.

# Generando "parts" a partir de cada línea en "lines"
for line in lines:
    parts = line.split()
    if len(parts) < 3:
        continue

    # Extraer la fecha y el estado
    status = parts[2]
    date_str = parts[1]
    
    # Comprobando si hay horarios
    if 'Libre' in status:
        continue  # Ignoramos las líneas que son "Libre". Para generar ICS de LIBRES ADICIONALES se ha desarrollado otro código independiente.

    # Convertir la fecha a un objeto datetime
    date = datetime.strptime(date_str, '%d/%m/%Y')

    # Recuperar el tiempo de inicio y fin
    start_time_str = parts[2][:5]  # Hora de inicio
    end_time_str = parts[2][5:]     # Hora de fin
    start_time = datetime.combine(date, datetime.strptime(start_time_str, '%H:%M').time())
    end_time = datetime.combine(date, datetime.strptime(end_time_str, '%H:%M').time())

    # Crear un evento
    event_description = f'{parts[3]}'
    ical_content += "BEGIN:VEVENT\n"
    ical_content += f"SUMMARY:{event_description}\n"
    ical_content += f"DTSTART:{start_time.strftime('%Y%m%dT%H%M%S')}\n"
    ical_content += f"DTEND:{end_time.strftime('%Y%m%dT%H%M%S')}\n"
    ical_content += "END:VEVENT\n"

# Finalizar el archivo ICS
ical_content += "END:VCALENDAR\n"

# Guardar el contenido en un archivo .ics
with open('guardias.ics', 'w') as ics_file:
    ics_file.write(ical_content)

# print("Archivo ICS generado como 'guardias.ics'")