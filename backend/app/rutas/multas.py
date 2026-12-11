from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core import reloj
from app.core.database import obtener_db
from app.core.dependencias import obtener_usuario_actual, require_role
from app.esquemas.multa import (
    MultaAnular,
    MultaCrear,
    MultaCumplir,
    MultaRespuesta,
    ResumenMultas,
)
from app.modelos.usuario import Usuario
from app.servicios.prestamos import sancion_servicio

router = APIRouter(prefix="/api/multas", tags=["Multas"])

_personal = require_role(["admin", "bibliotecario"])


def _respuesta(multa) -> MultaRespuesta:
    datos = MultaRespuesta.model_validate(multa)
    datos.vigente = sancion_servicio.esta_vigente(multa, reloj.ahora_utc())
    return datos


def _resumen(db: Session, usuario_id: UUID) -> ResumenMultas:
    return ResumenMultas(
        restriccion=sancion_servicio.restriccion(db, usuario_id),
        multas=[_respuesta(m) for m in sancion_servicio.listar(db, usuario_id)],
    )


@router.get("/mias", response_model=ResumenMultas)
def mis_multas(db: Session = Depends(obtener_db), usuario: Usuario = Depends(obtener_usuario_actual)):
    """Las multas de quien tiene la sesion iniciada."""
    return _resumen(db, usuario.id)


@router.get("/usuario/{usuario_id}", response_model=ResumenMultas)
def multas_de_un_usuario(
    usuario_id: UUID, db: Session = Depends(obtener_db), personal: Usuario = Depends(_personal)
):
    return _resumen(db, usuario_id)


@router.post("/", response_model=MultaRespuesta, status_code=status.HTTP_201_CREATED)
def crear_multa(
    datos: MultaCrear, db: Session = Depends(obtener_db), personal: Usuario = Depends(_personal)
):
    """Registra una multa: de reposicion (hasta cumplirla) o una suspension por dias."""
    if datos.tipo == "suspension" and not datos.dias:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Indica cuantos dias dura la suspension")
    return _respuesta(
        sancion_servicio.crear(
            db, personal, datos.usuario_id, datos.tipo, datos.motivo,
            datos.descripcion, datos.dias, datos.prestamo_detalle_id,
        )
    )


@router.post("/{multa_id}/cumplir", response_model=MultaRespuesta)
def cumplir_multa(
    multa_id: UUID, datos: MultaCumplir,
    db: Session = Depends(obtener_db), personal: Usuario = Depends(_personal),
):
    """Marca la multa como cumplida (la persona ya repuso, pago o devolvio lo que correspondia)."""
    return _respuesta(sancion_servicio.cumplir(db, personal, multa_id, datos.resolucion, datos.observaciones))


@router.post("/{multa_id}/anular", response_model=MultaRespuesta)
def anular_multa(
    multa_id: UUID, datos: MultaAnular,
    db: Session = Depends(obtener_db), personal: Usuario = Depends(_personal),
):
    """Anula una multa registrada por error o perdonada."""
    return _respuesta(sancion_servicio.anular(db, personal, multa_id, datos.motivo))
