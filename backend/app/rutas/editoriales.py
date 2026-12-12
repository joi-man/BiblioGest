"""Mantenimiento de editoriales (solo personal; renombrar, solo administradores)."""
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.constantes_roles import ROLES_PERSONAL
from app.core.database import obtener_db
from app.core.dependencias import require_role
from app.modelos.usuario import Usuario
from app.servicios import editorial_servicio

router = APIRouter(prefix="/api/editoriales", tags=["Editoriales"])


class EditorialRespuesta(BaseModel):
    nombre: str
    materiales: int


class EditorialRenombrar(BaseModel):
    actual: str = Field(..., min_length=1)
    nuevo: str = Field(..., min_length=1, max_length=editorial_servicio.LARGO_MAXIMO)


@router.get("/", response_model=List[EditorialRespuesta])
def listar_editoriales(
    db: Session = Depends(obtener_db),
    personal: Usuario = Depends(require_role(ROLES_PERSONAL)),
):
    """Cada editorial con la cantidad de materiales que tiene."""
    return [EditorialRespuesta(nombre=n, materiales=c) for n, c in editorial_servicio.listar(db)]


@router.put("/")
def renombrar_editorial(
    datos: EditorialRenombrar,
    db: Session = Depends(obtener_db),
    admin: Usuario = Depends(require_role(["admin"])),
):
    """Cambia el nombre de una editorial en todos sus materiales (sirve para unir duplicadas)."""
    cambiados = editorial_servicio.renombrar(db, admin, datos.actual, datos.nuevo)
    return {"materiales_actualizados": cambiados}
