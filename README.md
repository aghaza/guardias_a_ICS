**main.py**

Código para generar calendarios en formato ICS a partir de un archivo **GUARDIAS.TXT** cuyo contenido
deberá ser el cuerpo del mensaje del correo enviado por guardias tal como se recibe.

El diálogo ofrece las siguientes opciones:
1.  Generar ICS con guardias.
2.  Generar ICS con libres adicionales.
3.  Generar ICS con libres reglamentarios.
4.  Generar ICS completo (con guardias, libres reglamentarios y libres adicionales).
    (también se generarán los ICS para las opciones 1, 2 y 3)
5.  Ver guardias.
6.  Salir.

Creado por ***George Aghazarian*** - *aghazarian@pm.me*
*Última revisión: domingo 21/12/2025 - 19:30*


**--------------------------------------------------------------------------------------**

**guardias2ICS(IAgen).py**

Recibe **GUARDIAS.TXT** cuyo contenido es el cuerpo del mail recibido desde guardias
y devuelve **GUARDIAS.ICS** calendario iCal con todos los eventos: guardias, libres y adicionales.

Generado 100% con IA Aria de Navegador Opera para Android el día 22 de diciembre de 2025.

Instrucciones dadas por ***George Aghazarian*** - *aghazarian@pm.me*
*Última revisión: 22/12/2025 - 14:30*


**--------------------------------------------------------------------------------------**

**paste2guardiasICS(IAhelp).py**

Adaptación que sustituye la carga de <guardias.txt> por la solicitud de pegar su contenido al usuario.


**--------------------------------------------------------------------------------------**

**guardias_app.py**

Implementación con **FLASK** para correr en la web.
Probado exitosamente en *https://www.pythonanywhere.com/*

Se puede acceder aquí: *https://aghazarian.pythonanywhere.com/*

