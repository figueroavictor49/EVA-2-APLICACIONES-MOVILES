# Invernadero IoT — EVA 2

Proyecto académico base para demostrar una aplicación Android en dos teléfonos conectados por Wi-Fi a un servidor IoT simulado.

## Qué incluye
- App Android nativa en Kotlin + Jetpack Compose.
- Registro e inicio de sesión con contraseña almacenada mediante PBKDF2-HMAC-SHA256.
- Token de sesión HMAC firmado.
- API REST local en Python/FastAPI.
- Lecturas simuladas de temperatura, humedad ambiental y humedad del suelo.
- Modo automático (riego cuando humedad del suelo < 30 %) y modo manual.
- Historial compartido de lecturas y cambios de riego en SQLite.
- Los dos teléfonos consultan el mismo servidor, por lo que ven el mismo estado.

> **Alcance honesto:** esta versión simula el ESP32 y sus sensores porque el equipo no dispone del hardware físico. No debe presentarse como una conexión física real. La guía de la evaluación también contempla microcontrolador; consulten al docente si acepta esta demostración simulada o si exige evidencia física.

## Estructura
- `server/`: API y base de datos SQLite.
- `android/`: proyecto Android Studio.
- `docs/`: instrucciones para el compañero y pauta de demostración.

## 1. Preparar Windows 11
Instalar:
1. Android Studio (incluye herramientas Android; aceptar instalación de SDK).
2. Python 3.11 o superior desde python.org. Durante la instalación marcar **Add Python to PATH**.
3. Git (opcional, para publicar el repositorio).

## 2. Ejecutar el servidor
En el PC Windows 11, abrir PowerShell dentro de la carpeta `server`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
py -m uvicorn app:app --host 0.0.0.0 --port 8000
```

Si PowerShell bloquea la activación, usar directamente:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 0.0.0.0 --port 8000
```

La API quedará en `http://IP_DEL_PC:8000`. Para verificar en el mismo PC:
`http://127.0.0.1:8000/health`

### Encontrar la IP del PC
En otra ventana de PowerShell:
```powershell
ipconfig
```
Buscar la dirección IPv4 del adaptador Wi-Fi (por ejemplo `192.168.1.25`). No usar el ejemplo literalmente: usar la IP real.

Permitir Python en el Firewall de Windows para redes privadas cuando Windows lo solicite. Los dos teléfonos y el PC deben estar conectados a la misma red Wi-Fi. No usar red de invitados con aislamiento de clientes.

## 3. Configurar Android
1. Abrir `android/` desde Android Studio.
2. Esperar la sincronización de Gradle.
3. Abrir `android/app/src/main/java/cl/inacap/invernaderoiot/MainActivity.kt`.
4. Cambiar `SERVER_URL` por la IP real del PC, conservando `:8000/`.
   Ejemplo de formato: `http://192.168.1.25:8000/`.
5. Ejecutar en un teléfono con depuración USB activada o generar APK desde **Build > Build Bundle(s) / APK(s) > Build APK(s)**.
6. Instalar el mismo APK en el segundo teléfono.

El proyecto permite HTTP sin TLS únicamente para la demostración en una red local controlada. El token y las contraseñas tienen protecciones, pero HTTP no cifra el tráfico. Para un despliegue real se debe usar HTTPS/TLS, gestión segura de secretos, rotación/revocación de tokens y controles adicionales.

## 4. Demostración con dos teléfonos
1. Iniciar el servidor en el PC.
2. Instalar la app en ambos teléfonos.
3. Crear una cuenta desde el teléfono A.
4. Iniciar sesión con la misma cuenta en el teléfono B.
5. Revisar que ambos muestren las mismas lecturas.
6. Cambiar el modo a MANUAL y encender/apagar el riego desde un teléfono.
7. Actualizar el otro teléfono: debe reflejar el mismo estado.
8. Volver a AUTO y observar la regla de humedad de suelo bajo 30 %.
9. Consultar el historial.

## 5. API
- `GET /health`
- `POST /auth/register` — `{ "username": "...", "password": "..." }`
- `POST /auth/login` — devuelve `access_token`
- `GET /api/state` — requiere `Authorization: Bearer TOKEN`
- `POST /api/irrigation` — `{ "mode": "AUTO" }` o `{ "mode": "MANUAL", "on": true }`
- `GET /api/history?limit=30` — requiere token

## 6. Consideraciones de seguridad
- Las contraseñas no se guardan en texto plano: se almacena un hash PBKDF2 con salt individual.
- La API exige token firmado para consultar estado, historial y cambiar el riego.
- La app no solicita permisos innecesarios.
- La demostración local utiliza HTTP; por eso no proporciona confidencialidad en tránsito. No afirmar que cumple TLS mientras no se configure HTTPS.
- No exponer el servidor directamente a Internet. Usar solo una red privada de laboratorio.

## 7. Problemas frecuentes
- **El teléfono no conecta:** confirmar misma Wi-Fi, IP correcta, puerto 8000 permitido en Firewall y que Uvicorn muestre `0.0.0.0:8000`.
- **No abre desde el teléfono:** probar `http://IP_DEL_PC:8000/health` en el navegador del teléfono.
- **Gradle falla:** actualizar Android Studio/SDK desde SDK Manager y volver a sincronizar.
- **No compila:** revisar que se haya cambiado solo `SERVER_URL`, no el resto del archivo.

## Nota de entrega
La pauta indica entregar un bloc de notas con el enlace GitHub en AAI antes del cierre de la actividad. Crear un repositorio, subir el contenido de esta carpeta y copiar su URL en un `.txt` para entregar en AAI.
