from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core import reloj
from app.core.database import obtener_db
from app.core.dependencias import obtener_usuario_actual, require_role
from app.esquemas.multa import (
    MultaAnular,
    MultaCrear,
    MultaConPersona,
    MultaCumplir,
    MultaRespuesta,
    ResumenMultas,
)
from app.esquemas.paginacion import Pagina
from app.modelos.usuario import Usuario
from app.rutas.dependencias_prestamos import vencimientos_al_dia
from app.core.ordenamiento import Orden
from app.rutas.dependencias_listados import (
    ParametrosPagina,
    armar_pagina,
    parametros_orden,
    parametros_pagina,
    respuesta_de_descarga,
)
from app.servicios.exportacion.exportador import exportar
from app.servicios.exportacion.listados_exportacion import tabla_de_multas
from app.servicios.exportacion.tabla_exportable import MAX_FILAS_EXPORTACION
from app.servicios.prestamos import sancion_servicio

router = APIRouter(
    prefix="/api/multas",
    tags=["Multas"],
    dependencies=[Depends(vencimientos_al_dia)],
)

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


@router.get("/", response_model=Pagina[MultaConPersona])
def listar_multas(
    vigentes: bool = Query(True, description="Solo las que hoy impiden pedir materiales"),
    estado: Optional[str] = Query(None, description="pendiente, cumplida o anulada (si vigentes=false)"),
    q: Optional[str] = Query(None, description="Nombre, usuario o documento"),
    paginacion: ParametrosPagina = Depends(parametros_pagina),
    orden: Orden = Depends(parametros_orden),
    db: Session = Depends(obtener_db),
    personal: Usuario = Depends(_personal),
):
    """Vista central: las multas de todas las personas."""
    multas, total = sancion_servicio.buscar(
        db, paginacion.pagina, paginacion.tamano, solo_vigentes=vigentes, estado=estado, texto=q, orden=orden
    )
    filas = []
    for multa in multas:
        fila = MultaConPersona.model_validate(multa)
        fila.vigente = sancion_servicio.esta_vigente(multa, reloj.ahora_utc())
        fila.persona = f"{multa.usuario.nombre} {multa.usuario.apellido}"
        fila.username = multa.usuario.username
        fila.numero_documento = multa.usuario.numero_documento
        filas.append(fila)
    return armar_pagina(filas, total, paginacion)


@router.get("/exportar")
def exportar_multas(
    formato: str = Query("xlsx", description="xlsx, pdf o csv"),
    vigentes: bool = Query(True),
    estado: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    orden: Orden = Depends(parametros_orden),
    db: Session = Depends(obtener_db),
    personal: Usuario = Depends(_personal),
):
    """Descarga las multas con los mismos filtros y orden de la vista central."""
    multas = sancion_servicio.listar_todas(
        db, MAX_FILAS_EXPORTACION, solo_vigentes=vigentes, estado=estado, texto=q, orden=orden
    )
    filtro = "Vigentes" if vigentes else {"cumplida": "Cumplidas", "anulada": "Anuladas"}.get(estado or "", "Todas")
    return respuesta_de_descarga(exportar(tabla_de_multas(multas, filtro, q), formato, "multas"))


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
    return _respuesta(sancion_servicio.cumplir(
            db, personal, multa_id, datos.resolucion, datos.observaciones, datos.monto
        ))


@router.post("/{multa_id}/anular", response_model=MultaRespuesta)
def anular_multa(
    multa_id: UUID, datos: MultaAnular,
    db: Session = Depends(obtener_db), personal: Usuario = Depends(_personal),
):
    """Anula una multa registrada por error o perdonada."""
    return _respuesta(sancion_servicio.anular(db, personal, multa_id, datos.motivo))
