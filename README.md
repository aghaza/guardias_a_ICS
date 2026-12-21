# guardias_a_ICS

Convierte el texto de las guardias (recibido por mail) en un calendario iCal `.ics`.

## Archivos

* **guardias_app_2_1.py** — versión **2.1** (dic 2026), la más reciente. Flask, con descarga del ICS y suscripción webcal.
* **guardias_app_2_05.py**, **guardias_app_2_03.py**, **guardias_app_2_01.py** — versiones intermedias, conservadas como avances del progreso.
* **backend.py** — extracto sin Flask del motor de conversión (tomado de la 2.05), para mostrar el procesamiento a quien lo pida. Uso: `python backend.py guardias.txt` (o pegar el texto y terminar con una línea vacía); imprime advertencias en stderr y genera `guardias_YYYY_MM.ics`.

## Cómo funciona

Se pega el texto del mail de guardias y se genera un ICS:

* Línea a línea: se ignoran encabezados (`Nro.Func`, `Dia - Fecha`, `Cantidad de …`) y líneas sin fecha `dd/mm/YYYY`.
* `libre` → evento de todo el día («Libre» / «Libre Adicional»).
* `HH:MM-HH:MM` → evento con ese horario; si la hora de fin ≤ inicio, el turno cruza la medianoche y termina al día siguiente.
* Sin horario → fallback 07:00–13:00 con advertencia en el log.
* Resumen = primer fragmento que parece base (Prado, Libertad, …).
* UIDs deterministas: reimportar el ICS no duplica eventos.
* Escape RFC 5545 en SUMMARY.
* **Tiempo flotante** (sin TZID ni VTIMEZONE): algunos clientes aplicaban el offset de America/Montevideo dos veces y mostraban las guardias 3 h desplazadas. Con tiempo flotante cada cliente muestra la hora tal como viene en el mail.

## Novedades desde la 2.01

* **2.02** — interfaz con paleta naranja, contactos (mail / WhatsApp) y nombre del archivo según el mes de las guardias (`guardias_YYYY_MM.ics`, tomado del primer evento, no del mes en curso).
* **2.03** — tiempo flotante (eliminación de TZID/VTIMEZONE), corrige el desplazamiento de 3 horas.
* **2.04** — descarga efímera: el ICS se guarda en el servidor con nombre aleatorio y se muestra una página de éxito con enlace de descarga; retención corta con limpieza al generar cada archivo.
* **2.05** — modo suscripción webcal: retención extendida (45 días), botones de descarga y suscripción, fecha exacta de expiración visible, eliminación anticipada por mail, URL construida con `request.host`.
* **2.1** — avisos justificados y aclaración del tratamiento de datos (anonimizado, sin cookies ni telemetría).

## Producción

La app corre en [PythonAnywhere](https://www.pythonanywhere.com/): en el WSGI se apunta a `guardias_app_2_1:app`. Las versiones anteriores quedan como rollback.

Creado por George Aghazarian — aghazarian@pm.me
