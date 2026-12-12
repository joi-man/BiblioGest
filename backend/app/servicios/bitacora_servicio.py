from typing import Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from app.core.ordenamiento import aplicar_orden
from app.modelos.bitacora import BitacoraAccion


def registrar_accion(
    db: Session,
    usuario_id: Optional[UUID],
    accion: str,
    tabla_afectada: Optional[str] = None,
    registro_id: Optional[UUID] = None,
    detalles: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    confirmar: bool = True,
) -> BitacoraAccion:
    """Registrar una accion en la bitacora de auditoria.

    Con `confirmar=False` solo agrega el registro a la sesion (flush) y deja el
    commit al llamador, para que la accion y su auditoria queden en una unica
    transaccion.
    """
    bitacora = BitacoraAccion(
        usuario_id=usuario_id,
        accion=accion,
        tabla_afectada=tabla_afectada,
        registro_id=registro_id,
        detalles=detalles,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(bitacora)
    if confirmar:
        db.commit()
        db.refresh(bitacora)
    else:
        db.flush()
    return bitacora


def registrar_login(
    db: Session,
    usuario_id: UUID,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> BitacoraAccion:
    """Registrar un inicio de sesion exitoso."""
    return registrar_accion(
        db=db,
        usuario_id=usuario_id,
        accion="LOGIN",
        tabla_afectada="usuarios",
        registro_id=usuario_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def registrar_login_fallido(
    db: Session,
    correo_electronico: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> BitacoraAccion:
    """Registrar un intento de login fallido."""
    return registrar_accion(
        db=db,
        usuario_id=None,
        accion="LOGIN_FAILED",
        tabla_afectada="usuarios",
        detalles={"correo_electronico": correo_electronico},
        ip_address=ip_address,
        user_agent=user_agent,
    )


def registrar_logout(
    db: Session,
    usuario_id: UUID,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> BitacoraAccion:
    """Registrar un cierre de sesion."""
    return registrar_accion(
        db=db,
        usuario_id=usuario_id,
        accion="LOGOUT",
        tabla_afectada="usuarios",
        registro_id=usuario_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def ORDENABLES_BITACORA(Usuario):
    """Columnas por las que se puede ordenar la bitacora."""
    from sqlalchemy import func

    return {
        "fecha": BitacoraAccion.fecha_accion,
        "persona": [func.lower(Usuario.apellido), func.lower(Usuario.nombre)],
        "accion": BitacoraAccion.accion,
        "sobre": BitacoraAccion.tabla_afectada,
        "direccion": BitacoraAccion.ip_address,
    }


def _consulta_bitacora(accion=None, tabla=None, texto=None, desde=None, hasta=None, orden=None):
    """La bitacora filtrada y ordenada (lo mas reciente primero salvo que se pida otro orden).

    `texto` busca por nombre, usuario o documento de quien hizo la accion;
    `desde` y `hasta` son dias (incluidos) en hora de Paraguay.
    """
    from datetime import timedelta

    from sqlalchemy import or_, select

    from app.core.hora_paraguay import inicio_de_dia_utc
    from app.modelos.usuario import Usuario

    consulta = select(BitacoraAccion).outerjoin(Usuario, Usuario.id == BitacoraAccion.usuario_id)
    if accion:
        consulta = consulta.where(BitacoraAccion.accion == accion)
    if tabla:
        consulta = consulta.where(BitacoraAccion.tabla_afectada == tabla)
    if desde:
        consulta = consulta.where(BitacoraAccion.fecha_accion >= inicio_de_dia_utc(desde))
    if hasta:
        consulta = consulta.where(BitacoraAccion.fecha_accion < inicio_de_dia_utc(hasta + timedelta(days=1)))
    if texto and texto.strip():
        patron = f"%{texto.strip()}%"
        consulta = consulta.where(
            or_(
                (Usuario.nombre + " " + Usuario.apellido).ilike(patron),
                Usuario.username.ilike(patron),
                Usuario.numero_documento.ilike(patron),
            )
        )
    consulta = consulta.order_by(BitacoraAccion.fecha_accion.desc(), BitacoraAccion.id)
    if orden is not None:
        consulta = aplicar_orden(consulta, orden, ORDENABLES_BITACORA(Usuario), BitacoraAccion.id)
    return consulta


def buscar(db: Session, pagina: int, tamano: int, accion=None, tabla=None, texto=None, desde=None, hasta=None, orden=None):
    """Una pagina de la bitacora, de lo mas reciente a lo mas antiguo."""
    from app.core.paginacion import paginar

    return paginar(db, _consulta_bitacora(accion, tabla, texto, desde, hasta, orden), pagina, tamano)


def listar_todas(db: Session, limite: int, accion=None, tabla=None, texto=None, desde=None, hasta=None, orden=None):
    """Hasta `limite` acciones con los mismos filtros y orden del listado (para exportar)."""
    consulta = _consulta_bitacora(accion, tabla, texto, desde, hasta, orden)
    return list(db.execute(consulta.limit(limite)).scalars().all())


def acciones_registradas(db: Session) -> list:
    """Los tipos de accion que ya aparecen en la bitacora (para el filtro)."""
    from sqlalchemy import select

    return list(db.execute(select(BitacoraAccion.accion).distinct().order_by(BitacoraAccion.accion)).scalars().all())
