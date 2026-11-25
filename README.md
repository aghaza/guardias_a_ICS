# guardias_a_ICS

Convierte el texto de guardias (recibido por mail) en un calendario iCal `.ics`.

* **guardias_app.py** — versión 2.0 en producción en [PythonAnywhere](https://www.pythonanywhere.com/). Base funcional, tal como se subió.
* **guardias_app_2_01.py** — versión mejorada (nov 2026) sobre la 2.0. Pendiente de migrar a producción.

## Mejoras de la 2.01

1. **Turnos nocturnos que cruzan la medianoche** (ej. `22:00-08:00`): en la 2.0 el evento terminaba el mismo día (DTEND < DTSTART). Ahora termina al día siguiente.
2. **UIDs deterministas** por fecha/hora: reimportar el mismo ICS no duplica eventos.
3. **Escape RFC 5545** en títulos (comas, punto y coma, barras, saltos de línea).
4. **VTIMEZONE America/Montevideo** explícito: compatibilidad con Outlook y Evolution.
5. **Advertencia en el log** cuando una guardia no trae horario (antes caía silenciosamente a 07:00–13:00, hoy configurable en `FALLBACK_HORA_*`).

Ambas versiones tienen la misma interfaz: pegás el texto del mail y descargás `guardias.ics`.

Creado por George Aghazarian — aghazarian@pm.me
