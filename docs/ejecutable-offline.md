# Ejecutable de escritorio (offline y sincronización)

BiblioGest para Windows es casi la misma aplicación que la web, pero **no depende de internet**: guarda los datos en el propio equipo, sigue funcionando si se corta la conexión y sincroniza solo cuando vuelve. También sirve en una red privada sin internet o en un único equipo aislado.

## Modos de uso

| Modo | Para qué | Cómo se configura |
|---|---|---|
| **Solo en este equipo** | Una biblioteca con una sola computadora, sin red ni internet | Primer inicio → "Usar solo en este equipo" → se crea el administrador |
| **Con servidor (internet)** | Varios equipos + la versión web comparten los datos | Primer inicio → "Conectar con un servidor" → `https://mi-servidor` |
| **Con servidor (red privada)** | Varios equipos en una LAN sin internet | Igual, con la IP del servidor: `http://192.168.1.10:8000` |

> **Dirección del servidor ≠ dirección de la página web.** Hay que escribir la dirección de la **API** (en producción, la de Render: `https://bibliogest-6j8f.onrender.com`), no la de la página web de Vercel. La web no tiene API: si se escribe esa dirección, el programa lo avisa («Esa dirección responde con el código 405 y no parece ser el servidor de BiblioGest…»).

El servidor es el mismo backend de siempre (FastAPI + PostgreSQL, ver README). En una LAN se instala en una PC con Docker y los equipos apuntan a su IP.

Un administrador puede cambiar de modo después desde **Sincronización** (menú lateral). Al unir un equipo que ya tiene datos propios a un servidor, esos datos se guardan en una **copia local** y se muestran los del servidor; la aplicación **cierra la sesión** y hay que entrar con una cuenta del servidor. Al desconectar se puede volver a los datos locales. Detalle: [copias-locales.md](copias-locales.md).

Si en cualquier momento el servidor rechaza la sesión (token vencido o usuario inexistente), la aplicación vuelve sola al inicio de sesión con un aviso, en vez de quedarse con pantallas que no cargan.

### Usuarios y contraseñas con un servidor configurado

El equipo no se fía de su copia local de los usuarios cuando hay servidor: la actualiza al iniciar sesión y vigila la sesión abierta.

- **Al iniciar sesión** el equipo pregunta primero al servidor y, si lo acepta, **sincroniza antes de validar** en local. Así una contraseña cambiada o un usuario creado en la web ya valen en el equipo en ese mismo inicio de sesión.
- **Si el servidor rechaza** al usuario (eliminado, o con otra contraseña) no se entra con la copia local, que está desactualizada: responde 401 «El servidor no reconoce este usuario o contraseña…». Una cuenta suspendida responde 403 con el motivo. La única excepción es un usuario creado en este mismo equipo que todavía no se envió.
- **Sin conexión** (o con el servidor caído) se valida con la copia local, para poder trabajar sin red.
- **Con la sesión abierta**, si desde la web se elimina o suspende al usuario (o se le cambia la contraseña), la siguiente ronda de sincronización —cada 30 s— lo detecta, el equipo olvida las credenciales (no reintenta con datos inválidos: cada intento fallido contaría para el bloqueo de la cuenta en el servidor) y la aplicación **cierra la sesión sola** y muestra el inicio de sesión con un aviso, aunque la ventana esté minimizada o la persona no toque nada. Al volver a la ventana ya está el login, no la pantalla donde se quedó.

Cómo se señala: `GET /api/local/estado` incluye `sesion_rechazada` (el motivo, o `null`); el frontend lo consulta cada 8 s (`GuardiaSesionServidor`, `frontend/lib/features/auth/presentation/widgets/guardia_sesion_servidor.dart`). Se borra al iniciar sesión de nuevo. Desde que se elimina al usuario hasta que se cierra la sesión pasan como máximo unos 40 s (30 s de ciclo + 8 s de consulta).

## Cómo funciona

```
┌──────────────── Equipo (BiblioGest.exe) ───────────────┐          ┌──── Servidor central ────┐
│  Flutter  ──HTTP──>  backend local (SQLite)            │          │  FastAPI + PostgreSQL    │
│  (misma UI)          ├─ reglas de préstamos (las mismas)│  lotes   │                          │
│                      ├─ bandeja de salida (sync_lotes) ─┼────────> │  /api/sync/lotes         │
│                      └─ motor de sincronización  <──────┼───────── │  /api/sync/cambios       │
└────────────────────────────────────────────────────────┘ cambios   └──────────────────────────┘
```

- La aplicación inicia su propio backend (`backend\bibliogest-backend.exe`, el mismo código Python empaquetado) y habla con él en `127.0.0.1`. Por eso **todas las reglas** (plazos, límites, estados, multas opcionales) son idénticas a las de la web y funcionan sin conexión.
- Los datos están en `%LOCALAPPDATA%\BiblioGest\bibliogest.db` (SQLite). No se borran al desinstalar ni al actualizar.
- Si la aplicación se cierra o falla, su backend se cierra con ella.

### Sincronización

1. **Captura.** Cada transacción local se guarda como un **lote** en la bandeja de salida, en la misma transacción del cambio (si se deshace, el lote también). No hay que tocar los servicios: se engancha a SQLAlchemy (`app/sync/captura.py`).
2. **Versiones.** Las 6 tablas replicadas (usuarios, categorías, materiales, préstamos, items y devoluciones) tienen `version`, que sube con cada cambio, y `fecha_actualizacion`. Un cambio local viaja con la versión sobre la que se basó.
3. **Envío.** Cada lote se aplica en el servidor **completo o no se aplica**. Se acepta solo si todas las filas siguen en la versión esperada. Es idempotente (un reintento no duplica) y respeta los permisos por rol (por ejemplo, solo un administrador puede enviar cambios de usuarios o categorías).
4. **Descarga.** Después se bajan los cambios del servidor por `fecha_actualizacion` (con un margen de 5 min para no perder escrituras en vuelo). Una fila con cambios locales sin aceptar **no se pisa**.
5. **Cuándo.** Al iniciar sesión, luego cada 30 s mientras el programa está abierto y hay alguien con sesión iniciada, o al pulsar "Sincronizar ahora". Las credenciales para hablar con el servidor son las de quien inició sesión y viven **solo en memoria**. Si el servidor deja de aceptarlas, se olvidan y la sesión se cierra (ver arriba).

### Conflictos

Ejemplo: dos equipos sin conexión prestan el mismo proyector. El primero que sincroniza gana; el lote del segundo se rechaza completo ("Material cambió en el servidor…") y aparece en **Sincronización → Cambios por revisar**, con dos opciones:

- **Reintentar**: vuelve a la bandeja de salida (útil si el problema ya se arregló).
- **Descartar mis cambios**: se deshace lo hecho sin conexión (los registros que solo existían en este equipo se eliminan, el resto se reemplaza por la versión del servidor). Requiere conexión. También descarta los cambios posteriores que dependían de ese.

Los cambios automáticos del sistema (por ejemplo, marcar un préstamo como vencido) que choquen se descartan solos y se baja la versión del servidor: no hay nada que decidir.

### Seguridad

- El backend local escucha solo en `127.0.0.1` y sus sesiones se firman con un secreto propio del equipo (`secreto.txt`, generado en el primer inicio).
- Al equipo solo se replican las contraseñas (hash) del **personal**; las de los estudiantes no salen del servidor. Los estudiantes no usan el ejecutable.
- La base local contiene datos de la biblioteca sin cifrar: conviene proteger la cuenta de Windows (o cifrar el disco con BitLocker).
- Enviar cambios por sincronización salta las reglas de las rutas, por eso el servidor repite las de permisos (`app/sync/tablas.py`).

## Construir el instalador

Requisitos, **una sola vez**:

1. **Modo desarrollador de Windows** activado: `start ms-settings:developers` (Flutter lo necesita para enlazar los plugins).
2. **Visual Studio Build Tools** con la carga de trabajo *Desarrollo para el escritorio con C++* (Visual Studio Installer → Modificar). Se comprueba con `flutter doctor`.
   - **Visual Studio 2026 necesita Flutter 3.4x o más nuevo** (`flutter upgrade`). Con Flutter 3.32 falla con `Generator Visual Studio 16 2019 could not find any instance of Visual Studio`. Si aparece `Does not match the generator used previously`, borra `frontend\build\windows`.
   - Si no puedes actualizar tu Flutter global, usa uno aparte (`git clone --depth 1 -b stable https://github.com/flutter/flutter.git C:\flutter_bibliogest`) y pasa `-Flutter C:\flutter_bibliogest\bin\flutter.bat` al script.
3. **Inno Setup 6**: `winget install JRSoftware.InnoSetup`.
4. Entorno del backend: `cd backend; python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt`.

Luego:

```powershell
.\scripts\construir_ejecutable.ps1 [-Flutter C:\flutter_bibliogest\bin\flutter.bat]
# -> build\instalador\BiblioGest-Setup-<version>.exe (la version sale de frontend/pubspec.yaml)
```

El script empaqueta el backend con PyInstaller, compila Flutter para Windows, copia el backend dentro de la aplicación y genera el instalador (`instalador\bibliogest.iss`). El instalador no pide permisos de administrador: instala en `%LOCALAPPDATA%\Programs\BiblioGest`.

Para probar el backend empaquetado sin compilar Flutter: `.\scripts\construir_ejecutable.ps1 -SoloBackend`.

### Desarrollo

- `flutter run -d windows` **sin** `backend\bibliogest-backend.exe` usa el servidor de `ApiConstants.baseUrl`, como la web.
- Para usar el backend empaquetado: `--dart-define=BACKEND_LOCAL_EXE=C:\ruta\bibliogest-backend.exe`.
- Backend local a mano: `cd backend; python local_main.py --datos C:\temp\datos --puerto 8766 --sin-vigilar-padre`.

## Actualizaciones

El ejecutable se instala una vez y luego se actualiza solo desde la propia aplicación (aviso opcional, actualización obligatoria y actualización automática). Cómo funciona y cómo publicar una versión: [actualizaciones.md](actualizaciones.md). Las versiones anteriores a la 0.10.0 no traen el actualizador y hay que reemplazarlas a mano una vez.

## Servidor central

Después de actualizar el código del servidor:

```bash
docker compose up -d --build backend
docker compose exec backend python -m alembic upgrade head   # agrega version/fecha_actualizacion
```

## Limitaciones conocidas

- **Esquema SQLite:** el ejecutable crea sus tablas con `create_all`. Un cambio futuro de columnas necesitará una migración propia para los equipos ya instalados (las migraciones de Alembic actuales son de PostgreSQL).
- **Recuperación de contraseña por correo** necesita internet y servidor; en el ejecutable no está disponible.
- **Un lote se pierde** solo si el equipo se apaga justo entre confirmar un cambio y guardarlo en la bandeja; es la misma transacción, así que en la práctica no ocurre.
- **Reglas entre equipos:** el servidor impide que dos equipos presten la *misma unidad*, pero no compara reglas globales como "máximo 3 préstamos por persona" entre lotes de equipos distintos.
- **Estudiantes:** siguen usando solo la app móvil; no pueden iniciar sesión en el ejecutable.
- El ejecutable usa el ícono por defecto de Flutter hasta que se diseñe uno propio.

## Pruebas

- Backend: `backend/tests/test_sincronizacion.py` (captura, envío, descarga, conflictos, permisos, idempotencia, sin conexión) y `test_equipo_local.py` (configuración, conexión a un servidor, modo solo local, inicio de sesión que sincroniza, usuario eliminado o suspendido).
- Frontend: `frontend/test/modo_local_test.dart` y `guardia_sesion_servidor_test.dart` (cierre de sesión cuando el servidor rechaza al usuario); `backend_local_test.dart` prueba el arranque del backend real si se define `BACKEND_LOCAL_EXE`.
- Verificado a mano contra PostgreSQL real: edición y préstamo con el servidor detenido, y sincronización al volver.
