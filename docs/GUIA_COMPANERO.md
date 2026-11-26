# Guía rápida para el compañero (Windows 11)

## Antes de ejecutar
- Tener Android Studio actualizado y SDK Android 35 instalado.
- Tener Python 3.11+.
- Conectar PC y ambos Android a la misma Wi-Fi.
- No usar una red Wi-Fi de invitados.

## Servidor
Abrir PowerShell en `server` y ejecutar:
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 0.0.0.0 --port 8000
```
Probar `http://127.0.0.1:8000/health`.

Buscar IPv4 con `ipconfig`. Si el móvil no puede abrir `http://IP_DEL_PC:8000/health`, revisar Firewall de Windows y Wi-Fi.

## App
Abrir carpeta `android` en Android Studio. En `MainActivity.kt`, cambiar:
`SERVER_URL = "http://192.168.1.100:8000/"`
por la IP real del PC. Ejecutar primero en un teléfono y luego instalar el mismo APK en el segundo.

## Prueba cruzada
Crear usuario en móvil 1; iniciar sesión con ese usuario en móvil 2. Cambiar riego desde móvil 1 y refrescar el estado desde móvil 2. Ambos usan la misma API y la misma base SQLite del PC.

## Qué decir en la demostración
"Para esta etapa académica se implementó un backend que representa el comportamiento del ESP32 y permite validar la comunicación bidireccional con dos aplicaciones Android. Las lecturas son simuladas porque no se dispone de hardware físico. La arquitectura permite reemplazar el simulador por el ESP32 cuando esté disponible."

No afirmar que hay sensores físicos, TLS ni comunicación serial implementados en esta versión.
