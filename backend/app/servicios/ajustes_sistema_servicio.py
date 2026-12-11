"""Ajustes del sistema que cambia un administrador (hoy, el limite de materiales por persona)."""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import configuracion
from app.modelos.ajuste_sistema import AjusteSistema
from app.modelos.usuario import Usuario
from app.servicios import bitacora_servicio

CLAVE_MAX_ITEMS = "max_prestamos_activos"
MAXIMO_PERMITIDO = 20


def _fila(db: Session, clave: str):
    return db.execute(
        select(AjusteSistema).where(AjusteSistema.clave == clave, AjusteSistema.eliminado == False)  # noqa: E712
    ).scalars().first()


def max_items_por_persona(db: Session) -> int:
    """Materiales que una persona puede tener a la vez (reservados, pendientes o prestados)."""
    fila = _fila(db, CLAVE_MAX_ITEMS)
    if fila is not None:
        try:
            return int(fila.valor)
        except ValueError:
            pass
    return configuracion.MAX_PRESTAMOS_ACTIVOS


def guardar_max_items(db: Session, valor: int, administrador: Usuario) -> int:
    if valor < 1 or valor > MAXIMO_PERMITIDO:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"El limite debe estar entre 1 y {MAXIMO_PERMITIDO}"
        )
    anterior = max_items_por_persona(db)
    fila = _fila(db, CLAVE_MAX_ITEMS)
    if fila is None:
        db.add(AjusteSistema(clave=CLAVE_MAX_ITEMS, valor=str(valor)))
    else:
        fila.valor = str(valor)
    bitacora_servicio.registrar_accion(
        db=db, usuario_id=administrador.id, accion="AJUSTE_CAMBIADO", tabla_afectada="ajustes_sistema",
        registro_id=None, detalles={"clave": CLAVE_MAX_ITEMS, "antes": anterior, "despues": valor},
        confirmar=False,
    )
    db.commit()
    return valor
