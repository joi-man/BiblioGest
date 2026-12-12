"""Multas como sanciones: registrarlas, cumplirlas y saber si alguien esta restringido.

El sistema NO decide como se resuelve una multa (reponer el material, pagar su
costo, entregar uno nuevo, otras consecuencias de la institucion): solo marca
correctamente quien esta multado y, mientras lo este, no deja que pida mas
materiales. Distinto del calculo de montos de `multa_servicio`.
"""
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core import reloj
from app.core.constantes_prestamo import (
    CONDICION_DANO_MAYOR,
    CONDICION_PERDIDO,
    MAX_DIAS_SUSPENSION,
    MULTA_ANULADA,
    MULTA_CUMPLIDA,
    MULTA_PENDIENTE,
    MULTA_REPOSICION,
    MULTA_SUSPENSION,
    MOTIVOS_MULTA,
    RESOLUCIONES_MULTA,
    TIPOS_MULTA,
)
from app.core.ordenamiento import Orden, aplicar_orden
from app.core.paginacion import paginar
from app.modelos.multa import Multa
from app.modelos.usuario import Usuario
from app.servicios import bitacora_servicio


def esta_vigente(multa: Multa, ahora: datetime) -> bool:
    """Una multa vigente es la que hoy impide pedir materiales."""
    if multa.eliminado or multa.estado != MULTA_PENDIENTE:
        return False
    if multa.tipo == MULTA_SUSPENSION:
        return multa.bloqueado_hasta is not None and multa.bloqueado_hasta > ahora
    return True


def listar(
    db: Session, usuario_id: Optional[UUID] = None, estado: Optional[str] = None
) -> List[Multa]:
    consulta = select(Multa).where(Multa.eliminado == False)  # noqa: E712
    if usuario_id is not None:
        consulta = consulta.where(Multa.usuario_id == usuario_id)
    if estado is not None:
        consulta = consulta.where(Multa.estado == estado)
    return list(db.execute(consulta.order_by(Multa.fecha_creacion.desc())).scalars())


# Columnas por las que se puede ordenar la vista central de multas.
ORDENABLES = {
    "persona": [func.lower(Usuario.apellido), func.lower(Usuario.nombre)],
    "documento": Usuario.numero_documento,
    "tipo": Multa.tipo,
    "motivo": Multa.motivo,
    "desde": Multa.fecha_creacion,
    "estado": [Multa.estado, Multa.bloqueado_hasta],
}


def _consulta_central(
    solo_vigentes: bool = True,
    estado: Optional[str] = None,
    texto: Optional[str] = None,
    orden: Orden = Orden(),
):
    """Multas de todas las personas, con su usuario.

    `solo_vigentes` deja las que hoy impiden pedir materiales; sin el, `estado` filtra.
    """
    consulta = (
        select(Multa)
        .join(Usuario, Usuario.id == Multa.usuario_id)
        .where(Multa.eliminado == False)  # noqa: E712
    )
    if solo_vigentes:
        consulta = consulta.where(
            Multa.estado == MULTA_PENDIENTE,
            or_(Multa.tipo == MULTA_REPOSICION, Multa.bloqueado_hasta > reloj.ahora_utc()),
        )
    elif estado:
        consulta = consulta.where(Multa.estado == estado)
    if texto and texto.strip():
        patron = f"%{texto.strip()}%"
        consulta = consulta.where(
            or_(
                (Usuario.nombre + " " + Usuario.apellido).ilike(patron),
                Usuario.username.ilike(patron),
                Usuario.numero_documento.ilike(patron),
            )
        )
    consulta = consulta.order_by(Multa.fecha_creacion.desc(), Multa.id)
    return aplicar_orden(consulta, orden, ORDENABLES, Multa.id)


def buscar(
    db: Session,
    pagina: int,
    tamano: int,
    solo_vigentes: bool = True,
    estado: Optional[str] = None,
    texto: Optional[str] = None,
    orden: Orden = Orden(),
):
    """Una pagina de multas de todas las personas, para la vista central."""
    return paginar(db, _consulta_central(solo_vigentes, estado, texto, orden), pagina, tamano)


def listar_todas(
    db: Session,
    limite: int,
    solo_vigentes: bool = True,
    estado: Optional[str] = None,
    texto: Optional[str] = None,
    orden: Orden = Orden(),
):
    """Hasta `limite` multas con los mismos filtros y orden de la vista central (para exportar)."""
    consulta = _consulta_central(solo_vigentes, estado, texto, orden)
    return list(db.execute(consulta.limit(limite)).scalars().all())


def vigentes_del_usuario(db: Session, usuario_id, ahora: Optional[datetime] = None) -> List[Multa]:
    ahora = ahora or reloj.ahora_utc()
    return [m for m in listar(db, usuario_id, MULTA_PENDIENTE) if esta_vigente(m, ahora)]


def ids_con_multa_vigente(db: Session, usuario_ids: list) -> set:
    """De estos usuarios, los que hoy tienen alguna multa vigente (una sola consulta)."""
    if not usuario_ids:
        return set()
    ahora = reloj.ahora_utc()
    consulta = select(Multa).where(
        Multa.usuario_id.in_(usuario_ids),
        Multa.estado == MULTA_PENDIENTE,
        Multa.eliminado == False,  # noqa: E712
    )
    return {m.usuario_id for m in db.execute(consulta).scalars() if esta_vigente(m, ahora)}


def restriccion(db: Session, usuario_id, ahora: Optional[datetime] = None) -> Optional[str]:
    """Texto que explica por que no puede pedir materiales, o None si puede."""
    ahora = ahora or reloj.ahora_utc()
    vigentes = vigentes_del_usuario(db, usuario_id, ahora)
    pendientes = [m for m in vigentes if m.tipo == MULTA_REPOSICION]
    if pendientes:
        return "Tiene una multa pendiente de cumplir: debe resolverla en la biblioteca para volver a pedir materiales"
    if vigentes:
        hasta = max(m.bloqueado_hasta for m in vigentes)
        return f"Esta suspendido para pedir materiales hasta el {hasta:%d/%m/%Y %H:%M} (UTC)"
    return None


def validar_sin_restriccion(db: Session, usuario: Usuario) -> None:
    motivo = restriccion(db, usuario.id)
    if motivo:
        raise HTTPException(status.HTTP_409_CONFLICT, motivo)


def crear(
    db: Session,
    personal: Usuario,
    usuario_id: UUID,
    tipo: str,
    motivo: str,
    descripcion: Optional[str] = None,
    dias: Optional[int] = None,
    prestamo_detalle_id: Optional[UUID] = None,
    confirmar: bool = True,
) -> Multa:
    if tipo not in TIPOS_MULTA or motivo not in MOTIVOS_MULTA:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tipo o motivo de multa no valido")
    if db.get(Usuario, usuario_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado")

    hasta = None
    if tipo == MULTA_SUSPENSION:
        if not dias or dias < 1 or dias > MAX_DIAS_SUSPENSION:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"La suspension debe durar entre 1 y {MAX_DIAS_SUSPENSION} dias",
            )
        hasta = reloj.ahora_utc() + timedelta(days=dias)

    multa = Multa(
        usuario_id=usuario_id,
        prestamo_detalle_id=prestamo_detalle_id,
        tipo=tipo,
        motivo=motivo,
        descripcion=descripcion,
        bloqueado_hasta=hasta,
        estado=MULTA_PENDIENTE,
        creada_por_id=personal.id,
    )
    db.add(multa)
    db.flush()
    bitacora_servicio.registrar_accion(
        db=db, usuario_id=personal.id, accion="MULTA_CREADA", tabla_afectada="multas",
        registro_id=multa.id,
        detalles={"usuario_id": str(usuario_id), "tipo": tipo, "motivo": motivo},
        confirmar=False,
    )
    if confirmar:
        db.commit()
        db.refresh(multa)
    return multa


def multar_por_devolucion(db: Session, personal: Usuario, usuario_id, detalle_id, condicion: str) -> None:
    """Un material perdido o con dano mayor deja una multa de reposicion pendiente.

    No se confirma aqui: va en la misma transaccion que la devolucion.
    """
    if condicion in (CONDICION_PERDIDO, CONDICION_DANO_MAYOR):
        crear(
            db, personal, usuario_id, MULTA_REPOSICION, condicion,
            descripcion="Registrada al recibir el material",
            prestamo_detalle_id=detalle_id, confirmar=False,
        )


def _obtener_pendiente(db: Session, multa_id: UUID) -> Multa:
    multa = db.get(Multa, multa_id)
    if multa is None or multa.eliminado:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Multa no encontrada")
    if multa.estado != MULTA_PENDIENTE:
        raise HTTPException(status.HTTP_409_CONFLICT, f"La multa ya esta {multa.estado}")
    return multa


def cumplir(
    db: Session,
    personal: Usuario,
    multa_id: UUID,
    resolucion: str,
    observaciones: Optional[str],
    monto: Optional[Decimal] = None,
) -> Multa:
    if resolucion not in RESOLUCIONES_MULTA:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Resolucion no valida")
    if resolucion == "pago_costo" and monto is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Indica el monto que se pago")
    if resolucion != "pago_costo":
        monto = None  # el monto solo tiene sentido cuando se pago
    multa = _obtener_pendiente(db, multa_id)
    multa.estado = MULTA_CUMPLIDA
    multa.resolucion = resolucion
    multa.monto_pagado = monto
    multa.observaciones_resolucion = observaciones
    multa.fecha_resolucion = reloj.ahora_utc()
    multa.resuelta_por_id = personal.id
    _registrar_cierre(db, personal, multa, "MULTA_CUMPLIDA",
        {"resolucion": resolucion, **({"monto": str(monto)} if monto is not None else {})})
    db.commit()
    db.refresh(multa)
    return multa


def anular(db: Session, personal: Usuario, multa_id: UUID, motivo: str) -> Multa:
    multa = _obtener_pendiente(db, multa_id)
    multa.estado = MULTA_ANULADA
    multa.observaciones_resolucion = motivo
    multa.fecha_resolucion = reloj.ahora_utc()
    multa.resuelta_por_id = personal.id
    _registrar_cierre(db, personal, multa, "MULTA_ANULADA", {"motivo": motivo})
    db.commit()
    db.refresh(multa)
    return multa


def _registrar_cierre(db: Session, personal: Usuario, multa: Multa, accion: str, detalles: dict) -> None:
    bitacora_servicio.registrar_accion(
        db=db, usuario_id=personal.id, accion=accion, tabla_afectada="multas",
        registro_id=multa.id, detalles=detalles, confirmar=False,
    )
