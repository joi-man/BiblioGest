# Trabajar en local y en red: copias locales

En el ejecutable de Windows, un equipo puede trabajar solo, conectarse a un servidor, volver a desconectarse y seguir, sin perder los datos que tenía. Las copias se guardan **solo en el equipo**; nunca se envían al servidor.

## Copias

Una copia es una foto completa de la base local. Están en `%LOCALAPPDATA%\BiblioGest\copias\` y se ven en **Sincronización → pestaña Copias** (solo `admin`), en una grilla con páginas.

| Cuándo se crea | Tipo |
|---|---|
| Al pulsar **Guardar copia ahora** | Manual |
| Cada N horas con el programa abierto (**Configuración → Copias automáticas**; por defecto una vez al día, se puede apagar) | Periódica |
| Antes de conectar con un servidor, de desconectar y de restaurar | Automática |
| Al usar **Importar copia** | Importada |

Se conservan las 10 automáticas y periódicas más recientes, además de la que guarda los datos locales de antes de conectar. Las manuales e importadas no se borran solas.

Desde la lista se puede **exportar** una copia (a otra carpeta o a una memoria USB), **importar** una, **restaurarla** o eliminarla. Una copia exportada contiene datos personales y los hash de contraseña del personal: hay que guardarla con cuidado.

## Conectar con un servidor

- Se pide una cuenta **del servidor**. Los usuarios creados en el equipo no existen allí y no hacen falta.
- Antes se guarda una copia. Después se muestran los datos del servidor; **los locales no se suben ni se mezclan**.
- Si la descarga falla a la mitad, el equipo vuelve solo a como estaba, con sus datos y usuarios locales.

## Desconectar

La aplicación pregunta con qué datos seguir:

- **Los del servidor**, tal como están en el equipo.
- **Los datos locales** de antes de conectarse (hay que iniciar sesión con un usuario local). Solo si el equipo tenía datos propios.

Antes de desconectar intenta enviar los cambios pendientes y guarda una copia, así que lo que no llegó al servidor queda recuperable.

## Restaurar

Solo **sin servidor**: mientras el equipo está conectado mandan los datos del servidor, y el botón está deshabilitado (la API responde `409`). Para volver a una copia, primero hay que desconectar.

Restaurar reemplaza todos los datos por los de la copia, guarda antes lo actual, deja el equipo en modo local y cierra la sesión.

## API del backend local

Todas bajo `/api/local`, solo `admin`.

| Método y ruta | Qué hace |
|---|---|
| `GET /copias` | Lista de copias y cuál guarda los datos locales previos |
| `POST /copias` | Guarda una copia |
| `POST /copias/importar` `{ruta}` | Importa un archivo `.db` |
| `POST /copias/{id}/exportar` `{destino}` | Escribe la copia en un archivo |
| `POST /copias/{id}/restaurar` | Restaura (409 si hay servidor) |
| `DELETE /copias/{id}` | Elimina |
| `GET` / `PUT /ajustes` `{copia_cada_horas}` | Horas entre copias periódicas (0 = nunca) |
| `POST /desconectar` `{volver_a_locales}` | Desconecta, siguiendo con los datos elegidos |

Código: `backend/app/sync/copias.py`, `ajustes.py` y `servicio_local.py`; pantallas en `frontend/lib/features/sincronizacion/` y `features/configuracion/`. Pruebas: `backend/tests/test_copias.py` y `frontend/test/copias_y_ajustes_test.dart`.

## Qué no hace

Los registros hechos en local **no se pueden subir al servidor**. Habría que resolver materiales y personas repetidos; queda para más adelante si hace falta.
