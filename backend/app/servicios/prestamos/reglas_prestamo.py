"""Reglas de negocio que debe cumplir un usuario o material para prestarse."""
from typing import Sequence

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import configuracion
from app.core.constantes_inventario import TIPOS_BIBLIOGRAFICOS
from app.core.constantes_roles import ROLES_PERSONAL
from app.core.constantes_prestamo import (
    ESTADOS_QUE_OCUPAN_UNIDADES,
    PRESTAMO_PENDIENTE,
    PRESTAMO_VENCIDO,
)
from app.modelos.material import Material
from app.modelos.prestamo_cabecera import PrestamoCabecera
from app.modelos.prestamo_detalle import PrestamoDetalle
from app.modelos.usuario import Usuario
from app.servicios import ajustes_sistema_servicio
from app.servicios.prestamos import sancion_servicio

# Estados cuyos items cuentan contra el limite del usuario: lo que ya tiene
# reservado o en su poder, mas lo que tiene pendiente de revision.
_ESTADOS_PARA_LIMITE = (PRESTAMO_PENDIENTE, *ESTADOS_QUE_OCUPAN_UNIDADES)


def _conflicto(detalle: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detalle)


def validar_usuario_activo(usuario: Usuario) -> None:
    """El usuario debe existir, estar activo y no estar eliminado."""
    if usuario.eliminado or not usuario.activo:
        raise _conflicto("El usuario esta desactivado y no puede solicitar prestamos")


def contar_items_del_usuario(db: Session, usuario_id) -> int:
    """Cuenta los items sin devolver que el usuario tiene reservados, prestados o pendientes."""
    consulta = (
        select(func.count(PrestamoDetalle.id))
        .join(PrestamoCabecera, PrestamoCabecera.id == PrestamoDetalle.prestamo_cabecera_id)
        .where(
            PrestamoCabecera.usuario_id == usuario_id,
            PrestamoCabecera.estado.in_(_ESTADOS_PARA_LIMITE),
            PrestamoCabecera.eliminado == False,  # noqa: E712
            PrestamoDetalle.devolucion == None,  # noqa: E711
        )
    )
    return db.execute(consulta).scalar_one()


def tiene_items_sin_cerrar(db: Session, usuario_id=None, material_id=None) -> bool:
    """Indica si la persona o el material tienen items pendientes, reservados o sin devolver."""
    consulta = (
        select(func.count(PrestamoDetalle.id))
        .join(PrestamoCabecera, PrestamoCabecera.id == PrestamoDetalle.prestamo_cabecera_id)
        .where(
            PrestamoCabecera.estado.in_(_ESTADOS_PARA_LIMITE),
            PrestamoCabecera.eliminado == False,  # noqa: E712
            PrestamoDetalle.devolucion == None,  # noqa: E711
        )
    )
    if usuario_id is not None:
        consulta = consulta.where(PrestamoCabecera.usuario_id == usuario_id)
    if material_id is not None:
        consulta = consulta.where(PrestamoDetalle.material_id == material_id)
    return db.execute(consulta).scalar_one() > 0


def tiene_prestamos_vencidos(db: Session, usuario_id) -> bool:
    """Indica si el usuario tiene algun prestamo vencido sin resolver."""
    consulta = select(func.count(PrestamoCabecera.id)).where(
        PrestamoCabecera.usuario_id == usuario_id,
        PrestamoCabecera.estado == PRESTAMO_VENCIDO,
        PrestamoCabecera.eliminado == False,  # noqa: E712
    )
    return db.execute(consulta).scalar_one() > 0


def validar_usuario_puede_recibir(db: Session, usuario: Usuario) -> None:
    """Lo que se exige al aprobar o entregar: la situacion puede haber cambiado desde la solicitud."""
    validar_usuario_activo(usuario)

    # Multas vigentes: reposicion pendiente o suspension en curso.
    sancion_servicio.validar_sin_restriccion(db, usuario)

    if configuracion.BLOQUEAR_SI_HAY_VENCIDOS and tiene_prestamos_vencidos(db, usuario.id):
        raise _conflicto("El usuario tiene prestamos vencidos y debe devolverlos primero")


def validar_usuario_puede_pedir(db: Session, usuario: Usuario, cantidad_nueva: int) -> None:
    """Verifica que el usuario pueda pedir `cantidad_nueva` items mas.

    Aplica: usuario activo, sin prestamos vencidos (si esta configurado) y sin
    superar el maximo de items simultaneos.
    """
    validar_usuario_puede_recibir(db, usuario)

    actuales = contar_items_del_usuario(db, usuario.id)
    maximo = ajustes_sistema_servicio.max_items_por_persona(db)
    if actuales + cantidad_nueva > maximo:
        raise _conflicto(
            f"Se supera el maximo de {maximo} items simultaneos "
            f"(el usuario ya tiene {actuales})"
        )


def validar_materiales_disponibles(materiales: Sequence[Material]) -> None:
    """Cada material debe ser prestable y tener al menos un ejemplar disponible ahora."""
    for material in materiales:
        if not material.es_prestable:
            raise _conflicto(
                f"'{material.titulo}' ({material.codigo}) es solo para consulta en sala"
            )
        if material.cantidad_disponible < 1:
            raise _conflicto(
                f"'{material.titulo}' ({material.codigo}) no tiene ejemplares disponibles "
                f"(estado: {material.estado})"
            )


def validar_materiales_para_solicitante(usuario: Usuario, materiales: Sequence[Material]) -> None:
    """Un estudiante solo puede solicitar libros y revistas.

    Los equipos (proyectores, laptops...) los presta el personal en el mostrador.
    """
    if usuario.rol in ROLES_PERSONAL:
        return
    for material in materiales:
        if material.tipo_material not in TIPOS_BIBLIOGRAFICOS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"'{material.titulo}' no se puede solicitar desde la aplicacion; pidelo en la biblioteca",
            )
