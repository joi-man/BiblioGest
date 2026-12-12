"""Vencimientos: reservas que expiran y prestamos que pasan de plazo.

No hay tareas programadas: este modulo se ejecuta antes de cada consulta de
prestamos (ver la dependencia de las rutas), asi el estado siempre esta al dia.
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import reloj
from app.sync import captura
from app.core.constantes_prestamo import (
    MULTA_CUMPLIDA,
    MULTA_PENDIENTE,
    MULTA_SUSPENSION,
    PRESTAMO_ACTIVO,
    PRESTAMO_APROBADO,
    PRESTAMO_CANCELADO,
    RESOLUCION_VENCIO_PLAZO,
)
from app.modelos.multa import Multa
from app.modelos.prestamo_cabecera import PrestamoCabecera
from app.servicios.prestamos import (
    estado_prestamo_servicio,
    maquina_estados,
    material_estado_servicio,
)

MOTIVO_RESERVA_EXPIRADA = "La reserva no se retiro a tiempo"


def _expirar_reservas(db: Session, ahora: datetime) -> int:
    """Cancela las reservas aprobadas cuyo plazo de retiro ya paso y libera sus unidades."""
    consulta = (
        select(PrestamoCabecera)
        .where(
            PrestamoCabecera.estado == PRESTAMO_APROBADO,
            PrestamoCabecera.fecha_retiro_limite < ahora,
            PrestamoCabecera.eliminado == False,  # noqa: E712
        )
        .with_for_update(skip_locked=True)
    )
    reservas = list(db.execute(consulta).scalars().all())

    for prestamo in reservas:
        maquina_estados.validar_transicion(prestamo.estado, PRESTAMO_CANCELADO)
        prestamo.estado = PRESTAMO_CANCELADO
        prestamo.motivo_rechazo = MOTIVO_RESERVA_EXPIRADA
        material_estado_servicio.recalcular(  # libera los ejemplares reservados
            db, [d.material for d in prestamo.detalles], ahora
        )
    return len(reservas)


def _marcar_vencidos(db: Session, ahora: datetime) -> int:
    """Marca como vencidos los prestamos activos con algun item pasado de plazo."""
    consulta = (
        select(PrestamoCabecera)
        .where(
            PrestamoCabecera.estado == PRESTAMO_ACTIVO,
            PrestamoCabecera.fecha_devolucion_esperada < ahora,
            PrestamoCabecera.eliminado == False,  # noqa: E712
        )
        .with_for_update(skip_locked=True)
    )
    prestamos = list(db.execute(consulta).scalars().all())

    for prestamo in prestamos:
        estado_prestamo_servicio.recalcular(prestamo, ahora)
        material_estado_servicio.recalcular(  # prestados -> vencidos
            db, [d.material for d in prestamo.detalles if not d.devuelto], ahora
        )
    return len(prestamos)


def _cerrar_suspensiones_vencidas(db: Session, ahora: datetime) -> int:
    """Pasa a `cumplida` las suspensiones cuya fecha ya llego.

    Una suspension que llego a su fecha ya no impide pedir materiales (eso lo
    decide la fecha); aqui solo se le da el estado que le corresponde, con la
    fecha en que termino, para que el historial no las muestre como pendientes.
    """
    consulta = select(Multa).where(
        Multa.tipo == MULTA_SUSPENSION,
        Multa.estado == MULTA_PENDIENTE,
        Multa.bloqueado_hasta < ahora,
        Multa.eliminado == False,  # noqa: E712
    )
    vencidas = list(db.execute(consulta).scalars().all())
    for multa in vencidas:
        multa.estado = MULTA_CUMPLIDA
        multa.resolucion = RESOLUCION_VENCIO_PLAZO
        multa.fecha_resolucion = multa.bloqueado_hasta
    return len(vencidas)


def actualizar_vencimientos(db: Session) -> int:
    """Expira reservas, marca vencidos y cierra suspensiones. Devuelve cuantas filas cambiaron."""
    ahora = reloj.ahora_utc()
    cambios = (
        _expirar_reservas(db, ahora)
        + _marcar_vencidos(db, ahora)
        + _cerrar_suspensiones_vencidas(db, ahora)
    )
    if cambios:
        # Lo decide el reloj, no una persona: si hay conflicto al sincronizar se descarta.
        captura.marcar_como_automatico(db)
        db.commit()
    return cambios
