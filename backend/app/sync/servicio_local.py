"""Equipo: configuracion inicial y estado del ejecutable de escritorio."""
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core import reloj
from app.core.seguridad import hashear_contrasena
from app.modelos.sincronizacion import ConfiguracionLocal, SyncLote
from app.modelos.usuario import Usuario
from app.sync import copias, estado_local
from app.sync.captura import aplicando_datos_del_servidor
from app.sync.cliente_central import (
    ErrorCredenciales,
    ErrorDireccionIncorrecta,
    ErrorServidor,
    ErrorSinConexion,
)
from app.sync.motor import (
    MotorSincronizacion,
    SincronizacionEnCurso,
    SinSesionCentral,
    contar_pendientes,
)
from app.sync.tablas import PERSONAL, TABLAS


def hay_usuarios(db: Session) -> bool:
    return db.execute(select(func.count()).select_from(Usuario)).scalar_one() > 0


def estado(db: Session, motor: MotorSincronizacion) -> Dict[str, Any]:
    """Lo que la pantalla necesita saber: configuracion, conexion y trabajo pendiente."""
    pendientes, conflictos = contar_pendientes(db)
    return {
        "modo": "local",
        "configurado": hay_usuarios(db),
        "servidor_url": estado_local.servidor_url(db),
        "conectado": motor.conectado,
        "sincronizando": motor.sincronizando,
        "pendientes": pendientes,
        "conflictos": conflictos,
        "ultima_sincronizacion": estado_local.leer(db, estado_local.CLAVE_ULTIMA_SINCRONIZACION),
        "ultimo_error": estado_local.leer(db, estado_local.CLAVE_ULTIMO_ERROR),
        "requiere_inicio_de_sesion": (
            estado_local.servidor_url(db) is not None and motor.credenciales.obtener() is None
        ),
        "sesion_rechazada": motor.credenciales.motivo_rechazo,
    }


def configurar_solo_local(db: Session, datos: Dict[str, Any]) -> Usuario:
    """Crea el primer administrador de un equipo que trabajara sin servidor."""
    if hay_usuarios(db):
        raise HTTPException(status.HTTP_409_CONFLICT, "Este equipo ya esta configurado")

    admin = Usuario(
        username=datos["username"],
        correo_electronico=datos["correo_electronico"],
        contrasena_hash=hashear_contrasena(datos["contrasena"]),
        numero_documento=datos["numero_documento"],
        nombre=datos["nombre"],
        apellido=datos["apellido"],
        rol="admin",
        activo=True,
    )
    db.add(admin)
    db.commit()
    return admin


def vaciar_datos(db: Session) -> None:
    """Borra los datos replicados, la bandeja de salida y los cursores de descarga."""
    with aplicando_datos_del_servidor(db):
        for tabla in reversed(TABLAS):
            db.execute(delete(tabla.modelo))
        db.execute(delete(SyncLote))
        db.commit()
    estado_local.borrar_cursores(db)


def conectar_servidor(
    db: Session,
    motor: MotorSincronizacion,
    url: str,
    usuario: str,
    contrasena: str,
    reemplazar_datos_locales: bool,
) -> None:
    """Une este equipo a un servidor y descarga sus datos.

    `usuario` y `contrasena` son de una cuenta del servidor: los usuarios creados en
    este equipo no hacen falta alli. Los datos que tuviera el equipo se guardan en
    una copia y se reemplazan por los del servidor (no se envian); por eso hace falta
    confirmarlo. Si la descarga falla, el equipo vuelve a quedar como estaba.
    """
    url = url.strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "La direccion debe empezar con http:// o https://")

    cliente = motor.crear_cliente(url)
    try:
        datos_usuario = cliente.iniciar_sesion(usuario, contrasena)
    except ErrorSinConexion:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "No se pudo conectar con el servidor")
    except ErrorCredenciales:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Usuario o contraseña incorrectos en el servidor. Usa una cuenta del servidor: "
            "los usuarios creados en este equipo no existen allí.",
        )
    except ErrorDireccionIncorrecta as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error))
    except ErrorServidor as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"El servidor respondio con un error: {error}")
    finally:
        cliente.cerrar()

    if datos_usuario["rol"] not in PERSONAL:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo el personal de la biblioteca puede usar este programa")

    if hay_usuarios(db) and not reemplazar_datos_locales:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Este equipo ya tiene datos propios. Al conectarlo se reemplazaran por los del servidor.",
        )

    copia = copias.crear(db, copias.ANTES_DE_CONECTAR) if hay_usuarios(db) else None
    url_anterior = estado_local.servidor_url(db)

    vaciar_datos(db)
    estado_local.escribir(db, estado_local.CLAVE_SERVIDOR_URL, url)
    motor.credenciales.recordar(usuario, contrasena)
    try:
        motor.sincronizar()
    except (SincronizacionEnCurso, ErrorSinConexion, ErrorCredenciales, ErrorServidor):
        _deshacer_conexion(db, motor, copia, url_anterior)
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "No se pudieron descargar los datos del servidor. El equipo quedó como estaba.",
        )


def _deshacer_conexion(
    db: Session, motor: MotorSincronizacion, copia: Optional[Dict[str, Any]], url_anterior: Optional[str]
) -> None:
    motor.credenciales.olvidar()
    motor.conectado = None
    if copia is not None:
        with motor.en_exclusiva():
            copias.restaurar(db, copia["id"], mantener_servidor=url_anterior is not None)
    else:
        vaciar_datos(db)
        estado_local.escribir(db, estado_local.CLAVE_SERVIDOR_URL, None)
    estado_local.escribir(db, estado_local.CLAVE_ULTIMO_ERROR, None)


def desconectar_servidor(db: Session, motor: MotorSincronizacion, volver_a_locales: bool = False) -> None:
    """El equipo pasa a trabajar solo.

    Sigue con los datos que bajo del servidor o, con `volver_a_locales`, recupera los
    que tenia antes de conectarse. Antes intenta enviar lo pendiente y guarda una copia.
    """
    previa = copias.copia_local_previa(db)
    if volver_a_locales and previa is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Este equipo no tiene datos locales anteriores a la conexión"
        )
    try:
        motor.sincronizar()
    except (SincronizacionEnCurso, SinSesionCentral, ErrorSinConexion, ErrorCredenciales, ErrorServidor):
        pass  # lo que no se pudo enviar queda en la copia
    copias.crear(db, copias.ANTES_DE_DESCONECTAR, conservar=[previa["id"]] if previa else [])

    with motor.en_exclusiva():
        estado_local.escribir(db, estado_local.CLAVE_SERVIDOR_URL, None)
        estado_local.escribir(db, estado_local.CLAVE_ULTIMO_ERROR, None)
        db.execute(delete(SyncLote))  # ya no hay a donde enviarlos
        db.commit()
        estado_local.borrar_cursores(db)
        motor.credenciales.olvidar()
        motor.conectado = None
        if volver_a_locales:
            copias.restaurar(db, previa["id"])


def restaurar_copia(db: Session, motor: MotorSincronizacion, copia_id: str) -> None:
    """Vuelve a una copia. Solo en local: conectado al servidor mandan sus datos."""
    if estado_local.servidor_url(db):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Desconecta el equipo del servidor antes de restaurar una copia: "
            "mientras está conectado mandan los datos del servidor.",
        )
    with motor.en_exclusiva():
        copias.crear(db, copias.ANTES_DE_RESTAURAR, conservar=[copia_id])
        copias.restaurar(db, copia_id)
        motor.credenciales.olvidar()
        motor.conectado = None


def consultar_servidor_al_iniciar_sesion(
    db: Session, motor: MotorSincronizacion, identificador: str, contrasena: str
) -> None:
    """Antes de validar en el equipo, pregunta al servidor y trae sus novedades.

    - El servidor acepta: se recuerdan las credenciales y se sincroniza, asi que usuarios
      nuevos y contrasenas cambiadas llegan antes de validar la copia local.
    - El servidor rechaza (usuario eliminado o contrasena cambiada): no se entra con la
      copia local, que esta desactualizada. Excepcion: un usuario creado en este equipo
      que aun no se envio, que el servidor todavia no conoce.
    - Sin conexion u otro fallo: se sigue con la copia local para poder trabajar sin red.
    """
    url = estado_local.servidor_url(db)
    if not url:
        return

    cliente = motor.crear_cliente(url)
    try:
        datos_usuario = cliente.iniciar_sesion(identificador, contrasena)
        motor.conectado = True
    except ErrorCredenciales:
        motor.credenciales.olvidar()
        if _es_usuario_sin_enviar(db, identificador):
            return
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "El servidor no reconoce este usuario o contraseña (pudo eliminarse o cambiar su "
            "contraseña). Usa tus datos actuales o consulta a un administrador.",
        )
    except ErrorSinConexion:
        motor.conectado = False
        return
    except ErrorServidor as error:
        if error.codigo == status.HTTP_403_FORBIDDEN:  # cuenta suspendida en el servidor
            motor.credenciales.olvidar()
            raise HTTPException(status.HTTP_403_FORBIDDEN, str(error).split(": ", 1)[-1])
        return
    finally:
        cliente.cerrar()

    if datos_usuario["rol"] not in PERSONAL:
        return
    motor.credenciales.recordar(identificador, contrasena)
    try:
        motor.sincronizar()
    except (SincronizacionEnCurso, SinSesionCentral, ErrorSinConexion, ErrorCredenciales, ErrorServidor):
        pass  # el motor deja el motivo en el estado; el inicio de sesion sigue con la copia local


def _es_usuario_sin_enviar(db: Session, identificador: str) -> bool:
    """True si el usuario existe solo en este equipo y su alta aun no llego al servidor."""
    usuario = db.execute(
        select(Usuario).where(
            or_(
                func.lower(Usuario.correo_electronico) == identificador.strip().lower(),
                Usuario.username == identificador,
            ),
            Usuario.eliminado == False,  # noqa: E712
        )
    ).scalars().first()
    return usuario is not None and ("usuarios", str(usuario.id)) in estado_local.claves_sin_sincronizar(db)


def recordar_inicio_de_sesion(
    db: Session, motor: MotorSincronizacion, usuario: Usuario, identificador: str, contrasena: str
) -> None:
    """Guarda (en memoria) las credenciales de quien inicio sesion, para sincronizar con ellas."""
    if estado_local.servidor_url(db) and usuario.rol in PERSONAL:
        motor.credenciales.recordar(identificador, contrasena)
