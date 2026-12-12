from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import obtener_db
from app.core.dependencias import require_role
from app.esquemas.bitacora import BitacoraRespuesta
from app.esquemas.paginacion import Pagina
from app.modelos.usuario import Usuario
from app.core.ordenamiento import Orden
from app.rutas.dependencias_listados import ParametrosPagina, armar_pagina, parametros_orden, parametros_pagina
from app.servicios import bitacora_servicio

router = APIRouter(prefix="/api/bitacora", tags=["Bitacora"])

# La bitacora es de auditoria: solo la ve el administrador.
_admin = require_role(["admin"])


@router.get("/", response_model=Pagina[BitacoraRespuesta])
def listar_bitacora(
    accion: Optional[str] = Query(None, description="Tipo de accion, por ejemplo LOGIN_FAILED"),
    tabla: Optional[str] = Query(None, description="Tabla afectada"),
    q: Optional[str] = Query(None, description="Nombre, usuario o documento de quien la hizo"),
    desde: Optional[date] = Query(None, description="Desde este dia (AAAA-MM-DD), incluido"),
    hasta: Optional[date] = Query(None, description="Hasta este dia (AAAA-MM-DD), incluido"),
    paginacion: ParametrosPagina = Depends(parametros_pagina),
    orden: Orden = Depends(parametros_orden),
    db: Session = Depends(obtener_db),
    _admin_actual: Usuario = Depends(_admin),
):
    """Las acciones registradas, de la mas reciente a la mas antigua."""
    if desde and hasta and desde > hasta:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "La fecha 'desde' no puede ser posterior a 'hasta'"
        )
    filas, total = bitacora_servicio.buscar(
        db, paginacion.pagina, paginacion.tamano,
        accion=accion, tabla=tabla, texto=q, desde=desde, hasta=hasta, orden=orden,
    )
    items = []
    for fila in filas:
        dato = BitacoraRespuesta.model_validate(fila, from_attributes=True)
        if fila.usuario is not None:
            dato.persona = f"{fila.usuario.nombre} {fila.usuario.apellido}"
            dato.username = fila.usuario.username
        items.append(dato)
    return armar_pagina(items, total, paginacion)


@router.get("/acciones", response_model=List[str])
def acciones_registradas(db: Session = Depends(obtener_db), _admin_actual: Usuario = Depends(_admin)):
    """Tipos de accion que existen en la bitacora, para el filtro."""
    return bitacora_servicio.acciones_registradas(db)
