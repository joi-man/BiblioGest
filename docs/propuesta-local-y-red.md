# Propuesta: trabajar en local y en red sin perder registros

**Estado: propuesta, sin implementar.** Hay decisiones pendientes al final.

## Objetivo

Que un equipo pueda trabajar solo, conectarse después a un servidor, volver a desconectarse y seguir trabajando, **sin que se pierdan nunca los registros que tenía**: siempre debe poder recuperarlos.

## Qué pasa hoy

| Acción | Comportamiento actual | Riesgo |
|---|---|---|
| Conectar un equipo con datos a un servidor | Pide confirmación y **borra todos los datos locales** (`vaciar_datos` en `app/sync/servicio_local.py`); luego baja los del servidor | **Pérdida definitiva.** No queda copia |
| Desconectar ("Trabajar solo en este equipo") | Conserva los datos descargados y sigue funcionando. **Descarta la bandeja de cambios sin enviar** | Esos cambios siguen en el equipo pero nunca llegarán al servidor, y al reconectar se borran |
| Volver a conectar | Borra otra vez todo lo local | Se pierde todo lo hecho mientras estuvo desconectado |

Desconectar y seguir en local **ya funciona**. Lo que falta es la red de seguridad.

Dos detalles que condicionan el diseño:

- Las contraseñas de los **estudiantes** no se replican al equipo. Desconectado, siguen sin poder entrar (el ejecutable es para el personal).
- La base local es un único archivo SQLite (`%LOCALAPPDATA%\BiblioGest\bibliogest.db`), así que copiarla y restaurarla es sencillo y fiable.

## Propuesta

### Fase 1: copias de seguridad (recomendada para empezar)

Una **copia** es una foto completa de la base local, guardada en `%LOCALAPPDATA%\BiblioGest\copias\` con fecha, motivo, versión del programa y un resumen (cuántos usuarios, materiales y préstamos tiene).

- **Automáticas**, antes de cualquier operación que pueda perder datos: conectar a un servidor, desconectar y restaurar otra copia. Si la copia falla, la operación **no se hace**.
- **Manuales**, con un botón "Guardar copia ahora".
- **Exportar** una copia a una carpeta o memoria USB, e **importarla** en otro equipo.
- Se conservan las últimas 10 automáticas; las manuales no se borran solas.

Pantalla: en **Sincronización**, una tarjeta "Copias locales" con la lista y las acciones Guardar, Restaurar, Exportar y Eliminar. Solo `admin`.

Implementación: API de respaldo de SQLite (copia consistente con el programa abierto), un servicio `app/sync/copias.py`, rutas `/api/local/copias` y la tarjeta en `frontend/lib/features/sincronizacion/`. No cambia el servidor central ni el esquema de la base.

### Fase 2: ir y volver entre local y red

- Al **desconectar**, elegir con qué datos seguir:
  - los del servidor, tal como están ahora (lo de hoy), o
  - los datos propios de antes de conectarse (restaura la copia automática).
- Antes de desconectar, intentar enviar los cambios pendientes y avisar cuántos quedarían sin enviar.
- **Restaurar una copia deja el equipo en modo local**, sin servidor. Así una copia vieja nunca pisa datos nuevos del servidor por accidente.

### Fase 3 (opcional): llevar registros locales al servidor

Importar al servidor lo que se registró en local (por ejemplo, meses de préstamos hechos antes de tener servidor). Es la parte difícil: hay que resolver materiales con el mismo código, personas con el mismo documento y unidades prestadas en los dos lados. Requiere una pantalla de revisión y conviene decidirla cuando las fases 1 y 2 estén en uso.

## Cuidados

- Las copias contienen datos personales y los hash de contraseña del personal: tienen la misma sensibilidad que la base. Una copia exportada a USB debe guardarse con cuidado.
- No se puede restaurar una copia hecha con una versión **más nueva** del programa.
- Restaurar cierra la sesión: los usuarios pueden ser otros.

## Decisiones pendientes

1. **Al conectar a un servidor**, ¿alcanza con guardar los datos locales en una copia y usar los del servidor (recomendado), o además deben subirse al servidor (fase 3)?
2. **Al desconectar**, ¿preguntar cada vez con qué datos seguir (recomendado), o seguir siempre con los del servidor?
3. **Recuperar**, ¿basta con restaurar una copia completa (recomendado), o hace falta abrir una copia y recuperar registros sueltos?
4. **Frecuencia**, ¿además de las copias antes de operaciones delicadas, una automática diaria?
