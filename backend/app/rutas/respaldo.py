"""Respaldo de la base de datos (solo administradores)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import obtener_db
from app.core.dependencias import require_role
from app.modelos.usuario import Usuario
from app.rutas.dependencias_listados import respuesta_de_descarga
from app.servicios import bitacora_servicio, respaldo_servicio
from app.servicios.exportacion.exportador import ArchivoExportado

router = APIRouter(prefix="/api/respaldo", tags=["Respaldo"])


@router.get("/")
def descargar_respaldo(
    db: Session = Depends(obtener_db),
    admin: Usuario = Depends(require_role(["admin"])),
):
    """Descarga todos los datos del sistema en un archivo comprimido."""
    contenido = respaldo_servicio.generar(db)
    bitacora_servicio.registrar_accion(
        db=db,
        usuario_id=admin.id,
        accion="RESPALDO_DESCARGADO",
        tabla_afectada="respaldo",
        registro_id=None,
        detalles={"bytes": len(contenido)},
    )
    return respuesta_de_descarga(
        ArchivoExportado(contenido, "application/gzip", respaldo_servicio.nombre_archivo())
    )
