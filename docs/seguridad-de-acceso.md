# Seguridad de acceso

Cómo protege BiblioGest el inicio de sesión y la sesión abierta. Vale para la Web, el escritorio y el móvil: las reglas viven en el servidor, salvo el bloqueo por inactividad, que es del cliente.

## Cierre de sesión

El botón **Cerrar sesión** (menú lateral, o *Perfil* en el móvil) borra el token del equipo y vuelve al inicio de sesión. Las rutas protegidas redirigen al login mientras no haya sesión; en la Web también se borra la sesión guardada en el navegador. Con otro token viejo el servidor responde 401.

## Bloqueo temporal por intentos fallidos

| Parámetro | Valor por defecto | Ajuste (variable de entorno) |
|---|---|---|
| Intentos permitidos | 5 fallos seguidos | `LOGIN_MAX_INTENTOS` |
| Duración del bloqueo | 15 minutos | `LOGIN_BLOQUEO_MINUTOS` |

- Se cuenta por el **correo o usuario escrito** (sin distinguir mayúsculas), exista o no la cuenta: así no se revela si existe.
- Cada fallo responde 401 con el mensaje «Correo/usuario o contraseña incorrectos. Te quedan N intentos.».
- El quinto fallo responde **429** con «Demasiados intentos fallidos. Tu acceso está bloqueado temporalmente: intenta de nuevo en 15 minutos.» y la cabecera `Retry-After`.
- Mientras dura el bloqueo se rechaza todo intento, **incluso con la contraseña correcta**. Al vencer, la cuenta vuelve a tener sus 5 intentos.
- Un inicio de sesión correcto borra el conteo de fallos.
- Cada fallo queda en la bitácora (`LOGIN_FALLIDO`).

**Dónde viven los contadores:** en el servidor central, en la base de datos (tabla `intentos_acceso`), así que un reinicio —por ejemplo, cuando Render lo suspende por inactividad— no regala intentos nuevos. El ejecutable de escritorio los lleva en memoria.

**Limitaciones:** alguien que conozca un usuario puede bloquearlo 15 minutos a propósito; es el costo de este tipo de protección. Para demostrarlo con rapidez, basta escribir 5 veces una contraseña incorrecta.

## Bloqueo por inactividad

- Tras **10 minutos** (valor por defecto) sin tocar la pantalla, mover el puntero, desplazarse ni pulsar teclas, la sesión se **cierra** y se vuelve al inicio de sesión con el aviso «Tu sesión se bloqueó por inactividad. Inicia sesión de nuevo para continuar.».
- Para retomar hay que autenticarse otra vez: el token se borra del equipo.
- El administrador elige el tiempo en **Configuración** (icono de engranaje del menú lateral, web y escritorio): 1, 5, 10, 15, 30 o 60 minutos. El ajuste vale para ese equipo o navegador.
- El valor inicial se puede cambiar al compilar: `--dart-define=INACTIVIDAD_MINUTOS=1`.
- Es independiente de la vigencia del token (60 minutos) y de la sesión guardada del navegador (55 minutos).
- Implementación: `frontend/lib/features/auth/presentation/widgets/guardia_inactividad.dart`.

## Sesión cerrada por el servidor (escritorio)

En el ejecutable con servidor configurado, si desde la web se **elimina o suspende** al usuario que tiene la sesión abierta, o se le **cambia la contraseña**, la aplicación cierra la sesión sola en menos de un minuto y muestra el inicio de sesión con un aviso, sin esperar a que se toque la pantalla (incluso minimizada). Además, al iniciar sesión el equipo consulta al servidor y rechaza a quien ya no existe aunque su copia local aún lo tenga. Detalle: [ejecutable-offline.md](ejecutable-offline.md#usuarios-y-contraseñas-con-un-servidor-configurado).

## Recuperación de cuentas

1. En el inicio de sesión: **¿Olvidaste tu contraseña?** → se escribe el correo.
2. El servidor envía un **código de 6 dígitos** al correo (Brevo). La respuesta es siempre la misma, exista o no el correo.
3. El código **vence a los 15 minutos** y es de **un solo uso**; un pedido nuevo invalida los anteriores.
4. Se admiten **5 códigos erróneos**: no se muestra cuántos quedan y al quinto el código queda **bloqueado**, con un aviso; hay que pedir otro.
5. Con el código correcto se elige la nueva contraseña. Se pueden pedir como máximo **3 códigos cada 15 minutos** por correo.

## Otras protecciones de la cuenta

- Contraseñas con hash bcrypt; sesiones con token JWT de 60 minutos.
- **Suspensión:** el administrador puede suspender una cuenta; pierde la sesión en la siguiente petición (en el escritorio, en la siguiente sincronización, ver arriba).
- Cambio de contraseña con límite de intentos (10 cada 15 minutos).

## Política de contraseñas

Toda contraseña **nueva** (crear un usuario, cambiarla, restablecerla por correo o crear el primer administrador de un equipo) debe tener:

- Entre 8 y 72 caracteres, sin espacios al inicio ni al final.
- Una letra minúscula, una mayúscula, un número y un símbolo (por ejemplo `- # ! @ $ %`).

Mientras se escribe, la aplicación marca qué reglas ya se cumplen, y cada campo de contraseña tiene su propio botón para verla u ocultarla. El servidor aplica las mismas reglas y responde `422` si no se cumplen (`backend/app/core/politica_contrasena.py`; la copia del lado de la aplicación está en `frontend/lib/features/core/politica_contrasena.dart`: hay que mantenerlas iguales).

El **inicio de sesión no la exige**: las contraseñas anteriores a la política siguen funcionando hasta que se cambien.
