'''
Código para generar calendarios en formato ICS a partir de un archivo GUARDIAS.TXT cuyo contenido
deberá ser el cuerpo del mensaje del correo enviado por guardias tal como se recibe.

El diálogo ofrece las siguientes opciones:
    1.  Generar ICS con guardias.
    2.  Generar ICS con libres adicionales.
    3.  Generar ICS con libres reglamentarios.
    4.  Generar ICS completo (con guardias, libres reglamentarios y libres adicionales).
        (también se generarán los ICS para las opciones 1, 2 y 3)
    5.  Ver guardias.
    6.  Salir.

Creado por George Aghazarian - aghazarian@pm.me
Última revisión: domingo 21/12/2025 - 19:30
'''


from datetime import datetime, timedelta 
from os import system, path
if system('clear') != 0: system('cls')

# Estilos de texto
bold  = "\033[1m"
reset = "\033[0m"
subr  = "\033[4m"
cursiva = "\033[3m"

# Colores de texto
verde = "\033[32m"
azul  = "\033[34m"
rojo  = "\033[31m"
amarillo = "\033[33m"
naranja = "\033[38;5;214m"

def guardias():
    '''Genera guardias_sin_libres.ics y en el proceso genera guardias_limpio.txt'''
    # Recuperación de GUARDIAS.TXT necesario. Si no se encuentra en el directorio, termina el programa.
    if path.exists('guardias.txt'):
        with open('guardias.txt', 'r') as origen:
            guardias = list(origen)
    else:
        print(f'\nNo se encuentra {bold}GUARDIAS.TXT{reset}.\nSaliendo...\n')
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

    # Recuperando GUARDIAS_LIMPIO.TXT en la variable "lines"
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
            continue  # Ignoramos las líneas que son "Libre".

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
    with open('guardias_sin_libres.ics', 'w') as ics_file:
        ics_file.write(ical_content)
    
    print(f'\nArchivo {bold}<guardias_sin_libres.ics>{reset} creado.\n')
    


def crear_adicionales_ics(libres, nombre_calendario="Libres Adicionales"):
    '''Genera libres_adicionales.ics'''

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
UID:{i}@adic
DTSTAMP:{datetime.now().strftime("%Y%m%dT%H%M00Z")}
DTSTART;VALUE=DATE:{dtstart}
DTEND;VALUE=DATE:{dtend}
SUMMARY:LIBRE ADICIONAL
END:VEVENT
"""
    
    contenido += "END:VCALENDAR"

    with open('libres_adicionales.ics', 'w') as archivo:
        archivo.write(contenido)

def crear_reglamentarios_ics(libres, nombre_calendario="Libres Reglamentarios"):
    '''Genera libres_reglamentarios.ics'''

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
UID:{i}@reglam
DTSTAMP:{datetime.now().strftime("%Y%m%dT%H%M00Z")}
DTSTART;VALUE=DATE:{dtstart}
DTEND;VALUE=DATE:{dtend}
SUMMARY:LIBRE REGLAMENTARIO
END:VEVENT
"""
    
    contenido += "END:VCALENDAR"

    with open('libres_reglamentarios.ics', 'w') as archivo:
        archivo.write(contenido)


def adicionales():
    '''Prepara y activa generador de libres_adicionales.ics'''

    if path.exists('guardias.txt'):
        with open('guardias.txt', 'r') as origen:
            guardias = list(origen)
    else:
        print(f'\nNo se encuentra {bold}GUARDIAS.TXT{reset}.\nSaliendo...\n')
        exit()

    libres_adicionales = []

    for i in guardias:
        if 'Libre Adicional' in i:
            libres_adicionales.append(i.strip())

    crear_adicionales_ics(libres_adicionales, "Libres Adicionales")
    print(f'\nArchivo {bold}<libres_adicionales.ics>{reset} creado.\n')


def reglamentarios():
    '''Prepara y activa generador de libres_reglamentarios.ics'''

    if path.exists('guardias.txt'):
        with open('guardias.txt', 'r') as origen:
            guardias = list(origen)
    else:
        print(f'\nNo se encuentra {bold}GUARDIAS.TXT{reset}.\nSaliendo...\n')
        exit()

    libres_reglamentarios = []

    for i in guardias:
        if 'Libre' in i and 'Adicional' not in i:
            libres_reglamentarios.append(i.strip())

    crear_reglamentarios_ics(libres_reglamentarios, "Libres Reglamentarios")
    print(f'\nArchivo {bold}<libres_reglamentarios.ics>{reset} creado.\n')


def ver_guardias():
    '''Prepara y genera guardias_limpio.txt y muestra el listado de guardias en pantalla.'''

    if path.exists('guardias.txt'):
        with open('guardias.txt', 'r') as origen:
            guardias = list(origen)
    else:
        print(f'\nNo se encuentra {bold}GUARDIAS.TXT{reset}.\nSaliendo...\n')
        exit()

    quitar = ('Nro.', 'Dia', 'e-mail', 'Cantidad')
    jornadas = [e for e in guardias if not any(str(k) in e for k in quitar)]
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

    print('\n')
    for _ in jornadas: print('>> ',_.strip())
    # print(jornadas)

    # Salvando GUARDIAS_LIMPIO.TXT
    with open('guardias_limpio.txt', 'w') as archivo:
        for line in jornadas:
            archivo.write(str(line))
    

def preparar_ICS(ics):
    '''Prepara los calendarios ICS fuente para fusionar() pero quedan corruptos, 
    es necesario que se vuelvan a llamar las funciones generadoras, fusionar() lo hace.'''

    if path.exists(ics):
        with open(ics, 'r') as file:
            cal = list(file)

        listo = []
        for line in cal: 
            if line.strip() != 'BEGIN:VCALENDAR' and line.strip() != 'END:VCALENDAR' and line.strip() != 'X-WR-CALNAME:Libres Adicionales' and line.strip() != 'X-WR-CALNAME:Libres Reglamentarios' and line.strip() != 'VERSION:2.0' and line.strip() != 'CALSCALE:GREGORIAN':
                listo.append(line)
                
        with open(ics,'w') as archivo:
            for e in listo:
                archivo.write(e)


def fusionar():
    '''Fusiona los calendarios generados en uno llamado guardias.ics.
    Si no se encuentran los archivos ICS fuente llama a los generadores.'''

    input_files = [
        'guardias_sin_libres.ics', 
        'libres_adicionales.ics', 
        'libres_reglamentarios.ics'
    ]
    
    # Verificar y crear archivos si no existen
    for file in input_files:

        if file == 'guardias_sin_libres.ics':
            guardias()
            preparar_ICS('guardias_sin_libres.ics')
        elif file == 'libres_adicionales.ics':
            adicionales()
            preparar_ICS('libres_adicionales.ics')
        elif file == 'libres_reglamentarios.ics':
            reglamentarios()
            preparar_ICS('libres_reglamentarios.ics')
        

    output_file = 'guardias.ics'
    
    with open(output_file, 'w') as outfile:
        # Escribir el encabezado del nuevo archivo ICS
        outfile.write("BEGIN:VCALENDAR\n")
        
        for file_path in input_files:
            with open(file_path, 'r') as infile:
                lines = infile.readlines()

                for line in lines:
                    # Ignorar la línea de cierre del calendario
                    if line.startswith("END:VCALENDAR"):
                        continue
                    
                    # Escribir la línea en el archivo de salida
                    outfile.write(line)

        # Añadir el final del calendario
        outfile.write("END:VCALENDAR\n")
    
    print(f'\nArchivo {bold}<guardias.ics>{reset} creado.\n')
    print(f'{cursiva}Regenerando archivos ICS correctos...{reset}\n')
    guardias()
    adicionales()
    reglamentarios()



def elegir():
    '''Diálogo principal.'''
    
    print(f'''{naranja}
{cursiva}Programa rápido para generar calendarios en formato ICS a partir de 
un archivo {reset}{verde}{bold}GUARDIAS.TXT{reset} {naranja}{cursiva}cuyo contenido deberá ser el cuerpo del mensaje 
del correo enviado por guardias tal como se recibe.{reset}
{azul}
1.  Generar ICS con guardias.
2.  Generar ICS con libres adicionales.
3.  Generar ICS con libres reglamentarios.
4.  Generar ICS completo (con guardias, libres reglamentarios y libres adicionales).
    (también se generarán los ICS para las opciones 1, 2 y 3)
5.  Ver guardias.
6.  Salir.
{reset}
    ''')
    opc = input('\nIngresar una opción: ')
    if opc == '1':
        guardias()
        elegir()

    elif opc == '2':
        adicionales()
        elegir()
    
    elif opc == '3':
        reglamentarios()
        elegir()
    
    elif opc == '4':
        fusionar()
        elegir()

    elif opc == '5':
        ver_guardias()
        elegir()
    
    elif opc == '6':
        print('\nSaliendo...\n')
        exit()
    
    else:
        print('\nOpción Incorrecta.\n')
        elegir()

elegir()